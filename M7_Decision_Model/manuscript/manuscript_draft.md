# When Do Spindle Signals Improve Spare Cutter Planning in CNC Milling?

**Target Venue:** *Aven Journal by Kartexa*  
**Document Type:** Integrated Team Manuscript Draft (Sections 1–10 + All M7 Diagrams Placed in Section 7)  
**Your Role:** **Section 7 – Methodology II** (Debjyoty Dasgupta, `M7`)

> **Draft provenance & status note:** Sections 1–6, 8, 10, the core narrative of Section 9, and References `[1]`–`[13]` are compiled from [Aven (1).pdf](C:/Users/DEBJYOTY%20DASGUPTA/.gemini/antigravity/brain/1d21f193-96bc-458c-8a72-e3cebd29b621/.user_uploaded/media_1798098172676_0edfe7f5.pdf) with coauthor ownership preserved (`M1`–`M10`). **Section 7** integrates the verified Phase 7 methodology (`7.1`–`7.3` matching [phase7/section7.tex](phase7/section7.tex) and [phase7/M7_Section7.docx](phase7/M7_Section7.docx)) together with **all generated M7 decision/sensitivity diagrams (`Revised Fig. 5` + `Phase 6 Figs. 1, 2, 3, 4, 6`) and the Cutter 8 trajectory diagram (`7.2`–`7.4`)**, while Section 9 cross-references those figures without duplication. Pending human reviews (`M4`, `M9`), standalone exports of the two external pilot figures (PDF pp. 7 & 13), and `M1`/`M10` merge items remain open.

---

## Author Contributions by Section *(Final Author Order & Affiliations Pending M1/M10)*

| Role | Contributor | Assigned Scope |
|---|---|---|
| **M1** | Abhinay Kumar Singh | Abstract; manuscript compiler for title, cross-references, tables, and bibliography |
| **M2** | Aayushi | Introduction |
| **M3** | Akriti Verma | Related Work |
| **M4** | Shreyansh Gopal | Problem Formulation and Research Gaps; requested Section 7 verifier (pending) |
| **M5** | Roshni | Dataset Protocols |
| **M6** | Koustav | Methodology I (forecasting models) |
| **M7** | Debjyoty Dasgupta | **Methodology II (spare cutter reservation, worked boundaries, and decision-policy diagrams)** |
| **M8** | Ambhin | Experimental Setup and Evaluation Metrics |
| **M9** | Adiba | Results and Discussion; requested Section 7 verifier (pending) |
| **M10** | Shreyashi | Conclusion; manuscript compiler for figure placement, declarations, and venue checks |

---

## 1. Abstract *(M1 – Abhinay Kumar Singh)*

A milling cell can reserve a spare cutter before the next production block or leave it available for other jobs. This study tests whether spindle vibration and current improve that decision beyond cutter age and machining settings. Logistic models were evaluated on thirteen previously unseen cutter histories, one at a time. The experiment simulated a penalty of ten points for an uncovered failure and one for an unused reservation. Across 198 five-cycle decisions, adding spindle signals reduced uncovered failures from five to four and unused reservations from 42 to 36. Both models tied at two cycles, while the simpler model performed better at ten. The five-cycle advantage depended heavily on one cutter. These exploratory results support testing the review schedule before relying on sensor forecasts for spare allocation.

**Keywords:** CNC milling, Predictive maintenance, Spare tool demand, Inventory staging, Logistic regression

> *[Editorial note for M1 & M9 before final lock: Confirm that the expanded `85`-scenario findings (`setup_current` also scoring `76` at $H=5, r=10, \text{start}=1$; `setup_both` winning `64/85`, tying `4/85`, and losing `17/85`; and $H=10, r=10$ reversing by starting cycle at starts `1–6` vs `7–10`) remain aligned with the one-paragraph Abstract.]*

---

## 2. Introduction *(M2 – Aayushi)*

A tool crib serves several jobs. At the end of a milling cycle the planner can keep a compatible cutter beside the machine for the coming block or leave it in shared storage. Reserving the cutter too early makes it unavailable elsewhere. Waiting too long can leave the operator without a replacement. Tool traceability studies document problems in locating tools and managing inventory on the shop floor `[8]`.

The choice can be made from the tool’s age and cutting conditions. A controller may also supply vibration and current readings. The practical question is whether those extra measurements change enough decisions to justify using them. A probability estimate matters here only when it changes how the cell is supplied.

This study uses laboratory milling records `[1,2]` to compare decisions for unseen cutters. It holds the model type fixed, changes the information available to it and tests several review schedules. The forecast concerns demand for one replacement during the next block. The study does not estimate supplier orders or plant-wide savings.

---

## 3. Related Work *(M3 – Akriti Verma)*

