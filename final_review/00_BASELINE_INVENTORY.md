# Baseline inventory and freeze (2026-11-30, before the final revision)

Written for: anyone who needs to roll back or check what the final revision changed.

## Repository state at the start
- **Repository:** `MIT_Sloan_2027_Fantasy_Baseball_Projection_Lab_Paper` (public).
- **GitHub:** `origin/main` is at **`6299e9f`**, the 2026-11-25 state after the trailer-free history rewrite.
- **Local work branch:** `research/sloan27-two-question-fantasy` at **`82a447d`**, 8 commits ahead of `origin/main`, never pushed.
- **Rollback point:** annotated tag `rollback/pre-final-submission-2026-11-30` on `82a447d` (local only).
- **Final-revision branches:** `final/sloan27-submission` (manuscript, audits, documentation; the app branch was merged into it) and `final/app-redesign` (web app, in the separate worktree `~/MIT_Sloan_app_redesign`).
- **Local backup:** `backup-before-trailer-removal` still holds the pre-rewrite history with the Co-Authored-By trailers. **It must never be pushed.**
- **Original study, protected and untouched:**
  - `Projection-Signal-Lab` at `1571d28` (`~/Future_Predictor`).
  - The working tree's own uncommitted changes (`src/psl/catalog.py`, `src/psl/components.py` and the Phillies/K% study files) were left exactly as found.
  - The research worktree `.worktrees/sloan-2027` (`04fddeb`) was read only. Its virtual environment ran the builders with bytecode writing disabled, and `git status` is clean.
  - Site: future-predictor-green.vercel.app was not redeployed.

## Baseline outputs (SHA-256)
| File | Size (bytes) | SHA-256 |
|---|---|---|
| `two_question/paper/sloan_2027_two_question_blind.docx` (now in `paper/archive_2026-11-25/`) | 2,010,322 | `cd450b8909e723fa9830189ca3e8885c2c7bbd4e8898356711925dfd6bb0dbb6` |
| `two_question/paper/sloan_2027_two_question_proof.pdf` (now archived; 44 pages, main text 32) | 2,089,230 | `58be6bf5a24e7cdc66d60d16e0fff74789a82d25d6c7d4c4f038567f0f7cde36` |
| `app/public/data/direct_targets.json` | 734,750 | `511a19ce7eb6bb15f11eff2e7745c94cb46a48d7461baee0b1e7ba935d0a95b2` |
| `two_question/results/nested_target_model_comparisons.csv` | 88,097 | `4e2089f6d648e79a35140d30b6600ffe15e39b43b37c98ef5afda815a0c5fd37` |
| `two_question/results/retrospective_2026.csv` | 7,712 | `f2100d0869140a51a63657322df9be901930378929ef8c796c22a43ce625fb3f` |
| `two_question/results/units_interpretation.csv` | 7,302 | `a1517f5855a8608b9ad7cc7f0fe5fc35beb8dbde74b3d0f01ea84e184a60b163` |
| `two_question/results/player_forecasts/direct_target_cases.csv` | 12,233 | `33d3c8620982c58ddb10da950cef6c77d1e062045d583622567c136d93109158` |
| `two_question/audits/claims_to_evidence.csv` | 273,863 | `0b566503b0500adc9374b3c0ff1063789f8c04db91f02cef616d3ce7e30c3d9c` |

**No result, data, protocol or app-data file changed in the final revision.** `git diff 82a447d HEAD` is empty for:
- `two_question/results`, `two_question/data` and `two_question/protocol`;
- `sloan2027_fantasy/fantasy` and `sloan2027_fantasy/figures`;
- `app/public/data`, except one new file, `app/public/data/q1_pooled.json`. It is a read-only export of the canonical Question 1 pooled estimates, written by `npm run export-q1-pooled`.

## Baseline app
There were eight equally weighted tabs:
1. Home
2. Metric Explorer
3. Fantasy Targets
4. Fantasy Linkage
5. Player Casebook
6. Model Comparison
7. Value Lab
8. Methods & Sources

Pre-redesign screenshots are in `final_review/ui/before/`, and the 35-page screenshot PDF is reviewed in `final_review/UI_AUDIT_35_PAGES.md`.

**Tests at baseline:** the 2026-11-25 log reported 117 Vitest and 17 Playwright tests passing. These were not re-run against the baseline here; the redesigned app was tested fresh (`APP_TEST_LOG.md`). The Python suite was 16 tests.

## Final outputs
| File | SHA-256 |
|---|---|
| `two_question/paper/FINAL_SUBMISSION_BLIND.docx` (after the registered follow-up, 41fd53b) | `def6eb83a66f87e78caab2151ee00902f49424e6b802dba834a0ceb4493fae56` |
| `two_question/paper/FINAL_SUBMISSION_BLIND.pdf` (48 pages) | `cd24932030e51a7db7c5507d82903d3b5e02d833964639226ad72e0432dcbd69` |
| Fallback (tag `fallback/submission-ready-2026-11-30`, before the follow-up) | DOCX `bf1b5d88…`, PDF `17d4ecef…` |

Rebuilding the DOCX changes its bytes, because of zip timestamps. Its content is checked through the claims ledger and the independent check.
