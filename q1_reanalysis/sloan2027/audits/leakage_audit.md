# E3 — Temporal leakage and provenance audit

All checks executed 2026-11-12 on the canonical panels and code (branch `research/sloan-2027`). Machine-readable results: `leakage_audit_checks.csv`; regression tests: `sloan2027/tests/test_temporal_leakage.py` (4 passed).

## Verified (no leakage found)
| Area | Check | Result |
|---|---|---|
| Label alignment | `y_target(t)` equals the same player's base value in season t+1, all six panels | exact for 5,896 / 5,627 / 5,896 / 4,735 / 5,896 / 5,627 pairs |
| Joins | duplicate `(mlbam_id, season)` in seasons, labeled, sample tables | 0 everywhere |
| History features | `lag1`, IP/PA-weighted 2-y/3-y, `yoy`, league-z use only rows ≤ t (within-player `shift`, same-season z) | regression test: perturbing seasons ≥ 2021 leaves all ≤ 2020 features identical |
| Next-season targets | `add_next_season_targets` uses t+1 only | regression test passes |
| Stuff+ | expanding: logistic whiff models fit on seasons ≤ t, score season t only; z within season × role × pitch group; meta `method = expanding_window_seasons_le_t`; panels use the expanding series (coverage 100% of pitcher-seasons 2015–2025) | regression test: perturbing 2017 pitches leaves 2015–2016 scores identical and changes 2017 |
| Park factors | joined on (feature season t, team, MLB level); missing → 1.0; no t+1 information | code inspection |
| FIP label | counting-stat FIP + same-season constant (fallback to Savant FIP); constants never cross seasons | code inspection; 2025 labels rebuilt exactly |
| 2020 | shortened-season IP floors 25 SP / 10 RP applied to 287 rows | verified |
| Nested admission | selection for outer year T uses only rows ≤ T−2 and seasons-table rows ≤ T−1; outer labels cannot affect selection or predictions | regression test with real panel (pitcher WAR, T=2023): perturbing every row ≥ T−1 leaves baseline, selection, and predictions unchanged |

## Not leakage, but must be disclosed
1. **Conditional on future participation** (R3): eligibility uses t+1 PA/IP in every study except pitcher WAR. In 2026, 24% of 2025-eligible hitters and 34% of 2025-eligible pitchers failed the 2026 playing-time rule and would be silently excluded (`results/holdout2026/cohort_attrition_2026.csv`).
2. **"lag1" means the previous observed season**: 6.1% of lagged hitter rows skip at least one season.
3. **Park factors include the player's own team runs** (same-season team runs/PA vs league; generating code lives in an external project and cannot be audited here).
4. **Availability statistics in the canonical run** (coverage, kitchen-sink ≥5% eligibility, year-to-year reliability) used all seasons including outer years. Reliability never gates a verdict; coverage and eligibility are recomputed on training rows only in the nested pipeline.
5. **The canonical point estimate and bootstrap CI estimate different quantities**: `oos_rmse_delta` is the mean of per-fold ΔRMSE; the CI is a pooled-row iid bootstrap of pooled ΔRMSE. 7 of 208 canonical rows have the point estimate outside their own CI (including pitcher K% for FIP). The Sloan analysis uses the pooled statistic for both point and interval.
6. **Test-suite side effect**: `tests/test_public_figures.py` calls `write_all()` and `build_site()`, rewriting `research/figures/*.html` (Plotly element ids only). Running the canonical tests in the main checkout therefore modifies the public companion files.
7. **Canonical code fragility**: `build_defense_panel` assumes Statcast play files exist (reads `epcaa` unconditionally); label rebuilding supplies an all-missing play reconstruction, which does not affect any label.
