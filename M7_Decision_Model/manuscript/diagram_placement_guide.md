# Manuscript Diagram & Figure Placement Guide (All Decision & Empirical Diagrams in Section 7)

**Paper:** *When Do Spindle Signals Improve Spare Cutter Planning in CNC Milling?* (Aven Journal by Kartexa)  
**Section Updated:** **Section 7 – Methodology II** (Debjyoty Dasgupta, `M7`)  
**Source References:** [Aven (1).pdf](C:/Users/DEBJYOTY%20DASGUPTA/.gemini/antigravity/brain/1d21f193-96bc-458c-8a72-e3cebd29b621/.user_uploaded/media_1798098172676_0edfe7f5.pdf), [phase7/section7.tex](phase7/section7.tex), [phase7/Reviewer_notes.md](phase7/Reviewer_notes.md), [../phase5_validation_report_revised.md](../phase5_validation_report_revised.md), and [../phase6_validation_report.md](../phase6_validation_report.md).

---

## 1. Layout Decision: Placing All M7 Diagrams Inside Section 7 – Methodology II

Per your instruction, **all generated M7 decision and sensitivity diagrams (`Revised Fig. 5` + `Phase 6 Figs. 1, 2, 3, 4, 6`) and the Cutter 8 threshold-crossing trajectory plot (`Aven (1).pdf`, p. 13)** are now placed **directly inside Section 7 – Methodology II** across Subsections `7.2`, `7.3`, and `7.4`:

- **Section 7.1–7.3** preserve the exact verified text, penalty table, threshold derivation, and worked boundary examples from [phase7/section7.tex](phase7/section7.tex) (which remains untouched as the standalone Phase 7 artifact).
- **Section 7.2** inserts **Revised Fig. 5** (*Reservation threshold and expected loss*).
- **Section 7.3** inserts the **Cutter 8 Risk Trajectory** plot right beside the worked Cutter `8` cycle `111` boundary example (`10.83%` vs the `9.09%` threshold).
- **Section 7.4** (*Decision-policy behaviour across horizons, ratios, and review schedules*) hosts the remaining **five Phase 6 diagrams (`Fig1`, `Fig6`, `Fig2`, `Fig3`, `Fig4`)**, linking the threshold rule to its empirical behavior across all `85` scenarios.
- **Section 6.4 (Methodology I, M6)** keeps only the **M6 Pipeline Flowchart** (`Aven (1).pdf`, p. 7), because it depicts Section 6's preprocessing and logistic regression pipeline ending at *"Spare cutter reservation — Section 7"*.
- **Section 9 (Results and Discussion, M9)** cross-references Figures `3–8` defined in Section 7 rather than duplicating them.

> **Editorial note for `M1`, `M9`, and `M10`:** Because Section 7 sits *before* Section 8 (Experimental Setup) and Section 9 (Results and Discussion), placing Figures `4–8` (`Fig1`, `Fig6`, `Fig2`, `Fig3`, `Fig4`) in Section `7.4` places empirical replay results inside Methodology II. Section `7.4` states the `85`-scenario protocol conditions concisely so the figures are self-contained, and Section `9` cross-references them cleanly. If `M1`/`M10` later enforce a strict Methods-vs-Results split for journal formatting, move Subsection `7.4` figures into Section `9` using this same table.

---

## 2. Sequential Diagram Placement Table (Entire Manuscript)

