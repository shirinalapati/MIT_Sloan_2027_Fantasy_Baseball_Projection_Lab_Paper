# Final manuscript changelog (2026-11-30)

Written for: the author and reviewers comparing the final submission with the 2026-11-25 version.

| | 2026-11-25 version (archived) | Final version |
|---|---|---|
| File | `archive_2026-11-25/sloan_2027_two_question_blind_2026-11-25.docx` + proof | `FINAL_SUBMISSION_BLIND.docx` + `FINAL_SUBMISSION_BLIND.pdf` |
| Pages (LibreOffice proof) | 44: main text 1–32, appendices 33–39, references 40–44 | **48: main text 1–26, appendices 27–43, references 44–48** |
| Figures / tables / equations / references | 11 / 20 / 7 / 93 | **13 / 20 / 7 / 93** (no reference added or removed) |
| Main-text tables | some at 7–8 pt | **all 9 pt** (appendix reference tables are 7.5–8 pt) |
| Numbers logged to the claims ledger | 779 | **809** (ledger 839 rows; 148 Q2 values re-derived, 0 mismatches) |

The science is unchanged: no model was refit and no result file was regenerated. Every number is still read from the same committed result files, and the result files' SHA-256 hashes are unchanged (`final_review/00_BASELINE_INVENTORY.md`). The changes are presentation and structure, plus corrections from an independent numeric check.

## 1. Structure: one argument per question, detail moved to appendices
| Final section | Contents | Moved from / to |
|---|---|---|
| Title block | Accepted title **unchanged**; new subtitle "With a pre-specified extension to home runs, stolen bases, ERA and WHIP" | new |
| Abstract | Rewritten (328 words). It covers both questions and the methods, gives two findings in native units (HR RMSE 7.89 → 7.74; SB gain only 0.035 steals), and reports the negative findings (ties with the bridge, a tuned elastic net better for ERA/WHIP, 2026 inconclusive, hitter picks not better). It also says "four of the ten standard 5×5 categories", "registered before any model was fit but scored on seasons the study had already examined", and "No 2027 forecasts are made". | rewritten |
| 1 Introduction | Adds a paragraph saying the method is not a new algorithm, plus **Box 1: what we tested / what we found / what we cannot conclude** | Box 1 new |
| 2 Prior work | Projection systems, beliefs, prior research, community views | Formats and scoring weights → **Appendix I.1** |
| 3 Question 1 design | Six targets (Table 1, Box 2), data, baseline and incremental test (Eqs 1–3, Figure 2), labels (Table 2), nested validation (Eq 4) | Merges old Sections 3, 5 and 6 (Q1 parts). "Six targets in brief" → **Appendix B.3**; "unstable" table → **Appendix B.2**; data-rights paragraph → **Appendix C** |
| 4 Question 1 results | New opening: sprint speed's two jobs and the two accepted-abstract claims that did not survive. Then headline contrasts (Table 3), nested results (Table 4, Figure 4) and broad models | "Reproduces" → **Appendix G.1**; K-BB% → **G.2**; gate ablations → **G.3**; Q1 season-by-season figure → **Appendix G (Figure 11)** |
| 5 Question 2 design | Why HR/SB/ERA/WHIP (Table 5), cohorts and attrition (Table 6), the A/B/C/D/broad models (Table 7, Eq 5) | Worked Projection/Diagnostic/Exclude example → **Appendix F** |
| 6 Question 2 results | 6.1 primary results (Table 8, **new Figure 5**, native units, a near-threshold note); 6.2 reality checks (tuned broad models, hybrid, 2026, baseline strength, re-expressed history; Table 9); 6.3 admitted metrics (Table 10); 6.4 **four ordinary forecasts (new Figure 6)**; 6.5 illustrative selection exercise (Table 11, Eqs 6–7) | Forest of all 12 comparisons → **Appendix F (Figure 8)**; per-season → **Figure 9**; decision per season → **Figure 10**; sensitivity analyses → **Appendix F**; extremes and the all-cases table/figure → **Appendix H** |
| 7 Discussion | 7.1 answers; **7.2 why neither "more metrics" nor "fewer metrics" wins (new)**; 7.3 conventional wisdom (summary); **7.4 what a small accuracy gain does and does not mean (new)**; 7.5 conditionality; 7.6 front office; 7.7 public data compress the game; 7.8 alternative explanations | Audit table → **Appendix I.2 (Table 20)**; earlier-linkage section → **Appendix D** |
| 8 Limitations and reproducibility | Unchanged list; bWAR vs fWAR made explicit | — |
| 9 Conclusion | **New separate conclusion**, not a repeat of the results | new |
| Appendices | A accepted abstract verbatim (unchanged) + claim-status table; B gates, reason codes, "unstable", six targets in brief; C reproducibility and data rights; D earlier exploratory linkage; E ablations and families; F Q2 protocol details, eligibility, all comparisons, sensitivity analyses, three appendix figures; G Q1 supplements; **H all declared Q2 cases (new)**; **I fantasy formats and the conventional-wisdom audit (new)** | — |

## 2. New main figures (`make_final_figures.py`; data in `figures/data/`)
- **Figure 5, Question 2 at a glance.**
  - **What it shows:** for each category, the bridge, direct admission and a tuned elastic net, each compared with the category-history baseline, plus the 2026 estimate (hollow).
  - **Axis:** one shared percent axis, so the stolen-base gain is not enlarged. Native-unit RMSEs and their differences are in the row labels.
  - **Source:** `results/nested_target_model_comparisons.csv`, `results/retrospective_2026.csv`.
