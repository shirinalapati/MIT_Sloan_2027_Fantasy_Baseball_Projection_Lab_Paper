# One Metric, Different Jobs: Target-Specific Feature Admission for Major League Baseball Player Projection

Research repository for **Paper ID 18**, MIT Sloan Sports Analytics Conference 2027, Baseball track. It includes the **Fantasy Projection Lab**, a web companion that explains the study for fans and keeps every number available to researchers.

## In 60 seconds
A statistic that describes a player well is not automatically a useful input for next season's forecast. A better forecast is not automatically a fantasy advantage either. The study tests both claims with one auditable rule. A public metric earns a place in a forecast only if it makes the forecast more accurate on **later seasons the model had not seen**, beyond what the player's own history already says.

- **Question 1 (the original, accepted study).** For six next-season performance targets (wOBA, FIP, baserunning value, fielding value, hitter WAR and pitcher WAR), which of 163 public metrics help? This covers **208 metric × target tests**; it is not a full 163 × 6 grid.
  - **The same stat does different jobs.** Sprint speed improved baserunning forecasts (pooled 2019–2025: −3.99% forecast error) but added nothing to wOBA.
  - **Five of six targets improved.** Admitted metrics improved five targets under nested selection (1.0–7.5% lower error), but not hitter WAR.
- **Question 2 (the fantasy extension).** Does the same rule help forecast four of the ten standard 5×5 categories directly: home runs, stolen bases, ERA and WHIP? This adds **201 separate tests**.
  - **Design.** The protocol was registered before any model was fit. The seasons had already been studied, so the evidence is retrospective.
  - **Results.** Adding the selected (admitted) metrics shrank the typical forecast miss for all four categories (outcome seasons 2021–2025, identical players):
    - **ERA:** 1.298 → 1.238 (−4.6%).
    - **WHIP:** 0.214 → 0.202 (−5.4%).
    - **Home runs:** 7.89 → 7.74 (−1.9%). The error got 0.15 HR smaller; no player was projected to hit more home runs.
    - **Stolen bases:** 6.24 → 6.21 (−0.56%). That is only 0.035 steals: detectable, but practically tiny.
  - **What it did not show.**
    - Going direct **tied** the two-stage route through the Question 1 forecasts, except for WHIP.
    - A **tuned elastic net using every candidate was more accurate** for ERA and WHIP.
    - In the already-played **2026 season, no primary interval excluded zero**.
    - In an illustrative selection exercise, better hitter forecasts **did not pick better hitters**.
    - A **registered follow-up** tried forecasting playing time and per-plate-appearance rates separately (worse for home runs and steals) and averaging models (no better than the tuned elastic net alone). Details: `sloan2027_fantasy/two_question/extension/`.
- **No 2027 forecasts, rankings or draft advice** are made anywhere in this repository.

## Status (2026-11-30)
| Item | State |
|---|---|
| Manuscript | Final blind version built and checked: [`FINAL_SUBMISSION_BLIND.docx`](sloan2027_fantasy/two_question/paper/FINAL_SUBMISSION_BLIND.docx) and a 48-page LibreOffice proof, [`FINAL_SUBMISSION_BLIND.pdf`](sloan2027_fantasy/two_question/paper/FINAL_SUBMISSION_BLIND.pdf). **Not yet submitted.** The Word layout still needs the author's check. |
| Web app | Redesigned around five destinations; builds and passes its tests. **Not deployed.** Run it locally (below). |
| Publication | The final revision is on the branch `final/sloan27-submission`. Until the author pushes it, GitHub `main` shows the 2026-11-25 state. |
| Data | Every dataset the study created is included: player-level forecasts for every model, feature-admission statistics for every window, aggregate results, derived inputs and the Question 1 reanalysis outputs. Third-party source data are not included, but the Question 2 outcomes rebuild exactly from the official MLB Stats API. See [`DATA.md`](DATA.md). |
| Open questions | Data rights under the conference's open-data rule, a missing open-source licence, and blind review against this public repository: see [`final_review/REMAINING_BLOCKERS.md`](final_review/REMAINING_BLOCKERS.md). |

