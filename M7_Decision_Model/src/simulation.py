"""Phase 4 non-overlapping spare cutter reservation replay simulation.

Replays the first-review-at-1 decision policy independently from M6 exported CSVs
(``predictions.csv``, ``Audit.csv``, and post-hoc verification against ``Scores.csv``),
reusing Phase 2 expected-loss functions in :mod:`src.decision_model`.

Key methodological safeguards
-----------------------------
1. Decision inputs exclude ``actual``, ``failure_cycle``, and ``reserve_at_ratio_10``.
2. Fitted ML probabilities are evaluated literally with no numerical tolerance.
3. Benchmark baselines (``historical_life`` and ``training_prevalence``) are audited
   with exact integer/rational arithmetic derived from ``Audit.csv`` and fold counts,
   while preserving the literal CSV decision separately to track 15-digit rounding diffs.
4. Unused reservations expire after ``t + H``, freeing the spare for subsequent blocks,
   and evaluation stops at each cutter's first failure cycle ``T``.
"""

from __future__ import annotations

import argparse
import csv
import math
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path
from typing import Any

from src.decision_model import (
    expected_penalty_no_reserve,
    expected_penalty_reserve,
    make_decision,
    optimal_threshold,
    realised_penalty,
    validate_penalty_ratio,
)