- **Figure 6, four ordinary forecasts.**
  - **What it shows:** the declared median-absolute-shift case per category (Heim HR, Bogaerts SB, Watson ERA, Sandlin WHIP), with history-only, with-metrics and actual values on a native axis that is at least two baseline RMSEs wide.
  - **Mix of outcomes:** two cases helped and two hurt.
  - **Arithmetic check:** the figure script asserts that the error changes re-compute from the case file.

## 3. Corrections from the independent numeric check (`final_review/independent_check/`)
| Issue | Before | After |
|---|---|---|
| Wording of the pitcher selection result | "the direct-model picks allowed about 122 fewer earned runs than the reference rate" | "measuring each pitcher's runs saved against the pool's reference ERA, the direct-model picks saved about 122 more earned runs per season than the baseline's picks". 121.6 is a difference between policies; against the reference rate the direct picks saved 422 and the baseline picks 301. |
| Double rounding of Question 1 values | e.g. abstract "−4.8% [−6.2, −3.3]" (true −4.748); baserunning bound "−4.0" (true −4.051); pitcher-WAR bound "−2.4" (true −2.346) | Question 1 values are printed at the stored 2 decimals: "−4.75% [−6.16, −3.30]", "−5.79% [−7.54, −4.05]", "−1.70% [−2.35, −1.02]" |
| Monte Carlo error near p = 0.05 (post hoc) | not reported | Section 6.1 has one sentence and Appendix F the detail. The three primary verdicts with Holm p = 0.036 (HR direct and bridge, SB direct) hold at 20,000 draws (0.032–0.035) but cross 0.05 for 1 of 20 seeds at 2,000 draws. |
| 2020 innings scaling of the ERA/WHIP weights (post hoc) | not stated | Appendix F: 2021 weights use 2020 IP × 162/60. Unscaled, the gains are ERA −4.47% and WHIP −5.28%, against the reported −4.61% and −5.41%. |
| Bootstrap draw counts | not stated | The Table 3 note and Table 14 caption say that the Q1 outer 2021–25 single-metric intervals and the gate ablations use 1,000 draws; all other intervals use 2,000. |

On the final build, the check reports:
- 197 matches and 0 mismatches;
- 6 notes, all documentation points that are addressed above;
- 2 items that cannot be re-derived, because the original Question 1 row-level predictions were never saved.

## 3b. Registered follow-up added (2026-11-30, evening)
A short extension (`two_question/extension/`) was registered, and its protocol committed, before any new model was fit. It tested two ideas on the same retrospective seasons:
- **Playing time × rate.** Forecasting playing time and the per-plate-appearance rate separately for HR and SB.
- **Forecast averaging.** Equal-weight averages of direct admission with the tuned elastic net, for all four categories.

**Decision gate.** The pre-specified gate (Holm p < 0.05, ΔRMSE ≤ −1%, better in ≥ 4 of 5 seasons, 2026 not worse than +1%) was formally met by one comparison, ERA average vs direct admission: −1.23% [−1.65, −0.79]. The same average was less accurate than the elastic net alone (+0.48% [+0.03, +0.93]), so it adds nothing beyond the paper's existing finding that the elastic net beats selection for ERA.

**Other results.** Splitting playing time and rate made HR (+1.07% [−0.13, +2.31]) and SB (+0.35% [−1.10, +2.29]) forecasts worse.

**What changed in the paper.**
- Established results are unchanged.
- Section 7.2 gained one clause pointing to the follow-up.
- Appendix F gained one paragraph with the registered comparisons (7 logged numbers; the claims ledger now has 816 printed values).
- The page count is unchanged (48; main text pp. 1–26).

## 4. Smaller edits
- **Captions:** every figure caption now states the cohort, period, what is plotted, which direction favors which model, how the 95% interval is built, the source file and the evidence tier.
- **Box 1 and the abstract** separate statistical support from fantasy usefulness. The abstract says "No 2027 forecasts are made".
- **Section 7.4:** "54% of hitters" corrected to "54% of hitter-seasons".
- **Anonymity:** alt text added to all 13 figures. The official template's footer logo had a stray local screenshot path as its alt text, which was replaced with "42 Analytics logo". The metadata scan is clean (`final_review/anonymity_scan.csv`).

## 5. Negative findings: all preserved
1. **Hitter WAR:** selection did not improve it.
2. **Exit velocity → hitter WAR:** not supported under nested selection.
3. **Stuff+ → FIP:** small (in-house Stuff+).
4. **Fielding:** the gain is a third season of history only.
5. **Steals:** the gain is practically negligible (0.035 steals of RMSE), and nothing was admitted before 2023.
6. **Direct vs bridge:** the direct model ties the bridge for HR, SB and ERA.
7. **Tuned elastic net:** better than selection for ERA and WHIP, and for both Q1 WAR rates.
8. **Hybrid:** adds almost nothing, and is worse for HR.
9. **2026:** every primary interval includes 0.
10. **Selection exercise:** better hitter forecasts did not pick better hitters.
11. **History-derivative metrics:** part of the HR gain.
12. **ERA/WHIP cohort:** conditional on pitching, with about 25% attrition.

All twelve appear in the main text, Box 1 or the abstract, and none is confined to an appendix.

## 6. Where each major claim comes from
`audits/claims_to_evidence_paper.csv` lists every printed number with its section, source file, row query, estimator, period, population, unit, interval and evidence tier. `audits/claims_to_evidence.csv` adds the re-derivation status. `final_review/SCIENTIFIC_CLAIMS_AUDIT.md` summarizes the 12 audit areas.
