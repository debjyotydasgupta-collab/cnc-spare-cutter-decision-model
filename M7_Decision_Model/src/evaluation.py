"""Phase 3 data integration and verification for M6 predicted failure probabilities.

Loads ``predictions.csv`` at full IEEE-754 float64 precision, validates schema and
domain integrity, applies the independent Phase 2 M7 decision model strictly to the
``probability`` column, and uses ``reserve_at_ratio_10`` solely as a post-hoc
cross-check (never as a decision input).

Scope note: Full non-overlapping trajectory simulation and starting-cycle sensitivity
analysis belong to Phases 4 and 5.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from src.decision_model import (
    compute_penalty_summary,
    expected_penalty_no_reserve,
    expected_penalty_reserve,
    make_decision,
    optimal_threshold,
    realised_penalty,
    validate_penalty_ratio,
)

REQUIRED_PREDICTION_COLUMNS: tuple[str, ...] = (
    "tool",
    "horizon",
    "review_cycle",
    "source_cycle",
    "carried_forward",
    "failure_cycle",
    "actual",
    "model",
    "probability",
    "training_rows",
    "training_positives",
    "reserve_at_ratio_10",
)

CORE_INTEGRATION_COLUMNS: tuple[str, ...] = tuple(
    col for col in REQUIRED_PREDICTION_COLUMNS if col != "reserve_at_ratio_10"
)


def load_predictions(csv_path: str | Path) -> pd.DataFrame:
    """Load predictions CSV preserving full floating-point precision."""
    path = Path(csv_path)
    if not path.is_file():
        raise FileNotFoundError(f"Predictions file not found: {path}")

    # float_precision='round_trip' preserves exact CSV float64 representation.
    df = pd.read_csv(path, float_precision="round_trip")
    df.columns = df.columns.str.strip()

    missing = [col for col in REQUIRED_PREDICTION_COLUMNS if col not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns in predictions CSV: {missing}")

    if df.empty:
        raise ValueError("Predictions CSV contains zero rows.")

    return df


def _assert_binary_column(series: pd.Series, name: str) -> None:
    vals = pd.to_numeric(series, errors="raise")
    if not np.all(np.isin(vals.to_numpy(), [0, 1])):
        raise ValueError(f"Column '{name}' must contain only binary values 0 or 1.")


def validate_predictions(df: pd.DataFrame) -> dict[str, Any]:
    """Validate schema, integrity, probability bounds, labels, and schedule coverage."""
    missing = [col for col in REQUIRED_PREDICTION_COLUMNS if col not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")
    if df.empty:
        raise ValueError("Predictions DataFrame is empty.")

    null_counts = df[list(REQUIRED_PREDICTION_COLUMNS)].isna().sum()
    if int(null_counts.sum()) > 0:
        bad = {k: int(v) for k, v in null_counts.items() if v > 0}
        raise ValueError(f"Missing values detected in required columns: {bad}")

    dup_mask = df.duplicated(subset=["model", "horizon", "tool", "review_cycle"], keep=False)
    if bool(dup_mask.any()):
        raise ValueError(
            f"Found {int(dup_mask.sum())} duplicate (model, horizon, tool, review_cycle) records."
        )

    probs = pd.to_numeric(df["probability"], errors="raise").to_numpy(dtype=np.float64)
    if not np.all(np.isfinite(probs)) or np.any((probs < 0.0) | (probs > 1.0)):
        raise ValueError("Column 'probability' must contain finite values within [0, 1].")

    for col in ("horizon", "review_cycle", "source_cycle", "failure_cycle", "training_rows", "training_positives"):
        vals = pd.to_numeric(df[col], errors="raise")
        if not np.all((vals % 1) == 0):
            raise ValueError(f"Column '{col}' must contain integer counts.")

    _assert_binary_column(df["actual"], "actual")
    _assert_binary_column(df["carried_forward"], "carried_forward")
    _assert_binary_column(df["reserve_at_ratio_10"], "reserve_at_ratio_10")

    if (df["horizon"] <= 0).any():
        raise ValueError("Forecast horizon must be strictly positive.")
    if (df["review_cycle"] < 1).any() or (df["source_cycle"] < 1).any():
        raise ValueError("Review cycle and source cycle must be >= 1.")
    if (df["source_cycle"] > df["review_cycle"]).any():
        raise ValueError("Future source_cycle > review_cycle leakage detected.")
    if (df["review_cycle"] >= df["failure_cycle"]).any():
        raise ValueError("Post-failure or terminal review_cycle >= failure_cycle detected.")

    expected_actual = (
        ((df["failure_cycle"] - df["review_cycle"]) >= 1)
        & ((df["failure_cycle"] - df["review_cycle"]) <= df["horizon"])
    ).astype(int)
    if not (df["actual"].astype(int) == expected_actual).all():
        raise ValueError("Column 'actual' is inconsistent with 1 <= failure_cycle - review_cycle <= horizon.")

    expected_cf = (df["source_cycle"].astype(int) != df["review_cycle"].astype(int)).astype(int)
    if not (df["carried_forward"].astype(int) == expected_cf).all():
        raise ValueError("Column 'carried_forward' is inconsistent with source_cycle != review_cycle.")

    starts = sorted(int(x) for x in df.groupby(["model", "horizon", "tool"])["review_cycle"].min().unique())
    horizons = sorted(int(x) for x in df["horizon"].unique())
    models = sorted(str(x) for x in df["model"].unique())
    tools = sorted(int(x) for x in df["tool"].unique())

    return {
        "rows": int(len(df)),
        "models": models,
        "horizons": horizons,
        "tools": tools,
        "tool_count": len(tools),
        "starting_review_cycles": starts,
        "only_starts_at_cycle_1": starts == [1],
        "carried_forward_rows": int(df["carried_forward"].sum()),
        "min_probability": float(np.min(probs)),
        "max_probability": float(np.max(probs)),
        "decisions_per_model_by_horizon": {
            int(h): int(len(g) // g["model"].nunique()) for h, g in df.groupby("horizon")
        },
    }


def apply_m7_decision_model(df: pd.DataFrame, r: float = 10.0) -> pd.DataFrame:
    """Compute M7 decisions strictly from ``probability`` using Phase 2 rules.

    Explicitly excludes ``reserve_at_ratio_10`` from decision computation so that M7
    remains mathematically independent of M6's threshold column.
    """
    r_val = validate_penalty_ratio(r)
    missing = [col for col in CORE_INTEGRATION_COLUMNS if col not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns for M7 evaluation: {missing}")

    # Deliberately work from probability & actual without reading reserve_at_ratio_10.
    probs = pd.to_numeric(df["probability"], errors="raise").to_numpy(dtype=np.float64)
    outcomes = pd.to_numeric(df["actual"], errors="raise").to_numpy(dtype=np.int64)

    decisions = make_decision(probs, r_val)
    e_reserve = expected_penalty_reserve(probs)
    e_no_reserve = expected_penalty_no_reserve(probs, r_val)
    realised = realised_penalty(decisions, outcomes, r_val)

    out = df.copy()
    out["m7_penalty_ratio"] = r_val
    out["m7_threshold"] = optimal_threshold(r_val)
    out["m7_expected_penalty_reserve"] = e_reserve
    out["m7_expected_penalty_no_reserve"] = e_no_reserve
    out["m7_decision"] = decisions
    out["m7_realised_penalty"] = realised
    return out


def crosscheck_with_m6_reserve_flag(
    df_evaluated: pd.DataFrame, r: float = 10.0
) -> dict[str, Any]:
    """Post-hoc cross-check of M7 decisions (at r=10) vs M6 ``reserve_at_ratio_10``."""
    r_val = validate_penalty_ratio(r)
    if not np.isclose(r_val, 10.0, rtol=0.0, atol=1e-12):
        raise ValueError("reserve_at_ratio_10 cross-check is only defined for r = 10.")
    for col in ("m7_decision", "reserve_at_ratio_10"):
        if col not in df_evaluated.columns:
            raise ValueError(f"Missing '{col}' column for cross-check.")

    m7 = df_evaluated["m7_decision"].astype(int)
    m6 = df_evaluated["reserve_at_ratio_10"].astype(int)
    mismatch_mask = m7 != m6
    matches = int((~mismatch_mask).sum())
    mismatches = int(mismatch_mask.sum())
    mismatch_df = df_evaluated.loc[mismatch_mask]

    return {
        "total_rows": int(len(df_evaluated)),
        "exact_matches": matches,
        "mismatches": mismatches,
        "all_match": mismatches == 0,
        "mismatch_by_model": {str(k): int(v) for k, v in mismatch_df["model"].value_counts().items()},
        "mismatch_by_horizon": {int(k): int(v) for k, v in mismatch_df["horizon"].value_counts().items()},
    }


def summarise_integrated_decisions(
    df_evaluated: pd.DataFrame, r: float = 10.0
) -> pd.DataFrame:
    """Aggregate M7 penalty summaries by forecast horizon and predictive model."""
    r_val = validate_penalty_ratio(r)
    if "m7_decision" not in df_evaluated.columns:
        raise ValueError("DataFrame must first be processed by apply_m7_decision_model().")

    rows: list[dict[str, Any]] = []
    for (horizon, model), g in df_evaluated.groupby(["horizon", "model"], sort=True):
        summary = compute_penalty_summary(g["m7_decision"], g["actual"], r=r_val)
        rows.append(
            {
                "horizon": int(horizon),
                "model": str(model),
                "carried_forward_decisions": int(g["carried_forward"].sum()),
                **summary,
            }
        )
    return pd.DataFrame(rows)