Machining research already connects random tool life with procurement `[3]`. Maintenance information can also improve demand forecasts `[4]`, and remaining-life estimates have been used to adjust inventory control under a service constraint `[5]`. More recent studies jointly model maintenance and provisioning under uncertainty `[10]` or allow delivery times to vary `[12]`. These approaches establish the link between physical condition and inventory.

A different line of work asks how well sensor models transfer to new tools. Schueller and Saldaña evaluate generalisation across experiments `[6]`. Paszkiewicz and colleagues report regression performance using a randomly selected test subset `[7]`. Airao and colleagues examine wear and remaining life with a Bayesian neural network `[11]`. The target and test unit matter when a planner meets a new tool.

The closest comparison for this study combines tool tracking `[8]` with a decision-based evaluation. A retail study of prediction and inventory metrics `[9]` motivates reporting both scores. Its numerical results cannot be transferred to milling. The present pilot measures the change in reservations when only two spindle summaries are added.

**Table 1: Closest comparisons**

| Evidence | Question for this paper |
|---|---|
| Li et al. `[3]` | What is already known about procurement and tool life? |
| Paszkiewicz et al. `[7]` | What changes when a whole tool is held out? |
| Rozas et al. `[10]` | Which decision is left after simplifying the warehouse? |

---

## 4. Problem Formulation and Research Gaps *(M4 – Shreyansh Gopal)*

Prior work establishes that maintenance and inventory can be linked. The narrower question left open by the reviewed studies is how often simple spindle data change a spare reservation for an unseen cutter when the planning interval changes. A second question is whether a different first review cycle changes the preferred rule.

Let $t$ denote the number of completed cycles and $T$ the recorded failure cycle. At a review after $t$, the next block has $H$ cycles. Demand equals one if the original cutter fails in cycles $t + 1$ through $t + H$ and zero otherwise. Thus a failure exactly $H$ cycles away is included. Only $t$ before $T$ is eligible. The event is observed retrospectively. The model never receives $T$ or time remaining as an input.

The planner reserves zero or one compatible spare. A reservation is immediately available and expires after the block. If the cutter fails, the replay ends at that first failure. An unused reservation incurs one point. Missing a required spare incurs $r$ points. Correct choices have zero incremental penalty. This single-cell model has no supplier delay or competing allocation queue.

**Table 2: Record of observed inputs versus replay assumptions**

| Observed | Assumed for the replay |
|---|---|
| Cutting conditions and sensor summaries | Readings available after each completed cycle |
| Tool failure label and cycle number | One compatible replacement for each failure |
| No inventory ledger | Immediate reservation for one block, $r = 10$ as an example |

---

## 5. Dataset Protocols *(M5 – Roshni)*

Piecuch and Żabiński report milling experiments on 42CrMo4 steel with a Haas VF-1 `[1]`. The processed file and metadata `[2]` contain 968 records from 14 cutters. The processed file has a generic first line, a second header and mixed decimal conventions. The field `TollIndex` corresponds to `ToolIndex` in the workbook. All 968 experiment identifiers, cutter identities, settings and unnormalised failure labels were cross-checked.

Within each cutter, the supplied cycle number plus the remaining cycles gives a constant endpoint. The 14 endpoints sum to 988 nominal positions. There are 21 missing positions and two records at age 34 for tool 2. Both ambiguous rows are withheld from fitting. Tool 11 failed on its first cycle and has no post-cut warning opportunity. All 14 failure rows are excluded from fitting.

The remaining 952 distinct, unambiguous pre-failure observations support training. For evaluation, the nominal clock includes 974 pre-failure positions on 13 tools. When an observation is absent or ambiguous, the last unambiguous readings and settings are carried forward while age advances. Five of 198 main reviews use this fallback. The interpretation of the clock is an assumption worth checking with the dataset authors.

**Table 3: Dataset validation checks**

| Item | Expected value |
|---|---|
| Recorded rows and tools | 968 rows, 14 cutters, 23 workpieces |
| Unambiguous training pool | $968 - 14 \text{ terminal rows} - 2 \text{ ambiguous rows} = 952$ |
| Eligible test grid | $988 \text{ nominal cycles} - 14 \text{ terminal cycles} = 974$ |
| First review after cycle 1 | 198 blocks, 13 events, 5 carried observations |

---

## 6. Methodology I *(M6 – Koustav)*

### 6.1 Forecasting the need for a replacement cutter

At each scheduled review, the planner decides whether to reserve a spare cutter for the next $H$ milling cycles. The simulation ends at the first failure, so each block requires either zero or one replacement. The estimated probability of failure within the block therefore gives the expected demand for spare cutters.

