"""Step 3 dataset inspection script for FeatureAndMetadata_Milling.csv."""

import hashlib
import json
from pathlib import Path

import pandas as pd


def inspect_dataset(csv_path: Path, mapping_path: Path) -> dict:
    raw_bytes = csv_path.read_bytes()
    lines = csv_path.read_text(encoding="utf-8-sig").splitlines()
    mapping = json.loads(mapping_path.read_text(encoding="utf-8"))

    df = pd.read_csv(csv_path, sep=";", skiprows=1, encoding="utf-8-sig")
    df.columns = df.columns.str.strip()

    comma_cols = [
        c
        for c in df.columns
        if df[c].dtype == object and df[c].astype(str).str.contains(",", regex=False).any()
    ]
    mapped_cols = [
        mapping["tool"],
        mapping["cycle"],
        mapping["remaining"],
        mapping["type"],
        mapping["adoc"],
        mapping["rdoc"],
        mapping["holder"],
        mapping["hardness"],
        *mapping["current"],
        *mapping["vibration"],
    ]

    dups = df[df.duplicated(subset=[mapping["tool"], mapping["cycle"]], keep=False)][
        ["FileName", mapping["tool"], mapping["cycle"], mapping["remaining"]]
    ].to_dict("records")

    summary = {
        "file": str(csv_path.resolve()),
        "size_bytes": len(raw_bytes),
        "md5": hashlib.md5(raw_bytes).hexdigest(),
        "sha256": hashlib.sha256(raw_bytes).hexdigest(),
        "total_lines": len(lines),
        "line_1_dummy_header": lines[0][:60] + "...",
        "delimiter": ";",
        "rows": int(df.shape[0]),
        "columns": int(df.shape[1]),
        "total_nulls": int(df.isna().sum().sum()),
        "mapped_columns_present": all(c in df.columns for c in mapped_cols),
        "comma_decimal_columns": comma_cols,
        "mapped_dtypes": {c: str(df[c].dtype) for c in mapped_cols},
        "unique_tools": sorted(int(x) for x in df[mapping["tool"]].unique()),
        "tool_count": int(df[mapping["tool"]].nunique()),
        "terminal_failure_rows": int((df[mapping["remaining"]] == 0).sum()),
        "duplicate_tool_cycle_rows": dups,
    }
    return summary


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    result = inspect_dataset(
        root / "FeatureAndMetadata_Milling.csv",
        Path(__file__).resolve().parent / "mapping.json",
    )
    print(json.dumps(result, indent=2))
