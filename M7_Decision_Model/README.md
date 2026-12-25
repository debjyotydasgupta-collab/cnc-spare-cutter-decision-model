# M7_Decision_Model — Section 7 (Methodology II)

Cost-sensitive spare cutter reservation framework for the research paper:

> **“When Do Spindle Signals Improve Spare Cutter Planning in CNC Milling?”**  
> *Aven Journal by Kartexa*

## Current Status

- **Completed:**
  - **Phase 1 & Phase 2:** Project structure, expected-loss derivations, core decision functions ([src/decision_model.py](src/decision_model.py)), worked examples, and unit tests ([tests/test_decision_model.py](tests/test_decision_model.py)).
  - **Phase 3:** Reconstructed M6 validation and integration ([src/evaluation.py](src/evaluation.py), [data_validation_report.md](data_validation_report.md), [tests/test_data_integration.py](tests/test_data_integration.py)).
  - **Phase 4:** Non-overlapping first-review-at-1 replay ([src/simulation.py](src/simulation.py), `126` checked score rows, rounding audit, [tests/test_simulation.py](tests/test_simulation.py)).
  - **Phase 5:** All-origins forecast integration ([data/predictions_all_origins.csv](data/predictions_all_origins.csv), `20,454` rows), `85`-scenario sensitivity sweep ([src/sensitivity_analysis.py](src/sensitivity_analysis.py), [tests/test_sensitivity_analysis.py](tests/test_sensitivity_analysis.py)), original [phase5_validation_report.md](phase5_validation_report.md), and revised [phase5_validation_report_revised.md](phase5_validation_report_revised.md).
  - **Phase 6:** Integrated independent verifier ([src/phase6/verify_phase5.py](src/phase6/verify_phase5.py)), publication figures ([src/phase6/make_figures.py](src/phase6/make_figures.py), [results/figures/phase6/](results/figures/phase6/)), [phase6_validation_report.md](phase6_validation_report.md), and updated [notebooks/decision_analysis.ipynb](notebooks/decision_analysis.ipynb).
  - **Phase 7 (Draft prepared for team review):** Section 7 manuscript drafts ([manuscript/phase7/M7_Section7.docx](manuscript/phase7/M7_Section7.docx) and [manuscript/phase7/section7.tex](manuscript/phase7/section7.tex)), reviewer instructions ([manuscript/phase7/Reviewer_notes.md](manuscript/phase7/Reviewer_notes.md)), independent review log generator ([manuscript/phase7/check_section7.py](manuscript/phase7/check_section7.py)), revised Figure 5 ([manuscript/phase7/Figure5/Fig5_threshold_rule.pdf](manuscript/phase7/Figure5/Fig5_threshold_rule.pdf)), and [phase7_validation_report.md](phase7_validation_report.md).
- **Pending:** Team review/reconciliation (M4, M6, M8, M9), LaTeX compilation inside the master paper, and final merging/publication.

No machine learning models are trained in this project, M6 scripts and original reports remain preserved, and all penalties represent **simulated dimensionless relative points** across the 13 eligible cutter histories (not monetary savings or statistical significance tests).

## Project Structure

```text
M7_Decision_Model/
├── data/
│   ├── Audit.csv
│   ├── Scores.csv
│   ├── predictions.csv                   # First-review-at-1 M6 forecasts (5,537 rows)
│   └── predictions_all_origins.csv       # All pre-failure origins 1..T-1 (20,454 rows)
├── notebooks/
│   └── decision_analysis.ipynb           # Derivations, worked cases, Phase 5 & 6 results
├── src/
│   ├── decision_model.py                 # Phase 2 expected-loss & threshold rules
│   ├── evaluation.py                     # Phase 3 data loading & validation
│   ├── simulation.py                     # Phase 4 non-overlapping replay & rounding audit
│   ├── sensitivity_analysis.py           # Phase 5 sensitivity sweep (85 scenarios x 9 policies)
│   └── phase6/
│       ├── verify_phase5.py              # Standalone Phase 5 verifier
│       └── make_figures.py               # Publication PDF/PNG figure generator
├── results/
│   ├── figures/phase6/                   # Six 600 DPI PNG + vector PDF pairs & M7_Phase6_Figures.pdf
│   └── tables/                           # Phase 4 & Phase 5 CSV tables
├── tests/
│   ├── test_decision_model.py
│   ├── test_data_integration.py
│   ├── test_simulation.py
│   └── test_sensitivity_analysis.py
├── manuscript/
│   └── phase7/                           # Team review drafts (DOCX/LaTeX), Reviewer_notes, check_section7.py & Figure5
├── data_validation_report.md
├── phase5_validation_report.md
├── phase5_validation_report_revised.md
├── phase6_validation_report.md
├── phase7_validation_report.md
├── phase6_verification.json
├── requirements.txt
└── README.md
```

## Installation

From inside `M7_Decision_Model/`:

```bash
python -m pip install -r requirements.txt
```

## Reproduction Commands (from `M7_Decision_Model/` root)

Run all automated tests:

```bash
python -m pytest -q
```

Re-run Phase 4 replay and Phase 5 sensitivity tables:

```bash
python -m src.simulation
python -m src.sensitivity_analysis
```

Run independent Phase 5 verification (defaults to project root paths, or pass explicit paths):

```bash
python src/phase6/verify_phase5.py . --scores results/tables/sensitivity_results.csv --out phase6_verification.json
```

Regenerate all Phase 6 vector PDFs, 600 DPI PNGs, and the 3-page reading copy:

```bash
python src/phase6/make_figures.py --scores results/tables/sensitivity_results.csv --out results/figures/phase6
```

Execute the Jupyter Notebook non-interactively:

```bash
python -m jupyter nbconvert --to notebook --execute --inplace notebooks/decision_analysis.ipynb
```

Reproduce Phase 7 team review log, verification JSON, and revised Figure 5:

```bash
python manuscript/phase7/check_section7.py data/predictions_all_origins.csv --out manuscript/phase7/M7_review_log.csv
python src/phase6/verify_phase5.py . --scores results/tables/sensitivity_results.csv --out manuscript/phase7/replay_verification.json
python manuscript/phase7/make_figures.py --scores results/tables/sensitivity_results.csv --out manuscript/phase7/regenerated
```

## Reports & Key Outputs

- [data_validation_report.md](data_validation_report.md) — Phase 3 M6 reproduction & dataset audit
- [phase5_validation_report.md](phase5_validation_report.md) — Original Phase 5 report (preserved)
- [phase5_validation_report_revised.md](phase5_validation_report_revised.md) — Revised Phase 5 findings (incorporating Phase 6 review)
- [phase6_validation_report.md](phase6_validation_report.md) — Phase 6 verification, figure checks & file manifest
- [phase7_validation_report.md](phase7_validation_report.md) — Phase 7 Section 7 team review verification & pending items
- [M7_Phase6_Figures.pdf](results/figures/phase6/M7_Phase6_Figures.pdf) — Combined 3-page Phase 6 figure pack

## Underlying Milling Data Source

G. Piecuch and T. Żabiński (2025), *A new open dataset from a milling process – data for classification and estimation of tool life*, Figshare version 1, DOI `10.6084/m9.figshare.28589216.v1`.
