"""Unit and integration tests for Phase 3 M6->M7 predictions integration."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from src.evaluation import (
    apply_m7_decision_model,
    crosscheck_with_m6_reserve_flag,
    load_predictions,
    summarise_integrated_decisions,
    validate_predictions,
)

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "predictions.csv"


def _sample_predictions() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "tool": 2,
                "horizon": 5,
                "review_cycle": 1,
                "source_cycle": 1,
                "carried_forward": 0,
                "failure_cycle": 50,
                "actual": 0,
                "model": "setup",
                "probability": 0.08,
                "training_rows": 907,
                "training_positives": 55,
                "reserve_at_ratio_10": 0,
            },
            {
                "tool": 2,
                "horizon": 5,
                "review_cycle": 6,
                "source_cycle": 6,
                "carried_forward": 0,
                "failure_cycle": 50,
                "actual": 0,
                "model": "setup",
                "probability": 0.12,
                "training_rows": 907,
                "training_positives": 55,
                "reserve_at_ratio_10": 1,
            },
            {
                "tool": 2,
                "horizon": 5,
                "review_cycle": 46,
                "source_cycle": 46,
                "carried_forward": 0,
                "failure_cycle": 50,
                "actual": 1,
                "model": "setup",
                "probability": 1.0 / 11.0,
                "training_rows": 907,
                "training_positives": 55,
                "reserve_at_ratio_10": 1,
            },
        ]
    )


class TestValidationChecks:
    def test_valid_sample_passes(self) -> None:
        info = validate_predictions(_sample_predictions())
        assert info["rows"] == 3
        assert info["only_starts_at_cycle_1"] is True

    def test_rejects_duplicate_record(self) -> None:
        df = _sample_predictions()
        df = pd.concat([df, df.iloc[[0]]], ignore_index=True)
        with pytest.raises(ValueError, match="duplicate"):
            validate_predictions(df)

    def test_rejects_out_of_range_probability(self) -> None:
        df = _sample_predictions()
        df.loc[0, "probability"] = 1.05
        with pytest.raises(ValueError, match="probability"):
            validate_predictions(df)

    def test_rejects_inconsistent_actual_label(self) -> None:
        df = _sample_predictions()
        df.loc[0, "actual"] = 1
        with pytest.raises(ValueError, match="actual"):
            validate_predictions(df)

    def test_rejects_post_failure_review_cycle(self) -> None:
        df = _sample_predictions()
        df.loc[0, "review_cycle"] = 50
        with pytest.raises(ValueError, match="failure_cycle"):
            validate_predictions(df)


class TestIndependentM7DecisionIntegration:
    def test_ignores_reserve_at_ratio_10_during_decision_making(self) -> None:
        df = _sample_predictions()
        df_corrupted_flag = df.copy()
        # Flip every M6 flag; M7 decisions must remain strictly driven by probability.
        df_corrupted_flag["reserve_at_ratio_10"] = 1 - df_corrupted_flag["reserve_at_ratio_10"]

        eval_clean = apply_m7_decision_model(df, r=10.0)
        eval_corrupted = apply_m7_decision_model(df_corrupted_flag, r=10.0)
        pd.testing.assert_series_equal(eval_clean["m7_decision"], eval_corrupted["m7_decision"])

        df_no_flag = df.drop(columns=["reserve_at_ratio_10"])
        eval_no_flag = apply_m7_decision_model(df_no_flag, r=10.0)
        pd.testing.assert_series_equal(eval_clean["m7_decision"], eval_no_flag["m7_decision"])

        check = crosscheck_with_m6_reserve_flag(eval_corrupted, r=10.0)
        assert check["mismatches"] == 3
        assert check["all_match"] is False


class TestRealIntegratedPredictions:
    @pytest.mark.skipif(not DATA_PATH.is_file(), reason="Integrated predictions.csv not present")
    def test_integrated_dataset_validation_and_targets(self) -> None:
        df = load_predictions(DATA_PATH)
        info = validate_predictions(df)
        assert info["rows"] == 5537
        assert info["tool_count"] == 13
        assert info["horizons"] == [2, 5, 10]
        assert info["only_starts_at_cycle_1"] is True
        assert info["decisions_per_model_by_horizon"] == {2: 491, 5: 198, 10: 102}

        evaluated = apply_m7_decision_model(df, r=10.0)
        check = crosscheck_with_m6_reserve_flag(evaluated, r=10.0)
        assert check["total_rows"] == 5537
        assert check["exact_matches"] == 5504
        # Genuine 1-ULP discrepancy from M6's float_format='%.15g' truncating 1/11 in historical_life.
        assert check["mismatches"] == 33
        assert check["mismatch_by_model"] == {"historical_life": 33}
        assert check["mismatch_by_horizon"] == {2: 11, 5: 11, 10: 11}

        summary = summarise_integrated_decisions(evaluated, r=10.0)
        h5_setup = summary[(summary["horizon"] == 5) & (summary["model"] == "setup")].iloc[0]
        assert h5_setup["total_decisions"] == 198
        assert h5_setup["unused_reservations"] == 42
        assert h5_setup["missed_failures"] == 5
        assert h5_setup["total_penalty"] == 92.0

        h5_both = summary[(summary["horizon"] == 5) & (summary["model"] == "setup_both")].iloc[0]
        assert h5_both["total_decisions"] == 198
        assert h5_both["unused_reservations"] == 36
        assert h5_both["missed_failures"] == 4
        assert h5_both["total_penalty"] == 76.0
