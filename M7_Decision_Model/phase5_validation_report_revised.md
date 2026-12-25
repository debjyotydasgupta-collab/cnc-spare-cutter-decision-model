# Phase 5 Sensitivity Analysis & Validation Report (Revised)

**Project:** Section 7 – Methodology II (*“When Do Spindle Signals Improve Spare Cutter Planning in CNC Milling?”*, Aven Journal by Kartexa)  
**Scope:** Independent technical validation of Phase 5 all-origins predictions and sensitivity results, paired with the revised Phase 5 findings verified in Phase 6.

> **Scope & cost disclaimer:** All penalties reported here are **simulated dimensionless relative points** ($1$ point per unused spare reservation, $r$ points per uncovered failure). The $85$ scenarios ($10$ two-cycle, $25$ five-cycle, and $50$ ten-cycle combinations) reuse the **same $13$ eligible cutter histories**. These descriptive comparisons cannot establish financial cash savings, statistical significance on new cutters, or shop-floor deployment guarantees.

---

## 1. Technical Validation & Reproducibility

### 1.1 M6 All-Origins Forecast Generation

All-origins held-out predictions were generated using [Analysis_all_origins.py](../M6_Reproduction/Analysis_all_origins.py) inside the isolated M6 virtual environment (`Python 3.14.5`, `numpy 2.5.5`, `pandas 3.1.2`, `scikit-learn 1.10.0`) on the unmodified source dataset [FeatureAndMetadata_Milling.csv](../FeatureAndMetadata_Milling.csv) (`SHA-256: e125471f983e98ae326e2c47e15f633bb30738e285b9ad6e54b5e364d4d66dbc`; Piecuch & Żabiński 2025, Figshare v1, DOI `10.6084/m9.figshare.28589216.v1`).

| Check | Expected | Observed | Status |
|---|---|---|---|
| Eligible cutters (`T > 1`) | 13 | 13 (`2, 3, 4, 5, 6, 7, 8, 9, 10, 101, 102, 103, 105`) | Pass |
| Pre-failure origins `1..T-1` per `(H, model)` | 974 | 974 | Pass |
| Forecast horizons | 3 (`2, 5, 10`) | 3 (`2, 5, 10`) | Pass |
| Predictive & benchmark models | 7 | 7 (`age_only`, `setup`, `setup_current`, `setup_vibration`, `setup_both`, `historical_life`, `training_prevalence`) | Pass |
| Total forecast records (`974 × 3 × 7`) | 20,454 | 20,454 | Pass |
| Floating-point export precision | Round-trip float64 | Unrounded `to_csv`; `0` literal rounding discrepancies | Pass |
| Consistency with Phase 4 `first_review_cycle = 1` (`5,537` rows) | Consistent | Max probability diff `7.77156e-16` (from Phase 4 `%.15g`); `0` flag mismatches | Pass |
| Exact `first_review_cycle = 1` agreement vs Phase 4 `checked_scores.csv` (`105` rows) | `< 1e-12` | Max penalty diff `0.0`; max Brier diff `0.0` | Pass |

### 1.2 Independent Phase 5 Verification

Recomputed from saved held-out predictions by [src/phase6/verify_phase5.py](src/phase6/verify_phase5.py) against [results/tables/sensitivity_results.csv](results/tables/sensitivity_results.csv):

- **All `765` rows** across `85` `(horizon, first_review_cycle, r)` scenarios and `9` policies match independently recomputed counts, thresholds, penalties, rates, and applicable Brier scores within `1e-12` (with exact integer `Fraction` checks for `historical_life` and `training_prevalence`, blank Brier scores for `always_reserve`/`never_reserve`, and blank utilisation when `reservations == 0`).
- Verification output archived in [phase6_verification.json](phase6_verification.json).

---

## 2. Sensitivity Design Overview

Implemented in [src/sensitivity_analysis.py](src/sensitivity_analysis.py):

- **Horizons ($H$):** `2`, `5`, `10` cycles
- **Shortage penalty ratios ($r$):** `2`, `5`, `10`, `20`, `50` simulated points per missed failure
- **First review cycles ($s$):** `1..H` (`2` starts for $H=2$, `5` starts for $H=5$, `10` starts for $H=10$; $10 + 25 + 50 = 85$ scenarios)
- **Policies ($9$):** `age_only`, `setup`, `setup_current`, `setup_vibration`, `setup_both`, `historical_life`, `training_prevalence`, `always_reserve`, `never_reserve`

Each schedule steps non-overlappingly (`t = s, s + H, ... < T`), includes a failure when `t < T <= t + H` (inclusive upper boundary), releases unused spares after `t + H`, and stops after each cutter's first failure.

---

## 3. Revised Findings on the Six Research Questions

