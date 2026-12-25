"""Automated tests for Phase 5 all-origins predictions and sensitivity analysis."""

from __future__ import annotations

import copy
import csv
from pathlib import Path

import pytest

from src.sensitivity_analysis import (
    evaluate_policy_on_schedule,
    extract_non_overlapping_schedule,
    load_all_origins_records,
    run_sensitivity_analysis,
)
from src.simulation import read_csv_rows

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
ALL_ORIGINS_PATH = DATA_DIR / "predictions_all_origins.csv"
AUDIT_PATH = DATA_DIR / "Audit.csv"
PHASE4_SCORES_PATH = PROJECT_ROOT / "results" / "tables" / "checked_scores.csv"


class TestAllOriginsValidation:
    def test_counts_and_consistency_with_phase4_cycle1(self) -> None:
        indexed, failure_cycles = load_all_origins_records(ALL_ORIGINS_PATH, AUDIT_PATH)
        assert len(failure_cycles) == 13
        assert len(indexed) == 20454
        # Exactly 974 pre-failure origins per (horizon, model)
        for h in (2, 5, 10):
            for m in (
                "age_only",
                "setup",
                "setup_current",
                "setup_vibration",
                "setup_both",
                "historical_life",
                "training_prevalence",
            ):
                count = sum(1 for (kh, km, _, _) in indexed if kh == h and km == m)
                assert count == 974

        # Verify range(1, T, H) rows agree with Phase 4 predictions.csv
        p4_rows = read_csv_rows(DATA_DIR / "predictions.csv")
        assert len(p4_rows) == 5537
        for row in p4_rows:
            rec = indexed[int(row["horizon"]), row["model"], int(row["tool"]), int(row["review_cycle"])]
            assert rec["source_cycle"] == int(row["source_cycle"])
            assert rec["actual"] == int(row["actual"])
            assert rec["exported_probability"] == pytest.approx(float(row["probability"]), abs=1e-14)

    def test_rejects_missing_or_duplicate_origin(self, tmp_path: Path) -> None:
        rows = read_csv_rows(ALL_ORIGINS_PATH)
        fieldnames = list(rows[0].keys())

        missing_csv = tmp_path / "missing.csv"
        with missing_csv.open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fieldnames)
            w.writeheader()
            w.writerows(rows[1:])
        with pytest.raises(ValueError, match="Missing"):
            load_all_origins_records(missing_csv, AUDIT_PATH)

        dup_csv = tmp_path / "dup.csv"
        with dup_csv.open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fieldnames)
            w.writeheader()
            w.writerows(rows + [rows[0]])
        with pytest.raises(ValueError, match="Duplicate"):
            load_all_origins_records(dup_csv, AUDIT_PATH)

    def test_rejects_invalid_first_review_cycle(self) -> None:
        indexed, failure_cycles = load_all_origins_records(ALL_ORIGINS_PATH, AUDIT_PATH)
        with pytest.raises(ValueError, match="first_review_cycle"):
            extract_non_overlapping_schedule(indexed, failure_cycles, horizon=5, first_review_cycle=0, model_name="setup")
        with pytest.raises(ValueError, match="first_review_cycle"):
            extract_non_overlapping_schedule(indexed, failure_cycles, horizon=5, first_review_cycle=6, model_name="setup")

    def test_rejects_bad_probability_and_source_cycle(self, tmp_path: Path) -> None:
        rows = read_csv_rows(ALL_ORIGINS_PATH)
        fieldnames = list(rows[0].keys())

        bad_prob = copy.deepcopy(rows)
        bad_prob[0]["probability"] = "1.2"
        p_csv = tmp_path / "bad_prob.csv"
        with p_csv.open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fieldnames)
            w.writeheader()
            w.writerows(bad_prob)
        with pytest.raises(ValueError, match="Invalid probability"):
            load_all_origins_records(p_csv, AUDIT_PATH)

        bad_src = copy.deepcopy(rows)
        bad_src[0]["source_cycle"] = "99"
        s_csv = tmp_path / "bad_src.csv"
        with s_csv.open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fieldnames)
            w.writeheader()
            w.writerows(bad_src)
        with pytest.raises(ValueError, match="Invalid carry-forward origin"):
            load_all_origins_records(s_csv, AUDIT_PATH)


