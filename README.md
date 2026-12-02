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

## Status (2026-12-01)
| Item | State |
|---|---|
| Manuscript | Final blind version built and checked: [`FINAL_SUBMISSION_BLIND.docx`](sloan2027_fantasy/two_question/paper/FINAL_SUBMISSION_BLIND.docx) and a 54-page LibreOffice proof, [`FINAL_SUBMISSION_BLIND.pdf`](sloan2027_fantasy/two_question/paper/FINAL_SUBMISSION_BLIND.pdf). The submission copies are identical files named [`SSAC2027_Paper18_Blind_Manuscript.docx`](sloan2027_fantasy/two_question/paper/SSAC2027_Paper18_Blind_Manuscript.docx) and [`.pdf`](sloan2027_fantasy/two_question/paper/SSAC2027_Paper18_Blind_Manuscript.pdf). |
| Web app | Live at **https://app-fj9c.vercel.app**, deployed on Vercel from `main`. It builds and passes its tests, and you can also run it locally (below). |
| Publication | The final revision is on GitHub `main` (pushed 2026-12-01). |
| Data | Every dataset the study created is included: player-level forecasts for every model, feature-admission statistics for every window, aggregate results, derived inputs and the Question 1 reanalysis outputs. Third-party source data are not included, but the Question 2 outcomes rebuild exactly from the official MLB Stats API. See [`DATA.md`](DATA.md). |
| Submission | The manuscript and this repository are complete and prepared for submission. See **Submission requirements** below. |
| Open questions | Data rights under the conference's open-data rule: see [`final_review/REMAINING_BLOCKERS.md`](final_review/REMAINING_BLOCKERS.md). |

## Submission requirements (current)
Organizer guidance (Nikhil Chaturvedi, MIT Sloan research paper competition): do not include the GitHub link in the full-paper submission, to preserve anonymity for the judges; if the repository differs from the one submitted with the abstract, email the new link to him; and give instructions for obtaining external datasets in the README. Accordingly:
1. **The full-paper submission is the anonymous manuscript only** ([`SSAC2027_Paper18_Blind_Manuscript.docx`](sloan2027_fantasy/two_question/paper/SSAC2027_Paper18_Blind_Manuscript.docx)), not a repository ZIP.
2. **The blind manuscript contains no GitHub repository URL**, author name, affiliation or identifying metadata. It says only that links were provided to the organizers separately.
3. **This repository differs from the one submitted with the abstract**, so its link is to be emailed directly to Nikhil Chaturvedi. *Outstanding manual action for the author; not yet confirmed as sent.*
4. **External data:** retrieval and reconstruction instructions are in **Data Sources and Reproduction** below, [`DATA.md`](DATA.md) and [`REPRODUCING.md`](REPRODUCING.md).

