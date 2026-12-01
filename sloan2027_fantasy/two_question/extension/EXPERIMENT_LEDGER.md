# Experiment ledger: Question 2 extension v1

Every run is listed, including anything abandoned. Times are PST on 2026-11-30.

Environment:
- Python 3.13 (Projection-Signal-Lab research environment) with `PYTHONDONTWRITEBYTECODE=1`.
- PSL_ROOT is read-only.
- Seeds: bootstrap `default_rng(42)`, 2,000 draws; LightGBM `random_state = 42` (inside the existing KS_lgbm forecasts only).

| # | Time | Commit | Step | Status | Label |
|---|---|---|---|---|---|
| 0 | 20:13 | `95a3bdb` | Phase 1 audit, protocol v1 and hypotheses committed (**freeze**). No new model had been fitted or evaluated. | done | — |
| 1 | ~20:16 | (code in results commit) | `ex01_decomposition.py`: fit the E1 playing-time model and the E1a/E1b rate models for windows 2021–2026. The tuned PA ridge chose α = 100 in every window. Output: 2,238 forecast rows per target and model, identical keys to the existing evaluation rows. No metric was computed in this step. | done, single run | pre-specified |
| 2 | ~20:20 | (code in results commit) | `ex02_evaluate.py`: evaluate E1a, E1b, COMB2 and COMB3 and the existing models; run the confirmatory family (Holm over 8), the exploratory comparisons (BH within target), the 2026 descriptive rows, calibration, per-season results, ranking and decision value; apply the gate. | done, single run | confirmatory family pre-specified; everything else exploratory |
| E4 | — | — | Archived preseason projections (Steamer, ZiPS, ATC, THE BAT): not run. No rights-cleared archived snapshots exist. | not run (by protocol) | — |

There were no failed or abandoned runs, no reruns, and no specification changes after results were seen. All evidence is retrospective (the seasons were examined earlier in the project) and is not prospective confirmation.