In the milling dataset published by Piecuch and Żabiński (2025) `[1,2]`, failure meant breakage of the cutter or one of its cutting edges. For cutter $i$, let $T_i$ denote its recorded failure cycle. After $t$ completed cycles, with $t < T_i$, we assigned a positive label if $1 \le T_i - t \le H$ and a negative label otherwise. We used a five-cycle horizon for the main analysis and tested two- and ten-cycle alternatives.

Of the 952 eligible observations identified in Section 5, 60 fell within five cycles of failure. These 60 positive labels corresponded to 13 distinct failures because consecutive forecast windows could overlap. We excluded both remaining-life variables, failure-cycle measurements, file names and cutter and workpiece identifiers from the predictors.

### 6.2 Representing cutting conditions and spindle signals

Huang et al. (2026) combined spindle current and vibration to classify tool wear states *[bibliographic entry to be added by M1/M6]*. We examined whether these signals also help forecast breakage within a fixed interval.

The simplest model used cutter age alone. The setup model added cutter type, axial and radial depths of cut, tool holder length and mean workpiece hardness. We then fitted three extensions of the setup model by adding spindle current, vibration or both. Comparing the two models that included current isolated the additional predictive value of vibration.

We used within-cycle standard deviations from three spindle current phases (`L1`, `L2` and `L3`) and three spindle acceleration axes (`+Y`, `−Z` and `−X`). For each signal group $g$, we averaged its three standard deviations and applied a logarithmic transformation:

$$S_g = \ln\!\left(1 + \frac{s_1 + s_2 + s_3}{3}\right)$$

Here, $s_1$, $s_2$ and $s_3$ are the channel standard deviations from the same cycle. The logarithm compresses large values. These summaries retain overall variability but discard differences between channels and information about individual frequencies.

### 6.3 Estimating failure probability on unseen cutters

Schueller and Saldaña (2022) `[6]` showed that tool wear prediction can depend on machining conditions. To test performance on an unseen cutter, we held out each of the 13 eligible cutters in turn. In each fold, we fitted the models on the other 12 cutters. We standardised the training and test observations using the mean and standard deviation of each predictor in the training fold. At missing or ambiguous review cycles, we advanced cutter age and carried forward the last reliable settings and measurements. These reconstructed records were excluded from fitting.

We used `scikit-learn 1.9.1` `[13]` *(local M6 reconstruction metadata recorded `scikit-learn 1.10.0`; see Section 12)* to fit a separate $L_2$-regularised logistic regression for each predictor set and forecast horizon. Each model estimated the probability of failure as

$$\hat{p} = \frac{1}{1 + \exp\![-(\beta_0 + \boldsymbol{\beta}^{\mathsf{T}}\mathbf{z})]}$$

The vector $\mathbf{z}$ contains the standardised predictors, $\beta_0$ is the intercept and $\boldsymbol{\beta}$ contains the fitted coefficients. We used the L-BFGS solver with inverse regularisation strength $C = 1$, a tolerance of $10^{-9}$ and a maximum of $2{,}000$ iterations. We gave each observed training cycle equal weight, so longer cutter histories contributed more to the fit.

### 6.4 Benchmarks and use of the forecast

The first benchmark used the proportion of positive observations in the training fold. The second considered only training cutters that survived beyond cycle $t$ and calculated the fraction that failed by cycle $t + H$. If none survived beyond $t$, this rule reserved a spare as a precaution.

We selected cutter 8 after reviewing the forecasts to illustrate a failure at the horizon boundary. The combined model used 837 observations from the other cutters. At cycle 111, the transformed current and vibration features were $10.8701$ and $5.7808$, respectively. The model produced a linear score of $-2.1087$. The logistic transformation gave a $10.83\%$ probability of failure during cycles 112–116. The cutter failed in cycle 116, the last cycle of the forecast window. The reservation rule in Section 7 uses the unrounded probabilities.

---

> **[INSERT FIGURE 1 HERE — M6 Pipeline Flowchart *(Methodology I)*]**  
> - **Source Asset:** Existing diagram on page 7 of [Aven (1).pdf](C:/Users/DEBJYOTY%20DASGUPTA/.gemini/antigravity/brain/1d21f193-96bc-458c-8a72-e3cebd29b621/.user_uploaded/media_1798098172676_0edfe7f5.pdf) *(standalone `.pdf`/`.png` export pending from M6 – Koustav)*.  
> - **Caption:** *Pipeline from validated milling cycle records and spindle summaries (Section 6) to held-out failure probabilities and single-block spare reservation decisions (Section 7).*

---

## 7. Methodology II — Spare Cutter Reservation *(M7 – Debjyoty Dasgupta)*

