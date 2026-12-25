"""Unit tests for the Phase 2 cost-sensitive spare cutter decision model."""

from __future__ import annotations

import math

import numpy as np
import pandas as pd
import pytest

from src.decision_model import (
    compute_penalty_summary,
    evaluate_single_decision,
    expected_penalty_for_decision,
    expected_penalty_no_reserve,
    expected_penalty_reserve,
    indifference_expected_penalty,
    make_decision,
    optimal_threshold,
    penalty_matrix,
    realised_penalty,
    validate_penalty_ratio,
)


class TestThresholdAndExpectedLoss:
    @pytest.mark.parametrize("r", [0.5, 1, 2, 5, 10, 20, 50, 100])
    def test_optimal_threshold_formula(self, r: float) -> None:
        expected = 1.0 / (1.0 + r)
        assert math.isclose(optimal_threshold(r), expected, rel_tol=0.0, abs_tol=1e-15)

    @pytest.mark.parametrize("r", [1, 2, 5, 10, 20, 50])
    def test_expected_penalties_equal_at_threshold(self, r: float) -> None:
        p_star = optimal_threshold(r)
        e_res = expected_penalty_reserve(p_star)
        e_no = expected_penalty_no_reserve(p_star, r)
        e_indiff = indifference_expected_penalty(r)
        assert math.isclose(e_res, e_no, rel_tol=1e-15, abs_tol=1e-15)
        assert math.isclose(e_res, e_indiff, rel_tol=1e-15, abs_tol=1e-15)
        assert math.isclose(e_indiff, r / (1.0 + r), rel_tol=1e-15, abs_tol=1e-15)

    def test_threshold_decreases_when_r_increases_from_10_to_20(self) -> None:
        t10 = optimal_threshold(10)
        t20 = optimal_threshold(20)
        assert math.isclose(t10, 1.0 / 11.0, abs_tol=1e-15)
        assert math.isclose(t20, 1.0 / 21.0, abs_tol=1e-15)
        assert t20 < t10

    def test_expected_penalty_endpoints(self) -> None:
        assert expected_penalty_reserve(0.0) == 1.0
        assert expected_penalty_reserve(1.0) == 0.0
        assert expected_penalty_no_reserve(0.0, 10.0) == 0.0
        assert expected_penalty_no_reserve(1.0, 10.0) == 10.0


class TestDecisionRule:
    @pytest.mark.parametrize("r", [2, 5, 10, 20, 50])
    def test_probability_exactly_equal_to_threshold_reserves(self, r: float) -> None:
        p_star = optimal_threshold(r)
        assert make_decision(p_star, r) == 1

    @pytest.mark.parametrize("r", [2, 5, 10, 20, 50])
    def test_probability_zero_and_one(self, r: float) -> None:
        assert make_decision(0.0, r) == 0
        assert make_decision(1.0, r) == 1

    def test_just_below_and_above_threshold(self) -> None:
        r = 10.0
        p_star = optimal_threshold(r)
        assert make_decision(math.nextafter(p_star, 0.0), r) == 0
        assert make_decision(p_star, r) == 1
        assert make_decision(math.nextafter(p_star, 1.0), r) == 1

    def test_worked_examples_r10(self) -> None:
        ex1 = evaluate_single_decision(0.08, 10.0)
        assert math.isclose(ex1.expected_penalty_reserve, 0.92, abs_tol=1e-15)
        assert math.isclose(ex1.expected_penalty_no_reserve, 0.80, abs_tol=1e-15)
        assert ex1.decision == 0
        assert math.isclose(ex1.optimal_expected_penalty, 0.80, abs_tol=1e-15)

        ex2 = evaluate_single_decision(0.12, 10.0)
        assert math.isclose(ex2.expected_penalty_reserve, 0.88, abs_tol=1e-15)
        assert math.isclose(ex2.expected_penalty_no_reserve, 1.20, abs_tol=1e-15)
        assert ex2.decision == 1
        assert math.isclose(ex2.optimal_expected_penalty, 0.88, abs_tol=1e-15)

    def test_vectorised_inputs_numpy_and_pandas(self) -> None:
        probs = np.array([0.0, 0.08, 1.0 / 11.0, 0.12, 1.0])
        decisions = make_decision(probs, 10.0)
        assert isinstance(decisions, np.ndarray)
        np.testing.assert_array_equal(decisions, np.array([0, 0, 1, 1, 1]))

        series_decisions = make_decision(pd.Series(probs), 10.0)
        np.testing.assert_array_equal(series_decisions, np.array([0, 0, 1, 1, 1]))

        exp_pen = expected_penalty_for_decision(probs, decisions, 10.0)
        np.testing.assert_allclose(exp_pen, np.minimum(1.0 - probs, 10.0 * probs), atol=1e-15)


