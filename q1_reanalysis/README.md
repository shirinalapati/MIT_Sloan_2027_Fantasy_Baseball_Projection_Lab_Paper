# q1_reanalysis/: the Question 1 reanalysis code and outputs

This folder holds the code and aggregate outputs behind every Question 1 number in the paper:
- nested validation;
- the frozen 2026 check;
- robustness, multiplicity, placebo and gate ablations;
- player cohorts;
- the tables.

They were produced in the original study's repository (Projection-Signal-Lab) on a research branch that is **not public on GitHub**. They are copied here so that the paper's Question 1 results can be inspected and traced.

## Provenance
- **Source:** Projection-Signal-Lab, branch `research/sloan-2027`, commit **`04fddeb`**, copied with `git archive` (tracked files only) by `reproduce/export_public_data.py`. The original repository was not modified.
- **`src/psl/`** (the feature-admission engine and the data-building code) is identical to Projection-Signal-Lab's public `main` at commit `1571d28` (no differences in `src/psl`).
- **Copied:**
  - `src/`, `pyproject.toml`, `requirements-lock.txt`;
  - `REPRODUCING.md`, renamed `REPRODUCING_original_study.md`;
  - `sloan2027/` (protocol, experiments, results, tables, audits, figures, reproducibility notes).
- **Left out:**
  - `sloan2027/paper/`: the superseded Question 1 manuscript, its named copies and the organizers' template;
  - `*.parquet` window files: exported as CSV to `data/admission/q1_nested_admission_windows.csv.gz`;
  - `*.log` run logs, which contain local paths.
  284 files were copied and 303 were skipped. With `forecast_changes.parquet` (below), the export held 285 files; `data/EXPORT_LOG.json` counts that file among the 285 "copied".
- **Changed from the source:**
  - Two files contained a local path with the author's username and were made generic: `sloan2027/experiments/p0_inventory.py` (now reads `PSL_REPO`) and `sloan2027/audits/companion_site_audit.md`.
  - One player-level file read by the manuscript builder, `sloan2027/results/players/forecast_changes.parquet`, was added without the realized FIP (`y`) and the raw metric values (`feature_value`).
- **Player-level forecasts** from this reanalysis are in `data/predictions/` (`q1_nested_predictions_*`, `q1_robustness_predictions`, `q1_frozen_predictions_2026`), with outcomes and weights removed.

## What you can do with it
- **Read the results.** `sloan2027/tables/` holds the tables as printed in the paper; `sloan2027/results/` holds the underlying aggregates, for example `nested/comparisons_default.csv`, `holdout2026/comparisons_2026.csv` and `multiplicity/canonical_208_tests_cluster_bh.csv`.
- **Rebuild the manuscript.** Point the paper builder at this folder: `PSL_ROOT=$(pwd)/q1_reanalysis` (see `../REPRODUCING.md`, section 7). In a fresh clone this reproduced the paper's text and all 809 printed numbers exactly.
- **Re-run the models.** This needs the player-season panels (`data/processed/`, `data/raw/`), which are built from MLB Advanced Media and Baseball-Reference data and are not redistributed. Follow `REPRODUCING_original_study.md` (level C) to rebuild them, then `sloan2027/reproducibility/run_all.sh`. Note that `sloan2027/tables/make_tables.py` also needs those panels: its gate module loads `data/processed/hitter_sample_pa150.parquet` when imported.
- **Rights.** `sloan2027/reproducibility/licenses_and_rights.md` and `sloan2027/audits/data_rights_research.md` record the original study's reading of the source terms (retrieved 2026-11-11). The repository-level summary is `../DATA.md`.