*(Subsections 7.1–7.3 preserve the verified wording of [phase7/section7.tex](phase7/section7.tex) and [phase7/M7_Section7.docx](phase7/M7_Section7.docx). Subsections 7.2–7.4 host **all six generated M7 diagrams** plus the **Cutter 8 risk trajectory diagram** from `Aven (1).pdf` p. 13. Independent arithmetic checks by M4 and M9 remain pending.)*

### 7.1 Review timing and replacement demand

After cycle $t$, the planner either reserves one compatible spare for the next $H$ cycles or leaves it in the shared tool crib. The forecast from Section 6 gives the probability $p$ of failure during cycles $t+1$ through $t+H$, inclusive. The replay ends at the first failure. Demand is therefore zero or one, and expected demand is $p$ cutters.

In the main schedule, the planner reviews after cycles $1, 6, 11$ and so on. If the cutter survives the block, the spare returns to the crib at the end of the last cycle, before the next decision. Reserving it again starts a new block. We count each unused block separately.

### 7.2 Reservation rule and penalty

We assigned one point to an unused reservation and $r$ points to a failure without a spare. The expected penalties are $1 - p$ for reserving and $rp$ for leaving the spare in the crib.

**Table 4: Incremental penalty per decision, in simulated points**

| Action | Failure in block | No failure in block |
|---|---:|---:|
| **Reserve one spare** | $0$ | $1$ |
| **Leave spare in crib** | $r$ | $0$ |

The planner reserves when

$$1 - p \le rp \quad \Longleftrightarrow \quad p \ge \frac{1}{1 + r}.$$

We reserve on a tie and use unrounded probabilities. Raising $r$ from $10$ to $20$ lowers the threshold from $1/11$ ($9.09\%$) to $1/21$ ($4.76\%$). This rule minimises expected loss for one block if the forecast equals the true failure probability.

---

> **[INSERT FIGURE 2 HERE — Revised Fig. 5: Reservation Threshold and Expected Loss]**  
> - **Source Files:** [phase7/Figure5/Fig5_threshold_rule.pdf](phase7/Figure5/Fig5_threshold_rule.pdf) | [phase7/Figure5/Fig5_threshold_rule.png](phase7/Figure5/Fig5_threshold_rule.png)  
> - **Caption:** *Reservation threshold and expected loss. Panel A shows the threshold $1/(1+r)$ on a logarithmic horizontal axis (`33.33%` at $r=2$ to `1.96%` at $r=50$). Panel B compares the expected simulated costs of reserving ($1-p$) and leaving a spare ($10p$) at $r = 10$. Ties favour reservation.*

---

### 7.3 Worked decisions at the five-cycle boundary

We selected two held-out forecasts from the combined model to illustrate the boundary at $r = 10$. Expected penalties below are rounded to three decimals.

- **Cutter 8.** At cycle $111$, $p \approx 10.83\%$ ($0.108257$). Reserving costs $0.892$ expected points versus $1.083$ for leaving the spare in the crib. The cutter failed at cycle $116$, the last cycle of the block. The spare was used and the penalty was zero.

---

> **[INSERT FIGURE 3 HERE — Cutter 8 Held-Out Trajectory (`Aven (1).pdf`, p. 13)]**  
> - **Source Asset:** Existing plot on page 13 of [Aven (1).pdf](C:/Users/DEBJYOTY%20DASGUPTA/.gemini/antigravity/brain/1d21f193-96bc-458c-8a72-e3cebd29b621/.user_uploaded/media_1798098172676_0edfe7f5.pdf) *(standalone `.pdf`/`.png` export pending from M8/M9)*.  
> - **Caption:** *Held-out five-cycle failure probability trajectory for Cutter 8 (`Age + setup` vs combined spindle model) against the $r = 10$ staging threshold (`9.09%`). The shaded region is the final five-cycle block (`112–116`), ending at failure on inclusive cycle $116$. Selected after examining the forecasts.*

---

- **Cutter 7.** At cycle $121$, $p \approx 69.04\%$ ($0.690391$). Reserving costs $0.310$ expected points versus $6.904$. The cutter survived cycles $122\text{--}126$, so the spare returned to the crib after cycle $126$ at a penalty of one point. Failure at cycle $127$ belongs to the next block.
- **Effect of the penalty ratio.** Cutter 8 had an estimated risk of $5.60\%$ ($0.056041$) at cycle $101$. This falls below the threshold for $r = 10$ ($9.09\%$) but above it for $r = 20$ ($4.76\%$). Only the second policy reserves a spare for cycles $102\text{--}106$.

The total penalty equals unused reservations plus $r$ times missed failures. These simulated points measure allocation errors and exclude purchase, transport, sensor and downtime costs.

---

### 7.4 Decision-Policy Behaviour Across Schedules, Ratios, and Horizons *(M7 Diagrams Integrated)*

