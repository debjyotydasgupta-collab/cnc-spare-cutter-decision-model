# Phase 6 Validation & Integration Report

**Project:** Section 7 – Methodology II (*“When Do Spindle Signals Improve Spare Cutter Planning in CNC Milling?”*, Aven Journal by Kartexa)  
**Scope:** Integration of Phase 6 publication figures, standalone verification, notebook visualisations, and revised Phase 5 findings inside `M7_Decision_Model`. M6 scripts, data tables, original reports, and previous test suites remain unchanged.

---

## 1. Input Verification & Baseline Comparison

Compared local [results/tables/sensitivity_results.csv](results/tables/sensitivity_results.csv) against the reference package copy (`../M7_Phase6/sensitivity_results.csv`) by `(horizon, first_review_cycle, shortage_to_unused_ratio, model)` and field:

- **Rows compared:** `765` (`85` scenarios × `9` policies) across `17` columns
- **Mismatches (tolerance `1e-12`, preserving blanks):** `0`
- **Maximum numeric difference:** `0.0`

### Independent Verification Output ([phase6_verification.json](phase6_verification.json))

- **Eligible cutters:** `13`
- **All-origins forecasts verified:** `20,454` (`974` pre-failure origins × `3` horizons × `7` models)
- **Prior Phase 4 rows verified:** `5,537` (maximum probability difference `7.771561172376096e-16` due to Phase 4's `%.15g` formatting; `0` flag mismatches)
- **Sensitivity results verified:** `765` across `85` scenarios (`10` at $H=2$, `25` at $H=5$, `50` at $H=10$)
- **Tied-penalty vs decision-level nuance (`setup_both` vs `setup_current`):** `57` tied scenarios overall; `55` matched on every decision, while `2` scenarios (`[5, 1, 20]` and `[5, 1, 50]`) differed on `2` decisions per scenario while maintaining equal total penalty.
- **`H = 10` pooled mean squared error by outcome (`setup` $\to$ `setup_both`):**
  - Survival blocks (`844` windows): `0.06238168` $\to$ `0.05575356`
  - Failure blocks (`130` windows): `0.50989215` $\to$ `0.47743383`

---

## 2. Commands Executed & Observed Results

All commands executed from `M7_Decision_Model/` using the workspace Python 3.14.5 environment (`numpy 2.4.6`, `pandas 2.3.3`, `matplotlib 3.11.0`, `pytest 9.2.0`):

1. **Pre-integration test check:** `python -m pytest -q` $\to$ **`82 passed` in `8.49s`** (1 `anyio` pytest deprecation warning).
2. **External reference verification:** `python ../M7_Phase6/verify_phase5.py . --scores results/tables/sensitivity_results.csv --out phase6_verification.json` $\to$ exited `0`, verified `13` tools, `20,454` forecasts, `5,537` prior rows, `765` score rows.
3. **Regenerated figures from integrated script:** `python src/phase6/make_figures.py --scores results/tables/sensitivity_results.csv --out results/figures/phase6` $\to$ exited `0`, generated `6` PDF/PNG pairs plus `M7_Phase6_Figures.pdf`.
4. **Notebook execution:** `python -m jupyter nbconvert --to notebook --execute --inplace notebooks/decision_analysis.ipynb` $\to$ exited `0` (`106,498` bytes written; `1` Phase 6 heading, `17/17` relative links valid).
5. **Post-integration test rerun:** `python -m pytest -q` $\to$ **`82 passed` in `8.68s`** (`0` failures).
6. **Integrated verifier rerun:** `python src/phase6/verify_phase5.py . --scores results/tables/sensitivity_results.csv --out phase6_verification.json` $\to$ exited `0`, identical verification payload.

---

## 3. Figure Checks (`results/figures/phase6/`)

Inspected all six high-resolution PNG exports (`read_file` at high resolution), PIL DPI/dimension metadata, and all three pages of the combined PDF:

| Figure | Files | PNG Dimensions | PNG DPI | Key Local Checks Verified |
|---|---|---|---|---|
| Fig 1 | [Fig1_penalty_components.png](results/figures/phase6/Fig1_penalty_components.png) / [PDF](results/figures/phase6/Fig1_penalty_components.pdf) | `4477 × 2250` | `600 × 600` | `H=5, s=1, r=10`: Setup `42+50=92`, Vibration `43+50=93`, Current `36+40=76`, Both `36+40=76`; clean labels, no clipping |
| Fig 2 | [Fig2_signal_comparisons.png](results/figures/phase6/Fig2_signal_comparisons.png) / [PDF](results/figures/phase6/Fig2_signal_comparisons.pdf) | `4477 × 2325` | `600 × 600` | `Current vs setup`: `66/5/14`; `Vibration vs setup`: `15/53/17`; `Both vs setup`: `64/4/17`; `Both vs current`: **`14` lower, `57` equal, `14` higher** |
| Fig 3 | [Fig3_timing_sensitivity.png](results/figures/phase6/Fig3_timing_sensitivity.png) / [PDF](results/figures/phase6/Fig3_timing_sensitivity.pdf) | `4477 × 2249` | `600 × 600` | All `85` signed cells (`2 cycles`: `10`, `5 cycles`: `25`, `10 cycles`: `50`), `−` minus signs rendered cleanly; `22/25` lower at `H=5` (`+35, +14, +14` at `r=20` starts `3–5`) |
| Fig 4 | [Fig4_error_and_penalty.png](results/figures/phase6/Fig4_error_and_penalty.png) / [PDF](results/figures/phase6/Fig4_error_and_penalty.pdf) | `4477 × 2616` | `600 × 600` | `H=10, r=10`: Brier change negative at all `10` starts; penalty changes `+7, +6, +5, +7, +7, +9, −2, −11, −2, −2` |
| Fig 5 | [Fig5_threshold_rule.png](results/figures/phase6/Fig5_threshold_rule.png) / [PDF](results/figures/phase6/Fig5_threshold_rule.pdf) | `4477 × 2291` | `600 × 600` | Log-scale cutoffs `33.33%` to `1.96%`; `Leave` vs `Reserve` intersection at `9.09%` (`r=10`). Note: bottom-left `0.0` y-tick sits slightly close to `0%` x-tick (minor layout characteristic preserved from supplied script) |
| Fig 6 | [Fig6_reservation_tradeoff.png](results/figures/phase6/Fig6_reservation_tradeoff.png) / [PDF](results/figures/phase6/Fig6_reservation_tradeoff.pdf) | `4477 × 2641` | `600 × 600` | `H=5, s=1`: combined unused reservations rise `36 -> 54` (`+18`) from `r=10` to `r=20` while missed failures plateau at `4` |
| Combined | [M7_Phase6_Figures.pdf](results/figures/phase6/M7_Phase6_Figures.pdf) | 3 pages (A4) | Vector PDF | All 3 pages checked via `read_file`; white background, crisp typography, no cropped borders or overlapping captions |

---

## 4. Issues Noted

- **Minor label proximity in Fig 5 Panel B:** At the origin `(0%, 0.0)`, the `0.0` y-axis tick label and `0%` x-axis tick label sit close together; fully readable and left untouched per the requirement to preserve the supplied figure logic.
- **Third-party pytest deprecation warning:** `anyio`'s pytest plugin emits `PytestRemovedIn10Warning: CallSpec2` under `pytest 9.2.0` / Python 3.14 (external site-package, unrelated to M7 code).
- **Methodological scope:** All penalties remain simulated dimensionless points across `85` schedules reusing `13` cutter histories; no financial savings, statistical significance, or deployment claims are made.

---

## 5. Preservation Verification & Changed Files

### Preserved Unchanged (SHA-256 Verified)
- Inputs: [data/Audit.csv](data/Audit.csv) (`d4332bbcfd68f447...`), [data/predictions.csv](data/predictions.csv) (`113e0006ec06a406...`), [data/Scores.csv](data/Scores.csv) (`2c8b918f5c723d3a...`), [data/predictions_all_origins.csv](data/predictions_all_origins.csv) (`9719c4c4c4d5425b...`)
- All Phase 4 & Phase 5 tables under `results/tables/` (`10` CSVs verified byte-identical)
- Original reports: [data_validation_report.md](data_validation_report.md) (`f673d25ec5fb1fe8...`), [phase5_validation_report.md](phase5_validation_report.md) (`419fa5409a43aa08...`)
- Existing source modules (`src/decision_model.py`, `src/evaluation.py`, `src/simulation.py`, `src/sensitivity_analysis.py`) and all 4 test files under `tests/`, as well as `M6_Reproduction/` and `M7_Phase6/`.

### Added / Updated Files in `M7_Decision_Model`
- Added [src/phase6/verify_phase5.py](src/phase6/verify_phase5.py) (default paths configured relative to project root; explicit CLI paths supported)
- Added [src/phase6/make_figures.py](src/phase6/make_figures.py) (default paths configured relative to project root; figure logic preserved)
- Added `results/figures/phase6/` (`Fig1`–`Fig6` PDF + 600 DPI PNG pairs and `M7_Phase6_Figures.pdf`)
- Added [phase6_verification.json](phase6_verification.json)
- Added [phase5_validation_report_revised.md](phase5_validation_report_revised.md) (portable relative links, revised RQ1/RQ3/RQ5/RQ6 findings)
- Added [phase6_validation_report.md](phase6_validation_report.md) (this report)
- Updated [notebooks/decision_analysis.ipynb](notebooks/decision_analysis.ipynb) (appended Section 16 with relative figure links, captions, and verification cell; executed cleanly)
- Updated [README.md](README.md) (exact reproduction commands, relative links, Phase 1–6 status)