### RQ1: How do higher miss penalties affect coverage and utilisation?

Raising the shortage penalty $r$ from `2` to `50` lowers the optimal reservation threshold $p_{\text{threshold}} = 1 / (1 + r)$ from `33.33%` to `1.96%`. With forecasts and review schedules held fixed, lowering the threshold **can only maintain or increase failure coverage** (though coverage can plateau across adjacent $r$ values when no additional failure-block probabilities cross the new cutoff).

By contrast, **reservation utilisation can move in either direction** as $r$ rises:
- At $H = 5$, start `1`, the combined model (`setup_both`) saw utilisation **fall** from `7/31` (`22.6%`) at $r = 5$ to `9/45` (`20.0%`) at $r = 10$. Raising $r$ further from `10` to `20` triggered `18` more unused reservations (`36` to `54`) while missed failures remained unchanged at `4` (utilisation `9/63 = 14.3%`).
- At $H = 2$, start `1`, `setup_both` utilisation **rose** from `2/22` (`9.1%`) at $r = 5$ to `7/52` (`13.5%`) at $r = 10$.

Mean failure coverage across starting cycles `1..H`:

| Horizon | Model | $r=2$ | $r=5$ | $r=10$ | $r=20$ | $r=50$ |
|---:|---|---:|---:|---:|---:|---:|
| 2 | `setup` | 0.0769 | 0.2308 | 0.4615 | 0.6154 | 0.7692 |
| 2 | `setup_both` | 0.1538 | 0.1538 | 0.5385 | 0.6538 | 0.6923 |
| 5 | `setup` | 0.2769 | 0.4615 | 0.6154 | 0.7385 | 0.7692 |
| 5 | `setup_both` | 0.3231 | 0.5385 | 0.6769 | 0.6769 | 0.8154 |
| 10 | `setup` | 0.4538 | 0.6077 | 0.7308 | 0.7692 | 0.8769 |
| 10 | `setup_both` | 0.4769 | 0.6692 | 0.6923 | 0.7923 | 0.9154 |

---

### RQ2: When did spindle signals reduce simulated penalties?

Comparing `setup_both` against `setup` within identical `(H, s, r)` schedules (`lower` penalty favours the combined model):

| Review interval | Lower | Equal | Higher | Total |
|---|---:|---:|---:|---:|
| 2 cycles | 4 | 1 | 5 | 10 |
| 5 cycles | 22 | 0 | 3 | 25 |
| 10 cycles | 38 | 3 | 9 | 50 |
| **All scenarios** | **64** | **4** | **17** | **85** |

- **Strongest regime (`5` cycles):** `setup_both` beat `setup` in `22` of `25` five-cycle scenarios, winning at every start for $r = 2, 5, 10$, and `50`, and losing only at $r = 20$ on starts `3–5`.
- **Two-cycle reviews (`10` scenarios):** Outcomes varied more strongly across $r$ because per-block failure risk is small.
- **Ten-cycle reviews (`50` scenarios):** `setup_both` won `38` of `50` overall, winning broadly at $r = 2, 5, 20$, and `50`, while losing `6` of `10` starts at $r = 10$.

---

### RQ3: What did vibration add beyond spindle current?

Every signal model retained the original setup inputs. Pairwise matched comparisons across the `85` scenarios:

| Comparison | Lower | Equal | Higher | Mean Diff (Simulated Points) |
|---|---:|---:|---:|---:|
| `setup_current` vs `setup` | 66 | 5 | 14 | −7.79 |
| `setup_vibration` vs `setup` | 15 | 53 | 17 | +2.06 |
| `setup_both` vs `setup` | 64 | 4 | 17 | −7.46 |
| `setup_both` vs `setup_current` | 14 | 57 | 14 | +0.33 |

- Adding spindle current to setup lowered total simulated penalty in `66` scenarios, tied in `5`, and raised it in `14`. Adding vibration alone lowered penalty in `15` scenarios, tied in `53`, and raised it in `17`.
- Adding vibration to a model already using current (`setup_both` vs `setup_current`) yielded `14` lower penalties, `57` ties, and `14` higher penalties.
- **Tied total penalty versus identical decisions:** Across the `57` tied scenarios between `setup_current` and `setup_both`, every individual review decision agreed in **`55` scenarios**; in the remaining **`2` scenarios** (`H = 5`, start `1`, `r = 20` and `r = 50`), **two decisions differed per scenario while producing the same total simulated penalty**. Across the tested schedules, vibration showed no consistent additional operational benefit beyond spindle current.

---

### RQ4: How much did the first review cycle matter?

