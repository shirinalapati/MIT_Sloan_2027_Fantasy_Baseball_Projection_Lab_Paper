# Extension v1 report: playing-time decomposition, forecast combinations, calibration and ranking

Written for: the author deciding on Phase 3 (whether anything changes the manuscript), and for reviewers.

**Protocol:** `protocol_extension_v1.md`, frozen in commit `95a3bdb` before any evaluation.
**Rows and design:** the same as Question 2: outcome seasons 2021–2025, with 1,845 hitter-seasons (679 players) and 1,567 pitcher-seasons (673 players).
**Inference:**
- 95% paired player-cluster bootstrap, 2,000 draws, seed 42.
- Holm over the 8 confirmatory comparisons; Benjamini–Hochberg within target for exploratory comparisons.
- 2026 is descriptive only.
**Evidence tier:** retrospective. The seasons had already been examined, so this is a pre-specified test, not prospective confirmation.

## Decision gate (pre-specified)
A comparison passes only if all four conditions hold:
1. Holm p < 0.05.
2. ΔRMSE ≤ −1.0%.
3. Improvement in at least 4 of 5 seasons.
4. A 2026 point estimate no worse than +1%.

| # | Target | Comparison | ΔRMSE (units) [95% CI] | ΔRMSE % [95% CI] | Holm p | Seasons better | 2026 % | Gate |
|---|---|---|---|---|---|---|---|---|
| 1 | HR | E1b (PA × rate) vs C | +0.083 HR [−0.010, +0.177] | +1.07% [−0.13, +2.31] | 0.237 | 1/5 | +0.86 | fail |
| 2 | SB | E1b vs C | +0.022 SB [−0.067, +0.141] | +0.35% [−1.10, +2.29] | 0.742 | 2/5 | +0.86 | fail |
| 3 | ERA | COMB2 vs KS_enet | +0.0059 [+0.0004, +0.0114] | +0.48% [+0.03, +0.93] | 0.175 | 1/5 | −0.08 | fail |
| 4 | ERA | COMB2 vs C | −0.0152 [−0.0204, −0.0098] | **−1.23% [−1.65, −0.79]** | **0.008** | **5/5** | −0.31 | **pass** |
| 5 | WHIP | COMB2 vs KS_enet | +0.0009 [−0.0000, +0.0017] | +0.45% [−0.01, +0.88] | 0.224 | 3/5 | +0.24 | fail |
| 6 | WHIP | COMB2 vs C | −0.0020 [−0.0028, −0.0011] | −0.98% [−1.40, −0.54] | 0.008 | 4/5 | −0.45 | fail (ΔRMSE −0.98%, short of the −1.0% threshold) |
| 7 | HR | COMB2 vs C | −0.025 HR [−0.052, +0.003] | −0.33% [−0.67, +0.04] | 0.237 | 4/5 | −1.06 | fail |
| 8 | SB | COMB2 vs C | −0.033 SB [−0.068, −0.005] | −0.53% [−1.10, −0.08] | 0.132 | 5/5 | −0.86 | fail |

**Formal outcome:** one comparison (ERA, COMB2 vs C) passes the gate.

**What it means:**
- The equal-weight average of direct admission and the tuned elastic net is **not better than the elastic net alone**. For ERA it is slightly worse: +0.48% [+0.03, +0.93], unadjusted.
- The pass therefore re-expresses a result the paper already reports: the tuned elastic net beats direct admission for ERA (−1.70% [−2.54, −0.81]).
- Averaging recovers most of that advantage while keeping the short, auditable list of admitted metrics as one of the two inputs. It adds **no accuracy beyond the paper's existing best model**.

**Recommendation for Phase 3:** keep the manuscript's established results unchanged. If anything is added, it should be at most one clearly labelled sentence or appendix note (pre-specified, retrospective).

## Exploratory findings (all labelled exploratory)
- **The playing-time × rate decomposition did not help.**
  - With history-only rates (E1a), HR error was +0.73% [−0.01, +1.43] against the baseline A and +2.67% [+1.16, +4.22] against C.
  - Adding the admitted metrics to the rate (E1b) brought HR to −0.84% [−1.90, +0.29] against A, still worse than direct admission.
  - SB was similar: E1b against A gave −0.22% [−1.69, +1.74].
  - Forecasting the total directly, with projected PA as an input, did at least as well as forecasting PA and rate separately.
