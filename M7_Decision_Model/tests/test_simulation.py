"""Comprehensive Phase 4 unit and integration tests for src/simulation.py."""

from __future__ import annotations

import copy
import math
from fractions import Fraction
from pathlib import Path

import pytest

from src.simulation import (
    compute_block_outcome,
    compute_historical_life_fraction,
    load_and_validate_replay_records,
    make_policy_decision,
    parse_audit,
    read_csv_rows,
    run_phase4_replay,
    simulate_non_overlapping_schedule,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
REF_RESULTS_DIR = PROJECT_ROOT.parent / "M7_Phase4" / "results"


class TestPhase4DecisionAndBoundaryLogic:
    @pytest.mark.parametrize("r", [1, 2, 5, 10, 20, 50])
    def test_threshold_ties_and_neighbours(self, r: int) -> None:
        thresh = 1.0 / (1 + r)
        assert make_policy_decision(math.nextafter(thresh, 0.0), r) == 0
        assert make_policy_decision(thresh, r) == 1
        assert make_policy_decision(Fraction(1, 1 + r), r) == 1
        assert make_policy_decision(math.nextafter(thresh, 1.0), r) == 1

    def test_inclusive_failure_boundary(self) -> None:
        # At t=6, H=5, failure window is (6, 11] => cycles 7..11 inclusive.
        assert compute_block_outcome(6, 5, 7) == 1
        assert compute_block_outcome(6, 5, 11) == 1
        assert compute_block_outcome(6, 5, 12) == 0
        for bad_t in (11, 12):
            with pytest.raises(ValueError):
                compute_block_outcome(bad_t, 5, 11)

    def test_expiry_and_repeated_unused_reservations(self) -> None:
        records = [
            {
                "tool": 99,
                "horizon": 5,
                "review_cycle": t,
                "source_cycle": t,
                "carried_forward": 0,
                "failure_cycle": 16,
                "actual": int(t == 11),
                "model": "synthetic_test",
                "exported_probability": 0.25,
                "decision_probability": 0.25,
                "ref_reserve_at_ratio_10": 1,
            }
            for t in (1, 6, 11)
        ]
        sim = simulate_non_overlapping_schedule(records, r=10)
        assert [row["reserve"] for row in sim] == [1, 1, 1]
        assert [row["outcome"] for row in sim] == [
            "unused_reservation",
            "unused_reservation",
            "covered_failure",
        ]
        assert [row["release_after_cycle"] for row in sim] == [6, 11, ""]
        assert [row["penalty"] for row in sim] == [1, 1, 0]

    def test_decision_excludes_outcome_failure_cycle_and_ref_flag(self) -> None:
        # Pure policy decision takes only (probability, r)
        p = 0.108256958386209
        assert make_policy_decision(p, 10) == 1

        # In simulation, changing actual/failure_cycle/ref_flag on an earlier block
        # does not alter the reserve decision made at that block.
        row1_base = {
            "tool": 8,
            "horizon": 5,
            "review_cycle": 1,
            "source_cycle": 1,
            "carried_forward": 0,
            "failure_cycle": 11,
            "actual": 0,
            "model": "setup_both",
            "exported_probability": p,
            "decision_probability": p,
            "ref_reserve_at_ratio_10": 0,
        }
        row2_term = {
            **row1_base,
            "review_cycle": 6,
            "source_cycle": 6,
            "actual": 1,
            "ref_reserve_at_ratio_10": 1,
        }
        row1_mut = {**row1_base, "failure_cycle": 999, "ref_reserve_at_ratio_10": 0}
        row2_mut = {**row2_term, "failure_cycle": 999, "ref_reserve_at_ratio_10": 0}

        sim_base = simulate_non_overlapping_schedule([row1_base, row2_term], r=10)
        sim_mut = simulate_non_overlapping_schedule([row1_mut, row2_mut], r=10)
        assert [row["reserve"] for row in sim_base] == [1, 1]
        assert [row["reserve"] for row in sim_mut] == [1, 1]

    def test_stops_after_first_failure_and_rejects_post_failure_rows(self) -> None:
        rows = [
            {
                "tool": 5,
                "horizon": 5,
                "review_cycle": 1,
                "source_cycle": 1,
                "carried_forward": 0,
                "failure_cycle": 5,
                "actual": 1,
                "model": "setup",
                "exported_probability": 0.2,
                "decision_probability": 0.2,
                "ref_reserve_at_ratio_10": 1,
            },
            {
                "tool": 5,
                "horizon": 5,
                "review_cycle": 6,
                "source_cycle": 6,
                "carried_forward": 0,
                "failure_cycle": 5,
                "actual": 0,
                "model": "setup",
                "exported_probability": 0.2,
                "decision_probability": 0.2,
                "ref_reserve_at_ratio_10": 1,
            },
        ]
        with pytest.raises(ValueError, match="after cutter failure"):
            simulate_non_overlapping_schedule(rows, r=10)


class TestAuditAndHistoricalBenchmarks:
    def test_first_cycle_failure_excluded_from_audit(self) -> None:
        audit_rows = read_csv_rows(DATA_DIR / "Audit.csv")
        ends, avail = parse_audit(audit_rows)
        assert 11 not in ends
        assert 11 not in avail
        assert len(ends) == 13

    def test_unexpected_first_cycle_or_excluded_tool_rejected(self) -> None:
        audit_rows = read_csv_rows(DATA_DIR / "Audit.csv")
        bad_audit = copy.deepcopy(audit_rows)
        for row in bad_audit:
            if row["tool"] == "11":
                row["status"] = "included"
        with pytest.raises(ValueError, match="missing valid observation at cycle 1"):
            parse_audit(bad_audit)

    def test_historical_life_excludes_held_and_handles_zero_survivors(self) -> None:
        ends = {i: 40 for i in range(12)}
        ends[1] = 31
        ends[0] = 28
        assert compute_historical_life_fraction(ends, 0, 26, 5) == Fraction(1, 11)
        assert compute_historical_life_fraction(ends, 0, 40, 5) == Fraction(1, 1)


class TestFileValidationErrors:
    def test_missing_origin_rejected(self, tmp_path: Path) -> None:
        pred_rows = read_csv_rows(DATA_DIR / "predictions.csv")
        # Remove first review at cycle 1 for tool 2, H=5, setup
        filtered = [
            row
            for row in pred_rows
            if not (row["tool"] == "2" and row["horizon"] == "5" and row["review_cycle"] == "1" and row["model"] == "setup")
        ]
        bad_csv = tmp_path / "missing_origin.csv"
        import csv

        with bad_csv.open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(pred_rows[0].keys()))
            w.writeheader()
            w.writerows(filtered)
        with pytest.raises(ValueError, match="Missing"):
            load_and_validate_replay_records(bad_csv, DATA_DIR / "Audit.csv")

    def test_duplicate_origin_rejected(self, tmp_path: Path) -> None:
        pred_rows = read_csv_rows(DATA_DIR / "predictions.csv")
        dup_rows = pred_rows + [pred_rows[0]]
        bad_csv = tmp_path / "dup_origin.csv"
        import csv

        with bad_csv.open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(pred_rows[0].keys()))
            w.writeheader()
            w.writerows(dup_rows)
        with pytest.raises(ValueError, match="Duplicate"):
            load_and_validate_replay_records(bad_csv, DATA_DIR / "Audit.csv")

    def test_future_source_cycle_rejected(self, tmp_path: Path) -> None:
        pred_rows = read_csv_rows(DATA_DIR / "predictions.csv")
        pred_rows[0]["source_cycle"] = "3"
        bad_csv = tmp_path / "future_source.csv"
        import csv

        with bad_csv.open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(pred_rows[0].keys()))
            w.writeheader()
            w.writerows(pred_rows)
        with pytest.raises(ValueError, match="Invalid carry-forward source_cycle"):
            load_and_validate_replay_records(bad_csv, DATA_DIR / "Audit.csv")

    def test_non_cycle1_start_rejected(self, tmp_path: Path) -> None:
        pred_rows = read_csv_rows(DATA_DIR / "predictions.csv")
        shifted = copy.deepcopy(pred_rows)
        for row in shifted:
            if row["tool"] == "2" and row["horizon"] == "5" and row["review_cycle"] == "1" and row["model"] == "setup":
                row["review_cycle"] = "2"
                row["source_cycle"] = "2"
                break
        bad_csv = tmp_path / "bad_start.csv"
        import csv

        with bad_csv.open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(shifted[0].keys()))
            w.writeheader()
            w.writerows(shifted)
        with pytest.raises(ValueError, match="off-schedule"):
            load_and_validate_replay_records(bad_csv, DATA_DIR / "Audit.csv")


