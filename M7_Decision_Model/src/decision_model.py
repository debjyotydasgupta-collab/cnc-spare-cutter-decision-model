"""Cost-sensitive spare cutter reservation decision model (Section 7 - Methodology II).

Implements expected loss minimisation for deciding whether to reserve a spare CNC
cutting tool at the end of a completed machining cycle, given a calibrated failure
probability ``p`` over the upcoming planning block and relative shortage penalty ``r``.

Mathematical summary
--------------------
Penalty matrix L(D, Y) (cost units normalised so unused reservation cost = 1):
    - Reserve (D = 1), Failure occurs (Y = 1):        0
    - Reserve (D = 1), No failure occurs (Y = 0):     1
    - Do not reserve (D = 0), Failure occurs (Y = 1): r  (r > 0)
    - Do not reserve (D = 0), No failure occurs (Y = 0): 0

Expected penalties:
    E_reserve(p)    = 1 - p
    E_no_reserve(p) = r * p

Optimal threshold and decision rule (tie broken in favour of reserving):
    p_threshold = 1 / (1 + r)
    D = 1  if p >= p_threshold  else  0

Total realised penalty over a sequence of decisions:
    Total_penalty = Unused_reservations + r * Missed_failures

Scope note: This module implements Phase 2 only (core mathematical framework).
Data integration and non-overlapping simulation belong to Phases 3-4.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Union

import numpy as np
import pandas as pd

ArrayLike = Union[float, int, np.ndarray, pd.Series, list[float], tuple[float, ...]]


@dataclass(frozen=True)
class DecisionEvaluation:
    """Detailed breakdown of a single spare cutter reservation decision."""

    probability: float
    penalty_ratio: float
    threshold: float
    expected_penalty_reserve: float
    expected_penalty_no_reserve: float
    decision: int
    optimal_expected_penalty: float
    outcome: int | None = None
    realised_penalty: float | None = None


def _is_bool_scalar(value: object) -> bool:
    """Return True if value is a Python or NumPy boolean scalar."""
    return isinstance(value, (bool, np.bool_))


def _to_float_array(values: ArrayLike, name: str) -> tuple[np.ndarray, bool]:
    """Convert scalar or array-like input to a float64 NumPy array, rejecting booleans."""
    if _is_bool_scalar(values):
        raise TypeError(f"{name} must be numeric, not boolean.")
    if np.ndim(values) == 0:
        try:
            scalar = float(values)  # type: ignore[arg-type]
        except (TypeError, ValueError) as exc:
            raise TypeError(f"{name} must be numeric.") from exc
        return np.asarray(scalar, dtype=np.float64), True

    arr_raw = np.asarray(values)
    if arr_raw.dtype == np.bool_:
        raise TypeError(f"{name} must be numeric, not boolean.")
    try:
        arr = arr_raw.astype(np.float64)
    except (TypeError, ValueError) as exc:
        raise TypeError(f"{name} must contain numeric values only.") from exc
    return arr, False


def _validate_probability(p: ArrayLike) -> tuple[np.ndarray, bool]:
    """Validate that failure probability p is finite and within [0, 1]."""
    arr, is_scalar = _to_float_array(p, "probability p")
    if arr.size == 0:
        raise ValueError("probability p must not be empty.")
    if not np.all(np.isfinite(arr)):
        raise ValueError("probability p must contain finite values only (no NaN or inf).")
    if np.any((arr < 0.0) | (arr > 1.0)):
        raise ValueError("probability p must lie in the closed interval [0, 1].")
    return arr, is_scalar


def validate_penalty_ratio(r: float) -> float:
    """Validate that the relative shortage penalty r is a finite number with r > 0."""
    if _is_bool_scalar(r) or np.ndim(r) != 0:
        raise ValueError("penalty ratio r must be a positive finite numeric scalar.")
    try:
        r_val = float(r)
    except (TypeError, ValueError) as exc:
        raise TypeError("penalty ratio r must be numeric.") from exc
    if not np.isfinite(r_val):
        raise ValueError("penalty ratio r must be finite (no NaN or inf).")
    if r_val <= 0.0:
        raise ValueError("penalty ratio r must be strictly positive (r > 0).")
    return r_val


def _validate_binary(values: ArrayLike, name: str) -> tuple[np.ndarray, bool]:
    """Validate that binary indicator values (D or Y) contain only 0 or 1."""
    if isinstance(values, (bool, np.bool_)):
        raise TypeError(f"{name} must be integer 0 or 1, not boolean.")
    if np.ndim(values) == 0:
        try:
            fval = float(values)  # type: ignore[arg-type]
        except (TypeError, ValueError) as exc:
            raise TypeError(f"{name} must contain integer 0 or 1.") from exc
        if not np.isfinite(fval) or fval not in (0.0, 1.0):
            raise ValueError(f"{name} must contain only 0 or 1.")
        return np.asarray(int(fval), dtype=np.int64), True

    arr_raw = np.asarray(values)
    if arr_raw.dtype == np.bool_:
        raise TypeError(f"{name} must contain integer 0 or 1, not boolean.")
    if arr_raw.size == 0:
        raise ValueError(f"{name} must not be empty.")
    try:
        arr_float = arr_raw.astype(np.float64)
    except (TypeError, ValueError) as exc:
        raise TypeError(f"{name} must contain numeric 0/1 values.") from exc
    if not np.all(np.isfinite(arr_float)):
        raise ValueError(f"{name} must not contain NaN or inf.")
    if not np.all((arr_float == 0.0) | (arr_float == 1.0)):
        raise ValueError(f"{name} must contain only 0 or 1.")
    return arr_float.astype(np.int64), False


def penalty_matrix(r: float) -> pd.DataFrame:
    """Return the normalised 2x2 penalty matrix L(D, Y) as a DataFrame.

    Rows represent decisions (D = 1 Reserve, D = 0 Do not reserve).
    Columns represent outcomes (Y = 1 Failure occurs, Y = 0 No failure occurs).
    """
    r_val = validate_penalty_ratio(r)
    return pd.DataFrame(
        [[0.0, 1.0], [r_val, 0.0]],
        index=["Reserve (D=1)", "Do not reserve (D=0)"],
        columns=["Failure occurs (Y=1)", "No failure occurs (Y=0)"],
    )


def expected_penalty_reserve(p: ArrayLike) -> float | np.ndarray:
    """Compute the expected penalty of reserving a spare cutter: E_reserve = 1 - p."""
    p_arr, is_scalar = _validate_probability(p)
    result = 1.0 - p_arr
    return float(result) if is_scalar else result


def expected_penalty_no_reserve(p: ArrayLike, r: float) -> float | np.ndarray:
    """Compute the expected penalty of not reserving: E_no_reserve = r * p."""
    r_val = validate_penalty_ratio(r)
    p_arr, is_scalar = _validate_probability(p)
    result = r_val * p_arr
    return float(result) if is_scalar else result


def optimal_threshold(r: float) -> float:
    """Compute the Bayes-optimal reservation threshold: p_threshold = 1 / (1 + r)."""
    r_val = validate_penalty_ratio(r)
    return 1.0 / (1.0 + r_val)


def indifference_expected_penalty(r: float) -> float:
    """Compute the common expected penalty at p = p_threshold: E* = r / (1 + r)."""
    r_val = validate_penalty_ratio(r)
    return r_val / (1.0 + r_val)


def make_decision(p: ArrayLike, r: float) -> int | np.ndarray:
    """Apply the optimal threshold rule: D = 1 if p >= 1 / (1 + r) else 0."""
    thresh = optimal_threshold(r)
    p_arr, is_scalar = _validate_probability(p)
    decision = (p_arr >= thresh).astype(np.int64)
    return int(decision) if is_scalar else decision


def expected_penalty_for_decision(
    p: ArrayLike, decision: ArrayLike, r: float
) -> float | np.ndarray:
    """Compute expected penalty E[L(D, Y) | p] = D * (1 - p) + (1 - D) * r * p."""
    r_val = validate_penalty_ratio(r)
    p_arr, p_scalar = _validate_probability(p)
    d_arr, d_scalar = _validate_binary(decision, "decision D")
    if p_arr.shape != d_arr.shape:
        raise ValueError(
            f"Shape mismatch: probability shape {p_arr.shape} != decision shape {d_arr.shape}."
        )
    result = d_arr * (1.0 - p_arr) + (1 - d_arr) * (r_val * p_arr)
    return float(result) if (p_scalar and d_scalar) else result


def realised_penalty(
    decision: ArrayLike, outcome: ArrayLike, r: float
) -> float | np.ndarray:
    """Compute single-block realised penalty L(D, Y) = D*(1-Y) + r*(1-D)*Y."""
    r_val = validate_penalty_ratio(r)
    d_arr, d_scalar = _validate_binary(decision, "decision D")
    y_arr, y_scalar = _validate_binary(outcome, "outcome Y")
    if d_arr.shape != y_arr.shape:
        raise ValueError(
            f"Shape mismatch: decision shape {d_arr.shape} != outcome shape {y_arr.shape}."
        )
    unused = d_arr * (1 - y_arr)
    missed = (1 - d_arr) * y_arr
    result = unused.astype(np.float64) + r_val * missed.astype(np.float64)
    return float(result) if (d_scalar and y_scalar) else result


def evaluate_single_decision(
    p: float, r: float, outcome: int | None = None
) -> DecisionEvaluation:
    """Evaluate a single scalar decision with full expected and optional realised breakdown."""
    p_arr, is_scalar = _validate_probability(p)
    if not is_scalar:
        raise ValueError("evaluate_single_decision expects a scalar probability p.")
    p_val = float(p_arr)
    r_val = validate_penalty_ratio(r)
    thresh = optimal_threshold(r_val)
    e_res = float(1.0 - p_val)
    e_no = float(r_val * p_val)
    dec = 1 if p_val >= thresh else 0
    opt_e = e_res if dec == 1 else e_no

    y_val: int | None = None
    real_pen: float | None = None
    if outcome is not None:
        y_arr, y_scalar = _validate_binary(outcome, "outcome Y")
        if not y_scalar:
            raise ValueError("evaluate_single_decision expects a scalar outcome Y.")
        y_val = int(y_arr)
        real_pen = float(realised_penalty(dec, y_val, r_val))

    return DecisionEvaluation(
        probability=p_val,
        penalty_ratio=r_val,
        threshold=thresh,
        expected_penalty_reserve=e_res,
        expected_penalty_no_reserve=e_no,
        decision=dec,
        optimal_expected_penalty=opt_e,
        outcome=y_val,
        realised_penalty=real_pen,
    )


def compute_penalty_summary(
    decisions: ArrayLike, outcomes: ArrayLike, r: float
) -> dict[str, int | float]:
    """Aggregate realised outcomes and Total_penalty = Unused_reservations + r * Missed_failures.

    Validates binary inputs and matching lengths, then computes confusion-matrix counts
    and total realised penalty across the provided sequence of decisions.
    """
    r_val = validate_penalty_ratio(r)
    d_arr, d_scalar = _validate_binary(decisions, "decisions")
    y_arr, y_scalar = _validate_binary(outcomes, "outcomes")
    if d_scalar or y_scalar:
        d_arr = np.atleast_1d(d_arr)
        y_arr = np.atleast_1d(y_arr)
    if d_arr.shape != y_arr.shape:
        raise ValueError(
            f"Shape mismatch: decisions shape {d_arr.shape} != outcomes shape {y_arr.shape}."
        )
    if d_arr.ndim != 1:
        raise ValueError("decisions and outcomes must be 1-dimensional sequences.")

    covered = int(np.sum((d_arr == 1) & (y_arr == 1)))
    unused = int(np.sum((d_arr == 1) & (y_arr == 0)))
    missed = int(np.sum((d_arr == 0) & (y_arr == 1)))
    correct_non = int(np.sum((d_arr == 0) & (y_arr == 0)))
    total_penalty = float(unused + r_val * missed)

    return {
        "penalty_ratio": r_val,
        "threshold": optimal_threshold(r_val),
        "total_decisions": int(d_arr.size),
        "total_reservations": covered + unused,
        "covered_failures": covered,
        "unused_reservations": unused,
        "missed_failures": missed,
        "correct_nonreservations": correct_non,
        "total_penalty": total_penalty,
    }
