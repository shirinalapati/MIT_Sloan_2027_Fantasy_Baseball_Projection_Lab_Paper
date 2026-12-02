# Final report: submission package for Paper ID 18 (2026-11-30, 22:11 PST)

> **Historical note (2026-12-01):** instructions below to place the repository link in the submission form or to await organizer clarification are superseded. Current requirements are in the README section "Submission requirements (current)".

Written for: the author, deciding what to review, approve and release before the deadline (Tuesday 1 December 2026, 8:59 p.m. PT).

## Verdict
- **Author-review ready.** The manuscript, results, web app, data release and documentation are complete, consistent and tested.
- **Not yet compliance-cleared.** Four decisions are yours (section 6).
- **Update 2026-12-01:** with the author's go-ahead, `main` was pushed to GitHub and the app was deployed at https://app-fj9c.vercel.app. Nothing has been e-mailed or submitted.
- **Fallback.** The submission-ready state before tonight's work is tag `fallback/submission-ready-2026-11-30`, with copies in `local/fallback_2026-11-30/`.

## 1. What is new tonight
| Area | What changed | Evidence |
|---|---|---|
| **Data release** | The repository now publishes every dataset the author owns: all player-level forecasts for Question 1, Question 2 and the earlier linkage; the feature-admission results for every yearly window; the run-environment index and in-house Stuff+; and a Chadwick ID crosswalk (ODC-By). It also includes the Question 1 reanalysis code and outputs (`q1_reanalysis/`), which had never been public. Third-party values are removed: realized outcomes, playing-time weights and raw metric values. | `DATA.md`, `data/EXPORT_LOG.json`, `final_review/DATA_AVAILABILITY_AND_REPRODUCIBILITY_REPORT.md` |
| **Reproducibility** | `reproduce/q2_outcomes.py` rebuilds all 9,516 Question 2 outcomes from the official MLB Stats API (SHA-256 identical to the study's table). `reproduce/verify_q2.py` recomputes all 104 comparison rows and 24 2026 rows from the published forecasts (all match, ≤ 3.4e-14). In a fresh clone, the manuscript rebuilds with identical text and an identical ledger of every printed number. | same report; `REPRODUCING.md` §7 |
| **Registered follow-up experiment** | The protocol was frozen (commit `95a3bdb`) before any evaluation. It tested a playing-time × rate split for HR and SB, and fixed-weight model averages for all four categories, with calibration, ranking and decision metrics. | `sloan2027_fantasy/two_question/extension/` (protocol, ledger, report, results) |
| **Manuscript** | Established results are unchanged. One clause was added in Section 7.2, and one paragraph in Appendix F (p. 34) reporting the follow-up. Still 48 pages, main text pp. 1–26. | `paper/FINAL_MANUSCRIPT_CHANGELOG.md` §3b |
| **Web app** | Beginner-first pass. It adds a "What to look at for each category" guide built only from the study's data, removes plain-page file paths, hashes and codes (kept under "For researchers"), uses "I tested / did not test this statistic for this prediction" cards, explains typical prediction error before "RMSE", and gives plain definitions of wOBA, FIP, Stuff+, ERA and WHIP. A How It Works FAQ entry covers the follow-up. It states plainly that there are no 2027 projections or rankings. | `final_review/APP_TEST_LOG.md`, `final_review/ui/` |

## 2. Follow-up results (pre-specified; retrospective seasons; Holm across 8)
| Comparison | Change in forecast error, 2021–2025 [95% CI] | Seasons better | Gate |
|---|---|---|---|
| HR: playing time × rate vs direct admission | +1.07% [−0.13, +2.31] (worse) | 1/5 | fail |
| SB: playing time × rate vs direct admission | +0.35% [−1.10, +2.29] | 2/5 | fail |
| ERA: average(direct, elastic net) vs direct | −1.23% [−1.65, −0.79], Holm p 0.008 | 5/5 | formal pass |
| ERA: the same average vs elastic net alone | +0.48% [+0.03, +0.93] (worse) | 1/5 | fail |
| WHIP: average vs direct | −0.98% [−1.40, −0.54] | 4/5 | fail (misses −1.0%) |
| WHIP: average vs elastic net | +0.45% [−0.01, +0.88] | 3/5 | fail |
| HR, SB: average vs direct | −0.33% and −0.53%, Holm p > 0.05 | 4/5, 5/5 | fail |

**Decision gate.** The one formal pass restates the paper's existing finding: the tuned elastic net beats selection for ERA. Averaging only dilutes that. So no established result changes.

**Archived preseason projections.** Not compared: no verifiable, rights-cleared archive exists.

**Exploratory observations, not claims in the paper:**
- ERA forecasts from the admitted set are too spread out (calibration slope 0.79, against 1.02 for the elastic net).
- A three-model average trimmed steals error by about 0.1 SB.

## 3. Unchanged
- Both research questions, all 208 + 201 evaluations, every primary result, the accepted abstract (verbatim in Appendix A) and every negative finding.
- Paper numbers trace to source files: 816 printed values. The ledger has 846 rows, 148 Question 2 values are re-derived, and there are 0 mismatches. The independent check gives 197 matches and 0 mismatches.
- The app's data files are unchanged since the data release, so the paper and the site report the same verified numbers.

## 4. Claims that need care
- **Near the line.** Home runs (direct and bridge) and steals (direct) are near p = 0.05 (Holm 0.036). Steals also change by only 0.035 SB.
- **2026.** The 2026 check is retrospective and inconclusive.
- **ERA/WHIP cohort.** Results cover only pitchers who threw at least 20 innings the next season (about 25% attrition).
- **Elastic net.** The tuned elastic net beats selection for ERA, WHIP and both Question 1 WAR targets.
- **Selection exercise.** It is illustrative only (no ADP, positions or replacement level), and hitter picks were not better.
- **Stuff+** is the study's own model.
- **Coverage.** Four of ten categories were tested, and playing time is not modelled separately.

## 5. Checks run tonight (all on the final code)
| Check | Result |
|---|---|
| Python tests | 16/16; in a fresh clone without player data, 10 passed and 6 skipped by design |
| Claims ledger (`tq09`) | 148 re-derived, 0 mismatches |
| Independent numeric check | 197 match, 0 mismatch, 6 notes, 2 not reproducible (original Question 1 row-level files were never saved) |
| Question 2 from the public API, in a fresh clone | outcomes SHA-256 identical; 128 result rows all match |
| Manuscript rebuild, in a fresh clone | identical text (671 paragraphs and table rows) and identical 816-value ledger |
| Proof (LibreOffice) | 48 pages; no placeholders or error glyphs; blank-space scan clean except deliberate section ends; changed pages inspected by eye |
| App | validate-data OK (11 files), typecheck clean, Vitest 183/183, build OK, Playwright 24/24 (axe light and dark, keyboard, 360–1440 px) |
| Safety | no credentials or e-mails; no home-directory paths in code; largest file 7.4 MB (Git LFS not needed); blind DOCX metadata clean |

## 6. Your remaining steps (details in `REMAINING_BLOCKERS.md` and `FINAL_RELEASE_CHECKLIST.md`)
1. **Read the paper in Microsoft Word** (`paper/AUTHOR_READ_THROUGH_GUIDE.md`). Remove personal information on save.
2. **Data rights.** Decide whether the published forecasts are acceptable. The MLB "derivative works" wording, scripted access and the Sports Reference AI/ML clause are open questions. The blockers file has commands to remove the forecasts if you prefer the cautious route. Optionally send the organizer question.
3. **Licence.** The repository has no `LICENSE`, and "open source" needs one. The recommendation is MIT for code and CC BY 4.0 for your own data and docs, using the one-line command in the blockers file.
4. **Anonymity.** Put the repository link in the submission form only.
5. **Publish.** With your go-ahead, fast-forward `main` to `final/sloan27-submission` and push `main` only, never `backup-before-trailer-removal`. Then submit through the form.

Other notes:
- Not verified: Safari, Firefox and screen-reader passes, and a real first-time user.
- The GitHub "Contributors" box still needs the Support request in `GITHUB_CONTRIBUTOR_FIX.md`.

## 7. Changes after this report (2026-11-30, late evening, to 2026-12-01)
Every change is editorial or explanatory. No result, method or analysis changed, and nothing was pushed, deployed, e-mailed or submitted.

| Commit | Change |
|---|---|
| `c72ca85` | **Introduction:** one paragraph on why the fantasy extension was run. Section 7.6 is unchanged. |
| `c8c0585` | **Section 7.2:** a parsimony sentence (the selected models tied the elastic net with far fewer metrics). **Box 3:** what this means for fantasy managers. Both use only existing results. |
| `0eecbe8` | **New Section 5.1:** how rotisserie, head-to-head category and head-to-head points leagues score players; why HR, SB, ERA and WHIP; why four categories are not a complete projection or valuation system. It makes no popularity ranking. Two sources were verified on 2026-11-30 and added. Duplicated format text was trimmed from Sections 2 and 3.1 and Appendix I.1. |
| `582310b` | **Section 5.2, revised:** an explicit justification for HR, SB, ERA and WHIP (a focused test across power, speed, run prevention and baserunner prevention; two hitting and two pitching; counting and rate), naming the six categories outside the extension. Timing wording now matches the protocol record (registered before any direct-target model was fit; prior knowledge disclosed). The Introduction's "before any result existed" was corrected. The ledger is identical, and the proof is still 50 pages. |
| `0369eb2` | **Web app:** the "How fantasy baseball works" guide (`#/how-it-works/fantasy-baseball`, no navigation item), with three small examples on made-up numbers and an educational points calculator, plus a shared four-of-ten scope note on Home, Explore Metrics, Fantasy Results and How It Works. **Docs:** updated (this report, the changelog §3c, the read-through guide, REPRODUCING §7, the app test log and the claims audit). |

**Checks on the final state (2026-12-01):**
- Printed numbers: 828, identical to the build before these edits (10 section labels moved).
- Ledger: 148 of 148 re-derived. Independent check: 197 match, 0 mismatch. Pytest: 16/16.
- Fresh clone (re-run after `582310b`): identical text (693 paragraphs and table rows), a byte-identical ledger, and 10 passed / 6 skipped.
- Blind DOCX: metadata and text free of author identifiers.
- App: validate-data OK, typecheck clean, Vitest 209/209, build OK, Playwright 25/25.
- **Proof:** 50 pages (main text pp. 1–28; the Conclusion alone on p. 28).

**Fallbacks:**
- `fallback/pre-editorial-2026-11-30` is the state before `c72ca85`.
- `fallback/pre-formats-2026-11-30` is `c8c0585`, before the formats work. Copies are in `local/fallback_2026-11-30/pre-formats/`.
- `fallback/submission-ready-2026-11-30` is unchanged.