class TestEndToEndPhase4Replay:
    def test_full_replay_126_configs_and_specific_findings(self, tmp_path: Path) -> None:
        out = run_phase4_replay(
            predictions_path=DATA_DIR / "predictions.csv",
            audit_path=DATA_DIR / "Audit.csv",
            scores_path=DATA_DIR / "Scores.csv",
            out_dir=tmp_path,
        )
        assert len(out["replay_r10"]) == 5537
        assert len(out["checked_scores"]) == 126
        assert out["rounding_counts_by_ratio"] == {2: 9, 10: 33}

        # H=5, r=10: current matches both row-by-row; setup_both saves 16 points (10 from Cutter 8)
        pairs = out["comparisons_H5_r10"]
        assert len(pairs) == 198
        assert all(row["current_matches_both"] == 1 for row in pairs)
        assert sum(row["decision_changed"] for row in pairs) == 15
        assert sum(row["both_minus_setup"] for row in pairs) == -16

        per_tool = {row["tool"]: row for row in out["per_tool_H5_r10"]}
        assert per_tool[8]["both_minus_setup"] == -10

        # H=10, r=10 reversal: setup_both (65) worse than setup (58) by +7 points
        within = {
            (row["horizon"], row["shortage_to_unused_ratio"]): row
            for row in out["within_horizon_comparisons"]
        }
        assert within[2, 10]["both_minus_setup"] == 0
        assert within[5, 10]["both_minus_setup"] == -16
        assert within[10, 10]["both_minus_setup"] == 7

        # Cross-check against reference M7_Phase4 outputs if present
        if (REF_RESULTS_DIR / "checked_scores.csv").is_file():
            ref_scores = read_csv_rows(REF_RESULTS_DIR / "checked_scores.csv")
            assert len(ref_scores) == len(out["checked_scores"]) == 126