To trace how the threshold rule in Section 7.2 maps Section 6 probabilities into realised allocation penalties, we replay non-overlapping review schedules (`t = s, s + H, ... < T`, inclusive boundary $t < T \le t + H$) across $13$ unseen cutters and $85$ `(H, s, r)` configurations in [../results/tables/sensitivity_results.csv](../results/tables/sensitivity_results.csv). All penalties are simulated dimensionless points and reuse the same $13$ cutter histories.

#### 7.4.1 Five-cycle penalty components at $r = 10$ (`H = 5`, start `1`, `198` reviews)
Across `198` reviews containing `13` failures (`5` carried-forward observations), each total simulated penalty splits into unused reservations ($1$ point each) and missed failures ($10$ points each): `setup` scored $42 + 50 = 92$, `setup_vibration` scored $43 + 50 = 93$, and both `setup_current` and `setup_both` scored $36 + 40 = 76$.

> **[INSERT FIGURE 4 HERE — Phase 6 Fig. 1: Five-Cycle Penalty Components]**  
> - **Source Files:** [../results/figures/phase6/Fig1_penalty_components.pdf](../results/figures/phase6/Fig1_penalty_components.pdf) | [../results/figures/phase6/Fig1_penalty_components.png](../results/figures/phase6/Fig1_penalty_components.png)  
> - **Caption:** *Five-cycle penalty components for first review after cycle 1 at $r = 10$. Each bar sums unused reservations ($1$ point each) and missed failures ($10$ points each) across `198` decisions. Setup incurred `92` simulated points, adding vibration incurred `93`, while current alone and both signals each incurred `76`.*

#### 7.4.2 Trade-off between unused reservations and missed failures across $r \in \{2, 5, 10, 20, 50\}$
Lowering the threshold $1/(1+r)$ can only maintain or increase failure coverage on fixed forecasts, whereas reservation utilisation can fall or rise. On the five-cycle start-`1` schedule, raising $r$ from `10` to `20` triggered `18` more unused reservations (`36` to `54`) for `setup_both` without covering an additional failure (`4` missed at both ratios, raising total penalty from `76` to `134`). At $r = 50$, `always_reserve` scored `185` unused-reservation points against `228` (`78` unused, `3` missed) for `setup_both` and `234` (`84` unused, `3` missed) for `setup`.

> **[INSERT FIGURE 5 HERE — Phase 6 Fig. 6: Unused Reservations vs Missed Failures Across $r$]**  
> - **Source Files:** [../results/figures/phase6/Fig6_reservation_tradeoff.pdf](../results/figures/phase6/Fig6_reservation_tradeoff.pdf) | [../results/figures/phase6/Fig6_reservation_tradeoff.png](../results/figures/phase6/Fig6_reservation_tradeoff.png)  
> - **Caption:** *Unused reservations (Panel A) and missed failures (Panel B) across miss penalty ratios $r \in \{2, 5, 10, 20, 50\}$ for five-cycle blocks starting after cycle `1` (`198` decisions, `13` failures).*

#### 7.4.3 Matched policy comparisons across `85` scenarios
Across all `85` `(H, s, r)` combinations, adding both signals outperformed `setup` in `64` scenarios, tied in `4`, and lost in `17` (`setup_current` vs `setup`: `66` lower, `5` tied, `14` higher; `setup_vibration` vs `setup`: `15` lower, `53` tied, `17` higher). Adding vibration on top of spindle current (`setup_both` vs `setup_current`) yielded `14` lower penalties, `57` ties, and `14` higher penalties (`55` of the `57` ties agreed on every individual action; `[5, 1, 20]` and `[5, 1, 50]` differed on two actions whose errors cancelled).

> **[INSERT FIGURE 6 HERE — Phase 6 Fig. 2: Matched Policy Comparisons Across 85 Scenarios]**  
> - **Source Files:** [../results/figures/phase6/Fig2_signal_comparisons.pdf](../results/figures/phase6/Fig2_signal_comparisons.pdf) | [../results/figures/phase6/Fig2_signal_comparisons.png](../results/figures/phase6/Fig2_signal_comparisons.png)  
> - **Caption:** *Matched pairwise comparisons across `85` scenarios (`10` two-cycle, `25` five-cycle, `50` ten-cycle schedules reusing `13` cutter histories). Adding vibration to current yielded `14` lower, `57` tied (`55` decision-identical), and `14` higher penalties.*

#### 7.4.4 Sensitivity to first review cycle and planning interval
Shifting the starting cycle $s \in \{1 \dots H\}$ alters block endpoints and changes both the magnitude and sign of signal gains. At $H = 5, r = 10$, `setup_both − setup` stayed negative at all five starts (`−16, −13, −2, −14, −12`), whereas at $H = 5, r = 20$ it shifted to `−6, −5, +35, +14, +14` (winning `22` of `25` five-cycle scenarios overall, losing only at $r = 20$ starts `3–5`). At $H = 2, r = 10$, start `1` tied (`105` vs `105`) while start `2` improved by `20` points (`106` vs `126`).

