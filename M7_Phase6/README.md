# Aven M7 • Phase 5 review and Phase 6 figures

This is a standalone figure package. The original Aven project and report remain unchanged. Use the individual vector PDFs for typesetting. Each 600 dpi PNG contains the same chart. The three-page reading copy combines the figures with interpretation. Figure numbers are provisional.

## Reproduction

Use Python 3.10 or newer. The rendering script requires NumPy and Matplotlib. Verification uses the Python standard library. The supplied figures were generated with Python 3.14, NumPy 2.4.6 and Matplotlib 3.11.0.

Extract this folder next to M7_Decision_Model and open a terminal in the extracted M7_Phase6 folder.

    python verify_phase5.py ../M7_Decision_Model --out rerun.json
    python make_figures.py --out regenerated

The first command reads Audit.csv, predictions.csv and predictions_all_origins.csv from your M7_Decision_Model/data folder. The second needs only the included sensitivity_results.csv. The two programs accept --scores to use a different copy of that table. The figure annotations describe this study's verified run and should be reviewed if the input changes. For all six charts, the comparison uses setup and the same setup extended with current, vibration or both.

## What was checked

- All 20,454 forecast rows cover the expected 974 pre-failure cycles for each of three horizons and seven predictive methods. The validator checks the observed source cycle, event window, held-out training counts and benchmark probabilities. It does not fit any model.
- The same 5,537 origins used by the Phase 4 replay agree to within 7.8 × 10⁻¹⁶ in probability. The reserve flags at r = 10 agree.
- For each H, start s and ratio r, the validator enumerates t = s, s + H, ... while t is less than the failure cycle. A failure at t + H counts. Reserve when p ≥ 1/(1+r). Fractions for count-based benchmarks are compared exactly. Reference decisions are checked after recomputation.
- Each unused block adds one point and each missed failure adds r points. All 765 rows of decision counts, penalties, rates, thresholds and applicable Brier scores match within 10⁻¹². Brier scores are blank for the always and never policies. Utilisation is undefined if there are no reservations.
- The 85 scenarios comprise 10 two-cycle, 25 five-cycle and 50 ten-cycle combinations. Each reuses the same 13 eligible cutter histories. A count of scenarios with lower penalty is descriptive and depends on this choice of grid.

## Suggested revisions to the Phase 5 report

**RQ1, coverage and utilisation.** With predictions and schedules held fixed, increasing r can only maintain or raise coverage because the reservation threshold falls. Utilisation may rise or fall. At H = 5, start 1, the combined model's utilisation fell from 7/31 (22.6%) at r = 5 to 9/45 (20.0%) at r = 10. At H = 2, start 1, it rose from 2/22 (9.1%) at r = 5 to 7/52 (13.5%) at r = 10.

**RQ3, tie interpretation.** Current plus vibration produced the same penalty as current alone in 57 scenarios. In 55 of those, every action agreed. In the two remaining scenarios (H = 5, start 1, r = 20 and 50), two decisions differed per scenario while the total penalty stayed equal.

**RQ5, always reserving.** Always reserving beat the combined model in 19 of 85 scenarios. At H = 10 and r = 20, it won at starts 1–6 and 10. The combined model won at starts 7–9. At start 8, it incurred 31 unused reservations plus one miss worth 20 points, totalling 51 against 82. Always reserving is cheaper only when its additional unused reservations cost less than the misses it prevents. It tied for the best overall penalty in 14 scenarios and was never the unique winner.

**RQ6, the ten-cycle reversal.** With r = 10, the combined model improved the Brier score at all ten starts. Its penalty increased at starts 1–6. In the first schedule, the extra missed failure on cutter 102 at review 81 cost ten points, outweighing three fewer unused reservations. The 130 positive review origins across ten starts correspond to 13 distinct failures. The number of blocks per start ranges from 90 to 102. Across all ten starts, mean squared error fell for both failure and non-failure blocks. The figures do not establish that the Brier improvement came entirely from safe cycles.

## Suggested figure captions

1. **Five-cycle penalty components.** Each bar combines the penalty from unused reservations with ten points per missed failure. The first review follows cycle 1. Across 198 decisions, setup alone incurred 92 points. Current and the combined model each incurred 76.
2. **Matched policy comparisons.** Each bar counts the scenarios in which the first method scored lower, the same or higher than the second. Adding vibration to current reduced the penalty in 14 cases, increased it in 14 and left it unchanged in 57.
3. **Sensitivity to review timing.** Cells give the signed change in total penalty after adding both signals to setup. Negative values favour both signals. The combined model improved 22 of the 25 five-cycle scenarios. The three losses occurred at r = 20 and starts 3–5.
4. **Forecast error and decision loss.** At H = 10 and r = 10, the sign of the Brier-score change is negative at every start. The sign of the penalty change depends on the first review cycle.
5. **Reservation threshold.** The left panel shows the threshold 1/(1+r) on a logarithmic horizontal axis. The right panel compares the expected costs of reserving and leaving a spare at r = 10. Ties favour reservation.
6. **Reservation trade-off.** At H = 5 and start 1, increasing r from 10 to 20 triggered 18 more unused reservations for the combined model, with no reduction in missed failures. The lines connect the tested ratios in order.

The source table is the supplied Phase 5 export. The underlying milling dataset is G. Piecuch and T. Żabiński (2025), [Figshare version 1](https://doi.org/10.6084/m9.figshare.28589216.v1). All penalties represent simulated relative points. The comparisons cannot establish plant-wide savings.
