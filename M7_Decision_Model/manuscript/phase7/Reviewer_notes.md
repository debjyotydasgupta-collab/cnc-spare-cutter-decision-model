# Section 7 review notes

**Paper** — When Do Spindle Signals Improve Spare Cutter Planning in CNC Milling?  
**Section owner** — Debjyoty Dasgupta, M7  
**Draft prepared** — 24 December 2026  
**Independent checks requested in the team draft** — Shreyansh Gopal (M4) and Adiba (M9). Neither review has been recorded here.

## How to reproduce the main scores

Give each reviewer M7_review_log.csv and these instructions before comparing their work with the results below. The 198 rows contain two probabilities per review and the cycle of the first failure. The extract deliberately omits decisions, labels and totals. Source line numbers refer to data/predictions_all_origins.csv with its header on line 1.

1. Check each cutter separately. The first review is after cycle 1, followed by 6, 11 and so on while the cutter is still running. Count a failure when the failure cycle is greater than the review cycle and at most five cycles later. Use the scheduled review cycle even if the measurement came from an earlier cycle.
2. Apply the rule separately to p_setup and p_setup_both. Reserve when 11 times the unrounded forecast is at least one. The second model adds spindle current and vibration to the setup predictors.
3. Count a reserved block with no failure as one unused reservation. Count a failure with no reservation as one miss. All other outcomes score zero. Sum unused reservations plus ten times misses for each model.
4. Each reviewer should record the two totals, the unused and missed counts, their name, the date and any differences before comparing answers. The initial check can be done in a spreadsheet. To repeat at r = 20, use 21 times the probability and charge 20 points per miss.

## Manual calculations for the section owner

The review at t covers t + 1 through t + 5. Once a block ends, an unused spare goes back to shared storage before the next decision. In the simulated policy, a new reservation for the same spare counts separately. At the first failure, the replay for that cutter ends.

| Combined model forecast | Check by hand | Decision and outcome |
|---|---|---|
| Cutter 8 at cycle 111, source line 10016 | p = 0.108257279. Reserve costs 1 − p = 0.891743. Leave costs 10p = 1.082573. | Reserve. Failure at 116 is the last cycle of 112–116. Score 0. The setup forecast of 4.40% would leave the spare in the crib and score 10. |
| Cutter 7 at cycle 121, source line 9204 | p = 0.690391131. Reserve costs 0.309609. Leave costs 6.903911. | Reserve. Failure at 127 is outside 122–126. Release the unused spare after cycle 126 and score 1. The review at 126 is a separate decision. |
| Cutter 8 at cycle 101, source line 9946 | p = 0.056041248. Reserve costs 0.943959. Leave costs 0.560412 at r = 10 and 1.120825 at r = 20. | Leave at 10, reserve at 20. No failure in cycles 102–106. The change adds one unused reservation. |

Shown probabilities are rounded. For the underlying rule, solve 1 − p ≤ rp by adding p to both sides and dividing by 1 + r, which is positive. The cutoff falls from 1/11 (9.09%) to 1/21 (4.76%) as a miss becomes more costly. Equality favours reserving. The examples were selected after examining the predictions.

## Answers for reconciliation

| Model | r | Unused | Missed | Calculation | Points |
|---|---:|---:|---:|---|---:|
| Setup | 10 | 42 | 5 | 42 + 10 × 5 | 92 |
| Setup + current + vibration | 10 | 36 | 4 | 36 + 10 × 4 | 76 |
| Setup | 20 | 60 | 4 | 60 + 20 × 4 | 140 |
| Setup + current + vibration | 20 | 54 | 4 | 54 + 20 × 4 | 134 |

The main 16-point difference comprises six fewer unused reservations and one fewer miss. Cutter 8 accounts for ten points. At r = 20 the advantage falls to six points for start 1. The 198 decisions involve 13 cutters and 13 distinct failures. Five decisions use earlier measurements. Penalties are hypothetical and cannot establish financial savings. The five-cycle and 10-point assumptions are study scenarios.

## Before the paper is merged

- **M6 and M8.** Section 6.3 of Aven (1).pdf, page 7, lists scikit-learn 1.9.1. The local M6_Reproduction/outputs/all_origins_metadata.json and run_metadata.json both record 1.10.0. The local run is a reconstruction. Confirm the version and prediction file used for the final paper with Koustav and Ambhin. Keep the pilot and reproduction labelled separately until then. The M7 totals above were recalculated from the local export.
- **M8 and M9.** The team draft on page 10 lists Brier scores for always and never reserving. The sensitivity table leaves those fields blank for action-only policies. Agree whether to leave them blank or explicitly define constant forecasts of one and zero. The decision penalties are unaffected.
- **M1 and M10.** The Word section and LaTeX fragment are alternatives. Use one and retain a single Section 7 heading. The equation in Word is a typeset image. The LaTeX source includes an editable expression. Compile it within the master paper. Figure 5 is optional and requires final numbering. The revised plot increases tick spacing without changing any data.
- **Evidence record.** The assignment is on page 8 of Aven (1).pdf, with the boundary checks on page 4. Pages 7 and 13 describe cutter 8. The project files used here are data/predictions_all_origins.csv, data/Audit.csv and results/tables/sensitivity_results.csv. The underlying data are credited to Piecuch and Żabiński (2025), [Figshare version 1](https://doi.org/10.6084/m9.figshare.28589216.v1).
- **AI assistance.** AI helped draft the text, check the calculations against the exported predictions, prepare the reviewer extract and adjust figure spacing. The section owner should check the worked arithmetic and record actual reviewers and approval dates. This package records no human sign-off.

## Reproducibility

From the extracted M7_Phase7 folder, with the existing M7_Decision_Model folder alongside it, run the following command. The standard-library script reads forecasts directly and writes a fresh review log. It does not use the scores table or train models.

    python check_section7.py ../M7_Decision_Model/data/predictions_all_origins.csv --out check_log.csv

A separate copy of the integrated project passed 82 tests. The independent verifier reproduced all 765 policy rows and matched the stored verification JSON. The notebook contained 17 valid relative links and no saved cell errors. This validation covers the decision replay. It does not establish the provenance of the earlier pilot or reproduce M8's separate refitting experiments.
