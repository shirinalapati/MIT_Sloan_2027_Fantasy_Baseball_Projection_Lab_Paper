# Remaining blockers and readiness (2026-11-30)

Written for: the author, deciding what must happen before submission (due **Tuesday 1 December 2026, 8:59 p.m. Pacific**).

## Verdict
| Gate | Status |
|---|---|
| **Author-review ready** | **Yes.** The blind DOCX and the LibreOffice proof exist. The proof is now 50 pages: every page was inspected on 2026-11-30, and the pages changed since then were checked by eye and by text and blank-space scans. The claims reconcile with the canonical results (independent check re-run 2026-12-01: 197 match, 0 mismatch). The redesigned app builds and passes its tests (validate-data OK, typecheck clean, Vitest 209/209, Playwright 25/25, as of 2026-12-01). both questions and every negative finding are preserved; nothing is presented as a 2027 forecast. |
| **Submission-ready (pending author release)** | **No: NOT YET COMPLIANCE-CLEARED.** The data release (`7264f20`) now publishes every dataset the study created, and the Question 2 results rebuild exactly from a fresh clone. Still unresolved: whether this satisfies the data rule and the source terms (P0-1, P0-1c), blind review against the public repository (P0-2), publication of the final work (P0-3), and a licence (P0-4). Each needs a human decision (below). |

No **scientific** P0 issue remains open. The one wording error found by the independent check (the "122 runs" sentence) and the three double-rounded values were fixed in the final build.

## P0: data rights, eligibility, publication (needs your action)
| # | Blocker | Why it blocks | What you can do |
|---|---|---|---|
| P0-1 | **Data rights against the Sloan open-data rule** (updated 2026-11-30, after the data release) | Rule text: the repository must hold "the data used to conduct the research. This should include any publicly available data or private data used in the research." Authors are "responsible for obtaining permission from third parties". **Now published** (`DATA.md`): every dataset the study created, namely player-level forecasts from every model, feature-admission statistics for every window, the derived inputs and the Question 1 reanalysis outputs. A reviewer can rebuild the Question 2 outcomes from the official MLB Stats API with an exact checksum match and recompute every Question 2 result (`REPRODUCING.md` §7). **Still not redistributed:** the raw MLB Advanced Media tables (Stats API, Baseball Savant, Statcast), the Baseball-Reference WAR files and the panels built from them, because their terms restrict it (quotes in `DATA.md`). **It is not established that this satisfies the rule.** | (a) Ask: send `sloan2027_fantasy/two_question/paper/organizer_questions_unsent.md` (a draft; nothing has been sent). It predates the data release, so first add to its "What the repository contains" bullet: "player-level forecasts from every model, the feature-admission statistics, and a script that rebuilds the Question 2 outcomes from the MLB Stats API with an exact checksum match". (b) Submit with the current repository and the availability statement in `DATA.md`, accepting the risk. (c) Formal permission from MLBAM or Sports Reference is not realistic before the deadline. Also decide what published data to keep (P0-1 details, below). |
| P0-1b | **Named player data already public** | `app/public/data/casebook.json` (420 Question 1 player-seasons), the 20 declared Question 2 cases (`results/player_forecasts/direct_target_cases.csv`) and the app's player stories show names, public season totals and the study's forecasts. Earlier versions are already on GitHub `main`. | Decide whether they stay. The rules' privacy sentence concerns personal information, and these are public figures' public statistics; the open question is third-party data rights, not privacy. |
| P0-1c | **Source-terms questions raised by publishing data** (new; not legal advice) | (1) The MLB terms forbid distributing "derivative works" without written permission and do not say whether model forecasts count. (2) Sports Reference's terms forbid using its content for "supporting machine learning methods used to predict, classify, label, or score inputs into the models"; the study's models used Baseball-Reference WAR. (3) The original data pulls were scripted. MLB.com's terms forbid using "automated scripts to collect information" (§1(xi)), and Sports Reference asks for written permission before automated access. `reproduce/q2_outcomes.py` also downloads by script, from the MLB Stats API. | Accept these risks, ask the sources, or use a fallback in P0-1 details. The original study recorded the same questions in `q1_reanalysis/sloan2027/audits/data_rights_research.md`. |
| P0-2 | **Resolved 2026-12-01 by organizer guidance:** no GitHub link in the manuscript; email the new repository link to Nikhil Chaturvedi (outstanding manual action). Previously: **Blind review against an identifying repository** | "Final reviews will occur without knowledge of the names of the authors", but the required repository link names the GitHub account. The manuscript itself is clean (`final_review/anonymity_scan.csv`). The app's technical documentation page also links to both repositories. | Put the repository link **only** in the submission form, as the draft question proposes, or ask the organizers (draft question 2). An anonymized mirror would be a new public action and needs your go-ahead. Removing the two links from the app is one line in `app/src/lib/links.ts`. |
| P0-3 | **Resolved 2026-12-01:** the final work is on GitHub `main`, and the app is live at https://app-fj9c.vercel.app. Previously: **the final work is not public** | `final/sloan27-submission` carries the whole final revision, including the data release (`7264f20`), on top of `origin/main` (`6299e9f`); see `git log origin/main..final/sloan27-submission`. A reviewer who follows the repository link today sees the 2026-11-25 state: the old paper, the 8-tab app and no `data/` folder. | Follow `FINAL_RELEASE_CHECKLIST.md` step 3 (fast-forward `main` and push), then its fresh-clone check. This needs your explicit authorization. |
| P0-4 | **Resolved 2026-12-01:** MIT `LICENSE` added for code; CC BY 4.0 for the study's own data and text (DATA.md). Previously: **no open-source licence** | The repository has no `LICENSE` file. Without one, default copyright applies: anyone can view the code and data on GitHub, but nobody has permission to reuse them, so the repository is public but not open source. The rule asks for "the team's GitHub repository, or another open-source repository". | Run the one-line command in "P0-4 command" (below) before step 3 of the checklist. |

