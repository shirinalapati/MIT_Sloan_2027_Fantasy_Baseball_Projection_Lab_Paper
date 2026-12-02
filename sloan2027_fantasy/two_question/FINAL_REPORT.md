# FINAL REPORT — two-question revision of Paper ID 18 (2026-11-25)

> **Historical note (2026-12-01):** instructions below to place the repository link in the submission form or to await organizer clarification are superseded. Current requirements are in the README section "Submission requirements (current)".

> **Superseded on 2026-11-30 by the final submission revision.** The manuscript is now `paper/FINAL_SUBMISSION_BLIND.docx` (the 2026-11-25 version is archived in `paper/archive_2026-11-25/`). Readiness, audits and open blockers are in the repository-level `final_review/` folder (start with `final_review/REMAINING_BLOCKERS.md`). This report is kept unchanged below as the historical record.

**Disposition: READY WITH DECLARED LIMITATIONS.** The research, manuscript, audits and app are complete and consistent. Before submitting, the author must open the DOCX in Microsoft Word, read the paper, decide how to handle anonymity and data rights, and decide whether to publish the branch. **Nothing was submitted, emailed, pushed or deployed.**

Deadline: Tuesday, 1 December 2026, 11:59 p.m. ET = **8:59 p.m. PT**. Form: https://forms.gle/nVY938fRkfgMJ2tb9 (Paper ID 18).

## 1. Repository state
- **Branch:** `research/sloan27-two-question-fantasy`, local only (not pushed). It was created from `main` at `6299e9f`, which is what `origin/main` has.
- **Commits:**
  - `91233dd`: snapshot and registered protocol, committed before any direct-target model was fit.
  - `d2fa9b9`: experiments.
  - `464f684`: figures.
  - `a45dece`: manuscript.
  - `453d1ba`: app data, claims ledger and review documents.
  - `110ba3b`: tests.
  - Later commits: app extension, the hybrid-statement correction and the complete eligibility matrix (see `git log`).
- **Preserved:**
  - The original Projection-Signal-Lab repository and its site at future-predictor-green.vercel.app were not modified, redeployed or pushed.
  - The research worktree (`04fddeb`) was used read-only.
  - The pre-change snapshot (checksums of all 195 tracked files, plus frozen app data) is in `00_inventories/`.

## 2. What was done for Question 2 (direct fantasy targets)
All four registered targets were completed, giving **201 new metric × target evaluations**: HR 49, SB 36, ERA 58, WHIP 58. They are counted separately from the original 208.

Main results:
- Outcome seasons 2021–2025, identical players.
- ΔRMSE is a percentage of the second-named model's RMSE.
- Intervals are 95% paired player-cluster bootstrap intervals.
- Holm adjustment covers the 12 primary comparisons.

| Target | Direct vs baseline (C vs A) | Bridge vs baseline (B vs A) | Direct vs bridge (C vs B) | In units (C vs A) |
|---|---|---|---|---|
| HR | −1.89% [−3.28, −0.54], Holm p 0.036, better in 5/5 seasons | −1.41% [−2.41, −0.41], p 0.036 | −0.48% [−1.16, +0.18], p 0.50 | RMSE 7.89 → 7.74 HR |
| SB | −0.56% [−0.97, −0.15], p 0.036, better in 3/5 seasons | −0.42% [−0.64, −0.19], p 0.012 | −0.14% [−0.46, +0.19], p 0.58 | RMSE 6.24 → 6.21 SB (0.035 steals) |
| ERA | −4.61% [−6.08, −3.10], p 0.012, better in 5/5 seasons | −4.13% [−5.68, −2.70], p 0.012 | −0.51% [−1.41, +0.48], p 0.58 | RMSE 1.298 → 1.238 ER/9 |
| WHIP | −5.41% [−7.04, −3.76], p 0.012, better in 5/5 seasons | −3.05% [−4.33, −1.82], p 0.012 | **−2.44% [−3.50, −1.25], p 0.012** | RMSE 0.214 → 0.202 |

**Nulls and negatives** (full list in `results/negative_findings.md`):
- **Steals:** the SB gain is statistically detectable but practically negligible, and nothing was admitted for steals before the 2023 window.
- **Direct vs bridge:** the direct model ties the bridge for HR, SB and ERA.
- **Broad models:** a tuned elastic net on all candidates beats direct selection for ERA (−1.70%) and WHIP (−1.42%).
- **Hybrid:** it adds almost nothing. It is better than direct admission only for SB, by a negligible -0.11%; it is worse for HR (+0.49%) and indistinguishable for ERA and WHIP.
- **2026 (retrospective):** every primary interval includes zero:
  - HR −0.22% [−3.13, +2.72]
  - SB −0.19% [−1.34, +1.05]
  - ERA −2.16% [−5.45, +1.40]
  - WHIP −0.25% [−3.41, +3.26]
- **Hitter selection:** better hitter forecasts did not pick better hitters (−2.4 summed z-units; 2 of 5 seasons better).
- **HR history-derivative metrics** account for about −0.5% of the HR gain. A strictly process-only HR model (post hoc) still gives −1.29% [−2.50, −0.14].
- **Pitcher attrition:** about 25% of pool pitchers fall out of the ERA/WHIP accuracy cohort each season. Those pitchers had worse baseline forecasts.

**Decision exercise (illustrative; no ADP or positions):**
- Ranking pitchers with the direct ERA and WHIP forecasts gave +29.0 [+18.8, +39.1] summed z-units, better in 5 of 5 seasons.
- That is about 122 more earned runs saved per season across the top 100 picks. Part of this comes from volume: those pitchers also threw more innings.