class TestPenaltyMatrixAndTotals:
    @pytest.mark.parametrize(
        ("decision", "outcome", "r", "expected"),
        [
            (1, 1, 10.0, 0.0),
            (1, 0, 10.0, 1.0),
            (0, 1, 10.0, 10.0),
            (0, 0, 10.0, 0.0),
            (0, 1, 20.0, 20.0),
            (1, 0, 20.0, 1.0),
        ],
    )
    def test_realised_penalty_all_cells(
        self, decision: int, outcome: int, r: float, expected: float
    ) -> None:
        assert realised_penalty(decision, outcome, r) == expected

    def test_penalty_matrix_dataframe(self) -> None:
        mat = penalty_matrix(10.0)
        assert mat.loc["Reserve (D=1)", "Failure occurs (Y=1)"] == 0.0
        assert mat.loc["Reserve (D=1)", "No failure occurs (Y=0)"] == 1.0
        assert mat.loc["Do not reserve (D=0)", "Failure occurs (Y=1)"] == 10.0
        assert mat.loc["Do not reserve (D=0)", "No failure occurs (Y=0)"] == 0.0

    def test_compute_penalty_summary_formula(self) -> None:
        decisions = [1, 1, 0, 0]
        outcomes = [1, 0, 1, 0]
        summary = compute_penalty_summary(decisions, outcomes, r=10.0)
        assert summary["total_decisions"] == 4
        assert summary["total_reservations"] == 2
        assert summary["covered_failures"] == 1
        assert summary["unused_reservations"] == 1
        assert summary["missed_failures"] == 1
        assert summary["correct_nonreservations"] == 1
        assert summary["total_penalty"] == 11.0

    def test_single_decision_with_outcome(self) -> None:
        ev = evaluate_single_decision(0.08, 10.0, outcome=1)
        assert ev.decision == 0
        assert ev.realised_penalty == 10.0


class TestInputValidation:
    @pytest.mark.parametrize("bad_r", [0, -1, -10.0, float("nan"), float("inf"), float("-inf")])
    def test_invalid_penalty_ratio_raises(self, bad_r: float) -> None:
        with pytest.raises(ValueError):
            validate_penalty_ratio(bad_r)
        with pytest.raises(ValueError):
            optimal_threshold(bad_r)

    def test_boolean_inputs_rejected(self) -> None:
        with pytest.raises(ValueError):
            validate_penalty_ratio(True)  # type: ignore[arg-type]
        with pytest.raises(TypeError):
            make_decision(True, 10.0)  # type: ignore[arg-type]
        with pytest.raises(TypeError):
            realised_penalty(True, 1, 10.0)  # type: ignore[arg-type]

    @pytest.mark.parametrize("bad_p", [-0.01, 1.01, float("nan"), float("inf"), float("-inf")])
    def test_invalid_probability_raises(self, bad_p: float) -> None:
        with pytest.raises(ValueError):
            expected_penalty_reserve(bad_p)
        with pytest.raises(ValueError):
            make_decision(bad_p, 10.0)

    def test_invalid_binary_and_shape_mismatch_raises(self) -> None:
        with pytest.raises(ValueError):
            realised_penalty(2, 0, 10.0)
        with pytest.raises(ValueError):
            realised_penalty([1, 0], [1], 10.0)
        with pytest.raises(ValueError):
            compute_penalty_summary([1, 0], [1, 0, 1], 10.0)
        with pytest.raises(ValueError):
            expected_penalty_for_decision([0.1, 0.2], [1], 10.0)
        with pytest.raises(ValueError):
            compute_penalty_summary([], [], 10.0)