### P0-1 details: what published data to keep
- **Keep everything (current state).** This is the author's reading in `DATA.md`: the forecasts, statistics, scores and indices are the study's own research outputs, and no third-party values are republished in bulk.
- **Narrow fallback.** Remove only the run-environment index, which the original study's rights note (2026-11-11) classed as carrying "the same restrictions as their sources". Nothing in the repository reads it.
  `git rm data/derived_inputs/run_environment_index_mlb.csv`
- **Conservative fallback.** Remove all player-level forecasts and derived inputs.
  `git rm -r data/predictions data/derived_inputs`
  - This disables the exact Question 2 check, because `reproduce/q2_outcomes.py` and `reproduce/verify_q2.py` read `data/predictions/q2_direct_target_predictions.csv.gz`.
  - The manuscript rebuild and the tests still work.
  - `q1_reanalysis/sloan2027/results/players/forecast_changes.parquet` is also player-level. Removing it as well stops the manuscript rebuild (`REPRODUCING.md` §7, step 3), because the builder reads it.
- **After any removal:** run `python reproduce/make_data_dictionary.py`, update `DATA.md`, `README.md` and `data/README.md`, and commit. Claude can do this when you ask.

### P0-4 command: add a licence
Run this in the repository root on `final/sloan27-submission`, before publishing. Replace YOUR NAME first. The command was tested on 2026-11-30: it writes the 22-line MIT text with no placeholders left.
```bash
gh api licenses/mit --jq .body | sed -e 's/\[year\]/2026/' -e 's/\[fullname\]/YOUR NAME/' > LICENSE && git add LICENSE && git commit -m "Add MIT licence"
```
- **Your own data, figures and text:** add this sentence to `DATA.md`: "This study's own data, figures and text are licensed under CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/). This does not cover third-party data; the Chadwick crosswalk remains under ODC-By 1.0."
- **Anonymity:** the copyright line names you, as the repository URL already does (P0-2).
- **Order:** do this locally before step 3 of the checklist. Adding the file on github.com instead would make the push in step 3 fail, because `main` would no longer fast-forward.

## P1: quality (fix or confirm before submitting)
| # | Item | Status / action |
|---|---|---|
| P1-1 | **Microsoft Word layout not verified** (proof rendered with LibreOffice and metric-compatible Caladea) | **Required before submitting:** open the DOCX in Word and check equations, figure and table placement and page breaks (`AUTHOR_READ_THROUGH_GUIDE.md` §5). Known LibreOffice-only quirk: Table 3's note falls at the top of p. 12. |
| P1-2 | Word stamps your name into the file when you save | Use the Document Inspector (Windows) or "Remove personal information from this file on save" (Mac) before the final save. |
| P1-3 | Three primary verdicts sit near p = 0.05 (HR direct and bridge, SB direct; Holm p 0.036) | Disclosed in Section 6.1 and Appendix F (post hoc). With 20,000 draws: 0.032–0.035. The app labels them "Supported, but close to the line". No action needed. |
| P1-4 | Question 1 outer 2021–25 single-metric intervals (Table 3) and the gate ablations use 1,000 bootstrap draws; everything else uses 2,000 | Disclosed (Table 3 note, Table 14 caption). Re-running at 2,000 would change those displayed Question 1 values slightly; not done, to keep the canonical outputs. |
| P1-5 | Appendix reference tables are set at 7.5–8 pt | Main-text tables are 9 pt. Acceptable for dense appendix tables; enlarge in Word if you prefer. |
| P1-6 | App browser coverage | Tested in Chromium only (axe in light and dark, keyboard, 360–1440 px). No Safari or Firefox run and no manual screen-reader pass. The live Vercel site has not been tested (not deployed). |
| P1-7 | Python environment | The manuscript builds with the research worktree's virtual environment (Python 3.13, python-docx 1.2.0). The system Python lacks python-docx. Documented in `REPRODUCING.md`. |

## P2: optional
| # | Item |
|---|---|
| P2-1 | **Done 2026-12-01:** deployed at https://app-fj9c.vercel.app (new project `app-fj9c`; the original future-predictor site is untouched). Previously: deploy the app to Vercel as a **new** project (never the existing future-predictor project). Needs your authorization and a Vercel login (`FINAL_RELEASE_CHECKLIST.md` step 4). |
| P2-2 | GitHub "Contributors" box still lists "claude". For this repository it is a stale cache (0 trailers on any ref), so ask GitHub Support. For Projection-Signal-Lab, 3 commits really carry the trailer; removing it means a rewrite and force-push that redeploys the original site. See `final_review/GITHUB_CONTRIBUTOR_FIX.md`. |
| P2-3 | Shorten the main text further. The template says "There is no page limit (papers are typically less than 8 pages)"; the main text is 26 pages, down from 32. |
| P2-4 | Tag the submitted state (`git tag sloan2027-submission`) after pushing. |

## Not done by design (needs your explicit authorization)
Update 2026-12-01: `main` was pushed and the app was deployed, both with the author's go-ahead. Before that, no push, merge to `main`, release, deployment, e-mail, form submission or GitHub Support request was made. No licence file was added (P0-4), and no published data file was removed (P0-1 details).