- At $H = 5, r = 10$, `setup_both` outperformed `setup` at all five starting cycles (`76–91` vs `90–93` simulated points). When the first review followed cycle `1`, `setup_current` and `setup_both` made identical decisions across all `198` reviews (`36` unused reservations and `4` missed failures = `76` simulated points, vs `42` unused and `5` missed = `92` points for `setup`). Moving the first review to cycle `3` narrowed the advantage from `16` simulated points to `2` points (`91` vs `93`).
- At $H = 10, r = 10$, changing the starting review cycle reversed which model incurred lower simulated penalty: `setup_both` scored higher penalties than `setup` at starts `1–6` (`64–76` vs `57–67`) and lower penalties at starts `7–10` (`55–64` vs `65–66`).

---

### RQ5: When did always reserving outperform selective policies?

Always reserving incurs `1` simulated point per block without failure and `0` missed-failure points. It beats a selective model only when the missed-failure points avoided exceed the cost of the extra unused reservations required.

- Across `85` scenarios, `always_reserve` beat `setup` in **`25`** scenarios, beat `setup_both` in **`19`** scenarios, tied for the best overall penalty in **`14`** scenarios (when `training_prevalence` or `age_only` predicted above $1/(1+r)$ at every block and collapsed into reserving every block), and was **never the unique winner (`0 / 85`)**.
- **At $H = 10, r = 20$ (`always_reserve` vs `setup_both` counterexample):** `always_reserve` beat `setup_both` at starts `1–6` and `10`, whereas `setup_both` won at starts `7–9`. Specifically, at **start `8`**:
  - `setup_both` incurred `31` unused reservations plus `1` missed failure worth `20` points, totalling **`51` simulated points**.
  - `always_reserve` incurred **`82` unused reservations** (`82` simulated points).
  - Preventing that single missed failure by always reserving would have saved `20` miss-penalty points at the cost of `51` additional unused reservations (`+31` net simulated points).

---

### RQ6: Why could a better Brier score coincide with a higher simulated penalty?

The Brier score averages squared probability errors across every reviewed block, whereas the realised penalty depends on threshold crossings at $1/(1+r)$ weighted by the asymmetric `r : 1` error costs.

- At $H = 10, r = 10$, `setup_both` reduced the Brier score at **all `10` starting cycles**, yet incurred a higher simulated penalty than `setup` at **starts `1–6`** (`65` vs `58` at start `1`).
- At **start `1`**, `setup_both`'s forecast for **Cutter `102` at cycle `81`** (`T = 85`) fell below the `9.09%` (`1/11`) threshold (`0.0686` vs `0.1541` for `setup`). That single additional missed failure cost `10` simulated points, outweighing saving `3` unused reservations (`-3` points, `25` vs `28`) and raising total simulated penalty from **`58` to `65`** (`+7` points).
- Across the `10` starting schedules (`90` to `102` reviewed blocks per schedule, reusing the same `13` failures across `130` positive review windows and `844` survival windows), pooled mean squared error improved for **both** outcome groups:
  - **Failure blocks (`130` windows):** `0.5099` (`setup`) $\to$ `0.4774` (`setup_both`)
  - **Survival blocks (`844` windows):** `0.0624` (`setup`) $\to$ `0.0558` (`setup_both`)
- Thus, lower overall squared error across both failure and survival windows can coexist with higher realised penalty when threshold-crossing changes hit a small number of high-cost failure blocks.

---

## 4. Source & Output References (Portable Project-Relative Links)

- Original dataset: [../FeatureAndMetadata_Milling.csv](../FeatureAndMetadata_Milling.csv)
- All-origins M6 generator: [../M6_Reproduction/Analysis_all_origins.py](../M6_Reproduction/Analysis_all_origins.py)
- Integrated datasets: [data/Audit.csv](data/Audit.csv), [data/predictions.csv](data/predictions.csv), [data/predictions_all_origins.csv](data/predictions_all_origins.csv)
- Sensitivity engine & outputs: [src/sensitivity_analysis.py](src/sensitivity_analysis.py), [results/tables/sensitivity_results.csv](results/tables/sensitivity_results.csv), [results/tables/model_comparison.csv](results/tables/model_comparison.csv), [results/tables/starting_cycle_analysis.csv](results/tables/starting_cycle_analysis.csv), [results/tables/optimal_policy_by_scenario.csv](results/tables/optimal_policy_by_scenario.csv)
- Independent verifier & verification JSON: [src/phase6/verify_phase5.py](src/phase6/verify_phase5.py), [phase6_verification.json](phase6_verification.json)
- Original Phase 5 report (preserved): [phase5_validation_report.md](phase5_validation_report.md)
- Phase 6 figures & report: [results/figures/phase6/M7_Phase6_Figures.pdf](results/figures/phase6/M7_Phase6_Figures.pdf), [phase6_validation_report.md](phase6_validation_report.md)
