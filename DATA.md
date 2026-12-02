# Data in this repository

Written for: conference reviewers and researchers who want to know which data are here, which are not, and how to rebuild the rest.

## Licence
- **Code:** MIT licence (see [`LICENSE`](LICENSE)).
- **This study's own data, figures and text:** CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/).
- **Third-party data are not covered by either licence.** The Chadwick crosswalk remains under ODC-By 1.0, and MLB Advanced Media and Sports Reference data stay under their own terms (below).

## In 60 seconds
- **Included: every dataset this study created.** That means:
  - player-level forecasts from every model, for Question 1, Question 2 and the earlier exploratory linkage;
  - feature-admission statistics for every yearly window;
  - all aggregate results and the data behind every figure;
  - two derived inputs (the team run-environment index and the in-house Stuff+ score);
  - a player-ID crosswalk;
  - the Question 1 reanalysis code and outputs, which were not public before.
- **Not included: third-party source data, or anything that would republish it in bulk.** That covers raw MLB Advanced Media tables (MLB Stats API, Baseball Savant / Statcast) and Baseball-Reference tables, player-season panels, feature panels, modelling samples, realized outcomes and playing-time weights. Their terms restrict redistribution (quotes below).
- **How to fill the gap:**
  - **Question 2 outcomes:** a script rebuilds them from the official MLB Stats API in seconds. The result matches the study's own table byte for byte (SHA-256), and every Question 2 result then re-verifies exactly from the published forecasts.
  - **Question 1 targets:** these need the full original pipeline, including the third-party downloads.
- **Status:** this is the author's reading of the published terms, not legal advice, and the conference organizers have not formally ruled on it. Their guidance for external datasets is to provide instructions for obtaining the data in the README, which the README's **Data Sources and Reproduction** section, this file and `REPRODUCING.md` do (see also `final_review/REMAINING_BLOCKERS.md`).