| Paper Figure # | Source Asset / Phase ID | Placed In | Exact Insertion Spot | File Path (relative to `M7_Decision_Model/manuscript/`) | Status |
|---|---|---|---|---|---|
| **Figure 1** | M6 Pipeline Flowchart (`Aven (1).pdf`, p. 7) | **Section 6.4** | End of Section 6.4 (*Benchmarks and use of the forecast*) | *Embedded inside `Aven (1).pdf` p. 7 only* | Request standalone `.pdf`/`.png` from **M6 (Koustav)** |
| **Figure 2** | **Revised Fig. 5** (`Fig5_threshold_rule`, Phase 7 spacing fix) | **Section 7.2** | Right after $1-p \le rp \iff p \ge 1/(1+r)$ and the $1/11$ (`9.09%`) $\to$ $1/21$ (`4.76%`) text | [phase7/Figure5/Fig5_threshold_rule.pdf](phase7/Figure5/Fig5_threshold_rule.pdf)<br>[phase7/Figure5/Fig5_threshold_rule.png](phase7/Figure5/Fig5_threshold_rule.png) | Ready (`M7`); use Phase 7 file, not `results/figures/phase6/Fig5*` |
| **Figure 3** | Cutter 8 Trajectory (`Aven (1).pdf`, p. 13) | **Section 7.3** | Directly after the **Cutter 8** (`cycle 111`, `10.83%` vs `4.40%`, failure `116`) worked example | *Embedded inside `Aven (1).pdf` p. 13 only* | Request standalone `.pdf`/`.png` from **M8 / M9** |
| **Figure 4** | **Phase 6 Fig. 1** (`Fig1_penalty_components`) | **Section 7.4.1** | After explaining total penalty breakdown on the main `H=5, r=10, start 1` schedule (`92`, `93`, `76`, `76`) | [../results/figures/phase6/Fig1_penalty_components.pdf](../results/figures/phase6/Fig1_penalty_components.pdf)<br>[../results/figures/phase6/Fig1_penalty_components.png](../results/figures/phase6/Fig1_penalty_components.png) | Ready (`M7` asset; **M9** sign-off pending) |
| **Figure 5** | **Phase 6 Fig. 6** (`Fig6_reservation_tradeoff`) | **Section 7.4.2** | After explaining $r \in \{2,5,10,20,50\}$ threshold sensitivity (`36 -> 54` unused at $r=10\to 20$, `4` misses flat; `r=50` always-reserve) | [../results/figures/phase6/Fig6_reservation_tradeoff.pdf](../results/figures/phase6/Fig6_reservation_tradeoff.pdf)<br>[../results/figures/phase6/Fig6_reservation_tradeoff.png](../results/figures/phase6/Fig6_reservation_tradeoff.png) | Ready (`M7` asset; **M9** sign-off pending) |
| **Figure 6** | **Phase 6 Fig. 2** (`Fig2_signal_comparisons`) | **Section 7.4.3** | After the `85`-scenario pairwise win/tie/loss counts (`66/5/14`, `15/53/17`, `64/4/17`, `14/57/14`) | [../results/figures/phase6/Fig2_signal_comparisons.pdf](../results/figures/phase6/Fig2_signal_comparisons.pdf)<br>[../results/figures/phase6/Fig2_signal_comparisons.png](../results/figures/phase6/Fig2_signal_comparisons.png) | Ready (`M7` asset; **M9** sign-off pending) |
| **Figure 7** | **Phase 6 Fig. 3** (`Fig3_timing_sensitivity`) | **Section 7.4.4** | After the multi-horizon & starting-cycle timing breakdown (`H=2` tie vs `−20`; `H=5, r=10` `5/5` wins; `H=5, r=20` `−6, −5, +35, +14, +14`) | [../results/figures/phase6/Fig3_timing_sensitivity.pdf](../results/figures/phase6/Fig3_timing_sensitivity.pdf)<br>[../results/figures/phase6/Fig3_timing_sensitivity.png](../results/figures/phase6/Fig3_timing_sensitivity.png) | Ready (`M7` asset; **M9** sign-off pending) |
| **Figure 8** | **Phase 6 Fig. 4** (`Fig4_error_and_penalty`) | **Section 7.4.5** | After explaining the `H=10, r=10` Brier-vs-penalty reversal (starts `1–6` `+7..+9` vs starts `7–10` `−2..−11`; Cutter `102` cycle `81`) | [../results/figures/phase6/Fig4_error_and_penalty.pdf](../results/figures/phase6/Fig4_error_and_penalty.pdf)<br>[../results/figures/phase6/Fig4_error_and_penalty.png](../results/figures/phase6/Fig4_error_and_penalty.png) | Ready (`M7` asset; **M9** sign-off pending) |

---

## 3. Section 7 Placement Details & Captions

1. **Section 7.2 — Paper Figure 2 (`phase7/Figure5/Fig5_threshold_rule.pdf`):**
   - *Visual content:* Panel A plots $p_{\text{threshold}} = 1/(1+r)$ across $r \in \{2,5,10,20,50\}$ on a log $x$-axis (`33.33%` to `1.96%`). Panel B plots `Reserve` ($1-p$) vs `Leave` ($10p$) crossing at `9.09%`.
   - *Caption:* Reservation threshold and expected loss. Panel A shows the threshold $1/(1+r)$ on a logarithmic horizontal axis. Panel B compares the expected simulated costs of reserving and leaving a spare at $r = 10$. Ties favour reservation.
