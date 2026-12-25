# Phase 7 Validation & Team Review Readiness Report

**Project:** Section 7 – Methodology II (*“When Do Spindle Signals Improve Spare Cutter Planning in CNC Milling?”*, Aven Journal by Kartexa)  
**Scope:** Preparation and independent verification of Section 7 team review materials inside [manuscript/phase7/](manuscript/phase7/). No machine learning models were trained, no datasets were downloaded, all prior Phase 3–6 reports/tables/figures remain preserved, and no human reviews or team approvals have been recorded or fabricated.

---

## 1. Verification Commands & Check Results

All checks executed from the `M7_Decision_Model/` project root (`Python 3.14.5`):

1. **Full automated test suite:**
   ```bash
   python -m pytest -q
   ```
   - **Observed result:** **`82 passed` in `8.56s`** (`1` third-party `anyio` `CallSpec2` pytest deprecation warning).

2. **Independent Phase 5 replay verification:**
   ```bash
   python src/phase6/verify_phase5.py . --scores results/tables/sensitivity_results.csv --out manuscript/phase7/replay_verification.json
   ```
   - **Observed result:** Exited `0` — verified `13` eligible tools, `20,454` forecasts, `5,537` prior rows (`max_prior_probability_difference = 7.771561172376096e-16`), and `765` checked score configurations across `85` scenarios (`10` at $H=2$, `25` at $H=5$, `50` at $H=10$). Saved to [manuscript/phase7/replay_verification.json](manuscript/phase7/replay_verification.json).

3. **Section 7 review log generation & reconciliation:**
   ```bash
   python manuscript/phase7/check_section7.py data/predictions_all_origins.csv --out manuscript/phase7/M7_review_log.csv
   ```
   - **Observed program output:**
     - `13` failure events across `13` eligible cutters, `5` carried-forward observations, and `198` paired decisions per model ($H = 5$, first review cycle `1`).
     - **`r = 10`:** `setup` $\to$ `unused = 42`, `missed = 5`, **`points = 92`**; `setup_both` $\to$ `unused = 36`, `missed = 4`, **`points = 76`**.
     - **`r = 20`:** `setup` $\to$ `unused = 60`, `missed = 4`, **`points = 140`**; `setup_both` $\to$ `unused = 54`, `missed = 4`, **`points = 134`**.
     - **Worked examples (exact `Decimal` output from `check_section7.py` & source line check against `data/predictions_all_origins.csv`):**
       - **Cutter `8`, review `111`** (`T = 116`, source line `10016`): `p = 0.10825727901782184`; expected reserve `0.89174272098217816`, expected leave at `r=10` `1.08257279017821840`, expected leave at `r=20` `2.16514558035643680`. Fails on inclusive upper boundary `116` of `112–116` (`0` points vs `10` for `setup` `4.40%`).
       - **Cutter `7`, review `121`** (`T = 127`, source line `9204`): `p = 0.6903911306620881`; expected reserve `0.3096088693379119`, expected leave at `r=10` `6.9039113066208810`, expected leave at `r=20` `13.8078226132417620`. Survives `122–126`, returns spare to crib after cycle `126` (`1` unused-reservation point); failure at `127` falls in the next block.
       - **Cutter `8`, review `101`** (`T = 116`, source line `9946`): `p = 0.05604124782813121`; expected reserve `0.94395875217186879`, expected leave at `r=10` `0.56041247828131210` (leave, $D=0$), expected leave at `r=20` `1.12082495656262420` (reserve, $D=1$, threshold drops from `1/11 = 9.09%` to `1/21 = 4.76%`).
   - **Row-by-row comparison vs supplied `../M7_Phase7/M7_review_log.csv`:** `198` vs `198` rows, matching column headers, **`0` row-by-row differences**.

---

## 2. Word & LaTeX Draft Audit

Inspected both draft alternatives — [manuscript/phase7/M7_Section7.docx](manuscript/phase7/M7_Section7.docx) and [manuscript/phase7/section7.tex](manuscript/phase7/section7.tex):

- **Content coverage verified in both drafts:**
  - Planning window `t + 1` through `t + H` inclusive, stopping at the first failure.
  - Both five-cycle boundary illustrations: Cutter `8` cycle `111` failing at inclusive boundary `116`, and Cutter `7` cycle `121` surviving `122–126` before failure at `127`.
  - Incremental penalty table (`Reserve one spare`: `0` / `1`; `Leave spare in crib`: `r` / `0`).
  - Threshold shift from `r = 10` (`1/11`, `9.09%`) to `r = 20` (`1/21`, `4.76%`) and Cutter `8` cycle `101` switch (`5.60%`).
  - Equality tie-breaking rule (`reserve on a tie`).
  - Spare release (`returns to the crib` after cycle `126`).
  - Scope exclusions (`Total penalty` equals `unused reservations + r * missed failures`; excludes purchase, transport, sensor, and downtime costs).
- **Equation format difference:** Inspection of `M7_Section7.docx` XML (`word/document.xml`, `word/media/image1.png`) confirms the displayed equation in the Word draft is an **embedded PNG image** (`<w:drawing>`, no `<m:oMath>`), whereas the **editable equation** (`1-p \leq rp \quad \Longleftrightarrow \quad p \geq \frac{1}{1+r}`) is in [manuscript/phase7/section7.tex](manuscript/phase7/section7.tex).
- **LaTeX compilation status:** **Not compiled.** No LaTeX engine (`pdflatex`, `xelatex`, `lualatex`, `latexmk`, or `tectonic`) is installed in this environment. Programmatic checks verified balanced braces, math delimiters (`\(...\)`, `\[...\]`), and `table`/`tabular` environments in `section7.tex`. Compile `section7.tex` inside the team's master single-column LaTeX wrapper alongside Sections 1–6.

