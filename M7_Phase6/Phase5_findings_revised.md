# When do spindle signals improve spare cutter planning in CNC milling?

## Findings from the M7 sensitivity analysis

Adding spindle current to the setup model reduced the simulated penalty in 66 of 85 scenarios. Vibration added to current improved the result in 14 scenarios and worsened it in another 14. The clearest advantage for the combined model occurred with five-cycle reviews. It beat setup in 22 of 25 scenarios at this interval.

The analysis compares nine policies on the same 13 cutter histories. For each review interval H, the first review s ranges from cycle 1 through H. Further reviews occur every H cycles until failure. Each unused reservation incurs one point and each missed failure incurs r points. The analysis uses r values of 2, 5, 10, 20 and 50. All comparisons pair policies on the same interval, first review and penalty ratio. The 85 scenarios reuse the same failure events, with 50 scenarios at H = 10, 25 at H = 5 and 10 at H = 2. The counts describe these planning choices. They cannot establish a probability of success on new cutters or monetary savings.

### RQ1. How do higher miss penalties affect coverage?

For a predicted probability p of failure during the next block, the expected loss is 1 − p for reserving a spare and r × p for leaving it unreserved. We reserve at or above p = 1/(1 + r), including ties. Raising r from 2 to 50 lowers the threshold from 33.33% to 1.96%. With forecasts and review times held fixed, this change can only maintain or increase the number of failures covered.

The share of reservations used can move in either direction. When r increased from 5 to 10 at start 1, the combined model's utilisation fell from 7/31 to 9/45 for five-cycle reviews and rose from 2/22 to 7/52 for two-cycle reviews. For five-cycle reviews, raising r further from 10 to 20 added 18 unused reservations while missed failures remained at four.

### RQ2. When did the signals reduce penalties?

The table shows the combined model's results relative to setup alone. A lower penalty favours the combined model.

| Review interval | Lower | Equal | Higher | Total |
|---|---:|---:|---:|---:|
| 2 cycles | 4 | 1 | 5 | 10 |
| 5 cycles | 22 | 0 | 3 | 25 |
| 10 cycles | 38 | 3 | 9 | 50 |
| All scenarios | 64 | 4 | 17 | 85 |

With five-cycle reviews, both signals reduced penalties at every start for r = 2, 5, 10 and 50. At r = 20, the combined model improved on setup only at starts 1 and 2. The two-cycle results varied more across penalty ratios.

### RQ3. What did vibration add beyond spindle current?

Every signal model retained the original setup features. Adding current to setup reduced the penalty in 66 scenarios, left it unchanged in five and increased it in 14. Adding vibration alone reduced it in 15 scenarios, left it unchanged in 53 and increased it in 17.

Adding vibration to the model that already used current produced 14 lower penalties, 57 ties and 14 higher penalties. Decisions agreed at every review in 55 of the 57 tied scenarios. At H = 5, s = 1 and r = 20 or 50, the models made two different decisions per scenario while incurring the same total penalty. We found no consistent additional benefit from vibration across the tested schedules.

### RQ4. How much did the first review matter?

At H = 5 and r = 10 the combined model beat setup at all five starts. When the first review followed cycle 1, both current and the combined model made identical decisions over 198 reviews. Each incurred 36 unused reservations and four missed failures, for 76 points. Setup incurred 42 unused reservations and five missed failures, for 92 points. Moving the first review to cycle 3 reduced the advantage from 16 points to two.

At H = 10 and r = 10 the direction changed with the schedule. The combined model incurred higher penalties than setup at starts 1 through 6 and lower penalties at starts 7 through 10.

### RQ5. When did reserving every time help?

Always reserving incurs one point per block without a failure. It beats a selective policy when the penalty for failures that policy misses exceeds the cost of the additional unused reservations. It beat setup in 25 of 85 scenarios and the combined model in 19. It shared the lowest penalty among all nine policies in 14 scenarios and never achieved the lowest penalty alone.

At H = 10 and r = 20, always reserving beat the combined model at starts 1 through 6 and 10. The combined model won at starts 7 through 9. At start 8, the combined model incurred 31 unused reservations and one missed failure, for 51 points. Always reserving incurred 82 unused reservations. In this case, avoiding the miss would have saved 20 points at the expense of 51 additional unused reservations.

### RQ6. Why could a better Brier score coincide with a higher penalty?

The Brier score averages squared probability errors over every reviewed block. The penalty depends on decisions at a specific threshold and the relative cost of each type of error. At H = 10 and r = 10, the combined model reduced the Brier score at all ten starts, yet increased the penalty at six. At start 1, its forecast for cutter 102 at cycle 81 fell below the 9.09% reservation threshold. This additional missed failure cost ten points. Three fewer unused reservations saved three points, raising the total penalty from 58 to 65.

Each of the ten schedules contained 90 to 102 reviewed blocks and the same 13 failures. Pooling the review positions across starts gives 130 positive windows for those 13 failures. Mean squared error improved both for blocks containing a failure (0.5099 to 0.4774) and for blocks without a failure (0.0624 to 0.0558). A lower average error can coexist with costly changes in a small number of decisions near the reservation threshold.

*Source material* — Phase 5 sensitivity table and a replay of the saved M6 forecasts against cutter failure cycles. The results depend on the assumed relative penalty, cycle interval and first review. No model was refitted for this verification.