## Availability at a glance
| Status | What | Where |
|---|---|---|
| **Included: the study's own outputs** | Aggregate results, feature-admission statistics, claims ledgers, figure data, app data, manuscript, Question 1 reanalysis outputs and code | `sloan2027_fantasy/`, `data/admission/`, `q1_reanalysis/`, `app/public/data/`, `final_review/` |
| **Included, sanitized** (own outputs with third-party columns removed) | Player-level forecasts for every model, with no realized outcomes (`y`, `y_target`), playing-time weights (`w`), outcome-season innings (`ip_T`) or raw metric values (`feature_value`); in-house Stuff+ score without the Statcast aggregates used to compute it | `data/predictions/`, `data/derived_inputs/stuff_plus_inhouse.csv`, `q1_reanalysis/sloan2027/results/players/forecast_changes.parquet` |
| **Included: author-derived input** | Team run-environment index ("park" input), MLB rows 2015–2026. It was made by the author's separate project, whose code is not in any repository. The original study's rights note treated it as carrying "the same restrictions as their sources"; it is published here as a derived statistic (author decision). | `data/derived_inputs/run_environment_index_mlb.csv` |
| **Included: third-party, permissive licence** | Chadwick Bureau register subset (player-ID crosswalk), Open Data Commons Attribution License 1.0 | `data/derived_inputs/player_id_crosswalk_chadwick.csv` |
| **Included: curated named cases** (non-bulk; author decision) | 20 declared Question 2 player cases and a 420-row Question 1 casebook (public season statistics plus this study's forecasts) | `sloan2027_fantasy/two_question/results/player_forecasts/`, `app/public/data/casebook.json` |
| **Not redistributable: rebuild from source** | Raw MLB Stats API and Baseball Savant / Statcast tables; Baseball-Reference WAR files; processed player-season and feature panels; Question 2 modelling samples; realized outcomes and weights | Scripts: `q1_reanalysis/src/psl/data/`, `sloan2027_fantasy/experiments/`, `sloan2027_fantasy/two_question/experiments/`, `reproduce/q2_outcomes.py` |
| **External: not in this repository** | The organizers' SSAC Word template; the code that derived the run-environment index; written permission from Sports Reference for automated access | — |

## Full inventory of the data behind the paper
| # | Dataset | Produced by | Location on the author's machine | In this repository? | How to get or rebuild it |
|---|---|---|---|---|---|
| 1 | MLB Stats API season totals (hitting, pitching, fielding, splits), 2015–2026 | `src/psl/data/pull.py`, `pull_extra.py`, `assemble_components.py` | `PSL_ROOT/data/raw/mlb_*.parquet` | No (MLBAM terms) | `q1_reanalysis/src/psl/data/` (full rebuild); for Question 2, `reproduce/q2_outcomes.py` downloads exactly the totals it needs |
| 2 | Baseball Savant leaderboards (batter, pitcher, sprint speed, arsenal) | `src/psl/data/pull.py` | `PSL_ROOT/data/raw/savant_*.parquet` | No (MLBAM terms) | Full rebuild via `q1_reanalysis/REPRODUCING_original_study.md` (level C) |
| 3 | Statcast pitch-level data, 2015–2025 (input to in-house Stuff+) | `src/psl/data/statcast_history.py` | Season files under `data/raw/statcast/` in the original study's layout (not in any repository) | No (MLBAM terms; very large) | Full rebuild (level C) |
| 4 | Baseball-Reference WAR files (batting and pitching) | `src/psl/data/bwar.py` | `PSL_ROOT/data/raw/bwar_*.parquet` | No (Sports Reference terms) | Download the two CSV files from https://www.baseball-reference.com/about/war_explained.shtml. Automated download needs Sports Reference's written permission. |
| 5 | Chadwick register (ID crosswalk) | `src/psl/data/ids.py` | `PSL_ROOT/data/raw/chadwick_people.parquet` | **Subset, yes** (ODC-By) | `data/derived_inputs/player_id_crosswalk_chadwick.csv`; full register at https://github.com/chadwickbureau/register |
| 6 | Team run-environment index | Author's separate project (code not available) | `PSL_ROOT/data/external/park_factors.parquet` | **Values, yes** (MLB rows) | `data/derived_inputs/run_environment_index_mlb.csv` |
| 7 | In-house Stuff+ | `src/psl/data/stuff_plus.py` | `PSL_ROOT/data/external/stuff_plus_expanding.parquet` | **Score, yes** | `data/derived_inputs/stuff_plus_inhouse.csv` |
| 8 | Processed player-season panels (targets and features: hitters, pitchers, baserunning, fielding, WAR) | `src/psl/data/assemble.py`, `component_targets.py` | `PSL_ROOT/data/processed/*.parquet` | No (they embed rows 1–4) | Full rebuild (levels B–C) |
| 9 | Question 1 nested forecasts (default and inner-2017 folds), 2021–2026 | `q1_reanalysis/sloan2027/experiments/` | `PSL_ROOT/sloan2027/results/nested/predictions_*.parquet` | **Yes, sanitized** | `data/predictions/q1_nested_predictions_{default,inner2017}.csv.gz` |
| 10 | Question 1 robustness forecasts | `q1_reanalysis/sloan2027/experiments/` | `PSL_ROOT/sloan2027/results/robustness/` | **Yes, sanitized** | `data/predictions/q1_robustness_predictions.csv.gz` |
| 11 | Question 1 forecasts for 2026, frozen before outcomes were downloaded | `q1_reanalysis/sloan2027/experiments/` | `PSL_ROOT/sloan2027/results/holdout2026/frozen_predictions_2026.parquet` | **Yes, sanitized** (`w` removed) | `data/predictions/q1_frozen_predictions_2026.csv.gz`. The recorded SHA-256 (`q1_reanalysis/.../frozen_predictions_2026.sha256`) is that of the original parquet. |
| 12 | Question 1 feature-admission statistics for every nested window | same | `PSL_ROOT/sloan2027/results/nested/admission/` | **Yes** | `data/admission/q1_nested_admission_windows.csv.gz` and `..._meta.json` |
| 13 | Question 1 aggregate results and tables (nested, 2026, robustness, multiplicity, players, placebo, gates) | same | `PSL_ROOT/sloan2027/results/`, `tables/` | **Yes** | `q1_reanalysis/sloan2027/` |
| 14 | Question 1 player forecast changes (Stuff+ and other flagship metrics) | same | `PSL_ROOT/sloan2027/results/players/forecast_changes.parquet` | **Yes, sanitized** (`y` and `feature_value` removed) | Same path under `q1_reanalysis/`; read by the manuscript builder |
| 15 | Canonical 208-evaluation results (seven folds) | Projection-Signal-Lab canonical study (commit 17da742) | `PSL_ROOT/artifacts/` | **Aggregates, yes** | `q1_reanalysis/sloan2027/results/multiplicity/canonical_208_tests_cluster_bh.csv`, `app/public/data/evaluations.json` |
| 16 | Out-of-time Question 1 forecasts used as bridge inputs | `sloan2027_fantasy/experiments/fb02_upstream.py` | `local/fantasy/out_of_time_upstream_forecasts.parquet` | **Yes, sanitized** | `data/predictions/q1_out_of_time_forecasts_for_bridge.csv.gz` |
| 17 | Earlier exploratory linkage: forecasts | `fb03_bridge.py` | `local/fantasy/downstream_predictions.parquet` | **Yes, sanitized** | `data/predictions/linkage_downstream_predictions.csv.gz` |
| 18 | Earlier linkage: category outcomes, pools, decision rankings | `fb01_outcomes.py`, `fb04_decision.py` | `local/fantasy/*.parquet` | No (they embed rows 1 and 4) | Rebuild with `fb01`–`fb05` after the panels |
| 19 | Earlier linkage: aggregate results | `fb03`–`fb05` | — | **Yes** | `sloan2027_fantasy/fantasy/*.csv` |
| 20 | Question 2 modelling samples (pools, features, baselines, outcomes) | `two_question/experiments/tq01_build.py` | `local/two_question/{hitter,pitcher}_{sample,seasons}.parquet` | No (they embed rows 1–4) | Rebuild with `tq01` after the panels |
| 21 | Question 2 forecasts, all 20 models and 6 windows | `tq03_models.py` | `local/two_question/predictions.parquet` | **Yes, sanitized** | `data/predictions/q2_direct_target_predictions.csv.gz`; outcomes from `reproduce/q2_outcomes.py` |
| 22 | Question 2 post hoc forecasts; older-bridge upstream forecasts | `tq04b_posthoc.py`, `tq01_build.py` | `local/two_question/` | **Yes** (post hoc sanitized) | `data/predictions/q2_posthoc_predictions.csv.gz`, `q2_old_bridge_upstream_forecasts.csv.gz` |
| 23 | Question 2 feature-admission statistics for every window | `tq02_admission.py` | `local/two_question/admission/` | **Yes** | `data/admission/q2_admission_windows.csv.gz` and `..._meta.json`; summaries in `two_question/results/direct_feature_evaluations.csv`, `direct_selected_sets.csv` |
| 24 | Question 2 results (comparisons, per season, units, 2026, attrition, selection exercise, cases, post hoc) | `tq04`–`tq06` | — | **Yes** | `sloan2027_fantasy/two_question/results/` |
| 25 | Question 2 metadata (eligibility, cohorts, input hashes, target registry) | `tq01_build.py` | — | **Yes** | `sloan2027_fantasy/two_question/data/` |
| 26 | Figure data | `make_figures.py`, `tq08_figures.py`, `make_final_figures.py` | — | **Yes** | `sloan2027_fantasy/figures/data/`, `sloan2027_fantasy/two_question/figures/data/` |
| 27 | Web-app data | `export_app_data.py`, `tq10_export_app.py`, `app/scripts/export-q1-pooled.mjs` | — | **Yes** | `app/public/data/*.json` |
| 28 | Claims ledgers and the independent check | `build_two_question.py`, `tq09_ledger.py`, `final_review/independent_check/` | — | **Yes** | `sloan2027_fantasy/two_question/audits/`, `final_review/independent_check/` |
| 29 | Manuscript | `build_two_question.py` + organizers' template | — | **Yes** (blind DOCX and PDF; the template is not included) | `sloan2027_fantasy/two_question/paper/` |

## What the published terms say (retrieved 2026-11-30 unless noted; not legal advice)
- **MLB Advanced Media**, the copyright notice that MLB Stats API responses point to (http://gdx.mlb.com/components/copyright.txt):
  - the data "are proprietary content of MLB Advanced Media, L.P";
  - "Only individual, non-commercial, non-bulk use of the Materials is permitted";
  - "any other use of the Materials is prohibited without prior written authorization from MLBAM."
- **MLB.com Terms of Use**, which the Baseball Savant footer links to (https://www.mlb.com/official-information/terms-of-use):
  - The automated fetch on 2026-11-30 was refused (HTTP 406). The original study's rights research (`q1_reanalysis/sloan2027/audits/data_rights_research.md`, retrieved 2026-11-11, "LAST UPDATED: MARCH 11, 2025") quotes it:
    - "you must not reproduce, prepare derivative works based upon, distribute, perform or display the MLB Digital Properties without first obtaining the written permission of MLB";
    - "Except for downloading one copy of the MLB Digital Properties on any single device for your personal, non-commercial home use";
    - users must not "(xi) use automated scripts to collect information from or otherwise interact with the MLB Digital Properties".
  - Whether model outputs count as "derivative works" is not stated.
  - Savant footer: "© MLB Advanced Media, LP. All rights reserved."
- **Sports Reference Terms of Use** (https://www.sports-reference.com/termsofuse.html, "Last Updated: May 19, 2023"), §5:
  - "sharing, using, modifying, repackaging, or publishing data found on individual SRL webpages is welcomed", "whether for commercial or non-commercial purposes", and users "should explicitly credit SRL as the source of the data to the maximum extent possible";
  - users may not, "without our express written permission, use any automated means to access or use the Site";
  - users may not use data "to copy a materially significant portion of our data" or "to create any database, archive, or other data store that competes with or constitutes a material substitute";
  - users may not use data "for purposes of training, fine-tuning, prompting, or instructing artificial intelligence models or technologies". The 2026-11-11 research quotes the rest of the clause: "in any manner, including without limitation for purposes of ... (ii) supporting machine learning methods used to predict, classify, label, or score inputs into the models".
- **Sports Reference "SR and Data Use"** (https://www.sports-reference.com/data_use.html):
  - "For some of our datasets, our licenses completely preclude any redistribution of the data."
  - "And, in some cases, we cannot even give you explicit permission to reuse en masse what you find on the site."
  - "copyright law is clear that facts cannot be copyrighted, so you are free to reuse facts found on this site".
  - "Please do not attempt to aggressively spider data from our web sites".
- **Sports Reference bot traffic** (https://www.sports-reference.com/bot-traffic.html):
  - "Most of our data comes from third parties who sell the data to us."
  - "As part of our agreements with them we can not provide the data available as a download on our site."
  - The rate limit is 20 requests per minute on most of its sites.
- **Baseball-Reference WAR page** (https://www.baseball-reference.com/about/war_explained.shtml):
  - It offers "Daily Updated Batting WAR data (in CSV)" and "Daily Updated Pitching WAR data (in CSV)" with no use or licence statement.
  - Its footer credits data "obtained free of charge from and is copyrighted by RetroSheet" and "Some defensive statistics Copyright © Sports Info Solutions, 2010-2026."
- **Chadwick Bureau register** (https://github.com/chadwickbureau/register): "This dataset is made available under the Open Data Commons Attribution License". The original study's research notes that this statement appears only in the README.
- **pybaseball** (https://github.com/jldbc/pybaseball): MIT licence. It covers the software only, not the data it downloads.
- **Lahman Baseball Database** (https://sabr.org/lahman-database/): no licence is stated on the page, and SABR's general site terms are restrictive. It was not used.
- **Sloan rules**, as quoted in `sloan2027_fantasy/two_question/paper/organizer_questions_unsent.md`:
  - the repository should hold "the data used to conduct the research. This should include any publicly available data or private data used in the research";
  - "Authors are responsible for obtaining permission from third parties to reprint copyrighted information such as data, tables, or figures that may be protected by copyright."

**How this repository applies them:**
1. **No bulk republishing of MLB or Sports Reference data.** Raw tables, panels, samples, realized outcomes and weights stay out. Reviewers download the source data themselves, under their own relationship with those sites, using the provided scripts.
2. **The study's own outputs are published as its research results.** Forecasts, statistics, scores and indices are derived from third-party data but do not reproduce it. The exceptions are the curated named cases, which show public season statistics for 20 + 420 player-seasons. This is a reasonable reading but not a settled one: the MLB terms do not say whether model outputs are "derivative works".
3. **The Chadwick subset carries its ODC-By attribution.**

**Open questions for the author** (`final_review/REMAINING_BLOCKERS.md`):
- whether the organizers accept this approach (their stated guidance asks only for retrieval instructions in the README, which are provided);
- whether to keep the derived files;
- the Sports Reference AI/ML clause, which may cover training the study's models on Baseball-Reference WAR (Question 1 baserunning, fielding and WAR targets);
- automated retrieval under MLB §1(xi) and the Sports Reference automated-access clause.

## Provenance
- **`data/EXPORT_LOG.json`** has one entry per exported file: source path, source SHA-256, rows, columns, the columns removed and why, and the output SHA-256. It is written by `reproduce/export_public_data.py`, which is deterministic (a re-run is byte-identical).
- **`data/checksums/q2_outcomes.sha256`** is the SHA-256 of the canonical Question 2 outcome table (9,516 rows) that the study used. `reproduce/q2_outcomes.py` checks a fresh rebuild against it.
- **`sloan2027_fantasy/two_question/data/input_hashes.csv`** holds the SHA-256 of every input file of the Question 2 pipeline.
- **`sloan2027_fantasy/fantasy/player_level_manifest.json` and `sloan2027_fantasy/provenance/reused_artifacts_sha256.csv`** record the row counts and hashes of the earlier linkage's local files and reused reanalysis artifacts.
- **`q1_reanalysis/`** is copied from the original study's research branch, commit `04fddeb` (tracked files only). See `q1_reanalysis/README.md`.

## Data dictionary
`data/DATA_DICTIONARY.csv` describes 548 columns across 42 files. Each row gives the file, column, type, rows, missing values, an example, a description, the units or code meanings, and the file's publication status. It is generated by `reproduce/make_data_dictionary.py`.

## Rebuilding what is not included
- **Question 2:** `python reproduce/q2_outcomes.py`, then `python reproduce/verify_q2.py` (see `REPRODUCING.md`, section 7).
- **Everything upstream** (raw downloads → panels → models): follow `q1_reanalysis/REPRODUCING_original_study.md` (level C), then `REPRODUCING.md` sections 1–6. The Baseball-Reference WAR CSVs must be downloaded by hand; automated download needs Sports Reference's permission.