> **[INSERT FIGURE 7 HERE — Phase 6 Fig. 3: Timing Sensitivity Heatmap Across 85 Scenarios]**  
> - **Source Files:** [../results/figures/phase6/Fig3_timing_sensitivity.pdf](../results/figures/phase6/Fig3_timing_sensitivity.pdf) | [../results/figures/phase6/Fig3_timing_sensitivity.png](../results/figures/phase6/Fig3_timing_sensitivity.png)  
> - **Caption:** *Signed penalty difference (`combined minus setup` points) across horizons `2`, `5`, and `10`, first review cycles `1..H`, and miss penalties $r \in \{2, 5, 10, 20, 50\}$. Negative values favour spindle signals; read each comparison strictly within its own schedule.*

#### 7.4.5 Why lower Brier error can raise threshold penalty (`H = 10, r = 10` reversal)
Because expected-loss thresholding weights only crossings at $1/(1+r)$ under $r:1$ asymmetric penalties whereas Brier score weights continuous squared errors over all blocks, `setup_both` reduced Brier error at **all ten starts** of $H = 10, r = 10$ (pooled failure-window MSE fell `0.5099 -> 0.4774`; survival-window MSE fell `0.0624 -> 0.0558`) while increasing penalty at starts `1–6` (`+7, +6, +5, +7, +7, +9`) and reducing it at starts `7–10` (`−2, −11, −2, −2`). At start `1`, Cutter `102` at cycle `81` (`T = 85`) dropped below `9.09%` (`6.86%` vs `15.41%` for `setup`), costing `+10` missed-failure points that outweighed `−3` unused blocks (`65` vs `58`).

> **[INSERT FIGURE 8 HERE — Phase 6 Fig. 4: Brier Error Change vs Penalty Change at $H = 10, r = 10$]**  
> - **Source Files:** [../results/figures/phase6/Fig4_error_and_penalty.pdf](../results/figures/phase6/Fig4_error_and_penalty.pdf) | [../results/figures/phase6/Fig4_error_and_penalty.png](../results/figures/phase6/Fig4_error_and_penalty.png)  
> - **Caption:** *Change in Brier score (Panel A) versus change in total simulated penalty (Panel B) for `combined minus setup` at ten-cycle reviews ($r = 10$). Brier error improved at every start, while threshold crossings increased simulated penalty at starts `1–6`.*

---

## 8. Experimental Setup and Evaluation Metrics *(M8 – Ambhin)*

Each fold withholds all records from one eligible tool and trains on the other twelve. Fitting uses all unambiguous pre-failure origins. These windows overlap, so the number of rows is not a count of independent failures. Evaluation uses non-overlapping blocks within each schedule. The main schedule starts after cycle one, uses five cycles per block and sets the miss penalty to ten.

The primary contrast is the spindle score minus the setup score. A negative value favours the extra measurements. Secondary measures are unused blocks, missed events, covered events and the Brier score, the mean squared difference between probability and outcome. All totals compare the same decisions within a schedule. A longer block changes both the number and the meaning of reservations.

The sensitivity analysis checks intervals of $2$, $5$ and $10$ cycles, every possible first review from $1$ through $H$, and miss penalties of $2$, $5$, $10$, $20$ and $50$. Additional checks vary regularisation, omit one cutter and refit, and withhold connected groups of cutters that share a workpiece. The same histories recur across these scenarios. These are exploratory comparisons.

**Table 5: Supporting verification outputs**

| File | What to check |
|---|---|
| `data/predictions_all_origins.csv` / `data/predictions.csv` | Held-out probabilities across origins, horizons, and configurations; filter before counting |
| `results/tables/sensitivity_results.csv` / `scores.csv` | Totals by interval, first review cycle, ratio, and policy (`765` rows across `85` scenarios) |
| `manuscript/phase7/M7_review_log.csv` | `198` paired main-schedule five-cycle reviews (`setup` vs `setup_both`) for independent M4/M9 check |
| `per_tool.csv` and `omit_one.csv` *(pilot outputs noted by M8)* | Separate a tool's contribution from the effect of refitting |

---

## 9. Results and Discussion *(M9 – Adiba; cross-referencing Figures 3–8 in Section 7)*

### 9.1 Main five-cycle results at $r = 10$

