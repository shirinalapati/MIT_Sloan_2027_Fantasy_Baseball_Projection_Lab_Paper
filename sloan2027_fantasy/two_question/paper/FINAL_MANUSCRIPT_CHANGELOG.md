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
| Title block | Accepted title **unchanged**; new subtitle, revised 2026-12-01 to "With a Pre-Specified Extension to Four Fantasy Baseball Categories: Home Runs, Stolen Bases, ERA, and WHIP" (originally "With a pre-specified extension to home runs, stolen bases, ERA and WHIP") | new |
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

## 3c. Editorial additions (2026-11-30, late evening, to 2026-12-01)
None of these change a result, a method or a printed number from an existing analysis.
- **Introduction** (`c72ca85`): one paragraph on why the fantasy extension was run: to test whether the admission framework generalizes beyond underlying performance measures, including where it offers little or no practical advantage. Section 7.6 is unchanged.
- **Section 7.2** (`c8c0585`): one sentence on what selection buys, which is parsimony. For wOBA, FIP, baserunning and fielding, the selected models tied the elastic net while adding on average 3.0, 10.6, 4.0 and 0.8 metrics, against 56, 62, 23 and 23 candidates given to the broad model. The values are read from the existing Question 1 results table that the builder loads as `D.t2` (columns "Mean features added" and "Kitchen-sink features").
- **Box 3** (`c8c0585`): "What this means for fantasy managers (historical evidence, not 2027 advice)", placed before Section 7, with one row each for ERA and WHIP, home runs, stolen bases and counting stats. Every number comes from the existing Question 2 results.
- **Section 5.1** (`0eecbe8`, new): "How fantasy leagues score players".
  - It defines rotisserie, head-to-head categories and head-to-head points.
  - It explains why HR, SB, ERA and WHIP were chosen (four of the ten 5×5 categories, covering counted and ratio outcomes for hitters and pitchers) and why four categories are not a complete projection or valuation system.
  - It makes no popularity ranking. It reports Yahoo's 2026 default and ESPN's own "most commonly used" wording, and states that neither source counts leagues.
  - Two sources were verified on 2026-11-30 and added: ESPN Fan Support "Scoring formats" and Yahoo Help "Head-to-Head scoring in Yahoo Fantasy". Yahoo's default-settings page (fa:S01) was re-checked the same day and is unchanged.
  - To avoid repetition, the Section 2 lead, Section 3.1 and Appendix I.1 now point to Section 5.1. The Section 2 lead also now says the four targets "are among the standard 5×5 categories" instead of "appear in every category format", because CBS's Roto-Plus set has no HR or SB.
  - The former Sections 5.1–5.3 are now 5.2–5.4.
- **Section 5.2, revised** (`582310b`): an explicit justification for choosing HR, SB, ERA and WHIP.
  - The aim is a focused test of whether the admission framework generalizes to representative fantasy outcomes, not a complete ten-category system.
  - Each category connects to an original study: hitting power (HR) to wOBA, speed and baserunning (SB) to baserunning, pitching run prevention (ERA) to FIP, and baserunner prevention (WHIP) as a distinct pitching outcome.
  - Together they cover two hitting and two pitching outcomes, and both counting and rate statistics.
  - R, RBI, AVG, W, SV and K are named as outside the direct extension, and the four are not claimed to be statistically representative of all ten.
  - Timing claims now match the protocol's registration record: registered 2026-11-25 (`91233dd`) before any direct-target model was fit (first results `d2fa9b9`), with the exploratory linkage and the ERA check disclosed as already seen. This replaces "before any result existed" (Introduction) and "not because their effects were known to be positive" (5.2). The abstract and Box 1 now say "before any of its models was fit".
  - The overlapping sentences in 5.1 were trimmed. The ledger is identical (all 828 rows), and the proof is still 50 pages with the same page breaks.
- **Checks after these edits:**
  - All 828 printed values are identical to the previous build (only 10 section labels moved).
  - The ledger re-derives 148 of 148 Question 2 values, and pytest passes 16/16.
  - The blind DOCX has 95 references, and its metadata and text are clean of author identifiers.
- **Pages:** 50 in the LibreOffice proof (main text pp. 1–28, appendices pp. 29–45, references pp. 46–50). The Conclusion sits alone on p. 28. No new blank-space gaps: every sparse page after p. 15 is the same page as before, one page later.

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

## 3d. Plain-language abstract and Question 2 terminology (2026-12-01)
- **Abstract** replaced with the author's plain-language text (`aa8f536`). Its numbers were checked against the results; the ledger re-derives 143 of 143.
- **Terminology (main text, tables, captions and figure legends):** "two-stage bridge" is now "two-step forecast", "direct admission" is now "direct forecast" (selected statistics added), and "category-history baseline" is now "past-performance baseline". The model codes A–D and the formal definitions are unchanged.
- **New explanations:** the Introduction's Question 2 now describes the three approaches in plain words. Section 5.4 opens with what each approach receives, how to read a comparison's sign, and that no approach sees anything from the season it predicts.
- **Unchanged:** results, numbers, formulas and conclusions. Figures 5, 9 and 10 were regenerated from unchanged data, with relabelled legends only. Pytest 16/16. The proof is now 52 pages.
- **Section 5.4 rewritten** in the author's plain-language text (`48847f2`). The plausibility-screen example was corrected to "speed statistics for home runs" (`313d33f`).
- **Table 10 (statistics selected for each fantasy category).**
  - Clearer headings and caption. Statistics selected in the final, full-history window are shown in bold.
  - A note under the table explains:
    - that the numbers in parentheses are selection frequencies out of six windows;
    - why the "selected at least once" list differs from the final Projection count (for home runs, 9 versus 5);
    - what Projection, Diagnostic and Exclude mean, checked against `engine.py` (Diagnostic and Exclude differ by whether the statistic is a process metric);
    - what the † history-derived flag means, and that K-BB% shares walks with WHIP but was not flagged under the registered protocol.
  - **Verified against the results:** the counts (49, 36, 58 and 58 evaluated; 9, 1, 15 and 14 selected at least once), the window counts, and the verdict totals. The final Projection set equals the 2026 selected set for all four categories.
  - No numbers changed. The ledger re-derives 143 of 143, and pytest passes 16/16.