HORIZONS: tuple[int, ...] = (2, 5, 10)
RATIOS: tuple[int, ...] = (1, 2, 5, 10, 20, 50)
MODELS: tuple[str, ...] = (
    "age_only",
    "setup",
    "setup_current",
    "setup_vibration",
    "setup_both",
    "historical_life",
    "training_prevalence",
)
SETUP_COMPARISON_MODELS: tuple[str, ...] = (
    "setup",
    "setup_current",
    "setup_vibration",
    "setup_both",
)


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def read_csv_rows(path: str | Path) -> list[dict[str, str]]:
    """Read a CSV file preserving exact textual strings for round-trip float parsing."""
    file_path = Path(path)
    if not file_path.is_file():
        raise FileNotFoundError(f"CSV file not found: {file_path}")
    with file_path.open("r", encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    _require(bool(rows), f"CSV file is empty: {file_path}")
    return rows


def save_csv_rows(
    path: str | Path, rows: list[dict[str, Any]], fieldnames: list[str] | None = None
) -> Path:
    """Write rows to CSV using exact round-trip Python str() float representation."""
    out_path = Path(path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fields = fieldnames if fieldnames is not None else (list(rows[0].keys()) if rows else [])
    with out_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    return out_path


def parse_cycle_indices(text: str) -> set[int]:
    """Parse semicolon-delimited integer cycle indices from Audit.csv."""
    cleaned = text.strip()
    return {int(tok) for tok in cleaned.split(";")} if cleaned else set()


def parse_audit(audit_rows: list[dict[str, str]]) -> tuple[dict[int, int], dict[int, set[int]]]:
    """Validate Audit.csv and extract eligible tools' failure cycles and valid origins."""
    failure_cycles: dict[int, int] = {}
    available_cycles: dict[int, set[int]] = {}
    seen_tools: set[int] = set()

    for row in audit_rows:
        tool = int(row["tool"])
        failure_cycle = int(row["failure_cycle"])
        _require(tool not in seen_tools and failure_cycle >= 1, f"Invalid or duplicate audit tool {tool}")
        seen_tools.add(tool)

        _require(
            int(row["source_rows"]) == int(row["prefailure_rows"]) + 1,
            f"Tool {tool}: source_rows must equal prefailure_rows + 1",
        )
        _require(
            int(row["remaining_life_inconsistencies"]) == 0,
            f"Tool {tool}: remaining_life_inconsistencies must be 0",
        )
        _require(
            int(row["incomplete_rows"]) == 0,
            f"Tool {tool}: incomplete_rows must be 0",
        )

        bad_cycles = parse_cycle_indices(row["missing_cycles"]) | parse_cycle_indices(row["duplicate_cycles"])
        good_cycles = set(range(1, failure_cycle)) - bad_cycles
        _require(
            len(good_cycles) == int(row["eligible_training_rows"]),
            f"Tool {tool}: reconstructed good cycles != eligible_training_rows",
        )

        if row["status"] != "included":
            _require(
                failure_cycle == 1 and not good_cycles,
                f"Tool {tool}: unexpected exclusion status '{row['status']}'",
            )
            continue

        _require(1 in good_cycles, f"Tool {tool}: missing valid observation at cycle 1")
        failure_cycles[tool] = failure_cycle
        available_cycles[tool] = good_cycles

    _require(bool(failure_cycles), "No eligible cutters found in Audit.csv")
    return failure_cycles, available_cycles


def compute_historical_life_fraction(
    failure_cycles: dict[int, int], held_tool: int, review_cycle: int, horizon: int
) -> Fraction:
    """Compute exact historical_life failure fraction from surviving OTHER eligible tools.

    Counts other eligible cutters still surviving beyond ``review_cycle`` (``T > t``)
    and how many of those survivors fail in ``(t, t + H]``. Returns ``1/1`` if no
    other cutter survives past ``t``.
    """
    _require(review_cycle >= 1 and horizon > 0, "review_cycle >= 1 and horizon > 0 required")
    survivors = [t_fail for k, t_fail in failure_cycles.items() if k != held_tool and t_fail > review_cycle]
    if not survivors:
        return Fraction(1, 1)
    failures_in_block = sum(1 for t_fail in survivors if t_fail <= review_cycle + horizon)
    return Fraction(failures_in_block, len(survivors))


def compute_block_outcome(review_cycle: int, horizon: int, failure_cycle: int) -> int:
    """Compute binary block failure outcome Y = 1 if t < T <= t + H else 0."""
    _require(
        review_cycle >= 1 and horizon > 0 and review_cycle < failure_cycle,
        f"Invalid review window: t={review_cycle}, H={horizon}, T={failure_cycle}",
    )
    return int(review_cycle < failure_cycle <= review_cycle + horizon)


def make_policy_decision(probability: float | Fraction, r: int | float) -> int:
    """Decide D in {0, 1} strictly from ``probability`` and shortage ratio ``r``.

    Uses exact integer comparison ``numerator * (1 + r) >= denominator`` for
    ``Fraction`` benchmarks, and delegates floating-point probabilities to
    :func:`src.decision_model.make_decision` with zero tolerance fudge factor.
    """
    r_val = validate_penalty_ratio(r)
    if isinstance(probability, Fraction):
        _require(Fraction(0, 1) <= probability <= Fraction(1, 1), "Fraction probability outside [0, 1]")
        if isinstance(r, int) and not isinstance(r, bool):
            return int(probability.numerator * (1 + r) >= probability.denominator)
        r_frac = Fraction(str(r_val))
        return int(probability * (Fraction(1, 1) + r_frac) >= Fraction(1, 1))
    return int(make_decision(float(probability), r_val))


def load_and_validate_replay_records(
    predictions_path: str | Path,
    audit_path: str | Path,
    horizons: tuple[int, ...] = HORIZONS,
    models: tuple[str, ...] = MODELS,
) -> dict[tuple[int, str], list[dict[str, Any]]]:
    """Load and validate first-review-at-1 schedules, outcomes, carry-forward, and benchmarks."""
    pred_rows = read_csv_rows(predictions_path)
    audit_rows = read_csv_rows(audit_path)
    failure_cycles, available_cycles = parse_audit(audit_rows)

    training_fold_counts: dict[tuple[int, int], tuple[int, int]] = {}
    expected_keys: set[tuple[int, int, int, str]] = set()
    for tool, t_fail in failure_cycles.items():
        for horizon in horizons:
            n_train = sum(len(cycles) for other, cycles in available_cycles.items() if other != tool)
            n_pos = sum(
                1
                for other, cycles in available_cycles.items()
                if other != tool
                for s in cycles
                if 1 <= failure_cycles[other] - s <= horizon
            )
            training_fold_counts[tool, horizon] = (n_train, n_pos)
            for review_cycle in range(1, t_fail, horizon):
                for model_name in models:
                    expected_keys.add((tool, horizon, review_cycle, model_name))

    grouped: dict[tuple[int, str], list[dict[str, Any]]] = defaultdict(list)
    for row in pred_rows:
        tool = int(row["tool"])
        horizon = int(row["horizon"])
        review_cycle = int(row["review_cycle"])
        source_cycle = int(row["source_cycle"])
        carried_forward = int(row["carried_forward"])
        failure_cycle = int(row["failure_cycle"])
        actual = int(row["actual"])
        training_rows = int(row["training_rows"])
        training_positives = int(row["training_positives"])
        ref_flag = int(row["reserve_at_ratio_10"])
        model_name = row["model"].strip()

        key = (tool, horizon, review_cycle, model_name)
        _require(key in expected_keys, f"Duplicate or off-schedule record: {key}")
        expected_keys.remove(key)

        _require(
            failure_cycle == failure_cycles[tool],
            f"Failure cycle mismatch for {key}: got {failure_cycle}, expected {failure_cycles[tool]}",
        )
        _require(
            actual == compute_block_outcome(review_cycle, horizon, failure_cycle),
            f"Inconsistent outcome label for {key}",
        )

        valid_prior_sources = [c for c in available_cycles[tool] if c <= review_cycle]
        _require(bool(valid_prior_sources), f"No valid pre-review observation for {key}")
        expected_source = max(valid_prior_sources)
        _require(
            source_cycle == expected_source and carried_forward == int(source_cycle != review_cycle),
            f"Invalid carry-forward source_cycle for {key}: got {source_cycle}, expected {expected_source}",
        )

        _require(
            (training_rows, training_positives) == training_fold_counts[tool, horizon],
            f"Fold training count mismatch for {key}",
        )

        raw_prob = float(row["probability"])
        _require(math.isfinite(raw_prob) and 0.0 <= raw_prob <= 1.0, f"Invalid probability for {key}")

        decision_prob: float | Fraction = raw_prob
        if model_name == "historical_life":
            decision_prob = compute_historical_life_fraction(failure_cycles, tool, review_cycle, horizon)
        elif model_name == "training_prevalence":
            decision_prob = Fraction(training_positives, training_rows)

        if isinstance(decision_prob, Fraction):
            _require(
                math.isclose(float(decision_prob), raw_prob, rel_tol=1e-14, abs_tol=0.0),
                f"Benchmark fraction {decision_prob} disagrees with exported probability {raw_prob} at {key}",
            )

        _require(ref_flag in (0, 1), f"Invalid reserve_at_ratio_10 value {ref_flag} at {key}")

        grouped[horizon, model_name].append(
            {
                "tool": tool,
                "horizon": horizon,
                "review_cycle": review_cycle,
                "source_cycle": source_cycle,
                "carried_forward": carried_forward,
                "failure_cycle": failure_cycle,
                "actual": actual,
                "model": model_name,
                "exported_probability": raw_prob,
                "decision_probability": decision_prob,
                "ref_reserve_at_ratio_10": ref_flag,
            }
        )

    _require(not expected_keys, f"Missing {len(expected_keys)} expected scheduled rows")

    for rows in grouped.values():
        rows.sort(key=lambda r: (r["tool"], r["review_cycle"]))

    return dict(grouped)


def simulate_non_overlapping_schedule(
    records: list[dict[str, Any]], r: int | float
) -> list[dict[str, Any]]:
    """Simulate spare cutter decisions for a validated non-overlapping schedule.

    Decisions depend strictly on each record's ``decision_probability`` and ``r``.
    Observed outcomes are applied only retrospectively to score penalties, detect
    expiry/release after ``t + H`` on unused reservations, and bound the horizon at
    first failure ``T``.
    """
    r_val = validate_penalty_ratio(r)
    threshold = optimal_threshold(r_val)

    by_tool: dict[int, list[dict[str, Any]]] = defaultdict(list)
    for rec in records:
        by_tool[int(rec["tool"])].append(rec)

    simulated: list[dict[str, Any]] = []
    for tool in sorted(by_tool):
        tool_rows = sorted(by_tool[tool], key=lambda x: int(x["review_cycle"]))
        expected_next = 1
        stopped = False
        for rec in tool_rows:
            _require(not stopped, f"Tool {tool}: review present after cutter failure")
            t = int(rec["review_cycle"])
            h = int(rec["horizon"])
            t_fail = int(rec["failure_cycle"])
            y = int(rec["actual"])
            _require(t == expected_next, f"Tool {tool}: expected review at cycle {expected_next}, got {t}")
            _require(t < t_fail, f"Tool {tool}: terminal/post-failure review at cycle {t} (T={t_fail})")

            p_dec = rec["decision_probability"]
            p_float = float(p_dec)
            d = make_policy_decision(p_dec, r)
            e_res = float(expected_penalty_reserve(p_float))
            e_leave = float(expected_penalty_no_reserve(p_float, r_val))
            pts = float(realised_penalty(d, y, r_val))
            pts_out: int | float = int(pts) if pts.is_integer() else pts

            if y == 1:
                outcome_label = "covered_failure" if d == 1 else "missed_failure"
                stopped = True
            else:
                outcome_label = "unused_reservation" if d == 1 else "correct_nonreservation"

            simulated.append(
                {
                    "tool": tool,
                    "horizon": h,
                    "review_cycle": t,
                    "source_cycle": int(rec["source_cycle"]),
                    "carried_forward": int(rec["carried_forward"]),
                    "failure_cycle": t_fail,
                    "actual": y,
                    "model": rec["model"],
                    "exported_probability": float(rec["exported_probability"]),
                    "probability_used": p_float,
                    "exact_fraction": str(p_dec) if isinstance(p_dec, Fraction) else "",
                    "ratio": r,
                    "threshold": threshold,
                    "expected_reserve": e_res,
                    "expected_leave": e_leave,
                    "reserve": d,
                    "block_from": t + 1,
                    "block_through": t + h,
                    "last_observed_cycle": min(t + h, t_fail),
                    # Unused reservation expires and returns to storage after cycle t + H.
                    "release_after_cycle": t + h if (d == 1 and y == 0) else "",
                    "outcome": outcome_label,
                    "penalty": pts_out,
                }
            )
            expected_next = t + h
        _require(stopped, f"Tool {tool}: replay never encountered the cutter's failure block")

    return simulated


def summarise_simulation(sim_rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Compute penalty, coverage, and utilisation summaries from simulated log rows."""
    counts = Counter(row["outcome"] for row in sim_rows)
    tp = counts["covered_failure"]
    fp = counts["unused_reservation"]
    fn = counts["missed_failure"]
    tn = counts["correct_nonreservation"]
    total_pen = sum(row["penalty"] for row in sim_rows)
    n_dec = len(sim_rows)
    return {
        "decisions": n_dec,
        "actual_failures": tp + fn,
        "reservations": tp + fp,
        "unused_reservations": fp,
        "missed_failures": fn,
        "covered_failures": tp,
        "correct_nonreservations": tn,
        "penalty": total_pen,
        "mean_penalty": total_pen / n_dec,
        "coverage": tp / (tp + fn) if (tp + fn) else "",
        "utilisation": tp / (tp + fp) if (tp + fp) else "",
    }


def compute_probabilistic_metrics(records: list[dict[str, Any]]) -> dict[str, float]:
    """Compute Brier score, tie-aware ROC AUC, and non-interpolated average precision."""
    grouped_counts: dict[float, Counter[int]] = defaultdict(Counter)
    for rec in records:
        grouped_counts[float(rec["decision_probability"])][int(rec["actual"])] += 1

    brier = math.fsum(
        (float(rec["decision_probability"]) - int(rec["actual"])) ** 2 for rec in records
    ) / len(records)
    positives = sum(int(rec["actual"]) for rec in records)
    negatives = len(records) - positives
    _require(positives > 0 and negatives > 0, "Both outcome classes required for ROC AUC / AP")

    tp = 0
    fp = 0
    wins = 0.0
    ap = 0.0
    for prob in sorted(grouped_counts, reverse=True):
        one = grouped_counts[prob][1]
        zero = grouped_counts[prob][0]
        wins += (tp + 0.5 * one) * zero
        tp += one
        fp += zero
        ap += one * tp / (tp + fp)

    return {
        "brier": brier,
        "roc_auc": wins / (positives * negatives),
        "average_precision": ap / positives,
    }


def compare_setup_models_h5_r10(
    replay_r10_rows: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Build row-by-row H=5, r=10 setup comparison and per-tool contribution tables."""
    by_review: dict[tuple[int, int], dict[str, dict[str, Any]]] = defaultdict(dict)
    for row in replay_r10_rows:
        if int(row["horizon"]) == 5 and row["model"] in SETUP_COMPARISON_MODELS:
            by_review[int(row["tool"]), int(row["review_cycle"])][row["model"]] = row

    paired_rows: list[dict[str, Any]] = []
    for (tool, review_cycle), model_map in sorted(by_review.items()):
        setup_row = model_map["setup"]
        both_row = model_map["setup_both"]
        entry: dict[str, Any] = {
            "tool": tool,
            "review_cycle": review_cycle,
            "failure_cycle": int(setup_row["failure_cycle"]),
            "actual": int(setup_row["actual"]),
            "carried_forward": int(setup_row["carried_forward"]),
        }
        for model_name in SETUP_COMPARISON_MODELS:
            entry[f"{model_name}_probability"] = model_map[model_name]["probability_used"]
            entry[f"{model_name}_reserve"] = int(model_map[model_name]["reserve"])
        entry["both_minus_setup"] = both_row["penalty"] - setup_row["penalty"]
        entry["decision_changed"] = int(setup_row["reserve"] != both_row["reserve"])
        entry["current_matches_both"] = int(
            model_map["setup_current"]["reserve"] == both_row["reserve"]
        )
        paired_rows.append(entry)

    per_tool_rows: list[dict[str, Any]] = []
    for tool in sorted({row["tool"] for row in paired_rows}):
        tool_group = [row for row in paired_rows if row["tool"] == tool]
        per_tool_rows.append(
            {
                "tool": tool,
                "decisions": len(tool_group),
                "actual_failures": sum(row["actual"] for row in tool_group),
                "different_actions": sum(row["decision_changed"] for row in tool_group),
                "both_minus_setup": sum(row["both_minus_setup"] for row in tool_group),
                "both_vs_current_changes": sum(
                    int(row["setup_both_reserve"] != row["setup_current_reserve"])
                    for row in tool_group
                ),
            }
        )

    return paired_rows, per_tool_rows


def compare_within_horizons(checked_scores: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Build within-horizon penalty comparison across all models and ratios."""
    by_hr: dict[tuple[int, int], dict[str, dict[str, Any]]] = defaultdict(dict)
    for row in checked_scores:
        by_hr[int(row["horizon"]), int(row["shortage_to_unused_ratio"])][row["model"]] = row

    comparisons: list[dict[str, Any]] = []
    for (horizon, ratio), model_map in sorted(by_hr.items()):
        entry: dict[str, Any] = {
            "horizon": horizon,
            "shortage_to_unused_ratio": ratio,
            "threshold": model_map["setup"]["threshold"],
        }
        for model_name in MODELS:
            entry[f"{model_name}_penalty"] = model_map[model_name]["penalty"]
        entry["both_minus_setup"] = (
            model_map["setup_both"]["penalty"] - model_map["setup"]["penalty"]
        )
        entry["current_minus_both"] = (
            model_map["setup_current"]["penalty"] - model_map["setup_both"]["penalty"]
        )
        comparisons.append(entry)
    return comparisons


def verify_against_scores_csv(
    checked_scores: list[dict[str, Any]], scores_path: str | Path, abs_tol: float = 1e-12
) -> None:
    """Verify all 126 computed score rows against M6 Scores.csv post-hoc."""
    ref_rows = read_csv_rows(scores_path)
    key_fn = lambda row: (
        int(row["horizon"]),
        row["model"].strip(),
        int(float(row["shortage_to_unused_ratio"])),
    )
    ref_by_key = {key_fn(row): row for row in ref_rows}
    _require(
        len(ref_by_key) == len(ref_rows) == len(checked_scores),
        f"Score grid count mismatch: ref={len(ref_rows)}, computed={len(checked_scores)}",
    )
    for comp in checked_scores:
        key = (int(comp["horizon"]), comp["model"], int(comp["shortage_to_unused_ratio"]))
        _require(key in ref_by_key, f"Missing reference score row for {key}")
        ref = ref_by_key[key]
        for col, ref_val in ref.items():
            if col == "model":
                continue
            _require(
                math.isclose(float(comp[col]), float(ref_val), rel_tol=0.0, abs_tol=abs_tol),
                f"Score discrepancy at {key} col '{col}': computed={comp[col]} vs ref={ref_val}",
            )


def run_phase4_replay(
    predictions_path: str | Path,
    audit_path: str | Path,
    scores_path: str | Path | None = None,
    out_dir: str | Path | None = None,
    ratios: tuple[int, ...] = RATIOS,
) -> dict[str, Any]:
    """Execute the full Phase 4 non-overlapping replay and post-hoc verification."""
    grouped = load_and_validate_replay_records(predictions_path, audit_path)

    replay_r10: list[dict[str, Any]] = []
    checked_scores: list[dict[str, Any]] = []
    rounding_differences: list[dict[str, Any]] = []

    for (horizon, model_name), records in sorted(grouped.items()):
        prob_metrics = compute_probabilistic_metrics(records)
        for ratio in ratios:
            sim_rows = simulate_non_overlapping_schedule(records, ratio)
            summary = summarise_simulation(sim_rows)
            checked_scores.append(
                {
                    "horizon": horizon,
                    "model": model_name,
                    "shortage_to_unused_ratio": ratio,
                    "threshold": optimal_threshold(float(ratio)),
                    **summary,
                    **prob_metrics,
                }
            )
            if ratio == 10:
                replay_r10.extend(sim_rows)

            for rec, sim in zip(records, sim_rows):
                literal_d = int(make_decision(rec["exported_probability"], float(ratio)))
                if literal_d != sim["reserve"]:
                    literal_penalty = float(realised_penalty(literal_d, rec["actual"], float(ratio)))
                    literal_pen_out = int(literal_penalty) if literal_penalty.is_integer() else literal_penalty
                    rounding_differences.append(
                        {
                            "horizon": horizon,
                            "model": model_name,
                            "ratio": ratio,
                            "tool": rec["tool"],
                            "review_cycle": rec["review_cycle"],
                            "actual": rec["actual"],
                            "exported_probability": rec["exported_probability"],
                            "fraction": str(rec["decision_probability"]),
                            "raw_decision": literal_d,
                            "audited_decision": sim["reserve"],
                            "penalty_change": sim["penalty"] - literal_pen_out,
                        }
                    )
                if ratio == 10:
                    _require(
                        sim["reserve"] == rec["ref_reserve_at_ratio_10"],
                        f"Post-hoc reserve_at_ratio_10 mismatch at {(horizon, model_name, rec['tool'], rec['review_cycle'])}",
                    )

    if scores_path is not None:
        verify_against_scores_csv(checked_scores, scores_path)

    comparisons_h5, per_tool_h5 = compare_setup_models_h5_r10(replay_r10)
    within_horizons = compare_within_horizons(checked_scores)

    rounding_fields = [
        "horizon",
        "model",
        "ratio",
        "tool",
        "review_cycle",
        "actual",
        "exported_probability",
        "fraction",
        "raw_decision",
        "audited_decision",
        "penalty_change",
    ]

    if out_dir is not None:
        out_path = Path(out_dir)
        save_csv_rows(out_path / "replay_r10.csv", replay_r10)
        save_csv_rows(out_path / "checked_scores.csv", checked_scores)
        save_csv_rows(out_path / "rounding_differences.csv", rounding_differences, rounding_fields)
        save_csv_rows(out_path / "comparisons_H5_r10.csv", comparisons_h5)
        save_csv_rows(out_path / "per_tool_H5_r10.csv", per_tool_h5)
        save_csv_rows(out_path / "within_horizon_comparisons.csv", within_horizons)

    return {
        "replay_r10": replay_r10,
        "checked_scores": checked_scores,
        "rounding_differences": rounding_differences,
        "comparisons_H5_r10": comparisons_h5,
        "per_tool_H5_r10": per_tool_h5,
        "within_horizon_comparisons": within_horizons,
        "rounding_counts_by_ratio": dict(Counter(row["ratio"] for row in rounding_differences)),
    }


def main() -> None:
    project_root = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description="Run Phase 4 non-overlapping cutter replay.")
    parser.add_argument("--predictions", type=Path, default=project_root / "data" / "predictions.csv")
    parser.add_argument("--audit", type=Path, default=project_root / "data" / "Audit.csv")
    parser.add_argument("--scores", type=Path, default=project_root / "data" / "Scores.csv")
    parser.add_argument("--out", type=Path, default=project_root / "results" / "tables")
    args = parser.parse_args()

    result = run_phase4_replay(
        predictions_path=args.predictions,
        audit_path=args.audit,
        scores_path=args.scores,
        out_dir=args.out,
    )
    print(
        f"Validated {len(result['replay_r10'])} r=10 rows and "
        f"{len(result['checked_scores'])} score configurations."
    )
    print("Rounding differences by ratio:", result["rounding_counts_by_ratio"])
    print("Outputs written to:", args.out.resolve())


if __name__ == "__main__":
    main()
