"""Working copy of supplied Analysis.py for M6 reproduction.

Preserves the exact M6 mathematical methodology (L2-regularised logistic regression
with C=1, LBFGS, StandardScaler inside leave-one-tool-out CV, log1p mean std features,
horizons 2/5/10, terminal/duplicate exclusion, carry-forward on review schedule) while
adding strict CSV-compatibility handling for the unmodified Figshare export:
1. Skips the leading dummy ``Column1;Column2;...`` header row when present and reads
   semicolon-delimited CSV cleanly.
2. Parses European decimal commas (e.g. ``4,5``, ``36,67``) in RDOC and HardnessMean.
3. Copies sliced clean frames explicitly to avoid pandas SettingWithCopyWarning.
"""

import argparse
import hashlib
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd
import sklearn
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler


def norm(x):
    return re.sub(r"[^a-z0-9]", "", str(x).lower())


def resolve(df, override):
    names = list(df.columns)
    aliases = {
        "tool": ["ToolNumber", "Tool Number", "ToolNo", "CutterNumber", "ToolID", "ToolIndex", "TollIndex"],
        "cycle": ["NumberOfCycle", "NumberOfCycles", "CycleNumber", "Cycle", "NOC"],
        "remaining": ["CycleToFailure", "CyclesToFailure"],
        "type": ["ToolType", "CutterType", "TypeOfTool", "Tool type", "MillingToolType"],
        "adoc": ["ADOC", "AxialDepthOfCut"],
        "rdoc": ["RDOC", "RadialDepthOfCut"],
        "holder": ["ToolHolderLength", "HolderLength"],
        "hardness": [
            "Hardness",
            "SampleHardness",
            "MeanHardness",
            "HardnessMean",
            "AverageHardness",
            "HardnessHRC",
            "SampleHardnessMean",
        ],
    }
    out = {}
    for key, opts in aliases.items():
        matches = [n for n in names if norm(n) in {norm(x) for x in opts}]
        if key == "hardness" and not matches:
            matches = [n for n in names if "hardness" in norm(n)]
        if key in override:
            matches = [override[key]]
        if len(matches) != 1 or matches[0] not in names:
            raise ValueError(f"Cannot uniquely identify {key}: {matches}. Use --columns. Headers: {names}")
        out[key] = matches[0]
    for key, term in [("current", "current"), ("vibration", "accelerometer")]:
        matches = [
            n
            for n in names
            if "spindle" in norm(n)
            and term in norm(n)
            and ("std" in norm(n) or "standarddeviation" in norm(n))
        ]
        if key == "vibration" and len(matches) != 3:
            matches = [
                n
                for n in names
                if "spindle" in norm(n)
                and ("vibration" in norm(n) or "acceleration" in norm(n))
                and ("std" in norm(n) or "standarddeviation" in norm(n))
            ]
        if key in override:
            matches = override[key]
        if len(matches) != 3 or len(set(matches)) != 3 or not set(matches) <= set(names):
            raise ValueError(f"Need exactly three {key} std columns, found {matches}. Use --columns. Headers: {names}")
        out[key] = matches
    return out


def parse_numeric(s):
    if pd.api.types.is_numeric_dtype(s):
        return s
    # Convert European decimal commas (no dots present) without altering source file bytes.
    cleaned = s.map(
        lambda v: v.strip().replace(",", ".") if isinstance(v, str) and "," in v and "." not in v else v
    )
    return pd.to_numeric(cleaned, errors="raise")


