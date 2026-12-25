"""Phase 5 sensitivity analysis across horizons, penalty ratios, and starting cycles.

Evaluates genuine all-origins held-out predictions (``predictions_all_origins.csv``)
across:
- Forecast horizons: ``H in (2, 5, 10)``
- Shortage-to-unused penalty ratios: ``r in (2, 5, 10, 20, 50)``
- Non-overlapping first review cycles: ``1..H`` per horizon
- Policies: all 7 M6 models plus ``always_reserve`` and ``never_reserve``

Reuses :mod:`src.decision_model` and :mod:`src.simulation` safeguards:
- Decisions depend strictly on probability and ``r`` (never ``actual`` or ``T``).
- Exact integer arithmetic handles ``historical_life`` and ``training_prevalence`` ties.
- Repeated starting schedules over the same 13 cutters are analysed as schedule
  sensitivity rather than independent experimental replicates.
"""

from __future__ import annotations

import argparse
import math
import statistics
from collections import defaultdict
from fractions import Fraction
from pathlib import Path
from typing import Any

from src.decision_model import optimal_threshold, realised_penalty, validate_penalty_ratio
from src.simulation import (
    HORIZONS,
    MODELS,
    compute_block_outcome,
    compute_historical_life_fraction,
    make_policy_decision,
    parse_audit,
    read_csv_rows,
    save_csv_rows,
)

SENSITIVITY_RATIOS: tuple[int, ...] = (2, 5, 10, 20, 50)
DETERMINISTIC_POLICIES: tuple[str, ...] = ("always_reserve", "never_reserve")
ALL_POLICIES: tuple[str, ...] = MODELS + DETERMINISTIC_POLICIES


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def _outcome_label(value: int) -> str:
    """Classify penalty difference (candidate - baseline) into win/loss/tie."""
    if value < 0:
        return "win"
    if value > 0:
        return "loss"
    return "tie"


