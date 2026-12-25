# Phase 3 Data Validation & M6 Reproduction Report

**Project:** Section 7 – Methodology II (*“When Do Spindle Signals Improve Spare Cutter Planning in CNC Milling?”*, Aven Journal by Kartexa)  
**Scope:** Phase 3 only (M6 reproduction, dataset audit, M7 data integration, and Phase 4 readiness check). No ML training logic was altered, no experimental values were fabricated, and Phase 4+ implementation has not yet started.

---

## 1. Dataset Source and Version

- **File:** [FeatureAndMetadata_Milling.csv](file:///c:/Users/DEBJYOTY%20DASGUPTA/aven/FeatureAndMetadata_Milling.csv) (located in workspace root; retained byte-for-byte unmodified)
- **Public repository:** Figshare DOI `https://doi.org/10.6084/m9.figshare.28589216` (Version 1, File ID `52968974`)
- **Source paper:** Piecuch, G. & Żabiński, T., *Scientific Data* 12, 650 (2025), DOI `https://doi.org/10.1038/s41597-025-04923-y`
- **File size:** `1,797,280` bytes
- **MD5:** `cbcad3f9631e0be6c4f71ff27749108c` (matches Figshare `computed_md5`)
- **SHA-256:** `e125471f983e98ae326e2c47e15f633bb30738e285b9ad6e54b5e364d4d66dbc`
- **Auxiliary verification file:** [metadata.xlsx](file:///c:/Users/DEBJYOTY%20DASGUPTA/aven/metadata.xlsx) (`968` metadata rows) cross-checked across all 968 records with zero discrepancies (`ToolIndex` == `TollIndex`, `RDOC` and `HardnessMean` max absolute difference `0.0`).

---

## 2. Dataset Dimensions & Schema Inspection

Inspected via [inspect_dataset.py](file:///c:/Users/DEBJYOTY%20DASGUPTA/aven/M6_Reproduction/inspect_dataset.py):

- **Raw lines:** `970` lines (`1` dummy header row `Column1;Column2;...;Column131`, `1` real header row, `968` observation rows)
- **Delimiter:** Semicolon (`;`)
- **Tabular shape:** `968` rows × `131` columns
- **Missing values (`NaN`):** `0` across all `968 × 131` cells
- **Exact duplicate rows:** `0`
- **Duplicate `(TollIndex, NumberOfCycle)` records:** `2` rows on Tool `2`, cycle `34` (`P002_F09_C1` and `P002_F09_C2`, both with `CycleToFailure = 16`)
- **Decimal conventions:** Mixed — sensor features use dot decimals (`.` in e.g. `741.619...`), while `RDOC` (`4,5`), `HardnessMean` (`36,67`), and `CycleToFailureNormalized` use European comma decimals (`,`) with `0` dot-containing entries in those columns.
- **Cutters (`TollIndex`):** `14` distinct tools (`2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 101, 102, 103, 105`), each with exactly `1` terminal failure row (`CycleToFailure == 0`).

---

## 3. Verified Column Mapping

Saved explicitly in [mapping.json](file:///c:/Users/DEBJYOTY%20DASGUPTA/aven/M6_Reproduction/mapping.json):

| M6 Role | Verified Source Column(s) | Raw Dtype | Notes / Cross-Check |
|---|---|---|---|
| `tool` | `TollIndex` | `int64` | Source CSV typo for `ToolIndex`; 100% match with `metadata.xlsx` `ToolIndex` |
| `cycle` | `NumberOfCycle` | `int64` | Integer count `>= 1` |
| `remaining` | `CycleToFailure` | `int64` | Unnormalised integer countdown; `0` marks terminal row |
| `type` | `MillingToolType` | `int64` | Binary values `{1, 2}` |
| `adoc` | `ADOC` | `int64` | Values `{5, 10}` mm |
| `rdoc` | `RDOC` | `object` | Values `{'4,5', '8'}` mm; comma decimal converted to `float64` |
| `holder` | `ToolHolderLength` | `int64` | Values `{80, 160}` mm |
| `hardness` | `HardnessMean` | `object` | Comma decimal (e.g. `36,67`) converted to `float64` |
| `current` (3 ch.) | `Current - Spindle L1 - std`, `Current - Spindle L2 - std`, `Current - Spindle L3 - std` | `float64` | Non-negative; combined via `log1p(mean)` |
| `vibration` (3 ch.) | `Accelerometer - Spindle +Y - std`, `Accelerometer - Spindle -Z - std`, `Accelerometer - Spindle -X - std` | `float64` | Non-negative; combined via `log1p(mean)` |

---

## 4. Data Cleaning & Compatibility Corrections

Only CSV-parsing compatibility adjustments were applied in [Analysis_working.py](file:///c:/Users/DEBJYOTY%20DASGUPTA/aven/M6_Reproduction/Analysis_working.py); the original dataset bytes and M6 modelling protocol were preserved untouched:

1. **Dummy header skip & delimiter detection:** `read_dataset()` detects `Column1..Column131` on line 1 (`skiprows=1`) and reads with `sep=';'`.
2. **European decimal normalisation:** `parse_numeric()` replaces `,` with `.` on string values containing `,` and no `.` in `adoc`, `rdoc`, `holder`, and `hardness`.
3. **Explicit slice copy:** `.copy()` added when creating `clean` to avoid pandas `SettingWithCopyWarning`.
4. **M6 protocol cleaning (executed verbatim by the script):**
   - Excluded `14` terminal rows (`NumberOfCycle == T` where `CycleToFailure == 0`), including Tool `11` (`T = 1`, `no reliable prefailure records`).
   - Excluded both ambiguous duplicate rows for Tool `2`, cycle `34` (`keep=False`), leaving `13` eligible tools and `952` eligible pre-failure training rows.
   - `0` remaining-life inconsistencies (`NumberOfCycle + CycleToFailure != T`) across all `968` rows.
   - Missing pre-failure cycles (Tools `2, 3, 5, 6, 7, 9, 102`) carried forward from the last unambiguous completed observation (`133` carried-forward rows across all horizons/models; `5` per model at `H=5`).

---

## 5. Software Environments & Versions

| Environment | Python | NumPy | Pandas | scikit-learn | SciPy / pytest |
|---|---|---|---|---|---|
| `M6_Reproduction/.venv` (fresh venv from `supplied/requirements.txt`) | `3.14.5` | `2.5.5` | `3.1.2` | `1.10.0` | `scipy 1.18.1` |
| `M7_Decision_Model` (workspace Python 3.14) | `3.14.5` | `2.4.6` | `2.3.3` | `1.9.0` | `pytest 9.2.0` |

*Note:* `scikit-learn 1.10.0` emits a `FutureWarning` that `LogisticRegression(C=1)` is deprecated in favour of `alpha=1/C`. Passing `C=1` was preserved as supplied; maximum absolute probability difference across all `5,537` rows between `scikit-learn 1.10.0` and `1.9.0` was `3.94e-10` with zero decision changes.

---

## 6. Model Reproduction & Validation Results

### 6.1 Dataset & Protocol Counts

| Check | Reference Target | Observed (`M6_Reproduction`) | Match |
|---|---:|---:|:---:|
| Original observations | 968 | 968 | Yes |
| Total cutters | 14 | 14 | Yes |
| Eligible cutters | 13 | 13 | Yes |
| Eligible training observations | 952 | 952 | Yes |
| Positive `H=5` training observations | 60 | 60 | Yes |
| `H=5` review decisions per model | 198 | 198 | Yes |

### 6.2 M6 Scores vs. Preliminary Reference Values (`r = 10`)

Values from [Scores.csv](file:///c:/Users/DEBJYOTY%20DASGUPTA/aven/M6_Reproduction/outputs/Scores.csv) compared against [Scores_previously_reported.csv](file:///c:/Users/DEBJYOTY%20DASGUPTA/aven/M6_Reproduction/supplied/Scores_previously_reported.csv):

| Horizon | Model | Unused Reservations (Ref / Obs) | Missed Failures (Ref / Obs) | Penalty (Ref / Obs) |
|---:|---|---:|---:|---:|
| 5 | `historical_life` | 55 / 55 | 8 / 8 | 135 / 135 |
| 5 | `age_only` | 38 / 38 | 9 / 9 | 128 / 128 |
| 5 | `setup` | 42 / 42 | 5 / 5 | 92 / 92 |
| 5 | `setup_both` | 36 / 36 | 4 / 4 | 76 / 76 |
| 2 | `setup` | — / 45 | — / 6 | 105 / 105 |
| 2 | `setup_both` | — / 45 | — / 6 | 105 / 105 |
| 10 | `setup` | — / 28 | — / 3 | 58 / 58 |
| 10 | `setup_both` | — / 25 | — / 4 | 65 / 65 |

### 6.3 M7 Independent Integration Summary (`H = 5, r = 10`)

Computed in [evaluation.py](file:///c:/Users/DEBJYOTY%20DASGUPTA/aven/M7_Decision_Model/src/evaluation.py) strictly from `probability` via [decision_model.py](file:///c:/Users/DEBJYOTY%20DASGUPTA/aven/M7_Decision_Model/src/decision_model.py) (ignoring `reserve_at_ratio_10`):

| Model | Decisions | Actual Failures | Total Reservations | Covered Failures | Unused Reservations | Missed Failures | Total Penalty |
|---|---:|---:|---:|---:|---:|---:|---:|
| `age_only` | 198 | 13 | 42 | 4 | 38 | 9 | 128.0 |
| `historical_life` | 198 | 13 | 49 | 5 | 44 | 8 | 124.0 |
| `setup` | 198 | 13 | 50 | 8 | 42 | 5 | 92.0 |
| `setup_both` | 198 | 13 | 45 | 9 | 36 | 4 | 76.0 |
| `setup_current` | 198 | 13 | 45 | 9 | 36 | 4 | 76.0 |
| `setup_vibration` | 198 | 13 | 51 | 8 | 43 | 5 | 93.0 |
| `training_prevalence` | 198 | 13 | 0 | 0 | 0 | 13 | 130.0 |

---

## 7. Discrepancies & Root-Cause Investigation

1. **Unmodified `supplied/Analysis.py` CSV failure:** Running [supplied/Analysis.py](file:///c:/Users/DEBJYOTY%20DASGUPTA/aven/M6_Reproduction/supplied/Analysis.py) directly on raw `FeatureAndMetadata_Milling.csv` fails with `ValueError: Cannot uniquely identify tool: []` because pandas reads the leading dummy line `Column1;...;Column131` as headers. In addition, the raw CSV uses `TollIndex`, `MillingToolType`, and European comma decimals in `RDOC`/`HardnessMean`. Resolved via [Analysis_working.py](file:///c:/Users/DEBJYOTY%20DASGUPTA/aven/M6_Reproduction/Analysis_working.py) and [mapping.json](file:///c:/Users/DEBJYOTY%20DASGUPTA/aven/M6_Reproduction/mapping.json).
2. **`historical_life` 1-ULP threshold-tie discrepancy (`33` of `5,537` rows):**
   - Cross-checking independent M7 decisions (`p >= 1/11`) against `reserve_at_ratio_10` yields **`5,504 / 5,537` exact matches** and **`33` mismatches**, all exclusively on the `historical_life` baseline (`11` tools × `3` horizons: `H=2` cycle `29`, `H=5` cycle `26`, `H=10` cycle `21`; all with `actual = 0`).
   - **Root cause:** When 1 of 11 surviving tools fails in the next `H` cycles, `Analysis_working.py` computes `1 / 11 = 0.09090909090909091` in IEEE-754 float64 memory (so `prob >= 1/11` is `True` -> `reserve_at_ratio_10 = 1`, giving `55` unused reservations and penalty `135` at `H=5`). However, `Analysis_working.py` exports `predictions.csv` using `float_format='%.15g'`, truncating `1/11` to `0.0909090909090909` — which is **1 ULP (`-1.3877787807814457e-17`) below** `1/11`.
   - Any downstream decision algorithm evaluating `p >= 1/11` cleanly from the CSV without reading `reserve_at_ratio_10` therefore assigns `D = 0` on those 33 rows (changing `historical_life` penalty at `H=5` from `135` to `124`, `H=2` from `143` to `132`, and `H=10` from `84` to `73`).
   - **Impact on ML models:** **Zero mismatches** (`0 / 3,955` ML rows). No ML probability lies within `1e-5` of `1/11`, so all 5 logistic regression models (`age_only`, `setup`, `setup_current`, `setup_vibration`, `setup_both`) and `training_prevalence` match `Scores.csv` and `Scores_previously_reported.csv` identically.
   - Neither M6 serialisation nor M7 decision logic was manipulated to hide this finding; in future M6 exports, omitting `float_format='%.15g'` (or using `%.17g`) would preserve exact float64 round-trip ties.
3. **Supplied file naming & workspace history:** The root workspace files (`Analysis.py`, `README.txt`, `requirements.txt`, `Scores_previously_reported.csv`) correspond to the files referenced as `(1)` in the Phase 3 brief. `M6_Reproduction/supplied/` preserves the unmodified reference copies of `README.txt`, `requirements.txt`, `Scores_previously_reported.csv`, and the pre-edit 136-line `Analysis.py`.

---

## 8. Limitations for Later Phases

- **Starting review cycle coverage (`first_review_cycle = 1` only):** `Analysis_working.py` currently generates review rows only along `range(1, T, H)` (`starting_review_cycles = [1]`). Phase 5 sensitivity analysis requires evaluating every possible first review cycle from `1` to `H` (`1..2`, `1..5`, `1..10`). Additional genuine held-out M6 predictions covering those starting schedules (or all pre-failure cycles `1..T-1`) will be needed before running the Phase 5 starting-cycle sweep. No predictions have been fabricated.
- **Implicit fold and regularisation columns:** `predictions.csv` identifies the held-out leave-one-tool-out fold via `tool` and records `C = 1` only in code / [run_metadata.json](file:///c:/Users/DEBJYOTY%20DASGUPTA/aven/M6_Reproduction/outputs/run_metadata.json), rather than as dedicated CSV columns.

---

## 9. Generated Output Files

- **M6 Reproduction (`M6_Reproduction/`):**
  - [Analysis_working.py](file:///c:/Users/DEBJYOTY%20DASGUPTA/aven/M6_Reproduction/Analysis_working.py)
  - [mapping.json](file:///c:/Users/DEBJYOTY%20DASGUPTA/aven/M6_Reproduction/mapping.json)
  - [inspect_dataset.py](file:///c:/Users/DEBJYOTY%20DASGUPTA/aven/M6_Reproduction/inspect_dataset.py)
  - [predictions.csv](file:///c:/Users/DEBJYOTY%20DASGUPTA/aven/M6_Reproduction/outputs/predictions.csv) (`5,537` rows × `12` columns)
  - [Scores.csv](file:///c:/Users/DEBJYOTY%20DASGUPTA/aven/M6_Reproduction/outputs/Scores.csv) (`126` rows × `14` columns)
  - [Audit.csv](file:///c:/Users/DEBJYOTY%20DASGUPTA/aven/M6_Reproduction/outputs/Audit.csv) (`14` rows × `10` columns)
  - [run_metadata.json](file:///c:/Users/DEBJYOTY%20DASGUPTA/aven/M6_Reproduction/outputs/run_metadata.json)
- **M7 Integration (`M7_Decision_Model/`):**
  - [predictions.csv](file:///c:/Users/DEBJYOTY%20DASGUPTA/aven/M7_Decision_Model/data/predictions.csv) (verified copy integrated for M7)
  - [evaluation.py](file:///c:/Users/DEBJYOTY%20DASGUPTA/aven/M7_Decision_Model/src/evaluation.py)
  - [test_data_integration.py](file:///c:/Users/DEBJYOTY%20DASGUPTA/aven/M7_Decision_Model/tests/test_data_integration.py)
  - [data_validation_report.md](file:///c:/Users/DEBJYOTY%20DASGUPTA/aven/M7_Decision_Model/data_validation_report.md)

---

## 10. Readiness for Phase 4

**Ready to proceed to Phase 4 (Non-Overlapping Reservation Simulation)** using [data/predictions.csv](file:///c:/Users/DEBJYOTY%20DASGUPTA/aven/M7_Decision_Model/data/predictions.csv) for `first_review_cycle = 1` across horizons `H = 2, 5, 10` (`58 / 58` unit and integration tests passing). Before running Phase 5's starting-review-cycle sweep (`1..H`), we should either generate/supply M6 predictions for starting cycles `2..H` or record the `first_review_cycle = 1` limitation explicitly in the Phase 5 scope.