- **Three-way average (COMB3 = C + KS_enet + KS_lgbm), counting stats only:**
  - SB: −1.64% [−2.91, −0.45] against C (BH p 0.033, 5/5 seasons) and −1.03% [−1.95, −0.08] against KS_enet (BH p 0.085, 5/5).
  - HR: −0.64% [−1.28, +0.00] against C.
  - In units these are about 0.10 SB and 0.05 HR of RMSE: small.
  - For ERA and WHIP, COMB3 ties the elastic net (+0.39% and +0.29%, intervals include 0).
- **Calibration is the clearest new insight.** For ERA the weighted slope of realized ERA on the forecast is:

  | Model | Slope |
  |---|---|
  | A | 0.57 |
  | C | 0.79 |
  | KS_enet | 1.02 |
  | COMB2 | 0.93 |

  - A slope below 1 means the forecasts are too spread out, so the selected-metric ERA forecasts are about 20% too extreme.
  - The elastic net's shrinkage removes this, which plausibly explains its ERA advantage.
  - WHIP: C 0.91 and KS_enet 1.17 (slightly compressed).
  - HR and SB slopes are 0.94–1.02 for every model.
  - HR forecasts run about 0.5 HR high on average for all models (mean of y − forecast ≈ −0.5 to −0.8), and SB bias is within ±0.4.
- **Ranking:** the mean within-season Spearman correlation of forecast with outcome is:

  | Model | ERA | WHIP | HR | SB |
  |---|---|---|---|---|
  | A | 0.19 | 0.29 | 0.64 | 0.69 |
  | C | 0.30 | 0.39 | 0.67 | 0.70 |
  | KS_enet | 0.33 | 0.40 | 0.67 | 0.70 |
  | COMB3 | 0.33 | 0.40 | 0.67 | 0.71 |

  Skill information roughly doubles how well ERA forecasts rank pitchers, compared with history alone. Among the skill-based models the differences are small.
- **Decision exercise** (illustrative; no ADP, positions or replacement level):
  - Pitchers: COMB2 picks realized +37.6 summed z-units per season against A [22.4, 52.7], better in 5/5 seasons. That compares with +29.0 for C. COMB2 against C gave +8.6 [−0.2, +17.4], better in 4/5 seasons, with an interval that includes 0.
  - Hitters: no policy differs detectably from A or from C. Every interval includes 0, and the hitter rankings are dominated by playing time.

## Not done
E4: there is no comparison with archived preseason projections, because no rights-cleared, verifiable snapshots exist. Nothing was approximated.

## Plain-language summary for the paper (if used)
In a pre-specified extension on the same retrospective seasons, two common forecasting ideas were tested. Forecasting playing time and per-plate-appearance rates separately did not improve home-run or stolen-base forecasts over forecasting the season totals directly. An equal-weight average of the admitted-metric model and the tuned elastic net was more accurate than the admitted-metric model alone for ERA (−1.2%) and WHIP (−1.0%), but not more accurate than the elastic net alone. The main mechanism was calibration: admitted-metric ERA forecasts were too spread out (slope 0.79), and shrinkage corrected this. None of these results changes the paper's conclusions, and none is prospective evidence.

## Summary for the web app (if used)
Splitting a hitter's forecast into playing time and per-plate-appearance production did not make home-run or steal forecasts more accurate. Averaging two good models helped pitchers' ERA and WHIP forecasts a little, but no more than the best single model already did. The ERA forecasts built from selected statistics were slightly too extreme, and a model that pulls forecasts toward average fixed that.

## Caveats
- Every season is retrospective; there is no prospective test.
- The decomposition used simple tuned-ridge components. A dedicated playing-time model (injuries, depth charts) was out of scope and is the obvious untested alternative.
- COMB2 and COMB3 use fixed weights. Estimated weights were deliberately not tried, to avoid overfitting to examined seasons.

## Files
`results/ex_gate.csv`, `ex_comparisons.csv`, `ex_retrospective_2026.csv`, `ex_calibration.csv`, `ex_per_season.csv`, `ex_ranking_spearman.csv`, `ex_decision_value.csv`, `ex_decision_value_summary.csv`, `ex01_model_specs.csv`. Scripts are in `scripts/ex01_decomposition.py` and `scripts/ex02_evaluate.py`. Player-level forecasts are in `local/extension/` (git-ignored).