Across $198$ decisions, the setup model reserved a cutter $50$ times. Eight reservations covered a failure and $42$ were unused. It missed five failures. Both the combined spindle model (`setup_both`) and `setup_current` made $45$ reservations, covered nine failures and missed four, whereas adding vibration alone (`setup_vibration`) made $51$ reservations, covered eight and missed five (**Figure 4** in Section 7.4.1). The resulting scores were $92$ points for `setup`, $93$ for `setup_vibration`, and $76$ points for `setup_current` and `setup_both`. The $16$-point difference comprises six fewer unused blocks and one additional covered failure.

Tool 8 accounts for ten of those $16$ points. At cycle $111$ the setup estimate was $4.40\%$ and the spindle estimate was $10.83\%$. Only the latter crossed $9.09\%$. Failure followed at cycle $116$ (**Figure 3** in Section 7.3). For the combined model at main settings, the four missed failures occurred on Cutter `6` (review `26`, failure `30`, $p = 1.60\%$), Cutter `10` (review `11`, failure `15`, $p = 0.07\%$), Cutter `102` (review `81`, failure `85`, $p = 3.06\%$), and Cutter `103` (review `56`, failure `60`, $p = 1.41\%$). Removing Tool 8 and refitting all folds shrank the main advantage to one point.

At ten cycles the spindle model improved the Brier score yet incurred a higher penalty (**Figure 8** in Section 7.4.5). Forecast quality and the action taken at a threshold answer different questions. The two-cycle models tied at start `1` (`105` vs `105`), and higher miss penalties or shifted starting cycles altered rankings across schedules (**Figures 5–7** in Section 7.4). Specifically, across `H = 5, r = 20` starts `1–5`, `setup_both` scored `134, 135, 157, 137, 133` versus `140, 140, 122, 123, 119` for `setup`, and `always_reserve` beat selective policies in `19/85` scenarios (`185` vs `228` at $H=5, \text{start}=1, r=50$) without ever being the unique winner. There were only $13$ predictable events on one laboratory platform, so the results cannot establish savings or reliability across production lines.

**Table 6: Five-cycle results at $r = 10$ (first review after cycle 1, $198$ decisions)**

| Rule | Reserved | Covered | Unused | Missed | Penalty (pts) | Brier Score |
|---|---:|---:|---:|---:|---:|---:|
| Never reserve | 0 | 0 | 0 | 13 | 130 | $0.0657^*$ |
| Always reserve | 198 | 13 | 185 | 0 | 185 | $0.9343^*$ |
| Training rate (`training_prevalence`) | 0 | 0 | 0 | 13 | 130 | $0.0616$ |
| Historical lives (`historical_life`) | 60 | 5 | 55 | 8 | 135 | $0.0874$ |
| Age only (`age_only`) | 42 | 4 | 38 | 9 | 128 | $0.0603$ |
| Age + setup (`setup`) | 50 | 8 | 42 | 5 | 92 | $0.0677$ |
| Setup + vibration (`setup_vibration`) | 51 | 8 | 43 | 5 | 93 | $0.0683$ |
| Setup + current (`setup_current`) | 45 | 9 | 36 | 4 | 76 | $0.0652$ |
| **Add both signals (`setup_both`)** | **45** | **9** | **36** | **4** | **76** | **$0.0656$** |

*\*Note on Brier convention:* Constant `Never` ($0$) and `Always` ($1$) Brier values follow `Aven (1).pdf` (p. 10); [../results/tables/sensitivity_results.csv](../results/tables/sensitivity_results.csv) leaves Brier blank for deterministic action-only rules. `Setup + current` and `Setup + vibration` rows are added from the verified Phase 5 export so Table 6 matches Figure 4 (`Fig1_penalty_components`) identically.

### 9.2 Pilot structural checks reported in *Aven (1).pdf* (p. 13; M8 refitting checks not rerun here)

Separately from the frozen-prediction replay in Section 7.4, the team pilot (`Aven (1).pdf`, p. 13) reports refitting checks by M8: grouping cutters sharing workpieces into eight groups scored $115$ vs $86$ at main settings ($86$ vs $87$ at $C = 0.1$); omitting five carried-forward reviews and one event yielded $91$ vs $76$ across $193$ observed reviews; per-cutter counts showed the spindle model winning on `5` tools, tying on `5`, and losing on `3`; and leave-one-cutter-omitted refits yielded differences from $-28$ to $-1$ points (an influence check, not a confidence interval).

---

## 10. Conclusion *(M10 – Shreyashi)*

Spindle summaries changed a small number of consequential decisions in this milling replay. At a five-cycle interval and a ten-point miss penalty, they covered one additional failure while reducing unused reservations. The difference weakened when one influential cutter was removed. Other schedules produced a tie or favoured the model based on setup alone, and adding vibration on top of spindle current showed no consistent net advantage across the $85$ tested schedules.