def read_dataset(path):
    with path.open("r", encoding="utf-8-sig") as f:
        first_line = f.readline().strip()
    first_cells = [c.strip() for c in re.split(r"[;,\t]", first_line) if c.strip()]
    has_dummy_header = bool(first_cells) and all(re.fullmatch(r"Column\d+", c) for c in first_cells)
    sep = ";" if first_line.count(";") > first_line.count(",") else None
    return pd.read_csv(
        path,
        sep=sep,
        skiprows=1 if has_dummy_header else 0,
        engine="python" if sep is None else "c",
        encoding="utf-8-sig",
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("dataset", type=Path)
    p.add_argument("--columns", type=Path)
    p.add_argument("--out", type=Path, default=Path("outputs"))
    p.add_argument("--ratios", type=float, nargs="+", default=[1, 2, 5, 10, 20, 50])
    a = p.parse_args()
    if any(r <= 0 for r in a.ratios):
        p.error("All ratios must be positive")
    a.out.mkdir(parents=True, exist_ok=True)
    df = read_dataset(a.dataset)
    df.columns = df.columns.str.strip()
    m = resolve(df, json.loads(a.columns.read_text(encoding="utf-8")) if a.columns else {})
    d = pd.DataFrame({k: df[m[k]] for k in ["tool", "cycle", "remaining", "type", "adoc", "rdoc", "holder", "hardness"]})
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
    audit = []
    histories = {}
    obs = []
    for tool, g in d.groupby("tool", sort=True):
        # Terminal row defines failure cycle; check against remaining-life values.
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
        missing = sorted(set(range(1, T)) - set(pre.cycle.astype(int)))
        ambiguous = sorted(set(pre.loc[duplicate, "cycle"].astype(int)))
        inconsistent = int(((g.cycle + g.remaining) != T).sum())
        reason = "included" if T > 1 and len(clean) else "no reliable prefailure records"
        audit.append(
            dict(
                tool=tool,
                source_rows=len(g),
                failure_cycle=T,
                prefailure_rows=len(pre),
                eligible_training_rows=len(clean),
                duplicate_cycles=";".join(map(str, ambiguous)),
                missing_cycles=";".join(map(str, missing)),
                incomplete_rows=int(pre[features].isna().any(axis=1).sum()),
                remaining_life_inconsistencies=inconsistent,
                status=reason,
            )
        )
        if reason == "included":
            if int(clean.cycle.iloc[0]) != 1:
                raise ValueError(f"Tool {tool}: no reliable cycle 1; review protocol needed")
            histories[tool] = (T, clean)
            clean["failure_cycle"] = T
            obs.append(clean)
    pd.DataFrame(audit).to_csv(a.out / "Audit.csv", index=False)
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
            times = list(range(1, T, H))
            # Use last unambiguous completed observation; age remains actual review age.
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
    pred.to_csv(a.out / "predictions.csv", index=False, float_format="%.15g")
    scores = []
    for (H, name), g in pred.groupby(["horizon", "model"]):
        actual = g.actual.astype(bool)
        prob = g.probability
        for ratio in a.ratios:
            reserve = prob >= 1 / (1 + ratio)
            fp = int((reserve & ~actual).sum())
            fn = int((~reserve & actual).sum())
            tp = int((reserve & actual).sum())
            tn = int((~reserve & ~actual).sum())
            scores.append(
                dict(
                    horizon=H,
                    model=name,
                    shortage_to_unused_ratio=ratio,
                    threshold=1 / (1 + ratio),
                    decisions=len(g),
                    actual_failures=int(actual.sum()),
                    unused_reservations=fp,
                    missed_failures=fn,
                    covered_failures=tp,
                    correct_nonreservations=tn,
                    penalty=fp + ratio * fn,
                    brier=brier_score_loss(actual, prob),
                    roc_auc=roc_auc_score(actual, prob) if actual.nunique() == 2 else np.nan,
                    average_precision=average_precision_score(actual, prob),
                )
            )
    pd.DataFrame(scores).to_csv(a.out / "Scores.csv", index=False)
    meta = {
        "status": "reconstructed implementation; compare independently against prior pilot before citation",
        "dataset_sha256": hashlib.sha256(a.dataset.read_bytes()).hexdigest(),
        "source_rows": len(df),
        "eligible_rows": len(train_all),
        "eligible_tools": len(histories),
        "positive_training_rows_H5": int((train_all.failure_cycle - train_all.cycle).between(1, 5).sum()),
        "columns": m,
        "sklearn": sklearn.__version__,
        "numpy": np.__version__,
        "pandas": pd.__version__,
    }
    (a.out / "run_metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(json.dumps(meta, indent=2))
    print("Outputs:", a.out.resolve())


if __name__ == "__main__":
    main()
