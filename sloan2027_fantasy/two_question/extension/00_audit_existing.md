# Phase 1 audit: what Question 2 has already tested (2026-11-30)

Written for: anyone checking that the extension does not duplicate completed work.

Sources: `two_question/protocol/` (v1, commit 91233dd, plus amendments 1–2), `experiments/tq03_models.py`, `tq04_inference.py`, `tq05_decision.py`, `tq04b_posthoc.py`, and `results/`.

## Already tested (do not repeat)
| Area | What was done | Where |
|---|---|---|
| Core models | A: Marcel-style category history (BF). B: selection-honest bridge through Question 1 forecasts. C: direct admission (BF plus admitted metrics). D: hybrid. All tuned ridge on inner chronological folds; training feature seasons 2017..T−2; outer windows 2021–2025; identical rows. | tq03, `nested_target_model_comparisons.csv` |
| Broad models | KS_ridge (α = 1), KS_ridge_tuned, KS_enet (tuned elastic net) and KS_lgbm (tuned LightGBM), all on every eligible candidate. | tq03/tq04 (secondary family) |
| Baseline strength | A2, a simple two-year baseline. | tq04 (secondary) |
| Sensitivities | Fixed α = 1 (A, B, C, D); training from 2015; dropping 2020 outcomes; the older bridge (B_old); realized-IP weights and an IP ≥ 50 cohort for ERA/WHIP. | tq04 (sensitivity family) |
| Post hoc | Process-only HR models (C_proc, C_proc_strict); clipping negative count forecasts at 0. | tq04b, amendment 2 |
| Decision level | Top 150 hitters ranked by HR+SB z-value and top 100 pitchers by volume-weighted ERA+WHIP value, for policies A, B, C and D only; Spearman of projected against realized value. | tq05, `decision_value*.csv` |
| 2026 | Retrospective descriptive comparisons (primary pairs plus D vs A, KS_enet vs C and KS_lgbm vs C). | `retrospective_2026.csv` |
| Earlier linkage | Question 1 forecasts against all ten 5×5 categories and points (exploratory). | `sloan2027_fantasy/fantasy/` |
| Player level | 20 declared cases, plus unit translation (forecast shifts, helped and hurt shares). | tq06, `units_interpretation.csv` |

## Not yet answered
1. **Explicit playing time × rate decomposition for HR and SB.** Every existing model forecasts the season total directly, with projected PA only as an input feature. It is untested whether forecasting PA and the per-PA rate separately helps.
2. **Fixed-weight forecast combinations.** The tuned elastic net beat direct admission for ERA and WHIP and tied for HR and SB. A simple average of the two was never evaluated.
3. **Calibration.** Bias and slope of outcomes on forecasts were not reported for any model.
4. **Ranking quality across all models.** The decision exercise covered only A, B, C and D. It never covered KS_enet, KS_lgbm or any new forecast, and within-season rank correlation per category was not reported.
5. **Archived preseason projections** (Steamer, ZiPS, ATC, THE BAT). They were never compared, because archived snapshots with redistribution rights were not available (manuscript Section 2.1). This remains true and is recorded as not run (protocol E4).