---

## 3. Revised Figure 5 Spacing Reproduction

Copied [src/phase6/make_figures.py](src/phase6/make_figures.py) to [manuscript/phase7/make_figures.py](manuscript/phase7/make_figures.py), inserted `a.tick_params(axis='x',pad=7)` and `a.tick_params(axis='y',pad=6)` directly before `a.set_xlabel('Predicted failure probability',labelpad=6)` in Panel B, and ran:

```bash
python manuscript/phase7/make_figures.py --scores results/tables/sensitivity_results.csv --out manuscript/phase7/regenerated
```

- **Regenerated vs supplied revised Figure 5 ([manuscript/phase7/Figure5/Fig5_threshold_rule.png](manuscript/phase7/Figure5/Fig5_threshold_rule.png)):** `2291 × 4477 × 4` RGBA, **`0` maximum pixel difference** (`pixel-identical`).
- **Figures 1–4 & 6 vs original [results/figures/phase6/](results/figures/phase6/):** **`0` pixel difference** across all five unmodified charts.
- **Figure 5 vs original Phase 6 Figure 5:** Only tick spacing changed (`69,171` of `10,256,807` pixels); original [results/figures/phase6/Fig5_threshold_rule.png](results/figures/phase6/Fig5_threshold_rule.png) preserved untouched (`SHA256[:16] = a318850eed7fa2b2`).

---

## 4. Unresolved Issues & Pending Team Reviews

1. **Section 6 `scikit-learn` version discrepancy (M6 & M8):**
   - As recorded in [manuscript/phase7/Reviewer_notes.md](manuscript/phase7/Reviewer_notes.md), Section 6.3 of `Aven (1).pdf` (page 7) cites `scikit-learn 1.9.1`, whereas our local M6 reconstruction metadata (`../M6_Reproduction/outputs/run_metadata.json` and `all_origins_metadata.json`) records **`scikit-learn 1.10.0`** (and the M7 workspace environment uses `scikit-learn 1.9.0`). Confirm the authoritative version and prediction export used in the final paper with **Koustav** and **Ambhin**, keeping pilot and reconstruction labelled separately until reconciled.
2. **Differing Brier-score conventions for constant policies (M8 & M9):**
   - The team draft (page 10) lists Brier scores for `always_reserve` and `never_reserve` (implicitly evaluating `1` and `0` as constant forecasts), whereas [results/tables/sensitivity_results.csv](results/tables/sensitivity_results.csv) and [manuscript/phase7/replay_verification.json](manuscript/phase7/replay_verification.json) leave `brier` blank for deterministic action-only policies. M8 and M9 should confirm whether to leave those cells blank or explicitly define constant `1`/`0` forecasts (decision penalties are unaffected).
3. **Master manuscript integration & LaTeX compilation (M1 & M10):**
   - Use **either** `M7_Section7.docx` (equation is a raster image) **or** `section7.tex` (editable equation) inside the master manuscript, retaining a single Section 7 heading and compiling the LaTeX fragment in the master environment. Optional Figure 5 requires final manuscript numbering.
4. **Pending independent human reviews (no sign-off recorded):**
   - Independent reviews requested in [manuscript/phase7/Reviewer_notes.md](manuscript/phase7/Reviewer_notes.md) from **Shreyansh Gopal (M4)** and **Adiba (M9)** remain **pending**. Neither review has been completed or recorded here, and final merging and publication remain with the team.

---

## 5. File Locations

### Phase 7 Drafts & Verification Artifacts (`manuscript/phase7/`)
- Word draft: [manuscript/phase7/M7_Section7.docx](manuscript/phase7/M7_Section7.docx)
- LaTeX fragment: [manuscript/phase7/section7.tex](manuscript/phase7/section7.tex)
- Reviewer notes: [manuscript/phase7/Reviewer_notes.md](manuscript/phase7/Reviewer_notes.md)
- Hand-check log builder: [manuscript/phase7/check_section7.py](manuscript/phase7/check_section7.py)
- Generated review log (`198` paired rows): [manuscript/phase7/M7_review_log.csv](manuscript/phase7/M7_review_log.csv)
- Replay verification JSON: [manuscript/phase7/replay_verification.json](manuscript/phase7/replay_verification.json)
- Supplied revised Figure 5: [manuscript/phase7/Figure5/Fig5_threshold_rule.png](manuscript/phase7/Figure5/Fig5_threshold_rule.png), [PDF](manuscript/phase7/Figure5/Fig5_threshold_rule.pdf), [3-page pack](manuscript/phase7/Figure5/M7_Phase6_Figures.pdf)
- Revised figure script & regenerated outputs: [manuscript/phase7/make_figures.py](manuscript/phase7/make_figures.py), [regenerated Fig 5 PNG](manuscript/phase7/regenerated/Fig5_threshold_rule.png), [regenerated Fig 5 PDF](manuscript/phase7/regenerated/Fig5_threshold_rule.pdf), [regenerated 3-page PDF](manuscript/phase7/regenerated/M7_Phase6_Figures.pdf)

### Root Documentation
- Project README (updated): [README.md](README.md)
- Phase 7 report (this file): [phase7_validation_report.md](phase7_validation_report.md)
