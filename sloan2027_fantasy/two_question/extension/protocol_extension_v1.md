# Protocol: Question 2 extension v1 (playing-time decomposition, forecast combinations, calibration and ranking)

**Status: frozen when this file is committed, before any evaluation metric of a new model was computed.**
**Date: 2026-11-30.** It extends `two_question/protocol/direct_fantasy_targets_v1.md`, which stays in force for everything not changed here.

**Evidence tier.** Every outcome season used here (2021–2025, and 2026) has already been examined in this project. These tests are pre-specified, but they are retrospective. They are not independent or prospective confirmation, and nothing here may be described as such.

## 1. Data and design (unchanged from Question 2)
- **Pools and cohorts.**
  - The same pools: `local/two_question/{hitter,pitcher}_sample.parquet`, built by tq01.
  - HR and SB keep genuine zeros for non-returners.
  - ERA and WHIP are scored only when the pitcher threw at least 20 innings in the outcome season.
- **Windows.**
  - The outer windows are T = 2021–2025: the test rows are every pool row with feature season T−1, and the training rows have feature seasons 2017..T−2 (ratio targets: IP_T ≥ 20).
  - The 2026 window is reported descriptively only and is never used to make a choice.
- **Tuning.** Hyperparameters are tuned only on inner chronological folds inside the training rows (`tq_lib.fit_outer`, `inner_folds`, start 2018), exactly as in tq03.
- **Admitted metrics.** These are the per-window sets in `results/direct_selected_sets.csv`, with no re-selection.
- **Evaluation rows.** The rows are identical across all models and are those of `results/nested_target_model_comparisons.csv`: the model A rows with a defined outcome.
- **Existing forecasts.** These are read from `local/two_question/predictions.parquet` (tq03) and are never refitted.

## 2. New forecasts
### E1. HR and SB: playing time × per-PA rate
- **PA model.**
  - Target: PA in season t+1, with 0 for players who did not return; outcome-season-2020 PA is scaled by 162/60, as for every counting outcome in protocol v1.
  - Features: `age, age_c2, pa_t, pa_lag1, pa_marcel, is_catcher`. Estimator: tuned ridge (`ridge_tuned` grid). Unweighted.
  - One PA model per window, shared by HR and SB.
- **Rate models.** These are fitted on returners only (PA_{t+1} > 0) and weighted by PA_{t+1}. The target is HR_{t+1}/PA_{t+1} or SB_{t+1}/PA_{t+1}, using raw (unscaled) totals. Estimator: tuned ridge.
  - **E1a:** features = the target's category-history baseline set BF (tq_lib.BF).
  - **E1b:** features = BF plus the window's admitted metrics (the same set as model C).
- **Forecast:** max(0, PA_hat) × max(0, rate_hat). Both components are floored at zero, and this floor is declared in advance.

### E2. Fixed equal-weight forecast combinations (all four targets)
- COMB2 = (C + KS_enet) / 2.
- COMB3 = (C + KS_enet + KS_lgbm) / 3.

No weights are estimated. **Rationale:** combining forecasts with fixed equal weights is a standard, low-variance way to pool models whose errors are not perfectly correlated, and equal weights often perform as well as estimated weights (Bates and Granger 1969; Clemen 1989; Timmermann 2006). Here C (selection) and KS_enet (shrinkage of all candidates) won in different categories.

## 3. Metrics (E3)
The models compared are A, B, C, D, KS_enet, KS_lgbm, E1a, E1b (HR and SB only), COMB2 and COMB3. Weights follow protocol v1: 1 for HR and SB, and feature-season IP for ERA and WHIP.
- **RMSE and MAE**, pooled over outcome seasons 2021–2025, in category units.
- **Calibration:**
  - mean error = weighted mean of (y − forecast); positive means the model under-forecasts;
  - the weighted OLS slope and intercept of y on the forecast, pooled. A slope below 1 means forecasts are too spread out; above 1, too compressed.
- **Year-by-year:** ΔRMSE per outcome season, and seasons improved of five.
- **Ranking:** the within-season Spearman rank correlation between forecast and outcome, reported per season and as the mean over five seasons.
- **Decision value:** tq05's selection exercise, unchanged in formulas.
  - Hitters: top 150 by z(HR_hat) + z(SB_hat), with policies A, B, C, D, KS_enet, KS_lgbm, E1a, E1b, COMB2 and COMB3.
  - Pitchers: top 100 by volume-weighted ERA+WHIP value, with policies A, B, C, D, KS_enet, KS_lgbm, COMB2 and COMB3.
  - Report realized value per season and the mean difference from policy A, with a t-interval over five seasons (descriptive).

### E4. Archived preseason projections: not run
Archived Steamer, ZiPS, ATC or THE BAT snapshots are members-only or carry terms that restrict redistribution (manuscript Section 2.1), so no verifiable, rights-cleared comparison is possible. Nothing is approximated or fabricated.

## 4. Inference
- **Bootstrap:** paired player-cluster bootstrap with 2,000 draws and seed 42 (`tq_lib.paired_bootstrap`, the same implementation as tq04), pooled over 2021–2025. ΔRMSE% = (RMSE_first − RMSE_second)/RMSE_second × 100.
- **Confirmatory family** (8 comparisons; Holm across all eight):

  | # | Target | Comparison |
  |---|---|---|
  | 1 | HR | E1b vs C |
  | 2 | SB | E1b vs C |
  | 3 | ERA | COMB2 vs KS_enet |
  | 4 | ERA | COMB2 vs C |
  | 5 | WHIP | COMB2 vs KS_enet |
  | 6 | WHIP | COMB2 vs C |
  | 7 | HR | COMB2 vs C |
  | 8 | SB | COMB2 vs C |

- **Exploratory:** every new model (E1a, E1b, COMB2, COMB3) against A, against C and against KS_enet, with Benjamini–Hochberg adjustment within target, plus all calibration and ranking metrics. These are labelled exploratory.
- **2026:** the confirmatory comparisons are reported on the 2026 rows with point estimates and intervals only, and no p-values.

## 5. Decision gate (fixed now)
A new approach **materially strengthens the paper** only if at least one confirmatory comparison meets **all** of the following:
1. Holm-adjusted p < 0.05.
2. ΔRMSE ≤ −1.0%.
3. Improvement in at least 4 of the 5 outer seasons.
4. A 2026 point estimate no worse than +1.0% (a descriptive check only).

If no comparison passes, the result is reported as null or marginal, and the manuscript's established results are not changed. A passing result may be added only as a clearly labelled, pre-specified, retrospective extension.

## 6. Conduct
- Every run, including failed or abandoned ones, is logged in `extension/EXPERIMENT_LEDGER.md`.
- A rerun forced by a bug is logged as a correction with its reason.
- No specification change is made after results are seen; any deviation is labelled post hoc.
- Player-level outputs go to `local/extension/` (git-ignored). Aggregate outputs go to `extension/results/`.