def load_all_origins_records(
    predictions_path: str | Path,
    audit_path: str | Path,
    horizons: tuple[int, ...] = HORIZONS,
    models: tuple[str, ...] = MODELS,
) -> tuple[dict[tuple[int, str, int, int], dict[str, Any]], dict[int, int]]:
    """Load and validate held-out probabilities for every eligible pre-failure origin 1..T-1."""
    pred_rows = read_csv_rows(predictions_path)
    audit_rows = read_csv_rows(audit_path)
    failure_cycles, available_cycles = parse_audit(audit_rows)

    training_fold_counts: dict[tuple[int, int], tuple[int, int]] = {}
    expected_keys: set[tuple[int, str, int, int]] = set()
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
            for model_name in models:
                for review_cycle in range(1, t_fail):
                    expected_keys.add((horizon, model_name, tool, review_cycle))

    indexed: dict[tuple[int, str, int, int], dict[str, Any]] = {}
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

        key = (horizon, model_name, tool, review_cycle)
        _require(key in expected_keys, f"Duplicate or unexpected origin record: {key}")
        expected_keys.remove(key)

        _require(
            failure_cycle == failure_cycles[tool],
            f"Failure cycle mismatch at {key}: got {failure_cycle}, expected {failure_cycles[tool]}",
        )
        _require(
            actual == compute_block_outcome(review_cycle, horizon, failure_cycle),
            f"Outcome label mismatch at {key}",
        )

        valid_prior_sources = [c for c in available_cycles[tool] if c <= review_cycle]
        _require(bool(valid_prior_sources), f"No valid prior source cycle at {key}")
        expected_source = max(valid_prior_sources)
        _require(
            source_cycle == expected_source and carried_forward == int(source_cycle != review_cycle),
            f"Invalid carry-forward origin at {key}: got {source_cycle}, expected {expected_source}",
        )
        _require(
            (training_rows, training_positives) == training_fold_counts[tool, horizon],
            f"Fold training count mismatch at {key}",
        )

        raw_prob = float(row["probability"])
        _require(math.isfinite(raw_prob) and 0.0 <= raw_prob <= 1.0, f"Invalid probability at {key}")

        decision_prob: float | Fraction = raw_prob
        if model_name == "historical_life":
            decision_prob = compute_historical_life_fraction(failure_cycles, tool, review_cycle, horizon)
        elif model_name == "training_prevalence":
            decision_prob = Fraction(training_positives, training_rows)

        if isinstance(decision_prob, Fraction):
            _require(
                math.isclose(float(decision_prob), raw_prob, rel_tol=1e-14, abs_tol=0.0),
                f"Benchmark fraction mismatch at {key}: {decision_prob} vs {raw_prob}",
            )

        _require(ref_flag in (0, 1), f"Invalid reserve_at_ratio_10 flag at {key}")

        indexed[key] = {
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

    _require(not expected_keys, f"Missing {len(expected_keys)} expected all-origins records")
    return indexed, failure_cycles


def extract_non_overlapping_schedule(
    indexed_records: dict[tuple[int, str, int, int], dict[str, Any]],
    failure_cycles: dict[int, int],
    horizon: int,
    first_review_cycle: int,
    model_name: str,
) -> list[dict[str, Any]]:
    """Extract non-overlapping schedule ``range(first_review_cycle, T, horizon)`` for one model."""
    _require(horizon > 0, f"Horizon must be positive, got {horizon}")
    _require(
        1 <= first_review_cycle <= horizon,
        f"first_review_cycle must lie in 1..{horizon}, got {first_review_cycle}",
    )

    schedule: list[dict[str, Any]] = []
    for tool in sorted(failure_cycles):
        t_fail = failure_cycles[tool]
        _require(
            first_review_cycle < t_fail,
            f"Tool {tool} fails at T={t_fail} before/at first review cycle {first_review_cycle}",
        )
        stopped = False
        for review_cycle in range(first_review_cycle, t_fail, horizon):
            _require(not stopped, f"Tool {tool}: unexpected review after first failure")
            rec = indexed_records[horizon, model_name, tool, review_cycle]
            if int(rec["actual"]) == 1:
                stopped = True
            schedule.append(rec)
        _require(stopped, f"Tool {tool}: schedule did not reach failure block")
    return schedule


def evaluate_policy_on_schedule(
    schedule_records: list[dict[str, Any]],
    policy_name: str,
    r: int | float,
) -> tuple[dict[str, Any], int]:
    """Evaluate one policy (probabilistic or deterministic) on a non-overlapping schedule."""
    r_val = validate_penalty_ratio(r)
    threshold = optimal_threshold(r_val)
    is_deterministic = policy_name in DETERMINISTIC_POLICIES

    tp = fp = fn = tn = 0
    total_penalty = 0
    brier_sq_errors: list[float] = []
    rounding_diffs = 0

    for rec in schedule_records:
        y = int(rec["actual"])
        if policy_name == "always_reserve":
            d = 1
        elif policy_name == "never_reserve":
            d = 0
        else:
            p_dec = rec["decision_probability"]
            d = make_policy_decision(p_dec, r)
            brier_sq_errors.append((float(p_dec) - y) ** 2)
            literal_d = make_policy_decision(float(rec["exported_probability"]), r)
            if literal_d != d:
                rounding_diffs += 1

        pen = int(round(float(realised_penalty(d, y, r_val)))) if float(r_val).is_integer() else float(
            realised_penalty(d, y, r_val)
        )
        total_penalty += pen
        if d == 1 and y == 1:
            tp += 1
        elif d == 1 and y == 0:
            fp += 1
        elif d == 0 and y == 1:
            fn += 1
        else:
            tn += 1

    n_decisions = len(schedule_records)
    total_reservations = tp + fp
    actual_failures = tp + fn
    brier: float | str = "" if is_deterministic else math.fsum(brier_sq_errors) / n_decisions

    summary = {
        "horizon": int(schedule_records[0]["horizon"]),
        "shortage_to_unused_ratio": r,
        "threshold": threshold,
        "model": policy_name,
        "decisions": n_decisions,
        "actual_failures": actual_failures,
        "reservations": total_reservations,
        "covered_failures": tp,
        "missed_failures": fn,
        "unused_reservations": fp,
        "correct_nonreservations": tn,
        "total_penalty": total_penalty,
        "avg_penalty_per_decision": total_penalty / n_decisions,
        "failure_coverage_rate": tp / actual_failures if actual_failures else "",
        "reservation_utilisation_rate": tp / total_reservations if total_reservations else "",
        "brier": brier,
    }
    return summary, rounding_diffs


def build_model_comparisons(sensitivity_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Compare models within identical (horizon, first_review_cycle, ratio) schedules."""
    by_scenario: dict[tuple[int, int, int], dict[str, dict[str, Any]]] = defaultdict(dict)
    for row in sensitivity_rows:
        key = (int(row["horizon"]), int(row["first_review_cycle"]), int(row["shortage_to_unused_ratio"]))
        by_scenario[key][str(row["model"])] = row

    comparisons: list[dict[str, Any]] = []
    for (horizon, first_cycle, ratio), model_map in sorted(by_scenario.items()):
        s_base = model_map["setup"]
        s_curr = model_map["setup_current"]
        s_vib = model_map["setup_vibration"]
        s_both = model_map["setup_both"]

        both_minus_setup = s_both["total_penalty"] - s_base["total_penalty"]
        curr_minus_setup = s_curr["total_penalty"] - s_base["total_penalty"]
        vib_minus_setup = s_vib["total_penalty"] - s_base["total_penalty"]
        both_minus_curr = s_both["total_penalty"] - s_curr["total_penalty"]

        row: dict[str, Any] = {
            "horizon": horizon,
            "first_review_cycle": first_cycle,
            "shortage_to_unused_ratio": ratio,
            "decisions": s_base["decisions"],
            "actual_failures": s_base["actual_failures"],
        }
        for policy in ALL_POLICIES:
            row[f"{policy}_penalty"] = model_map[policy]["total_penalty"]

        row.update(
            {
                "both_minus_setup": both_minus_setup,
                "setup_both_vs_setup": _outcome_label(both_minus_setup),
                "both_minus_setup_unused": s_both["unused_reservations"] - s_base["unused_reservations"],
                "both_minus_setup_missed": s_both["missed_failures"] - s_base["missed_failures"],
                "current_minus_setup": curr_minus_setup,
                "setup_current_vs_setup": _outcome_label(curr_minus_setup),
                "current_minus_setup_unused": s_curr["unused_reservations"] - s_base["unused_reservations"],
                "current_minus_setup_missed": s_curr["missed_failures"] - s_base["missed_failures"],
                "vibration_minus_setup": vib_minus_setup,
                "setup_vibration_vs_setup": _outcome_label(vib_minus_setup),
                "vibration_minus_setup_unused": s_vib["unused_reservations"] - s_base["unused_reservations"],
                "vibration_minus_setup_missed": s_vib["missed_failures"] - s_base["missed_failures"],
                "both_minus_current": both_minus_curr,
                "setup_both_vs_current": _outcome_label(both_minus_curr),
                "both_minus_current_unused": s_both["unused_reservations"] - s_curr["unused_reservations"],
                "both_minus_current_missed": s_both["missed_failures"] - s_curr["missed_failures"],
            }
        )
        comparisons.append(row)
    return comparisons


def build_starting_cycle_analysis(sensitivity_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Summarise variability across starting review cycles 1..H on the same 13 cutters."""
    by_hrm: dict[tuple[int, int, str], list[dict[str, Any]]] = defaultdict(list)
    by_hrs: dict[tuple[int, int, int], dict[str, dict[str, Any]]] = defaultdict(dict)
    for row in sensitivity_rows:
        h = int(row["horizon"])
        r = int(row["shortage_to_unused_ratio"])
        s0 = int(row["first_review_cycle"])
        m = str(row["model"])
        by_hrm[h, r, m].append(row)
        by_hrs[h, r, s0][m] = row

    summary_rows: list[dict[str, Any]] = []
    for (horizon, ratio, model_name), rows in sorted(by_hrm.items()):
        rows_sorted = sorted(rows, key=lambda x: int(x["first_review_cycle"]))
        penalties = [float(x["total_penalty"]) for x in rows_sorted]
        covs = [float(x["failure_coverage_rate"]) for x in rows_sorted]
        decs = [int(x["decisions"]) for x in rows_sorted]

        best_row = min(rows_sorted, key=lambda x: (x["total_penalty"], int(x["first_review_cycle"])))
        worst_row = max(rows_sorted, key=lambda x: (x["total_penalty"], -int(x["first_review_cycle"])))

        wins = ties = losses = 0
        for r_item in rows_sorted:
            s0 = int(r_item["first_review_cycle"])
            setup_pen = by_hrs[horizon, ratio, s0]["setup"]["total_penalty"]
            diff = r_item["total_penalty"] - setup_pen
            if diff < 0:
                wins += 1
            elif diff > 0:
                losses += 1
            else:
                ties += 1

        min_pen = min(penalties)
        max_pen = max(penalties)
        summary_rows.append(
            {
                "horizon": horizon,
                "shortage_to_unused_ratio": ratio,
                "model": model_name,
                "starting_cycles_evaluated": len(rows_sorted),
                "min_decisions": min(decs),
                "max_decisions": max(decs),
                "min_penalty": int(min_pen) if min_pen.is_integer() else min_pen,
                "max_penalty": int(max_pen) if max_pen.is_integer() else max_pen,
                "penalty_range": int(max_pen - min_pen) if (max_pen - min_pen).is_integer() else (max_pen - min_pen),
                "mean_penalty_across_starts": statistics.mean(penalties),
                "std_penalty_across_starts": statistics.stdev(penalties) if len(penalties) > 1 else 0.0,
                "best_start_cycle": int(best_row["first_review_cycle"]),
                "worst_start_cycle": int(worst_row["first_review_cycle"]),
                "min_coverage_rate": min(covs),
                "max_coverage_rate": max(covs),
                "mean_coverage_rate": statistics.mean(covs),
                "wins_vs_setup": wins,
                "ties_vs_setup": ties,
                "losses_vs_setup": losses,
            }
        )
    return summary_rows


def build_optimal_policy_table(sensitivity_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Identify optimal overall and predictive policies for each scenario."""
    by_scenario: dict[tuple[int, int, int], dict[str, dict[str, Any]]] = defaultdict(dict)
    for row in sensitivity_rows:
        key = (int(row["horizon"]), int(row["first_review_cycle"]), int(row["shortage_to_unused_ratio"]))
        by_scenario[key][str(row["model"])] = row

    optimal_rows: list[dict[str, Any]] = []
    for (horizon, first_cycle, ratio), model_map in sorted(by_scenario.items()):
        all_items = [model_map[p] for p in ALL_POLICIES]
        pred_items = [model_map[p] for p in MODELS]

        best_all_pen = min(x["total_penalty"] for x in all_items)
        best_all_names = [x["model"] for x in all_items if x["total_penalty"] == best_all_pen]

        best_pred_pen = min(x["total_penalty"] for x in pred_items)
        best_pred_names = [x["model"] for x in pred_items if x["total_penalty"] == best_pred_pen]

        always_pen = model_map["always_reserve"]["total_penalty"]
        never_pen = model_map["never_reserve"]["total_penalty"]

        optimal_rows.append(
            {
                "horizon": horizon,
                "first_review_cycle": first_cycle,
                "shortage_to_unused_ratio": ratio,
                "threshold": model_map["setup"]["threshold"],
                "best_overall_penalty": best_all_pen,
                "best_overall_policies": ";".join(best_all_names),
                "best_predictive_penalty": best_pred_pen,
                "best_predictive_models": ";".join(best_pred_names),
                "always_reserve_penalty": always_pen,
                "never_reserve_penalty": never_pen,
                "always_reserve_strictly_best": int(always_pen < best_pred_pen),
                "always_reserve_beats_or_ties_best_predictive": int(always_pen <= best_pred_pen),
                "always_reserve_minus_best_predictive": always_pen - best_pred_pen,
                "setup_penalty": model_map["setup"]["total_penalty"],
                "setup_both_penalty": model_map["setup_both"]["total_penalty"],
            }
        )
    return optimal_rows


def run_sensitivity_analysis(
    predictions_all_origins_path: str | Path,
    audit_path: str | Path,
    out_dir: str | Path | None = None,
    horizons: tuple[int, ...] = HORIZONS,
    ratios: tuple[int, ...] = SENSITIVITY_RATIOS,
) -> dict[str, Any]:
    """Execute full Phase 5 sensitivity sweep across horizons, ratios, and starting cycles."""
    indexed, failure_cycles = load_all_origins_records(
        predictions_all_origins_path, audit_path, horizons=horizons
    )

    sensitivity_rows: list[dict[str, Any]] = []
    total_rounding_diffs = 0

    for horizon in horizons:
        for first_cycle in range(1, horizon + 1):
            schedules_by_model = {
                model_name: extract_non_overlapping_schedule(
                    indexed, failure_cycles, horizon, first_cycle, model_name
                )
                for model_name in MODELS
            }
            base_schedule = schedules_by_model["setup"]
            for ratio in ratios:
                for policy_name in ALL_POLICIES:
                    sched = (
                        base_schedule
                        if policy_name in DETERMINISTIC_POLICIES
                        else schedules_by_model[policy_name]
                    )
                    summary, r_diffs = evaluate_policy_on_schedule(sched, policy_name, ratio)
                    total_rounding_diffs += r_diffs
                    sensitivity_rows.append(
                        {
                            "horizon": horizon,
                            "first_review_cycle": first_cycle,
                            "shortage_to_unused_ratio": ratio,
                            **{k: v for k, v in summary.items() if k not in ("horizon", "shortage_to_unused_ratio")},
                        }
                    )

    model_comparison = build_model_comparisons(sensitivity_rows)
    starting_cycle_analysis = build_starting_cycle_analysis(sensitivity_rows)
    optimal_policy = build_optimal_policy_table(sensitivity_rows)

    if out_dir is not None:
        out_path = Path(out_dir)
        save_csv_rows(out_path / "sensitivity_results.csv", sensitivity_rows)
        save_csv_rows(out_path / "model_comparison.csv", model_comparison)
        save_csv_rows(out_path / "starting_cycle_analysis.csv", starting_cycle_analysis)
        save_csv_rows(out_path / "optimal_policy_by_scenario.csv", optimal_policy)

    return {
        "sensitivity_results": sensitivity_rows,
        "model_comparison": model_comparison,
        "starting_cycle_analysis": starting_cycle_analysis,
        "optimal_policy_by_scenario": optimal_policy,
        "total_literal_rounding_differences": total_rounding_diffs,
    }


def main() -> None:
    project_root = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description="Run Phase 5 sensitivity analysis.")
    parser.add_argument(
        "--predictions",
        type=Path,
        default=project_root / "data" / "predictions_all_origins.csv",
    )
    parser.add_argument("--audit", type=Path, default=project_root / "data" / "Audit.csv")
    parser.add_argument("--out", type=Path, default=project_root / "results" / "tables")
    args = parser.parse_args()

    out = run_sensitivity_analysis(
        predictions_all_origins_path=args.predictions,
        audit_path=args.audit,
        out_dir=args.out,
    )
    print(
        f"Generated {len(out['sensitivity_results'])} sensitivity rows across "
        f"{len(out['model_comparison'])} scenarios "
        f"(literal CSV rounding differences: {out['total_literal_rounding_differences']})."
    )
    print("Outputs written to:", args.out.resolve())


if __name__ == "__main__":
    main()
