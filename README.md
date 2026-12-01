# One Metric, Different Jobs: Target-Specific Feature Admission for Major League Baseball Player Projection

Research repository for **Paper ID 18**, MIT Sloan Sports Analytics Conference 2027, Baseball track. It includes the **Fantasy Projection Lab**, a web companion that explains the study for fans and keeps every number available to researchers.

## In 60 seconds
A statistic that describes a player well is not automatically a useful input for next season's forecast. A better forecast is not automatically a fantasy advantage either. The study tests both claims with one auditable rule. A public metric earns a place in a forecast only if it makes the forecast more accurate on **later seasons the model had not seen**, beyond what the player's own history already says.

- **Question 1 (the original, accepted study).** For six next-season performance targets (wOBA, FIP, baserunning value, fielding value, hitter WAR and pitcher WAR), which of 163 public metrics help? This covers **208 metric × target tests**; it is not a full 163 × 6 grid.
  - **The same stat does different jobs.** Sprint speed improved baserunning forecasts (pooled 2019–2025: −3.99% forecast error) but added nothing to wOBA.
  - **Five of six targets improved.** Admitted metrics improved five targets under nested selection (1.0–7.5% lower error), but not hitter WAR.
- **Question 2 (the fantasy extension).** Does the same rule help forecast four of the ten standard 5×5 categories directly: home runs, stolen bases, ERA and WHIP? This adds **201 separate tests**.
  - **Design.** The protocol was registered before any model was fit. The seasons had already been studied, so the evidence is retrospective.
  - **Results.** Adding the screened metrics shrank the typical forecast miss for all four categories (outcome seasons 2021–2025, identical players):
    - **ERA:** 1.298 → 1.238 (−4.6%).
    - **WHIP:** 0.214 → 0.202 (−5.4%).
    - **Home runs:** 7.89 → 7.74 (−1.9%). The error got 0.15 HR smaller; no player was projected to hit more home runs.
    - **Stolen bases:** 6.24 → 6.21 (−0.56%). That is only 0.035 steals: detectable, but practically tiny.
  - **What it did not show.**
    - Going direct **tied** the two-stage route through the Question 1 forecasts, except for WHIP.
    - A **tuned elastic net using every candidate was more accurate** for ERA and WHIP.
    - In the already-played **2026 season, no primary interval excluded zero**.
    - In an illustrative selection exercise, better hitter forecasts **did not pick better hitters**.
- **No 2027 forecasts, rankings or draft advice** are made anywhere in this repository.

## Status (2026-11-30)
| Item | State |
|---|---|
| Manuscript | Final blind version built and checked: [`FINAL_SUBMISSION_BLIND.docx`](sloan2027_fantasy/two_question/paper/FINAL_SUBMISSION_BLIND.docx) and a 48-page LibreOffice proof, [`FINAL_SUBMISSION_BLIND.pdf`](sloan2027_fantasy/two_question/paper/FINAL_SUBMISSION_BLIND.pdf). **Not yet submitted.** The Word layout still needs the author's check. |
| Web app | Redesigned around five destinations; builds and passes its tests. **Not deployed.** Run it locally (below). |
| Publication | The final revision is on the branch `final/sloan27-submission`. Until the author pushes it, GitHub `main` shows the 2026-11-25 state. |
| Open questions | Data rights under the conference's open-data rule, and blind review against this public repository: see [`final_review/REMAINING_BLOCKERS.md`](final_review/REMAINING_BLOCKERS.md). |

