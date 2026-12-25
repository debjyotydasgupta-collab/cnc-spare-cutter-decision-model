# Phase 5 Sensitivity Analysis & Validation Report

**Project:** Section 7 – Methodology II (*“When Do Spindle Signals Improve Spare Cutter Planning in CNC Milling?”*, Aven Journal by Kartexa)  
**Scope:** Phase 5 only (all-origins M6 predictions, non-overlapping sensitivity sweep across horizons, penalty ratios, and starting review cycles, plus analysis of the six research questions). Publication-quality figures are deferred to Phase 6.

> **Cost interpretation note:** All penalties reported here are **simulated dimensionless relative penalty units** ($1$ unit per unused spare reservation, $r$ units per uncovered failure). They do **not** represent verified monetary cash savings.

---

## 1. Part 1 – Generation & Validation of `predictions_all_origins.csv`

Extended [Analysis_working.py](file:///c:/Users/DEBJYOTY%20DASGUPTA/aven/M6_Reproduction/Analysis_working.py) into [Analysis_all_origins.py](file:///c:/Users/DEBJYOTY%20DASGUPTA/aven/M6_Reproduction/Analysis_all_origins.py), running inside `M6_Reproduction/.venv` (`Python 3.14.5`, `numpy 2.5.5`, `pandas 3.1.2`, `scikit-learn 1.10.0`) on the unmodified [FeatureAndMetadata_Milling.csv](file:///c:/Users/DEBJYOTY%20DASGUPTA/aven/FeatureAndMetadata_Milling.csv) (`SHA-256: e125471f983e98ae326e2c47e15f633bb30738e285b9ad6e54b5e364d4d66dbc`).

### Validation Checks Passed

| Check | Expected | Observed | Status |
|---|---|---|---|
| Eligible cutters (`T > 1`) | 13 | 13 (`2, 3, 4, 5, 6, 7, 8, 9, 10, 101, 102, 103, 105`) | Pass |
| Pre-failure origins `1..T-1` per `(H, model)` | 974 | 974 | Pass |
| Forecast horizons | 3 (`2, 5, 10`) | 3 (`2, 5, 10`) | Pass |
| Predictive & benchmark models | 7 | 7 (`age_only`, `setup`, `setup_current`, `setup_vibration`, `setup_both`, `historical_life`, `training_prevalence`) | Pass |
| Total prediction records (`974 × 3 × 7`) | 20,454 | 20,454 | Pass |
| Floating-point precision | Full IEEE-754 float64 | Unrounded `to_csv` (no `%.15g`); `0` rounding diffs | Pass |
| Consistency with Phase 4 `first_review_cycle = 1` (`5,537` rows) | Consistent | Max prob diff `7.77e-16` (from Phase 4 `%.15g`); `0` flag mismatches | Pass |
| Exact `first_review_cycle = 1` agreement vs Phase 4 `checked_scores.csv` (`105` rows) | `0.0` | Max penalty diff `0.0`; max Brier diff `0.0` | Pass |

Saved to [M6_Reproduction/outputs/predictions_all_origins.csv](file:///c:/Users/DEBJYOTY%20DASGUPTA/aven/M6_Reproduction/outputs/predictions_all_origins.csv) and integrated into [M7_Decision_Model/data/predictions_all_origins.csv](file:///c:/Users/DEBJYOTY%20DASGUPTA/aven/M7_Decision_Model/data/predictions_all_origins.csv).

---

## 2. Part 2 & 3 – Sensitivity Sweep Overview

Implemented in [sensitivity_analysis.py](file:///c:/Users/DEBJYOTY%20DASGUPTA/aven/M7_Decision_Model/src/sensitivity_analysis.py):

- **Scenarios evaluated (`85` total):**
  - `H = 2`: starting cycles `1..2` × `5` ratios (`2, 5, 10, 20, 50`) = `10` scenarios
  - `H = 5`: starting cycles `1..5` × `5` ratios = `25` scenarios
  - `H = 10`: starting cycles `1..10` × `5` ratios = `50` scenarios
- **Policies (`9` per scenario -> `765` rows in `sensitivity_results.csv`):**
  - The 7 probabilistic M6 models (Brier score computed; exact `Fraction` integer checks for `historical_life` and `training_prevalence`; zero tolerance on fitted ML probabilities)
  - `always_reserve` ($D=1$ always) and `never_reserve` ($D=0$ always) (`brier` left blank as non-probabilistic action baselines)
- **Methodological safeguard:** Different starting review cycles for the same horizon slice the **same 13 cutter histories**; results in `starting_cycle_analysis.csv` quantify schedule-offset sensitivity and are **not** treated as independent experimental samples.

---

## 3. Part 4 – Findings on the Six Research Questions

### RQ1: Does increasing the shortage penalty improve failure coverage?

**Yes — overall failure coverage rises strongly as $r$ increases**, because the optimal reservation threshold $p_{\text{threshold}} = 1 / (1 + r)$ falls monotonically from `0.3333` ($r=2$) to `0.0196` ($r=50$):

Mean failure coverage rate across starting cycles `1..H`:

| Horizon | Model | $r=2$ | $r=5$ | $r=10$ | $r=20$ | $r=50$ |
|---:|---|---:|---:|---:|---:|---:|
| 2 | `setup` | 0.0769 | 0.2308 | 0.4615 | 0.6154 | 0.7692 |
| 2 | `setup_both` | 0.1538 | 0.1538 | 0.5385 | 0.6538 | 0.6923 |
| 5 | `setup` | 0.2769 | 0.4615 | 0.6154 | 0.7385 | 0.7692 |
| 5 | `setup_both` | 0.3231 | 0.5385 | 0.6769 | 0.6769 | 0.8154 |
| 10 | `setup` | 0.4538 | 0.6077 | 0.7308 | 0.7692 | 0.8769 |
| 10 | `setup_both` | 0.4769 | 0.6692 | 0.6923 | 0.7923 | 0.9154 |

*Nuance:* Coverage can plateau between adjacent $r$ levels when few pre-failure probabilities lie inside an interval (e.g. `setup_both` stays at `0.1538` from $r=2$ to $5$ at $H=2$, and `0.6769` from $r=10$ to $20$ at $H=5$), and higher coverage comes at the expense of lower reservation utilisation.

---

### RQ2: Under which conditions does spindle information reduce inventory penalties?

Across all `85` `(H, first_review_cycle, r)` scenarios (comparing within identical schedules):

| Comparison | Wins | Losses | Ties | Mean Penalty Diff | Min / Max Diff |
|---|---:|---:|---:|---:|---:|
| `setup_both` vs `setup` | **64** | 17 | 4 | **−7.46** | −103 / +35 |
| `setup_current` vs `setup` | **66** | 14 | 5 | **−7.79** | −103 / +35 |
| `setup_vibration` vs `setup` | 15 | 17 | **53** | +2.06 | −1 / +50 |
| `setup_both` vs `setup_current` | 14 | 14 | **57** | +0.33 | −4 / +20 |

- **Strongest regime (`H = 5`):** `setup_both` outperforms `setup` in **`22 / 25` scenarios** — sweeping **`5 / 5`** starting cycles at `r = 2, 5, 10`, and `50` (only losing `3 / 5` starts at `r = 20`).
- **Long horizon (`H = 10`):** `setup_both` wins **`38 / 50`** overall — winning `10 / 10` at `r = 50`, `8 / 10` at `r = 2, 5, 20`, while **losing `6 / 10`** at `r = 10`.
- **Short horizon (`H = 2`):** Base per-cycle failure probabilities are low, so `setup_both` wins `4 / 10` (`2/2` at `r=20`, `1/2` at `r=2, 10`), ties `1 / 10`, and loses `5 / 10` (mostly when single misses weigh heavily at `r=5` or `r=50`).

---

### RQ3: Does vibration provide additional operational value beyond spindle current?

**No consistent additional operational value was observed.**
- `setup_current` alone achieves `66` wins / `14` losses / `5` ties vs `setup` (mean `−7.79` penalty points), slightly better than `setup_both` (`64` wins / `17` losses / `4` ties, mean `−7.46`).
- `setup_vibration` alone ties `setup` in `53 / 85` scenarios and averages **`+2.06` penalty points** (`15` wins vs `17` losses).
- Comparing `setup_both` directly against `setup_current` yields **`57 / 85` exact ties**, `14` wins, `14` losses, and mean penalty difference `+0.33` points (`0` difference on all `198` reviews at `H=5, r=10, s0=1`).

---

### RQ4: How sensitive are results to the starting review cycle?

**Results vary substantially across starting cycles `1..H`**, even though all schedules observe the exact same 13 tools:

Summary at **`r = 10`**:

| Horizon | Model | Min Penalty (Start) | Max Penalty (Start) | Range | Mean ± SD | Wins / Ties / Losses vs `setup` |
|---:|---|---:|---:|---:|---:|---:|
| 2 | `setup` | 105 (s=1) | 126 (s=2) | 21 | 115.5 ± 14.85 | — |
| 2 | `setup_both` | 105 (s=1) | 106 (s=2) | 1 | 105.5 ± 0.71 | 1 / 1 / 0 |
| 5 | `setup` | 90 (s=5) | 93 (s=3) | 3 | 91.8 ± 1.10 | — |
| 5 | `setup_both` | **76 (s=1)** | **91 (s=3)** | **15** | 80.4 ± 6.02 | **5 / 0 / 0** |
| 10 | `setup` | 57 (s=5) | 67 (s=6) | 10 | 62.1 ± 4.20 | — |
| 10 | `setup_both` | **55 (s=8)** | **76 (s=6)** | **21** | 64.5 ± 5.02 | **4 / 0 / 6** |

- At `H = 5, r = 10`, starting at cycle `1` gives `setup_both`'s lowest penalty (`76`, a `16`-point advantage over `setup`'s `92`), whereas starting at cycle `3` narrows the margin to `2` points (`91` vs `93`), though `setup_both` still wins on **all 5** starting offsets.
- At `H = 10, r = 10`, shifting the start changes the sign of the comparison: `setup_both` loses on offsets `1..6` and wins on offsets `7..10`.

---

### RQ5: When does `always_reserve` outperform predictive reservation?

- Across all `85` scenarios, `always_reserve` is **never strictly better than every predictive model (`0 / 85`)**, because at high $r$ and $H=10$, `training_prevalence` (and `age_only` at $r=50$) exceed $1/(1+r)$ at every cycle and collapse into `always_reserve`, tying its penalty in `14 / 85` scenarios.
- However, `always_reserve` **outperforms `setup` in `25 / 85` scenarios** and **outperforms `setup_both` in `19 / 85` scenarios** — exclusively at high shortage penalties and longer windows:
  - **`H = 5, r = 50` (starts `1` and `5`):** `always_reserve` scores `185` and `174`, beating `setup_both` (`228` and `226`) when `setup_both` misses `3` failures (`150` shortage points).
  - **`H = 10, r = 20` and `r = 50`:** With only `77–89` non-failure `10`-cycle blocks across the 13 cutters, reserving every block incurs at most `77–89` points (`0` misses). Whenever `setup` or `setup_both` misses even `1–2` failures (`20–100` penalty points on top of unused blocks), `always_reserve` becomes cheaper than selective setup/spindle models.

---

### RQ6: Why does `setup_both` perform worse at `H = 10` and `r = 10` despite better Brier scores?

Across all `10` starting cycles at `H = 10, r = 10`:
- `setup_both` achieves a **better (lower) Brier score on all `10 / 10` starts** (mean `0.1121` vs `0.1223`; `0.1037` vs `0.1170` at `s0 = 1`) and **reduces unused reservations on every start** (mean `24.5` vs `27.1`; `25` vs `28` at `s0 = 1`).
- **Yet `setup_both` scores worse on penalty** on `6 / 10` starts (mean `64.5` vs `62.1`; `65` vs `58` at `s0 = 1`) because mean missed failures increase (`4.0` vs `3.5`; `4` vs `3` at `s0 = 1`).
- **Exact mechanism:**
  1. Brier score averages squared errors symmetrically across all `~102` blocks (`~89` non-failure blocks + `13` failure blocks), rewarding sharper low-probability estimates on safe cycles.
  2. Penalty at `r = 10` is **10:1 asymmetric** around the single threshold $1/11 \approx 0.0909$.
  3. Across all `130` positive-window origins (`13` cutters × `10` cycles before `T`), `setup_both` misses `40` vs `35` for `setup`: while `setup_both` rescues **Tool 8** (`T=116`) on cycles `107..110` (`4` starts), it drops below `1/11` (`0.0282–0.0777`) on **Tool 102** (`T=85`) across **`9` of the `10` pre-failure origins** (`75..77, 79..84`), whereas `setup` remains above `1/11` (`0.1086–0.1823`) on all `9`.
  4. On `s0 = 1`, that single `+10`-point miss on Tool 102 (cycle `81`) outweighs saving `3` unused reservations (`-3` points), creating the `+7` reversal (`65` vs `58`).

---

## 4. Discrepancies & Software Notes

1. **Zero literal rounding discrepancies in `predictions_all_origins.csv`:** Saving full float64 precision eliminates the `42` `historical_life` `%.15g` truncation differences observed in Phase 4 (`0` mismatches across all `765` sensitivity rows).
2. **`scikit-learn 1.10.0` `C=1` deprecation warning:** `LogisticRegression(C=1)` emits a `FutureWarning` in `1.10.0` (`alpha=1/C` replacement planned for `1.14`); results remain consistent with `1.9.0`.

---

## 5. Generated Output Files

- [Analysis_all_origins.py](file:///c:/Users/DEBJYOTY%20DASGUPTA/aven/M6_Reproduction/Analysis_all_origins.py) & [predictions_all_origins.csv](file:///c:/Users/DEBJYOTY%20DASGUPTA/aven/M6_Reproduction/outputs/predictions_all_origins.csv) (`20,454` rows)
- [predictions_all_origins.csv](file:///c:/Users/DEBJYOTY%20DASGUPTA/aven/M7_Decision_Model/data/predictions_all_origins.csv) (M7 integrated copy)
- [sensitivity_analysis.py](file:///c:/Users/DEBJYOTY%20DASGUPTA/aven/M7_Decision_Model/src/sensitivity_analysis.py)
- [sensitivity_results.csv](file:///c:/Users/DEBJYOTY%20DASGUPTA/aven/M7_Decision_Model/results/tables/sensitivity_results.csv) (`765` rows)
- [model_comparison.csv](file:///c:/Users/DEBJYOTY%20DASGUPTA/aven/M7_Decision_Model/results/tables/model_comparison.csv) (`85` rows)
- [starting_cycle_analysis.csv](file:///c:/Users/DEBJYOTY%20DASGUPTA/aven/M7_Decision_Model/results/tables/starting_cycle_analysis.csv) (`135` rows)
- [optimal_policy_by_scenario.csv](file:///c:/Users/DEBJYOTY%20DASGUPTA/aven/M7_Decision_Model/results/tables/optimal_policy_by_scenario.csv) (`85` rows)
- [test_sensitivity_analysis.py](file:///c:/Users/DEBJYOTY%20DASGUPTA/aven/M7_Decision_Model/tests/test_sensitivity_analysis.py)
- [decision_analysis.ipynb](file:///c:/Users/DEBJYOTY%20DASGUPTA/aven/M7_Decision_Model/notebooks/decision_analysis.ipynb) (updated & executed)
- [phase5_validation_report.md](file:///c:/Users/DEBJYOTY%20DASGUPTA/aven/M7_Decision_Model/phase5_validation_report.md)