## Where things are
| Path | What it is |
|---|---|
| [`sloan2027_fantasy/two_question/paper/`](sloan2027_fantasy/two_question/paper/) | The final manuscript, its builder (`build_two_question.py`), main-figure script (`make_final_figures.py`), [changelog](sloan2027_fantasy/two_question/paper/FINAL_MANUSCRIPT_CHANGELOG.md), [author read-through guide](sloan2027_fantasy/two_question/paper/AUTHOR_READ_THROUGH_GUIDE.md), the accepted abstract (verbatim) and the archived 2026-11-25 version |
| [`sloan2027_fantasy/two_question/`](sloan2027_fantasy/two_question/) | Question 2: registered protocol and amendments, pipeline `experiments/tq01`–`tq10`, results, figures, audits (leakage checks, claims ledger), literature audit |
| [`sloan2027_fantasy/`](sloan2027_fantasy/) | The Question 1 reanalysis manuscript builder and the earlier exploratory fantasy linkage (`fantasy/`), kept as the historical record |
| [`app/`](app/) | Fantasy Projection Lab (Vite + React + TypeScript). Static; every number comes from the audited JSON in `app/public/data/` |
| [`data/`](data/) · [`DATA.md`](DATA.md) | Published datasets (forecasts, feature-admission statistics, derived inputs, checksums), the [data dictionary](data/DATA_DICTIONARY.csv) and the export log; `DATA.md` explains what is included, what is not, and why |
| [`q1_reanalysis/`](q1_reanalysis/) | Question 1 reanalysis code and aggregate outputs, copied from the original study's non-public research branch (commit `04fddeb`), plus its engine (`src/psl`) |
| [`reproduce/`](reproduce/) | Repository-only reproduction: rebuild the Question 2 outcomes from the MLB Stats API, verify every Question 2 result, and the author-side export and dictionary scripts |
| [`final_review/`](final_review/) | Final-revision audits: [scientific claims](final_review/SCIENTIFIC_CLAIMS_AUDIT.md), [independent numeric check](final_review/independent_check/SUMMARY.md), [web-app claims](final_review/WEBAPP_CLAIMS_AUDIT.md), [35-page UI audit](final_review/UI_AUDIT_35_PAGES.md), [app test log](final_review/APP_TEST_LOG.md), [figure and PDF QC](final_review/FIGURE_AND_PDF_QC.md), [blockers](final_review/REMAINING_BLOCKERS.md), screenshots (`ui/`) |
| [`REPRODUCING.md`](REPRODUCING.md) · [`FINAL_RELEASE_CHECKLIST.md`](FINAL_RELEASE_CHECKLIST.md) | How to rebuild everything; the author-approved release steps |
| [`final_review/DATA_AVAILABILITY_AND_REPRODUCIBILITY_REPORT.md`](final_review/DATA_AVAILABILITY_AND_REPRODUCIBILITY_REPORT.md) | Data-sharing audit: what was added, what cannot be redistributed and why, which reproducibility checks passed |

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

## Reproduce the results
From a fresh clone, with Python 3.13 (`pip install -r requirements.txt`) and internet access. Full details and expected outputs are in [`REPRODUCING.md`](REPRODUCING.md), section 7.
1. **Rebuild the Question 2 outcomes from the official MLB Stats API:** `python reproduce/q2_outcomes.py`. It takes about 12 seconds and checks the rebuilt table against the study's checksum; the 2026-11-30 run matched exactly.
2. **Verify every Question 2 result:** `python reproduce/verify_q2.py`. It recomputes all 104 comparison rows and 24 rows for 2026 from the published forecasts, including bootstrap intervals and adjusted p-values, and ends with `ALL MATCH`.
3. **Rebuild the manuscript:**
   ```bash
   PSL_ROOT=$(pwd)/q1_reanalysis SSAC_TEMPLATE=/path/to/template.docx python sloan2027_fantasy/two_question/paper/build_two_question.py
   ```
   It needs the organizers' Word template. The printed-number ledger (809 values) and the text come out identical to the committed manuscript.
4. **Refit the models from raw data:** this needs third-party downloads that this repository cannot redistribute. Rebuild the panels with [`q1_reanalysis/REPRODUCING_original_study.md`](q1_reanalysis/REPRODUCING_original_study.md), then follow [`REPRODUCING.md`](REPRODUCING.md) sections 1–6.

## Data and rights: what is in this repository
| Category | Contents | In this repository? |
|---|---|---|
| **The study's own outputs** | All code; registered protocols and amendments; aggregate results; feature-admission statistics for every window; claims ledgers; figure data; app JSON; the blind manuscript and proof; the Question 1 reanalysis outputs | **Yes** |
| **The study's own player-level forecasts** | Forecasts from every model (Question 1, Question 2, earlier linkage), the in-house Stuff+ score and the run-environment index, with realized outcomes, playing-time weights and Statcast aggregates removed | **Yes, sanitized** ([`data/`](data/)) |
| **Third-party, permissive licence** | Chadwick Bureau player-ID crosswalk (ODC-By 1.0, attribution) | **Yes** |
| **Curated named cases** | 20 declared Question 2 cases and a 420-row Question 1 casebook (public season statistics plus this study's forecasts) | **Yes** (author decision; see [`final_review/REMAINING_BLOCKERS.md`](final_review/REMAINING_BLOCKERS.md)) |
| **Third-party source data** | Raw MLB Advanced Media tables (MLB Stats API, Baseball Savant / Statcast) and Baseball-Reference WAR files; player-season and feature panels; modelling samples; realized outcomes | **No.** MLB allows "only individual, non-commercial, non-bulk use". Sports Reference bars copying "a materially significant portion" of its data and automated access without written permission. Rebuild scripts: `q1_reanalysis/src/psl/data/` and `reproduce/q2_outcomes.py`. Checksums verify a rebuild. |

The conference asks for a repository "with the data used to conduct the research". Whether this approach satisfies the rule for rights-restricted sources has **not** been confirmed with the organizers. [`DATA.md`](DATA.md) quotes the terms and lists every dataset.

## Limitations
- All evidence is retrospective. The 2026 check covers one already-played season and was inconclusive.
- Four of ten fantasy categories were tested, and no points formats.
- Playing time is not modelled separately. ERA and WHIP accuracy covers only pitchers who threw at least 20 innings the next season.
- There are no external projections, ADP or roster positions, so the selection exercise is illustrative only.
- Role, process and family labels are human choices. Stuff+ is this study's own model, not FanGraphs'. WAR is Baseball-Reference's (bWAR).
