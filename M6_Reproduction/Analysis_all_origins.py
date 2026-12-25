"""Extended M6 reproduction script predicting all eligible pre-failure review origins.

Preserves the exact preprocessing, feature transformations, leave-one-tool-out
validation folds, and L2-regularised logistic regression setup (C=1, LBFGS,
StandardScaler, horizons 2/5/10) of ``Analysis_working.py``.

Difference from Analysis_working.py
-----------------------------------
Fits each model once per (horizon, held_tool) fold and evaluates genuine held-out
failure probabilities at EVERY pre-failure review cycle ``t = 1, ..., T - 1``
instead of only ``range(1, T, H)``, saving ``predictions_all_origins.csv`` with
full IEEE-754 floating-point precision (no ``%.15g`` truncation).
"""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
import sklearn
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from Analysis_working import parse_numeric, read_dataset, resolve


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path)
    parser.add_argument("--columns", type=Path, required=True)
    parser.add_argument("--out", type=Path, default=Path("outputs"))
    args = parser.parse_args()

    args.out.mkdir(parents=True, exist_ok=True)
    df = read_dataset(args.dataset)
    df.columns = df.columns.str.strip()
    m = resolve(df, json.loads(args.columns.read_text(encoding="utf-8")))

    d = pd.DataFrame(
        {k: df[m[k]] for k in ["tool", "cycle", "remaining", "type", "adoc", "rdoc", "holder", "hardness"]}
    )
    if d.tool.isna().any():
        raise ValueError("Missing tool ID")
    for k in ["cycle", "remaining"]:
        d[k] = pd.to_numeric(d[k], errors="raise")
    for k in ["adoc", "rdoc", "holder", "hardness"]:
        d[k] = parse_numeric(d[k])
    if d[["cycle", "remaining"]].isna().any().any() or not (d[["cycle", "remaining"]] % 1 == 0).all().all():
        raise ValueError("Cycle and remaining life must be integer counts")
    if (d.cycle < 1).any() or (d.remaining < 0).any():
        raise ValueError("Invalid cycle/remaining life")
    if not pd.api.types.is_numeric_dtype(d.type):
        values = sorted(d.type.dropna().unique())
        if len(values) != 2:
            raise ValueError("Expected two cutter types; check mapping")
        d["type"] = d.type.map({v: i for i, v in enumerate(values)})
    for k in ["current", "vibration"]:
        v = df[m[k]].apply(pd.to_numeric, errors="raise")
        if (v < 0).any().any():
            raise ValueError("Negative standard deviation")
        d[k] = np.log1p(v.mean(axis=1, skipna=False))

    features = ["cycle", "type", "adoc", "rdoc", "holder", "hardness", "current", "vibration"]
    histories = {}
    obs = []
    for tool, g in d.groupby("tool", sort=True):
        terminal = g.loc[g.remaining == 0, "cycle"].unique()
        if len(terminal) != 1:
            raise ValueError(f"Tool {tool}: ambiguous terminal cycle {terminal}")
        T = int(terminal[0])
        g = g.copy()
        if (g.cycle > T).any():
            raise ValueError(f"Tool {tool}: records after failure")
        pre = g[g.cycle < T].copy()
        duplicate = pre.cycle.duplicated(keep=False)
        clean = pre.loc[~duplicate].dropna(subset=features).sort_values("cycle").copy()
        reason = "included" if T > 1 and len(clean) else "no reliable prefailure records"
        if reason == "included":
            if int(clean.cycle.iloc[0]) != 1:
                raise ValueError(f"Tool {tool}: no reliable cycle 1; review protocol needed")
            histories[tool] = (T, clean)
            clean["failure_cycle"] = T
            obs.append(clean)

    if len(histories) < 3:
        raise ValueError("Too few eligible histories")
    train_all = pd.concat(obs, ignore_index=True)

    sets = {
        "age_only": features[:1],
        "setup": features[:6],
        "setup_current": features[:7],
        "setup_vibration": features[:6] + ["vibration"],
        "setup_both": features,
    }

    rows = []
    for H in [2, 5, 10]:
        for held, (T, clean) in histories.items():
            tr = train_all[train_all.tool != held].copy()
            y = ((tr.failure_cycle - tr.cycle) >= 1) & ((tr.failure_cycle - tr.cycle) <= H)
            if y.nunique() != 2:
                raise ValueError("Training fold lacks one class")

            # Evaluate every eligible pre-failure review origin 1..T-1 using latest valid prior record.
            times = list(range(1, T))
            reviews = []
            for t in times:
                row = clean[clean.cycle <= t].iloc[-1].copy()
                source = int(row.cycle)
                row["cycle"] = t
                reviews.append({**row.to_dict(), "source_cycle": source, "review_cycle": t})
            test = pd.DataFrame(reviews)

            probs = {}
            for name, cols in sets.items():
                model = make_pipeline(
                    StandardScaler(),
                    LogisticRegression(C=1, solver="lbfgs", tol=1e-9, max_iter=2000),
                )
                model.fit(tr[cols], y.astype(int))
                probs[name] = model.predict_proba(test[cols])[:, 1]

            probs["training_prevalence"] = np.repeat(y.mean(), len(times))
            other = [v[0] for k, v in histories.items() if k != held]
            probs["historical_life"] = [
                sum(t < x <= t + H for x in other) / sum(x > t for x in other)
                if any(x > t for x in other)
                else 1.0
                for t in times
            ]

            for j, t in enumerate(times):
                for name, pr in probs.items():
                    rows.append(
                        dict(
                            tool=held,
                            horizon=H,
                            review_cycle=t,
                            source_cycle=int(test.iloc[j].source_cycle),
                            carried_forward=int(test.iloc[j].source_cycle != t),
                            failure_cycle=T,
                            actual=int(t < T <= t + H),
                            model=name,
                            probability=float(pr[j]),
                            training_rows=len(tr),
                            training_positives=int(y.sum()),
                        )
                    )

    pred = pd.DataFrame(rows)
    pred["reserve_at_ratio_10"] = (pred.probability >= 1 / 11).astype(int)
    out_csv = args.out / "predictions_all_origins.csv"
    # Omit float_format to preserve full IEEE-754 float64 round-trip precision.
    pred.to_csv(out_csv, index=False)

    meta = {
        "status": "all-origins M6 extension (full float64 precision); no model alterations",
        "dataset_sha256": hashlib.sha256(args.dataset.read_bytes()).hexdigest(),
        "eligible_tools": len(histories),
        "origins_per_horizon_per_model": int(len(pred) // (3 * 7)),
        "models": sorted(pred["model"].unique().tolist()),
        "total_records": int(len(pred)),
        "sklearn": sklearn.__version__,
        "numpy": np.__version__,
        "pandas": pd.__version__,
    }
    (args.out / "all_origins_metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(json.dumps(meta, indent=2))
    print("Saved:", out_csv.resolve())


if __name__ == "__main__":
    main()
