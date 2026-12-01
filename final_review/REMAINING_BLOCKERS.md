# Remaining blockers and readiness (2026-11-30)

Written for: the author, deciding what must happen before submission (due **Tuesday 1 December 2026, 8:59 p.m. Pacific**).

## Verdict
| Gate | Status |
|---|---|
| **Author-review ready** | **Yes.** The blind DOCX and the LibreOffice proof exist; all 48 pages were inspected; the claims reconcile with the canonical results (independent check: 197 match, 0 mismatch); the redesigned app builds and passes its tests (validate-data OK, typecheck clean, Vitest 172/172, Playwright 24/24); both questions and every negative finding are preserved; nothing is presented as a 2027 forecast. |
| **Submission-ready (pending author release)** | **No: NOT YET COMPLIANCE-CLEARED.** Two external questions (data rights and blind review against the public repository) are unresolved. The final work is also not yet public. Each needs a human decision (below). |

No **scientific** P0 issue remains open. The one wording error found by the independent check (the "122 runs" sentence) and the three double-rounded values were fixed in the final build.

## P0: data rights, eligibility, publication (needs your action)
| # | Blocker | Why it blocks | What you can do |
|---|---|---|---|
| P0-1 | **Data rights against the Sloan open-data rule** | Rule text: the repository must hold "the data used to conduct the research. This should include any publicly available data or private data used in the research." Authors are "responsible for obtaining permission from third parties". The raw MLB Advanced Media tables (Stats API, Baseball Savant) and the Baseball-Reference/Sports Reference tables are **not redistributed**, because their terms restrict it; Sports Reference also restricts automated collection without permission. The repository ships code, protocol, SHA-256 checksums of every input, rebuild scripts and aggregate results instead. **It is not established that this satisfies the rule.** | (a) Send `sloan2027_fantasy/two_question/paper/organizer_questions_unsent.md`, which quotes the rule and asks directly (it is a draft; nothing has been sent). (b) If no answer arrives in time, submit with the current repository and the explicit availability statement in `README.md`, accepting the risk. (c) Formal permission from MLBAM or Sports Reference is not realistic before the deadline. |
| P0-1b | **Named player data already public** | `app/public/data/casebook.json` (420 Question 1 player-seasons), the 20 declared Question 2 cases (`results/player_forecasts/direct_target_cases.csv`) and the app's player stories show names, public season totals and the study's forecasts. Earlier versions are already on GitHub `main`. | Decide whether they stay. The rules' privacy sentence concerns personal information, and these are public figures' public statistics; the open question is third-party data rights, not privacy. |
| P0-2 | **Blind review against an identifying repository** | "Final reviews will occur without knowledge of the names of the authors", but the required repository link names the GitHub account. The manuscript itself is clean (`final_review/anonymity_scan.csv`). The app's technical documentation page also links to both repositories. | Put the repository link **only** in the submission form, as the draft question proposes, or ask the organizers (draft question 2). An anonymized mirror would be a new public action and needs your go-ahead. Removing the two links from the app is one line in `app/src/lib/links.ts`. |
| P0-3 | **The final work is not public** | `final/sloan27-submission` carries the whole final revision on top of `origin/main` (`6299e9f`); see `git log origin/main..final/sloan27-submission`. A reviewer who follows the repository link today sees the 2026-11-25 state: the old paper and the 8-tab app. | Follow `FINAL_RELEASE_CHECKLIST.md` step 3 (fast-forward `main` and push). This needs your explicit authorization. |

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
| P2-1 | Deploy the app to Vercel as a **new** project (never the existing future-predictor project). Needs your authorization and a Vercel login (`FINAL_RELEASE_CHECKLIST.md` step 4). |
| P2-2 | GitHub "Contributors" box still lists "claude". For this repository it is a stale cache (0 trailers on any ref), so ask GitHub Support. For Projection-Signal-Lab, 3 commits really carry the trailer; removing it means a rewrite and force-push that redeploys the original site. See `final_review/GITHUB_CONTRIBUTOR_FIX.md`. |
| P2-3 | Shorten the main text further. The template says "There is no page limit (papers are typically less than 8 pages)"; the main text is 26 pages, down from 32. |
| P2-4 | Tag the submitted state (`git tag sloan2027-submission`) after pushing. |

## Not done by design (needs your explicit authorization)
No push, merge to `main`, release, deployment, e-mail, form submission or GitHub Support request was made.