class TestScheduleAndDeterministicPolicies:
    def test_non_cycle1_schedule_spacing_and_always_never_policies(self) -> None:
        indexed, failure_cycles = load_all_origins_records(ALL_ORIGINS_PATH, AUDIT_PATH)
        sched = extract_non_overlapping_schedule(
            indexed, failure_cycles, horizon=5, first_review_cycle=3, model_name="setup"
        )
        # Verify Tool 10 (T=15) gets cycles 3 and 8 only (covering 4..8, 9..13) -> wait: 3, 8, 13!
        tool10_cycles = [r["review_cycle"] for r in sched if r["tool"] == 10]
        assert tool10_cycles == [3, 8, 13]
        assert [r["actual"] for r in sched if r["tool"] == 10] == [0, 0, 1]

        always_res, diff_a = evaluate_policy_on_schedule(sched, "always_reserve", 10)
        never_res, diff_n = evaluate_policy_on_schedule(sched, "never_reserve", 10)
        assert diff_a == 0 and diff_n == 0
        assert always_res["brier"] == ""
        assert never_res["brier"] == ""
        assert always_res["failure_coverage_rate"] == 1.0
        assert always_res["missed_failures"] == 0
        assert always_res["total_penalty"] == always_res["decisions"] - 13
        assert never_res["failure_coverage_rate"] == 0.0
        assert never_res["reservations"] == 0
        assert never_res["reservation_utilisation_rate"] == ""
        assert never_res["total_penalty"] == 130


class TestFullSensitivitySuite:
    def test_end_to_end_outputs_and_research_findings(self, tmp_path: Path) -> None:
        out = run_sensitivity_analysis(ALL_ORIGINS_PATH, AUDIT_PATH, out_dir=tmp_path)
        assert out["total_literal_rounding_differences"] == 0
        assert len(out["sensitivity_results"]) == 765
        assert len(out["model_comparison"]) == 85
        assert len(out["starting_cycle_analysis"]) == 135
        assert len(out["optimal_policy_by_scenario"]) == 85

        # Exact match against Phase 4 checked_scores.csv on first_review_cycle = 1
        p4_scores = {
            (int(r["horizon"]), int(r["shortage_to_unused_ratio"]), r["model"]): r
            for r in read_csv_rows(PHASE4_SCORES_PATH)
        }
        s1_rows = [
            r for r in out["sensitivity_results"] if r["first_review_cycle"] == 1 and r["model"] not in ("always_reserve", "never_reserve")
        ]
        assert len(s1_rows) == 105
        for row in s1_rows:
            ref = p4_scores[row["horizon"], row["shortage_to_unused_ratio"], row["model"]]
            assert row["decisions"] == int(ref["decisions"])
            assert row["total_penalty"] == int(ref["penalty"])
            assert row["unused_reservations"] == int(ref["unused_reservations"])
            assert row["missed_failures"] == int(ref["missed_failures"])
            assert row["brier"] == pytest.approx(float(ref["brier"]), abs=1e-12)

        # Verify RQ2 & RQ3 aggregates
        comp = out["model_comparison"]
        assert sum(1 for r in comp if r["setup_both_vs_setup"] == "win") == 64
        assert sum(1 for r in comp if r["setup_both_vs_setup"] == "loss") == 17
        assert sum(1 for r in comp if r["setup_both_vs_setup"] == "tie") == 4
        assert sum(1 for r in comp if r["setup_both_vs_current"] == "tie") == 57

        # Verify RQ5 always_reserve vs predictive policies
        opt = out["optimal_policy_by_scenario"]
        assert sum(r["always_reserve_strictly_best"] for r in opt) == 0
        assert sum(r["always_reserve_beats_or_ties_best_predictive"] for r in opt) == 14

        # Verify RQ6 H=10 r=10: setup_both has lower Brier on all 10 starts yet higher penalty on 6 starts
        h10_r10 = {
            (r["first_review_cycle"], r["model"]): r
            for r in out["sensitivity_results"]
            if r["horizon"] == 10 and r["shortage_to_unused_ratio"] == 10
        }
        assert all(
            h10_r10[s, "setup_both"]["brier"] < h10_r10[s, "setup"]["brier"]
            for s in range(1, 11)
        )
        assert sum(
            1 for s in range(1, 11) if h10_r10[s, "setup_both"]["total_penalty"] > h10_r10[s, "setup"]["total_penalty"]
        ) == 6