## Where things are
| Path | What it is |
|---|---|
| [`sloan2027_fantasy/two_question/paper/`](sloan2027_fantasy/two_question/paper/) | The final manuscript, its builder (`build_two_question.py`), main-figure script (`make_final_figures.py`), [changelog](sloan2027_fantasy/two_question/paper/FINAL_MANUSCRIPT_CHANGELOG.md), [author read-through guide](sloan2027_fantasy/two_question/paper/AUTHOR_READ_THROUGH_GUIDE.md), the accepted abstract (verbatim) and the archived 2026-11-25 version |
| [`sloan2027_fantasy/two_question/`](sloan2027_fantasy/two_question/) | Question 2: registered protocol and amendments, pipeline `experiments/tq01`–`tq10`, results, figures, audits (leakage checks, claims ledger), literature audit |
| [`sloan2027_fantasy/`](sloan2027_fantasy/) | The Question 1 reanalysis manuscript builder and the earlier exploratory fantasy linkage (`fantasy/`), kept as the historical record |
| [`app/`](app/) | Fantasy Projection Lab (Vite + React + TypeScript). Static; every number comes from the audited JSON in `app/public/data/` |
| [`final_review/`](final_review/) | Final-revision audits: [scientific claims](final_review/SCIENTIFIC_CLAIMS_AUDIT.md), [independent numeric check](final_review/independent_check/SUMMARY.md), [web-app claims](final_review/WEBAPP_CLAIMS_AUDIT.md), [35-page UI audit](final_review/UI_AUDIT_35_PAGES.md), [app test log](final_review/APP_TEST_LOG.md), [figure and PDF QC](final_review/FIGURE_AND_PDF_QC.md), [blockers](final_review/REMAINING_BLOCKERS.md), screenshots (`ui/`) |
| [`REPRODUCING.md`](REPRODUCING.md) · [`FINAL_RELEASE_CHECKLIST.md`](FINAL_RELEASE_CHECKLIST.md) | How to rebuild everything; the author-approved release steps |

The original study's code and its companion site live in [Projection-Signal-Lab](https://github.com/shirinalapati/Projection-Signal-Lab), which this work does not modify.

## The web app
Its five destinations:
- **Home**: the two questions, three findings and one real example.
- **Explore Metrics**: pick an outcome and a stat; get a plain answer in native units, with an honest "not evaluated" state when a pair was never tested.
- **Fantasy Results**: home runs, steals, ERA and WHIP, comparing the history-only, bridge and direct routes and a tuned broad model, with 2026 shown separately.
- **Player Stories**: real historical forecasts that got better or worse.
- **How It Works**: the method, glossary, FAQ and limitations.

Research views (all model comparisons, every case, the earlier exploratory bridge, technical documentation with checksums) are linked from How It Works and the footer. Old bookmarks redirect.

```bash
cd app
npm ci
npm run dev            # local development server (Vite prints the URL)
npm run validate-data  # schema and integrity checks on app/public/data
npm test               # Vitest (172 tests)
npm run build          # production build (validates data first)
npx playwright test    # end-to-end on a production build at port 4180 (24 tests)
```

## Data and rights: what is in this repository
| Category | Contents | In this repository? |
|---|---|---|
| **Public and redistributable** | All code (pipelines, manuscript builders, app); registered protocol and amendments; aggregate result tables; data behind every figure; claims ledgers; the blind manuscript and proof; app JSON (aggregates) | **Yes** |
| **Rebuild from source only** | Raw MLB Advanced Media tables (MLB Stats API, Baseball Savant), raw Baseball-Reference/Sports Reference tables, player-season panels and player-level predictions | **No.** Their terms restrict redistribution, and Sports Reference also restricts automated collection without permission. Fetch and build scripts are in Projection-Signal-Lab and in `sloan2027_fantasy/experiments` and `two_question/experiments`; SHA-256 manifests (`two_question/data/input_hashes.csv`, `sloan2027_fantasy/fantasy/player_level_manifest.json`) verify a rebuild. |
| **Author decision pending** | Named player examples: 20 declared Question 2 cases and a 420-row Question 1 casebook (public season statistics plus this study's forecasts), used in the paper and app | Currently included; see `final_review/REMAINING_BLOCKERS.md` (P0-1b) |

The conference asks for a repository "with the data used to conduct the research". Whether rebuild scripts and checksums satisfy that rule for rights-restricted sources has **not** been confirmed with the organizers.

## Limitations
- All evidence is retrospective. The 2026 check covers one already-played season and was inconclusive.
- Four of ten fantasy categories were tested, and no points formats.
- Playing time is not modelled separately. ERA and WHIP accuracy covers only pitchers who threw at least 20 innings the next season.
- There are no external projections, ADP or roster positions, so the selection exercise is illustrative only.
- Role, process and family labels are human choices. Stuff+ is this study's own model, not FanGraphs'. WAR is Baseball-Reference's (bWAR).