2. **Section 7.3 — Paper Figure 3 (`Aven (1).pdf`, p. 13):**
   - *Visual content:* Held-out five-cycle failure probability on Cutter `8` (`Age + setup` vs `With spindle`) crossing the dashed `Stage at 9.09%` cutoff at cycle `111` (`10.83%` vs `4.40%`), shaded across cycles `112–116` ending at inclusive failure `116`.
   - *Caption:* Held-out five-cycle risk trajectory for Cutter 8 against the $r = 10$ staging threshold (`9.09%`), selected post-hoc to illustrate the cycle `111` boundary decision before failure at inclusive cycle `116`.
3. **Section 7.4.1 — Paper Figure 4 (`../results/figures/phase6/Fig1_penalty_components.pdf`):**
   - *Visual content:* Stacked bar decomposition of unused reservation points (`1` pt) and missed failure points (`10` pts) over `198` reviews (`Setup = 92`, `Setup + vibration = 93`, `Setup + current = 76`, `Setup + both signals = 76`).
   - *Caption:* Five-cycle penalty components for first review after cycle `1` at $r = 10$. Each bar sums unused reservations (`1` point each) and missed failures (`10` points each) across `198` decisions (`13` failures).
4. **Section 7.4.2 — Paper Figure 5 (`../results/figures/phase6/Fig6_reservation_tradeoff.pdf`):**
   - *Visual content:* Dual-panel plot across $r \in \{2, 5, 10, 20, 50\}$ for `H = 5`, start `1`, tracking `Unused reservations` (Panel A) and `Missed failures` (Panel B).
   - *Caption:* Unused reservations (Panel A) and missed failures (Panel B) across shortage penalty ratios $r \in \{2, 5, 10, 20, 50\}$ for five-cycle blocks starting after cycle `1`. Moving from $r = 10$ to $r = 20$ raised unused reservations for the combined model from `36` to `54` while missed failures stayed at `4`.
5. **Section 7.4.3 — Paper Figure 6 (`../results/figures/phase6/Fig2_signal_comparisons.pdf`):**
   - *Visual content:* Stacked horizontal bars showing win/tie/loss counts across all `85` scenarios (`Current vs setup: 66/5/14`; `Vibration vs setup: 15/53/17`; `Both vs setup: 64/4/17`; `Both vs current: 14/57/14`).
   - *Caption:* Matched policy comparisons across `85` scenarios reusing `13` cutter histories. Adding vibration to current yielded `14` lower, `57` tied (`55` decision-identical; `2` with offsetting actions at `H=5`, start `1`, `r = 20` and `50`), and `14` higher simulated penalties.
6. **Section 7.4.4 — Paper Figure 7 (`../results/figures/phase6/Fig3_timing_sensitivity.pdf`):**
   - *Visual content:* `5 × 17` signed matrix of `setup_both − setup` simulated points across `r ∈ {2, 5, 10, 20, 50}`, horizons `2, 5, 10`, and starting cycles `1..H`.
   - *Caption:* Signed change in total simulated penalty (`combined minus setup` points) across horizons `2`, `5`, and `10` cycles, first review cycles `1..H`, and miss penalties $r \in \{2, 5, 10, 20, 50\}$. Negative values favour spindle signals within each column's schedule.
7. **Section 7.4.5 — Paper Figure 8 (`../results/figures/phase6/Fig4_error_and_penalty.pdf`):**
   - *Visual content:* Side-by-side bars across first review cycles `1..10` at `H = 10, r = 10` comparing `Change in Brier score` (negative at all `10` starts) against `Change in penalty (points)` (`+7, +6, +5, +7, +7, +9` at starts `1–6` vs `−2, −11, −2, −2` at starts `7–10`).
   - *Caption:* Change in Brier score (Panel A) versus change in total simulated penalty (Panel B) for `combined minus setup` at ten-cycle reviews ($r = 10$). Brier error fell at every start, yet penalty rose at starts `1–6` (at start `1`, one extra miss on Cutter `102` at cycle `81` costing `+10` outweighed `−3` unused blocks).

---

## 4. Files Explicitly Excluded from Manuscript Figures

- `results/figures/phase6/Fig5_threshold_rule.{pdf,png}` — superseded by Revised Fig. 5 in [phase7/Figure5/](phase7/Figure5/).
- `manuscript/phase7/regenerated/*` — verification build copy (`0` pixel diff vs Revised Fig. 5).
- `M7_Phase6_Figures.pdf` — multi-page reading bundle, not a standalone paper figure.
