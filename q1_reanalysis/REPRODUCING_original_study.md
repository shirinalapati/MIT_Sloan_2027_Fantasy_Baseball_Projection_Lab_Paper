# Reproducing Projection Signal Lab

This guide covers three levels of reproduction, from cheapest to most complete:

| Level | What you get | Needs | Time |
|---|---|---|---|
| **A. Verify** | Tests pass; published numbers re-read from canonical artifacts | Research bundle | ~1 min |
| **B. Re-model** | Re-run all six admission studies, the 208 feature–target evaluations, and the selective-vs-kitchen-sink comparisons from the shipped panels | Research bundle | minutes per study |
| **C. Rebuild** | Re-pull every public source and rebuild the panels from scratch | Internet + `data/external/` | several hours (network-bound) |

The canonical study is commit `17da742b3160f2944498a7a889e8bdb7db6f8738`. Numbers authority for the paper: [`docs/paper_packet.md`](docs/paper_packet.md). Do not overwrite canonical `artifacts/` when experimenting; see [Running new experiments](#running-new-experiments).

## 1. Environment

```bash
python3.13 -m venv .venv            # CPython 3.13.3 was used; >=3.11 works for the code
source .venv/bin/activate
pip install -r requirements-lock.txt   # exact versions behind the canonical artifacts
# or, loosely pinned:  pip install -r requirements.txt
```

All commands below are run from the repository root with `PYTHONPATH=src`. No absolute or machine-specific paths are required: every path resolves relative to the repo (`src/psl/config.py`).

Optional environment variables (only needed to re-link the non-public inputs from their upstream projects; see §4):

| Variable | Default |
|---|---|
| `PSL_EXTERNAL_PARK` | `data/external/park_factors.parquet` |
| `PSL_EXTERNAL_PLAYERS` | `data/external/players_canonical.parquet` |
| `PSL_EXTERNAL_STUFF` | `data/external/frozen_arsenal_scores_2023_2025.parquet` |
| `PSL_EXTERNAL_PITCH_TYPES` | `data/external/pitch_type_scores.parquet` |
| `PSL_STUFF_QUALITY_DIR` | `data/raw/statcast` (folder of pre-pulled `statcast_<year>.parquet` to copy instead of downloading) |

## 2. The research bundle

`Projection_Signal_Lab_research_bundle.zip` is the full source tree at a tagged commit plus the essential data. `BUNDLE_MANIFEST.json` lists every data file with size, SHA-256, and role. Check integrity after unzipping:

```bash
python scripts/make_research_bundle.py --verify .
```

Build a fresh bundle from a working copy (source comes from `git archive HEAD`, so uncommitted work is never included):

```bash
python scripts/make_research_bundle.py          # -> dist/Projection_Signal_Lab_research_bundle.zip
```

### What is in it, and why

| Path | Contents | Needed for |
|---|---|---|
| `data/processed/` (21 files, ~53 MB) | Per-component player-season panels: `*_seasons` (all player-seasons 2015–2025, features + history), `*_labeled` (t → t+1 targets attached), `*_sample` (study population) | **All modeling.** These are the only inputs the admission engine reads. |
| `data/external/` (11 files, ~6 MB) | Park factors, canonical player table, expanding-window Stuff+ and pitch-type scores, frozen 2023–25 arsenal scores | Panel rebuild; feature registry. **Not publicly downloadable** (§4). |
| `data/raw/*_2015_2025.parquet`, `bwar_*_player_season`, `chadwick_people` (~5 MB) | Season-level Savant custom/extra, MLB Stats API season + splits + fielding, Savant OAA, Baseball Reference WAR, Chadwick IDs | Feature registry / universe audit (`07`), methodology audit (`08`) |
| `artifacts/` | Canonical outputs: `admission_table.*` (208 rows), per-study admission tables, `kitchen_sink_comparison_*.json`, `model_comparison_*`, `family_ablation_*`, `feature_registry.csv`, `excluded_features.csv`, `audit/`, `passports/`, `historical/` (archival K-BB% target study) | Baseline to compare new experiments against; paper figures |
| `paper/` | Manuscript, figures, tables, supplementary | Paper |

Panel populations (study samples, feature year t = 2015–2024, target year t+1):

| Study id | Target | Sample file | Rows |
|---|---|---|---|
| `hitting_woba` | next-season wOBA | `hitter_sample_pa150.parquet` | 2,836 |
| `pitching_fip` | next-season FIP | `pitcher_sample_role_ip.parquet` | 2,682 |
| `baserunning_rv` | BR run-value rate | `baserunning_sample.parquet` | 2,836 |
| `defense_rv` | fielding run-value rate | `defense_sample.parquet` | 3,042 |
| `overall_war` | hitter bWAR / 600 PA | `war_hitter_sample.parquet` | 2,836 |
| `pitcher_war` | pitcher bWAR / 200 IP | `war_pitcher_sample.parquet` | 5,627 |

Historical panels for new experiments: `hitter_seasons` and `baserunning_seasons`/`war_hitter_seasons` (9,173 hitter-seasons), `pitcher_seasons`/`war_pitcher_seasons` (8,539), `defense_seasons` (6,659), all 2015–2025.

**Deliberately excluded** (regenerable, ~730 MB, ~25,000 files): pitch-level Statcast (`data/raw/statcast/`), harvested Statcast plays (`data/raw/statcast_plays/`), MLB play-by-play game files (`data/raw/mlb_pbp/`), per-year duplicates of the combined raw tables, daily bWAR, generated HTML site. These are only needed for Level C.

## 3. Level A / B commands

```bash
# A. Verify
PYTHONPATH=src pytest tests -q                          # expect: 67 passed

# B. Re-run admission studies from the shipped panels
PYTHONPATH=src python -c "from psl.admission.run import run_study; run_study('hitting_woba')"
#   study ids: hitting_woba, pitching_fip, baserunning_rv, defense_rv, overall_war, pitcher_war
PYTHONPATH=src python scripts/03_run_admission.py       # all studies (resume=True reuses cached per-study tables)
PYTHONPATH=src python scripts/09_apply_audit_verdicts.py  # rebuild the combined 208-row admission_table
PYTHONPATH=src python scripts/04_build_artifacts.py     # passports, figures, manifest, model cards, site
PYTHONPATH=src python scripts/08_methodology_audit.py   # artifacts/audit/*
PYTHONPATH=src python paper/figures/scripts/generate_all_figures.py   # paper figures from artifacts
```

Each `run_study` writes, per study: `admission_<component>_<target>.*`, `kitchen_sink_comparison_<study>.json`, `model_comparison_<study>.*`, `family_ablation_<study>.*`, `exact_redundancy_<study>.csv`, `extras_<study>.json`; pitcher/hitter studies also write `baseline_audit_<type>.*` and `family_representatives_<type>.csv`.

Expected headline outputs: `artifacts/admission_table.parquet` has **208 rows / 163 unique features** (hitting 62, pitching 69, defense 28, baserunning 26, overall 23). Kitchen-sink results are in `artifacts/kitchen_sink_comparison_*.json` (`bootstrap` field).

## 4. Level C: rebuild everything from public sources

Run in this order. Every fetcher caches to `data/raw/` and skips files that already exist (pass `force=True` in code to re-pull).

| Step | Command | Source | Writes |
|---|---|---|---|
| 1 | `scripts/01_pull_data.py` | Baseball Savant custom leaderboards + arsenal; MLB Stats API season stats and vs-L/R splits; Chadwick register (GitHub) | `data/raw/savant_*`, `mlb_*`, `chadwick_people`; copies §4 externals into `data/external/` |
| 2 | `scripts/10_fetch_statcast_history.py` | Baseball Savant pitch-level Statcast via `pybaseball`, 2015–2025 (month chunks) | `data/raw/statcast/` (~360 MB) |
| 3 | `scripts/11_score_stuff_plus.py` | (local) leakage-safe expanding-window Stuff+ | `data/external/stuff_plus_expanding.*`, `pitch_type_scores_expanding.parquet` |
| 4 | `scripts/12_harvest_statcast_plays.py` | Statcast batted-ball / play events | `data/raw/statcast_plays/` |
| 5 | `scripts/13_fetch_bwar.py` | Baseball Reference daily WAR files (`war_daily_bat/pitch`) | `data/raw/bwar_*` |
| 6 | `scripts/16_fetch_mlb_pbp.py` | MLB Stats API game feeds (one request per game) | `data/raw/mlb_pbp/` (~25k files) |
| 7 | `scripts/02_build_panels.py` | — | hitter/pitcher `*_seasons`, `*_labeled`, `*_sample` |
| 8 | `scripts/14_build_component_panels.py` | MLB Stats API fielding; Savant OAA (fetched on demand) | baserunning, defense, WAR panels |
| 9 | `scripts/07_feature_universe_audit.py` | — | `artifacts/feature_registry.csv`, `excluded_features.csv` |
| 10+ | Level B commands | | |

All commands: `PYTHONPATH=src python <script>`.

### External data requirements (not public downloads)

These are copied from the author's own sibling projects and are **shipped in `data/external/`**. A from-scratch rebuild needs these files; they are not regenerated by this repo.

| File | Origin | Used for |
|---|---|---|
| `park_factors.parquet` | Prospect_Lab `estimate_park_factors`: same-season team runs/PA vs league, shrunk to 1.0 | `park_factor` in every baseline |
| `players_canonical.parquet` | Prospect_Lab player table (MLBAM ids, birth date, handedness, position) | age, handedness, position |
| `frozen_arsenal_scores_2023_2025.parquet` | Stuff_Quality frozen arsenal model | fallback Stuff+ only if `stuff_plus_expanding` is absent; methodology audit |
| `pitch_type_scores.parquet` | Stuff_Quality | fallback pitch-type scores |

### Network notes

- Baseball Savant and Baseball Reference rate-limit; fetchers retry with backoff. A full Statcast pull is several hours.
- FanGraphs leaders-legacy is Cloudflare-blocked (403) and is **not** used.
- Upstream sources revise historical data (Statcast reprocessing, bWAR updates). A Level C rebuild on a later date can differ slightly from the shipped panels; Level B from the shipped panels is the exact reproduction path. Retrieval timestamps for the shipped raw files are in the `*.meta.json` sidecars.

## Running new experiments

Treat the shipped `artifacts/` as the frozen baseline. To experiment without overwriting it, work on a copy:

```bash
cp -r artifacts artifacts_baseline     # keep a pristine copy, or work in a separate checkout of the bundle
```

Study outputs share some file names across studies (`baseline_audit_pitcher.*`, `family_representatives_pitcher.csv`), so an extra pitcher study run in the same `artifacts/` directory overwrites the canonical FIP versions. Compare against `BUNDLE_MANIFEST.json` checksums to detect drift:

```bash
python scripts/make_research_bundle.py --verify .
```

## Verification record (2026-11-11)

Run from the unzipped bundle in a fresh CPython 3.13.3 venv built from `requirements-lock.txt`, with an empty `HOME` and no inherited environment variables:

| Check | Result |
|---|---|
| `make_research_bundle.py --verify` | 632/632 data files match SHA-256 |
| `pytest tests -q` | 67 passed |
| `run_study('pitching_fip')` (~50 s) | 69 rows; admission, kitchen-sink, model-comparison, family-ablation, redundancy, extras files **byte-identical** to canonical |
| `run_study('defense_rv')` | 28 rows; all outputs byte-identical |
| `run_study('hitting_woba')` | 62 rows; **all verdicts and all numeric columns identical (max abs diff 0.0)**. File bytes differ only in metadata: the canonical hitting table was preserved from an earlier code revision, so it lacks `study_id`/`target_label` inside `extra` and orders columns differently |
| Interactive figures (`artifacts/figures/*.html`) | Rewritten by `run_study`; identical after normalizing Plotly's random element ids |

Note: `baseline_audit_pitcher.*` and `family_representatives_pitcher.csv` in the bundle were regenerated with the canonical `pitching_fip` code (they had been overwritten locally by a non-canonical pitcher run sharing those file names); the regenerated FIP versions match `docs/paper_packet.md`.

## Known limitations

- `data/external/park_factors.parquet` and `players_canonical.parquet` come from the author's other projects; they are shipped but not regenerable from this repository.
- Level C rebuilds depend on live public endpoints (Savant, MLB Stats API, Baseball Reference) that revise history and can change format; exact equality with the shipped panels is not guaranteed.
- Verified on macOS arm64 only. Ridge/ElasticNet fits are deterministic (seed 42), but BLAS differences on other platforms can perturb results in the last decimal places.
- `run_study` writes into `artifacts/` in place; there is no output-directory flag yet, so copy the baseline before experimenting.
