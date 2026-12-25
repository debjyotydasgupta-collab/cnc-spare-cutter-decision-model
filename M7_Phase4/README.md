# M7 • Phase 4 reservation replay

This is a standalone check of the reconstructed M6 forecasts for the CNC milling pilot. The existing Antigravity project is unchanged. For the current calculations, the three included CSVs and Python 3.10+ are sufficient. The replay uses the standard library and never fits a model.

## Run locally

Extract the ZIP and open a terminal in the folder containing replay.py.

```powershell
python replay.py --out verify
python test_replay.py -v
```

Without --out the script refreshes the included results directory. To check a separate copy, pass --input followed by the folder containing predictions.csv, Audit.csv and Scores.csv. Keep an archive of the inputs you used. The tests check the original 15-significant-digit export. A future full-precision export should have zero rounding differences and will require updating that regression check.

## Find the results

| File in results/ | Contents |
|---|---|
| comparisons_H5_r10.csv | One line for each of 198 reviews. Compare the four setup variants and filter decision_changed = 1 to find all 15 switches between setup and both signals. |
| per_tool_H5_r10.csv | Signed change in penalty for each held-out cutter. Negative values favour the combined model. These are contributions to the original replay, without refitting. |
| replay_r10.csv | All 5,537 model-level decisions at a miss penalty of 10. Contains observed outcome, expected penalties, action, release cycle when unused, and realised points. |
| checked_scores.csv | Six penalty ratios from the supplied score file, including r = 1 as an extra check, across three horizons and seven methods. Coverage and utilisation are fractions. A blank utilisation means the method never reserved a spare. |
| rounding_differences.csv | All 42 cases where the printed benchmark probability changed a decision compared with its exact count fraction. |

## What the code checks

- Rebuild the expected set of reviews for every eligible tool, horizon and model. The first decision follows cycle 1. Subsequent reviews are H cycles apart, strictly before failure. Missing reviews, duplicate keys, future observation times and mismatched labels stop the replay.
- Check the latest usable cycle against the audit, along with the number of training observations and positive labels after excluding the held-out cutter.
- Calculate decisions from model probabilities. For the historical baseline, compute the fraction of other eligible tools surviving beyond the review that fail in the next H cycles. Reserve if there are no survivors. For the training-rate baseline use training positives divided by training rows. Compare both fractions to the exported values and use exact integer arithmetic at the threshold.
- A tie triggers reservation. Under the assumed penalty ratio r, reserve for p >= 1/(1+r). Observed failure is used only to score decisions and terminate the replay. A spare is released after the block if unused. Each block can incur a new penalty.
- The reference reservation flag and score totals serve only as checks. The program validates all 126 reference rows, including Brier score, ROC AUC and average precision within an absolute tolerance of 1e-12. Always and never reserving are outside the seven supplied methods.

## Interpretation

At H = 5 and r = 10 the setup model scored 92 points and the combined model scored 76. Current alone gave the same 198 actions as the combined model under these settings. Six fewer unused blocks and one fewer miss account for the difference. Cutter 8 contributed ten points. This is a small retrospective comparison of 13 failure events under a hypothetical penalty ratio. It cannot establish cash savings or industrial reliability.

The team report flags 33 benchmark disagreements at r = 10. The full score check also found nine at r = 2. All involved exact ties rounded down in the CSV. The historical score at H = 5 and r = 10 is 135 when ties reserve and 124 if the rounded file is used directly. No tolerance is added to the action rule.

The data cover reviews starting after cycle 1 only. To study other starts, obtain fresh held-out predictions at every pre-failure origin for each horizon. Do not reuse a different horizon's probabilities, interpolate missing origins or count overlapping schedules as independent trials.

## Source and scope

The input directory contains copies of the three supplied M6 reconstruction exports. The original milling data are from G. Piecuch and T. Żabiński (2025), [Figshare version 1](https://doi.org/10.6084/m9.figshare.28589216.v1), CC BY 4.0. The project uses derived forecasts. The team's data_validation_report.md documents the preprocessing and software. The code in this ZIP replicates the decision stage and checks the supplied audit and forecast outputs. It does not reproduce training or verify the source measurements independently.
