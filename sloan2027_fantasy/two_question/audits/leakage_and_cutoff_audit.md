# Leakage and forecast-cutoff audit (programmatic; `tq07_audits.py`)

Every check below is executed in code against the stored samples, model specifications and predictions.

| Check | Result | Detail |
|---|---|---|
| HR/SB outcome = raw MLB total in outcome season (0 if absent; 2020 scaled) | **pass** | 4215 hitter rows; non-returners kept with 0: 359 |
| HR/SB cohort uses only feature-season information (non-returners retained) | **pass** | all rows have PA >= 150 in t; 359 rows have no MLB PA in t+1 and score 0 |
| ERA/WHIP defined only when IP_T >= 20; never imputed as 0 | **pass** | 3336 rows in accuracy cohort; 1192 rows undefined (kept for selection exercise only) |
| History features recompute from raw seasons <= t (400 random rows) | **pass** | 0 mismatches |
| No outcome-year column in any fitted model's feature list | **pass** | 154 distinct features; offending: [] |
| Admission for window T uses feature seasons <= T-2 and inner years <= T-1 | **pass** | 24 target-window runs |
| Model training rows end at feature season T-2; test rows are feature season T-1 | **pass** | 480 fitted models; 190320 prediction rows |
| Upstream wOBA forecast for feature season f comes from window f+1 (selection used outcomes <= f) | **pass** | 2238 rows with f+1 >= 2021 matched exactly; rows with f+1 <= 2020 use the window-independent B0 forecast |
| Upstream window-(f+1) selections were trained on feature seasons <= f-1 | **pass** | original nested admission metadata |
| Imputation uses training-fold medians only | **pass** | tq_lib.impute |

## Known, disclosed (not leakage)
* ERA/WHIP accuracy cohort conditions on IP ≥ 20 in the outcome season (outcome-defined cohort). Attrition is reported in `results/attrition.csv`.
* The original six-target study samples condition on next-season eligibility; this is unchanged and disclosed. The direct targets do not use those samples as their cohort.
* Upstream (bridge) forecasts for training rows with outcome season ≤ 2020 use the history-baseline B0 forecast because no nested selection existed then.
* The original processed panels store IP in `.1/.2` notation read as decimals; the direct-target code replaces it with outs/3 (eligibility still uses the original rule on the original column, for consistency with the upstream FIP study).