**Question 1 preserved:**
- The six-target study is unchanged. That covers the 208 evaluations, the nested 2021–2025 results, the 2026 check and the accepted abstract, which is kept verbatim in Appendix A and in `paper/accepted_original_abstract_verbatim.md`.
- Its numbers are pulled from the same verified getters as before.

## 3. Weaknesses repaired and remaining
**Repaired:**
- **Baseline inputs presented as discoveries:** aliases and baseline members are excluded, history-derivative metrics are flagged, and Q1 target-history admissions are tabulated in `audits/baseline_member_feature_audit.csv`.
- **Cohorts conditioned on future playing time:** counting targets keep genuine zeros.
- **Bridge cross-fitting:** the bridge is selection-honest, and the old construction is kept only as a sensitivity check.
- **2026 rows:** they carry no p-values in either the paper or the app.
- **Weak baseline:** replaced by a Marcel-style baseline. A simple two-year baseline would have inflated count gains.
- **Innings notation:** innings are taken from outs, so `.1/.2` is never read as a decimal.
- **Equation 5 clipping and tiny table type:** fixed.

**Remaining (declared in the paper):**
- All evidence is retrospective, and there is no prospective 2027 test.
- Only four of the ten 5×5 categories were studied.
- Playing time is not modelled separately.
- The ERA/WHIP cohort is conditional on pitching.
- There are no external projections, ADP or roster positions.
- Labels and screens are human-specified.
- Stuff+ is the study's own model.
- xFIP, SIERA and max exit velocity could not be evaluated because their columns are empty.
- Data-rights questions remain open (see `data/source_permissions_inventory.md`).

## 4. Where things are
| Item | Path |
|---|---|
| Blind manuscript (submit this) | `paper/sloan_2027_two_question_blind.docx` (official template; 11 figures, 20 tables, 7 equations, 93 references) |
| Proof | `paper/sloan_2027_two_question_proof.pdf`: 44 pages; main text pp. 1–32; Appendices A–G pp. 33–39 (supplementary detail lives here); references pp. 40–44 |
| Named copy (local, git-ignored) | `paper/sloan_2027_two_question_named.docx` |
| Accepted abstract (verbatim) | `paper/accepted_original_abstract_verbatim.md` |
| Reviewer summary | `paper/reviewer_executive_summary.md` |
| Organizer questions (**unsent**) | `paper/organizer_questions_unsent.md` |
| Protocol, hypotheses, amendments | `protocol/` |
| Results | `results/` (comparisons, per-season, units, 2026, attrition, decision, cases, post hoc, negative findings) |
| Audits | `audits/`: leakage and cutoff checks (all pass), baseline-member audit, fresh-process reproduction (exact match), claims ledger (779 rows; 135 Q2 values re-derived, 0 mismatches), per-page proof QA, referee report, feedback crosswalk, app test log |
| Literature and practice audit | `literature/` (41 claims, 47 verified sources; Reddit inaccessible to the tools, so community rows are dated FanGraphs/RotoGraphs comments) |
| Reproduction | `REPRODUCING_two_question.md`; Python tests `sloan2027_fantasy/tests/` (16 pass) |

## 5. App
The existing Fantasy Projection Lab was extended, not replaced, and all seven original tabs are kept. Full log: `audits/app_test_log.md`.

**What changed:**
- **New "Fantasy Targets" tab** (`#/targets`). It gives a plain-English answer, a chart of the 12 primary comparisons, and a card for each category in native units. 2026 appears separately with no p-value, history-derivative metrics are flagged, and every card shows its evidence tier and the source file with its SHA-256.
- **Home:** two-question entrance and a 30-second summary.
- **Explorer:** a fantasy-category group showing each metric × category pair's own verdicts, or the eligibility reason when a pair was not evaluated.
- **Fantasy Linkage:** banner explaining it is a separate analysis; no p-values on 2026 rows.
- **Casebook:** the 20 declared Q2 cases.
- **Models:** takeaways panel.
- **Methods & Sources:** protocol, tiers, permissions, checksums and experiment history.

The data come only from `app/public/data/direct_targets.json`, which `tq10_export_app.py` generates.

**Tests:**
- `npm run validate-data`: OK, 10 files.
- `typecheck`: clean.
- `npm test`: 117 of 117 pass.
- `npm run build`: passes.
- `npx playwright test`: 17 of 17 pass, including axe in light and dark, no horizontal scroll at 360 and 390 px, and screenshots. Playwright reused the running dev server.

**Screenshots:** `app/screenshots/targets-*.png`.

**Deployment:** the app is not deployed. A checklist is in `audits/app_test_log.md`.

## 6. Reviewer-style verdict and priority actions
Scores (1–5): novelty 3, rigor 3.5, reproducibility 4, application 3 (`audits/referee_report.md`).

Before the deadline:
1. **Open the blind DOCX in Microsoft Word.** Check the equations, tables and page breaks. Word was not available here.
2. **Read the paper end to end.**
3. **Anonymity.** Put the repository link only in the form. Optionally send the organizer questions.
4. **Data rights.** Decide on raw data, the named player cases and Sports Reference permission.
5. **Publish the branch.** With your go-ahead, push `research/sloan27-two-question-fantasy` (and merge it to `main`) so that the repository link in the form shows this work.
6. **Optional:** approve a Vercel deployment of the app.