Older notes in this repository that say to paste the repository link into the submission form, or to wait for the organizers to clarify, are historical and superseded by this section.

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
npm test               # Vitest (183 tests)
npm run build          # production build (validates data first)
npx playwright test    # end-to-end on a production build at port 4180 (24 tests)
```

## Data Sources and Reproduction
The study uses four public, third-party data sources. Their terms do not allow this repository to redistribute the raw data, so this section explains how to obtain each one. Full details, with the terms quoted, are in [`DATA.md`](DATA.md); step-by-step commands and expected outputs are in [`REPRODUCING.md`](REPRODUCING.md).

**1. External sources and how to obtain them**

| Source | Used for | Where to get it | How |
|---|---|---|---|
| **MLB Stats API** (MLB Advanced Media) | Season totals: home runs, steals, earned runs, walks, hits, innings and plate appearances; splits; fielding | https://statsapi.mlb.com (public, no key) | **Automatic:** `python reproduce/q2_outcomes.py` downloads the Question 2 outcomes. The original study's pipeline (step 3 below) downloads the rest. |
| **Baseball Savant / Statcast** (MLB Advanced Media) | Exit velocity, barrels, expected stats, sprint speed, plate discipline, pitch traits; pitch-level data for the in-house Stuff+ | https://baseballsavant.mlb.com (public leaderboards; pitch-level data through the `pybaseball` package) | **Automatic, but slow:** the original study's pipeline (step 3). The full pitch-level pull takes several hours and is rate-limited. |
| **Baseball-Reference WAR** (Sports Reference) | Hitter and pitcher bWAR, baserunning and fielding run values (Question 1 targets) | The daily WAR files linked from https://www.baseball-reference.com/about/war_explained.shtml | **Manual download.** Sports Reference requires written permission for automated access, so download the batting and pitching WAR files by hand. |
| **Chadwick Bureau register** | Player-ID crosswalk | https://github.com/chadwickbureau/register | **Included:** the subset used is in `data/derived_inputs/player_id_crosswalk_chadwick.csv` (ODC-By 1.0). |

**2. What is already in this repository**
- All code, the registered protocols, aggregate results and the feature-admission statistics for every window.
- Every player-level forecast the study produced, with third-party values removed.
- The in-house Stuff+ score and the run-environment (park) index values.
- The Question 1 reanalysis code and outputs, the final blind manuscript, and the PDF proof.

**3. How to reproduce, from easiest to hardest**
1. **Question 2 outcomes and results (minutes, no restricted data):** run `python reproduce/q2_outcomes.py`, then `python reproduce/verify_q2.py`. Re-checked from a fresh clone on 2026-12-01: the rebuilt outcomes matched the study's checksum exactly, and every Question 2 result was recomputed (`ALL MATCH`). Details are in [`REPRODUCING.md`](REPRODUCING.md) §7.
2. **The manuscript:** rebuild it from repository files with the organizers' Word template ([`REPRODUCING.md`](REPRODUCING.md) §7, step 3).
3. **Everything from raw data (hours):** download the sources above, then rebuild the player-season panels with the original study's pipeline. Its data-pull scripts (`scripts/01_pull_data.py`, `10_fetch_statcast_history.py`, `13_fetch_bwar.py` and others) are in the [Projection-Signal-Lab repository](https://github.com/shirinalapati/Projection-Signal-Lab). The steps are in [`q1_reanalysis/REPRODUCING_original_study.md`](q1_reanalysis/REPRODUCING_original_study.md) (level C), and the code library is vendored here in `q1_reanalysis/src/psl/data/`. Then follow [`REPRODUCING.md`](REPRODUCING.md) sections 1–6 to refit the models.

**4. Limits on full reproduction**
- **Baseball-Reference WAR** must be downloaded manually (see above). The original pipeline's automated fetcher should be used only with Sports Reference's permission.
- **Two inputs come from the author's separate projects:** the park (run-environment) index and a player table (birth dates, handedness, positions). The index values are included, but the code that produced them is not public. Player attributes can be rebuilt from the MLB Stats API and the Chadwick register.
- **Upstream sources revise historical data** (Statcast reprocessing, bWAR updates), so a rebuild on a later date can differ slightly. The checksums in `data/checksums/` show whether a rebuild matches.
- **No credentials** are needed for any source, but Baseball Savant and Baseball-Reference rate-limit automated requests.

## Reproduce the results
From a fresh clone, with Python 3.13 (`pip install -r requirements.txt`) and internet access. Full details and expected outputs are in [`REPRODUCING.md`](REPRODUCING.md), section 7.
1. **Rebuild the Question 2 outcomes from the official MLB Stats API:** `python reproduce/q2_outcomes.py`. It takes about 12 seconds and checks the rebuilt table against the study's checksum; the 2026-11-30 run matched exactly.
2. **Verify every Question 2 result:** `python reproduce/verify_q2.py`. It recomputes all 104 comparison rows and 24 rows for 2026 from the published forecasts, including bootstrap intervals and adjusted p-values, and ends with `ALL MATCH`.
3. **Rebuild the manuscript:**
   ```bash
   PSL_ROOT=$(pwd)/q1_reanalysis SSAC_TEMPLATE=/path/to/template.docx python sloan2027_fantasy/two_question/paper/build_two_question.py
   ```
   It needs the organizers' Word template. The printed-number ledger (824 values) and the text come out identical to the committed manuscript.
4. **Refit the models from raw data:** this needs third-party downloads that this repository cannot redistribute. Rebuild the panels with [`q1_reanalysis/REPRODUCING_original_study.md`](q1_reanalysis/REPRODUCING_original_study.md), then follow [`REPRODUCING.md`](REPRODUCING.md) sections 1–6.

## Data and rights: what is in this repository
| Category | Contents | In this repository? |
|---|---|---|
| **The study's own outputs** | All code; registered protocols and amendments; aggregate results; feature-admission statistics for every window; claims ledgers; figure data; app JSON; the blind manuscript and proof; the Question 1 reanalysis outputs | **Yes** |
| **The study's own player-level forecasts** | Forecasts from every model (Question 1, Question 2, earlier linkage), the in-house Stuff+ score and the run-environment index, with realized outcomes, playing-time weights and Statcast aggregates removed | **Yes, sanitized** ([`data/`](data/)) |
| **Third-party, permissive licence** | Chadwick Bureau player-ID crosswalk (ODC-By 1.0, attribution) | **Yes** |
| **Curated named cases** | 20 declared Question 2 cases and a 420-row Question 1 casebook (public season statistics plus this study's forecasts) | **Yes** (author decision; see [`final_review/REMAINING_BLOCKERS.md`](final_review/REMAINING_BLOCKERS.md)) |
| **Third-party source data** | Raw MLB Advanced Media tables (MLB Stats API, Baseball Savant / Statcast) and Baseball-Reference WAR files; player-season and feature panels; modelling samples; realized outcomes | **No.** MLB allows "only individual, non-commercial, non-bulk use". Sports Reference bars copying "a materially significant portion" of its data and automated access without written permission. Rebuild scripts: `q1_reanalysis/src/psl/data/` and `reproduce/q2_outcomes.py`. Checksums verify a rebuild. |

The conference asks for a repository "with the data used to conduct the research". For external datasets, the organizers asked for instructions to obtain the data in the README; see **Data Sources and Reproduction** above. [`DATA.md`](DATA.md) quotes the terms and lists every dataset.

## Limitations
- All evidence is retrospective. The 2026 check covers one already-played season and was inconclusive.
- Four of ten fantasy categories were tested, and no points formats.
- Playing time is not modelled separately. ERA and WHIP accuracy covers only pitchers who threw at least 20 innings the next season.
- There are no external projections, ADP or roster positions, so the selection exercise is illustrative only.
- Role, process and family labels are human choices. Stuff+ is this study's own model, not FanGraphs'. WAR is Baseball-Reference's (bWAR).