The most useful next test is a second set of previously unseen cutter lives, evaluated using frozen inputs and a review schedule chosen by a planner. A shop study would also need actual tool-crib withdrawal times, reservation durations and shortage consequences. The first-cycle failure requires a separate startup policy. Until those checks are available, the results support a limited pilot comparison.

---

## 11. Linked References *(Aven (1).pdf, p. 14)*

`[1]` Piecuch, G. & Żabiński, T. (2025). *A new open dataset from a milling process – data for classification and estimation of tool life.* Scientific Data 12, 650.  
`[2]` Piecuch, G. & Żabiński, T. (2025). *A new open dataset from a milling process – data for classification and estimation of tool life.* Springer Nature Figshare, dataset v1, CC BY 4.0.  
`[3]` Li, C. R., Chen, X. L., Sarker, B. R. & Yi, H. Z. (2015). *Determining the optimal procurement policy and maximum allowable lifespan for machining tools with stochastically distributed toollife.* Journal of the Operational Research Society 66, 2050–2060.  
`[4]` Van der Auweraer, S. & Boute, R. (2019). *Forecasting spare part demand using service maintenance information.* International Journal of Production Economics, 138–149.  
`[5]` Rodrigues, L. R. & Yoneyama, T. (2020). *A spare parts inventory control model based on Prognostics and Health monitoring data under a fill rate constraint.* Computers & Industrial Engineering 148, 106724.  
`[6]` Schueller, A. & Saldaña, C. (2022). *Generalizability analysis of tool condition monitoring ensemble machine learning models.* Journal of Manufacturing Processes.  
`[7]` Paszkiewicz, A., Piecuch, G., Żabiński, T., Bolanowski, M., Salach, M. & Rączka, D. (2023). *Estimation of Tool Life in the Milling Process—Testing Regression Models.* Sensors 23, 9346.  
`[8]` Schreiber, M., Weisbrod, N., Ziegenbein, A. & Metternich, J. (2023). *Tool management optimisation through traceability and tool wear prediction in the aviation industry.* Production Engineering 17, 185–195.  
`[9]` Theodorou, E., Spiliotis, E. & Assimakopoulos, V. (2025). *Forecast accuracy and inventory performance: Insights on their relationship from the M5 competition data.* European Journal of Operational Research 322, 414–426.  
`[10]` Rozas, H., Xie, W., Gebraeel, N. & Robinson, S. (2026). *Data-driven joint optimization of maintenance and spare parts provisioning: A distributionally robust approach.* European Journal of Operational Research 328, 122–136.  
`[11]` Airao, J., Fattahi, S., Truong, T. T., Alinaghizadeh, A., Azarhoushang, B., Karras, P. & Aghababaei, R. (2026). *Data driven tool wear and remaining useful tool life estimation.* Wear 600, 206808.  
`[12]` Liu, Y., Zhao, X., He, S. & Wang, G. (2026). *A novel two-phase preventive maintenance and inventory policy considering random lead times for spare parts.* Omega 145, 103679.  
`[13]` Pedregosa, F. et al. (2011). *Scikit-learn: Machine Learning in Python.* Journal of Machine Learning Research 12, 2825–2830.  

---

## 12. Open Compilation & Reconciliation Checklist *(Before Journal Submission)*

1. **Pending M4 & M9 independent Section 7 checks:** Recompute `92` (`setup`) vs `76` (`setup_both`) at $r=10$ and `140` vs `134` at $r=20$ from [phase7/M7_review_log.csv](phase7/M7_review_log.csv) per [phase7/Reviewer_notes.md](phase7/Reviewer_notes.md). No team signatures have been recorded.
2. **Figure placement agreement (`M1`, `M9`, `M10`):** Confirm keeping Figures `2–8` in Section `7.2–7.4` versus moving Figures `4–8` (`Fig1`, `Fig6`, `Fig2`, `Fig3`, `Fig4`) back into Section `9` if journal formatting restricts Section 7 strictly to methods.
3. **Section 6 software version (`M6`, `M8`):** Reconcile `scikit-learn 1.9.1` (`Aven (1).pdf` Section 6.3) vs local M6 reconstruction metadata `1.10.0`.
4. **Constant-policy Brier score convention (`M8`, `M9`):** Confirm Table 6 `0.0657`/`0.9343` vs blank action-only CSV convention.
5. **Missing reference (`M1`, `M6`):** Add the full citation for `Huang et al. (2026)` (cited in Section 6.2) to Section 11 (`[14]`).
6. **External pilot figures (`M6`, `M8`, `M9`):** Export standalone vector PDF / 600 DPI PNG copies of **Figure 1** (M6 workflow, PDF p. 7) and **Figure 3** (Cutter 8 trajectory, PDF p. 13), and compile [main_draft.tex](main_draft.tex) in a full TeX environment.
