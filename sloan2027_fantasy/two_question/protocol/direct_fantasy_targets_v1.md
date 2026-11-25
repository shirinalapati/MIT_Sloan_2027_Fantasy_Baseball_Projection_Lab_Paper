# Direct fantasy-target extension (Research Question 2): registered protocol v1.0

**Registered:** 2026-11-25, before any direct-target (HR, SB, ERA, WHIP) model was fit. The commit that adds this file is the registration record; its hash is written into `protocol_amendments.md` by the next commit. Any later change is an amendment, logged with its own commit before the affected code is rerun.

**Parent state:** fantasy repository `main` at `6299e9f` (snapshot in `../00_inventories/`). Read-only inputs come from the Projection-Signal-Lab research worktree `research/sloan-2027` at `04fddeb` (`PSL_ROOT`). The original repository and its site are not modified.

**Disclosure of prior knowledge.** Before writing this protocol, the author and analyst had already seen: (i) the exploratory fantasy *bridge* results (forecasts of the six original targets → fantasy categories, 2021–2026; `../../fantasy/`); and (ii) the scoped ERA admission check (`../../fantasy/generalization_era/`, ERA-specific selection about −5% RMSE against a two-year ERA history baseline). The four targets were fixed by the study design brief for baseball reasons (below), not chosen after looking at direct-target results, because no direct-target results for HR, SB or WHIP exist yet. ERA's earlier, narrower result is known and is disclosed; the ERA analysis here uses a stronger baseline, a different cohort rule and new comparisons, so it is a new test, not a confirmation run.

---

## 1. Questions and the comparisons that answer them

**RQ2.** For actual fantasy-scored outcomes, does the same feature-admission procedure identify useful public metrics, and do directly admitted metric forecasts beat (a) a reasonable category-history baseline and (b) a two-stage approach that feeds forecasts of the six original performance targets into the category model? Does any accuracy gain change illustrative rankings or selections?

For each target and the same out-of-time rows:

| Code | Model | Feature set |
|---|---|---|
| **A** | Category-history baseline (BF) | §5 |
| **B** | Two-stage bridge | BF + the *primary* upstream forecast (§9) |
| **C** | Direct admission | BF + metrics admitted for this target inside each training window (§7) |
| **D** | Hybrid | BF + primary upstream forecast + directly admitted metrics |
| B_all | Full bridge (secondary) | BF + every same-group upstream forecast |
| A2 | Simple two-year baseline (sensitivity) | §5 |
| KS-ridge, KS-ridge-tuned, KS-EN, KS-LGBM | Broad competitors | BF + every eligible candidate (§6) |

**Primary comparisons (12, Holm-adjusted as one family):** for each of HR, SB, ERA, WHIP: **C vs A**, **B vs A**, **C vs B**.

**Secondary comparisons (Benjamini–Hochberg within each target):** D vs C, D vs B, B_all vs A, KS-ridge vs C, KS-ridge-tuned vs C, KS-EN vs C, KS-LGBM vs C, A2 vs A.

## 2. Targets, units, denominators and cohorts

All outcome totals come from MLB Stats API regular-season totals (`PSL_ROOT/data/raw/mlb_{hitting,pitching}_2015_2025.parquet`; 2026 from `PSL_ROOT/sloan2027/holdout2026/raw_2026/`). Innings are always `outs / 3`; the `.1/.2` text notation is never parsed as a decimal.

| Target | Definition (outcome season T) | Unit | Cohort (forecast-date pool, feature season t = T − 1) | Missing / zero policy |
|---|---|---|---|---|
| **HR** | home runs, season total | HR | hitters with PA ≥ 150 in t (the original wOBA study's year-t rule) | a pool player with no MLB plate appearance in T scores **0** (genuine future zero; not dropped) |
| **SB** | stolen bases, season total | SB | same hitter pool | same: 0 if no T appearance |
| **ERA** | 9 × ER / IP | earned runs per 9 IP | pitchers meeting the original FIP study's year-t rule in t | ERA is undefined without innings. **Primary accuracy cohort is conditional:** IP_T ≥ 20 (60 outs). No pitcher is assigned ERA = 0. Attrition is analysed (§10.6). |
| **WHIP** | (BB + H) / IP, where BB is all walks including intentional walks and HBP is excluded | baserunners per IP | same pitcher pool | same conditional rule |

* **2020.** The 60-game season is kept. Counting outcomes in outcome season 2020 and counting inputs from feature season 2020 are scaled by 162/60. Rates are not scaled. (Sensitivity: drop outcome-2020 training rows from model comparisons, §13.)
* **Rookies and tiny prior samples** are outside the pool by construction (PA ≥ 150 or the FIP IP rule in t). Results do not apply to them.
* **Coverage of the categories.** These are four of the ten standard 5×5 categories. R, RBI, AVG, W, SV and K, and other formats (OBP, QS, holds, points), are outside the direct-target extension.

## 3. Forecast cutoff and information set

The forecast for outcome season T is made at the end of feature season t = T − 1. Every input is computed from seasons ≤ t. Season-T data never enter model fitting, imputation (training-fold medians only), feature selection, role labels, or eligibility for HR/SB. The only season-T quantity used besides the outcome is the ERA/WHIP **evaluation** filter IP_T ≥ 20, which is an outcome-defined cohort and is reported as such. One announced-rule indicator is allowed: `sb_rules_era` = 1 for T ≥ 2023 (the base-size, pickoff and pitch-timer rules were announced in September 2022, before the 2023 season).

## 4. Windows

* **Admission sample:** pool rows with feature seasons 2015…T−2 (outcomes ≤ T−1). Inner chronological years 2018…T−1 (training feature seasons ≤ Y−2, test feature season Y−1), exactly as the original nested study.
* **Outer test years (primary):** T = 2021, 2022, 2023, 2024, 2025.
* **Model-comparison training rows:** feature seasons 2017…T−2 for **every** model (A–D and the broad competitors), so that all models use identical rows and upstream forecasts exist for every training row (the stored upstream forecasts start at feature season 2017). Sensitivity: A and C refit on feature seasons 2015…T−2.
* **2026 (retrospective, exploratory):** window T = 2026 (admission on feature seasons ≤ 2024, inner years 2018…2025; models trained on feature seasons 2017…2024; test feature season 2025). The 2026 season had already been played and partly inspected before this protocol, so it is **not** a prospective or blind holdout. It gets descriptive intervals only, no p-values and no multiplicity claims.

## 5. Baselines (fixed before fitting)

History uses all MLB players' season totals for seasons t, t−1, t−2 (zero when a player has no MLB season). 2020 counts are scaled by 162/60 before entering any total. League rates are computed from all MLB players in the same seasons.

**Marcel-style construction (declared; inspired by Tango's Marcel, not an exact reimplementation).** For a count X with opportunity D:
`rate_m3 = (Σ_k w_k X_{t−k} + R · lg_rate) / (Σ_k w_k D_{t−k} + R)`, where `lg_rate` is the w-weighted league rate over the same seasons.
* Hitters: w = (5, 4, 3); D = PA; R = 1200 PA. SB opportunity OPP = singles + BB + HBP (times reaching first base without an extra-base hit); R_SB = 400 opportunities.
* Pitchers: w = (3, 2, 1); D = IP; R = 120 IP.
* Marcel-style playing time: `pa_marcel = 0.5·PA_t + 0.1·PA_{t−1} + 200`; `ip_marcel = 0.5·IP_t + 0.1·IP_{t−1} + (60 if starter_role else 25)`.

| Target | **BF (primary baseline, A)** | **A2 (simple two-year, sensitivity)** |
|---|---|---|
| HR | age, (age−28)², PA_t, PA_{t−1}, pa_marcel, hr_rate_m3 (HR/PA), hr_proj_m3 = hr_rate_m3 × pa_marcel, HR_t, park_factor, is_catcher | age, PA_t, two-year HR/PA, park_factor |
| SB | age, (age−28)², PA_t, PA_{t−1}, pa_marcel, sb_opp_rate_m3 (SB/OPP), opp_per_pa_m3 (OPP/PA, R = 1200 PA), sb_proj_m3 = sb_opp_rate_m3 × opp_per_pa_m3 × pa_marcel, SB_t, sb_rules_era, is_catcher | age, PA_t, two-year SB/PA |
| ERA | age, (age−28)², IP_t, IP_{t−1}, ip_marcel, starter_role, gs_share, era_m3, ERA_t, park_factor | age, IP_t, starter_role, two-year ERA, park_factor |
| WHIP | age, (age−28)², IP_t, IP_{t−1}, ip_marcel, starter_role, gs_share, whip_m3, WHIP_t, park_factor | age, IP_t, starter_role, two-year WHIP, park_factor |

BF contains only the target's **own** history, opportunity, age, role and environment. FIP, wOBA, baserunning value and every process metric are *not* in BF; they enter only through B (as upstream forecasts) or C (as candidates). No public projection system (Steamer, ZiPS, ATC, THE BAT) is used: archived pre-season snapshots with a redistribution licence are not available in this workspace, so a fair external benchmark is **declared unavailable**.

## 6. Candidate metrics and eligibility (programmatic; recorded in `../data/metric_target_eligibility.csv`)

Candidates are drawn from the original study's catalog (`psl.catalog`: the hitter wOBA catalog plus the baserunning catalog for hitters; the pitcher FIP catalog for pitchers), using the same column names, families, roles and process flags. Rules, applied in order:

1. **Player type:** hitter metrics only for HR/SB; pitcher metrics only for ERA/WHIP.
2. **Leakage:** any outcome-year column (`y_*`, `target_season`), identifier or name is excluded.
3. **Baseline members and target-history aliases are excluded from admission** (they are the baseline, not discoveries): HR — HR counts/rates; SB — `sb`, `sb_rate`; ERA — `era`; WHIP — `whip`; plus every BF member.
4. **Context roles** (demographic, environment, playing time) are listed but not evaluated as predictors; the original engine would label them `Context` regardless of evidence.
5. **Target-relevance screen (families), fixed a priori:**
   * HR: outcome (non-HR forms), expected, plate discipline, contact ability, contact quality, power, batted ball, platoon. Not speed, stealing or advancement.
   * SB: speed, stealing, advancement, baserunning history, plate discipline, contact ability, expected, and the on-base outcome forms `avg`, `obp`, `babip`. Not contact quality, power, batted ball or platoon.
   * ERA, WHIP: every pitcher skill family in the catalog (outcome forms other than the alias, K/BB skill, contact suppression, batted ball, velocity, movement, spin, release, whiff/chase, command, pitch mix, Stuff+, platoon).
6. **History-derivative flag (evaluated, but reported separately and never described as a new process discovery):** HR — `iso`, `slg`, `ops`, `woba` and its lag/window/z forms, `wrc_plus`; SB — `sb_attempts`, `attempt_rate`, `sb_pct`, `cs`, `steal_rv_rate`.
7. **Infeasible:** `xfip`, `siera` (pitchers) and `max_ev` (hitters) exist as columns but are 100% missing in the pools; they are recorded as not evaluable.

The count of new metric × target evaluations is reported separately from the original study's 208 and never added to it.

## 7. Admission procedure (original engine, unchanged code)

The original engine (`psl.admission.engine.admit_feature` → `psl.admission.run.apply_post_admission_rules`) is run inside each outer window exactly as the original nested study runs it, with BF as the baseline. Gates are unchanged: material lift ≥ 0.5% of baseline RMSE; at least 3 inner windows; fold consistency ≥ 60% of windows improved **or** a pooled bootstrap interval below zero; redundancy, coefficient sign-drift (≥ 2 sign changes) and subgroup checks; greedy family representatives. `S_T` = features with verdict `Projection` that are not baseline members.

**Intentional departures from the original six-target studies:**

| Item | Original six targets | Direct fantasy targets | Reason |
|---|---|---|---|
| Cohort | conditions on t+1 eligibility | HR/SB: year-t pool with genuine zeros; ERA/WHIP: year-t pool, conditional on IP_T ≥ 20 for accuracy | a fantasy decision cannot condition on future participation |
| Weights | PA or IP (season t) | HR/SB: unweighted (each player's count error counts once); ERA/WHIP: IP_t | count errors are already in counting units; ratio errors scale with innings |
| Baseline | two-year target history | Marcel-style three-year history + opportunity (§5) | a stronger, non-strawman baseline |
| Reliability table | `*_seasons.parquet` | the labeled panel (all player-seasons ≤ T−1) | new candidate columns are not all in the seasons tables |
| Gate thresholds | as above | same values | the material-lift gate is relative (0.5% of baseline RMSE), so it transfers in scale; whether 0.5% is practically meaningful is judged separately in native units |

## 8. Estimators and tuning

* A, A2, B, B_all, C, D: ridge with α chosen on the inner chronological folds of the training rows from {0.01, 0.1, 1, 10, 100, 1000} (`ridge_tuned`), standardised features, training-median imputation. Sensitivity: α = 1.
* KS-ridge (α = 1), KS-ridge-tuned, KS elastic net (15-point grid), KS LightGBM (8-point grid), all tuned on the same inner folds.
* ERA/WHIP models are fit on training rows meeting IP ≥ 20 in their outcome season and then predict **every** pool row of the test season (needed for §11); accuracy is scored on the conditional cohort.

## 9. Upstream (bridge) forecasts — selection-honest rule

Primary bridges: HR ← wOBA forecast; SB ← baserunning run-value-rate forecast; ERA ← FIP forecast; WHIP ← FIP forecast. B_all adds every same-group upstream forecast (hitters: wOBA, baserunning, fielding, hitter bWAR; pitchers: FIP, pitcher bWAR).

For a row with feature season f (outcome f+1), the upstream forecast is the original study's admitted-model (`ADM`) forecast **with the selected set from window f+1** (`S_{f+1}`, chosen using outcomes ≤ f only), fit on the original study sample with feature seasons ≤ f−1. For f+1 ≤ 2020 no nested window exists; the original procedure would have had fewer than three inner windows and could admit nothing, so the history-baseline (`B0`) forecast is used. Thus no upstream feature set is ever selected with that row's own outcome season. The previous fantasy bridge used the window-T set for every training row; that older construction is kept only as a labelled comparison.

## 10. Loss and inference

1. **Loss.** Weighted RMSE (weights per §7) in native units; MAE alongside. ΔRMSE = RMSE(model) − RMSE(reference); negative favours the model. Reported in native units and as % of the reference RMSE.
2. **Pooled interval.** Paired player-cluster bootstrap over the pooled 2021–2025 test rows (2,000 draws, seed 42); two-sided bootstrap p-value. With 2,000 draws the smallest attainable p is about 0.001.
3. **Multiplicity.** Holm across the 12 primary comparisons; BH within each target for the secondary list. Per-feature admission diagnostics are descriptive (they are gates, not hypothesis tests). No adjusted p-value from the original study or from 2021–2025 is attached to 2026 rows.
4. **Season level.** Per-season ΔRMSE; number of seasons (of 5) improved; leave-one-season-out pooled Δ; a t-interval over the five season-level Δ% values (4 df). Five seasons give very coarse season-level inference and this is stated wherever it matters.
5. **Interpretation in units.** For flagship comparisons: baseline accuracy in units; ΔRMSE and ΔMAE in units; median, IQR and 90th percentile of |forecast shift|; share of player-seasons whose absolute error fell vs rose.
6. **Attrition (ERA/WHIP).** Share of the pool with IP_T < 20 by season; mean BF-forecast ERA/WHIP of attrited vs retained pitchers; sensitivity with IP_T ≥ 50 and with realised-IP_T weights.
7. **Verdict language (fixed now).** *Adds information (player level)*: Holm p < 0.05 and Δ < 0. *Worse*: Holm p < 0.05 and Δ > 0. Otherwise *no detectable difference*. Season-level consistency (k of 5 seasons; t-interval) is reported beside every verdict as a robustness descriptor.

## 11. Decision-value exercise (illustrative selection ranking, not a draft optimiser)

No historical ADP, roster positions or replacement levels are used, so this is labelled an *illustrative selection-ranking exercise*. For each outcome season 2021–2025 and policy (A, B, C, D):
* Hitters: projected value = z(HR̂) + z(SB̂) within the season pool; select the top 150.
* Pitchers: projected value = z((ERA_ref − ERÂ) × ÎP / 9) + z((WHIP_ref − WHIP̂) × ÎP), with ÎP = ip_marcel for every policy and ERA_ref/WHIP_ref the feature-season pool ratios (team ratios are always total ER/total IP and total (BB+H)/total IP; player rates are never averaged); select the top 100.
* Realised value: the same z-formulas with realised totals (zero HR/SB for non-returners; zero ratio contribution for pitchers with no innings).
* Report realised value of the selected set, Spearman correlation between projected and realised value over the full pool, and top-N overlap with A, per season and averaged.

## 12. Player cases (declared selection procedure)

From pooled 2021–2025 test rows, comparing C (or B where C admitted nothing) with A, per target: (i) the single largest reduction and the single largest increase in absolute error, labelled *extreme, chosen for illustration*; (ii) two rows drawn at random (seed 42) from all rows whose forecast changed by more than 0.01 units; (iii) the row at the median absolute forecast shift. Each case shows feature season → outcome season, the admitted metric value and pool percentile, BF forecast, augmented forecast, realised outcome, signed shift, signed change in absolute error, and whether the change helped. Repeated seasons of one player are flagged as repeated, not independent. The existing Tyler Rogers / Zack Wheeler Stuff+→FIP story is kept as a Q1 case.

## 13. Pre-declared sensitivity analyses (bounded)

α = 1 instead of tuned; A2 instead of BF; realised-IP_T weights (ERA/WHIP); IP_T ≥ 50 (ERA/WHIP); dropping outcome-2020 training rows; A and C trained on feature seasons 2015…T−2; the previous (non-selection-honest) bridge construction. Nothing else is added without an amendment.

## 14. Budget and stop rules

* Compute budget: one full run of all targets, windows and models (expected well under one hour). Code bugs found by the leakage and reproduction audits are fixed and the run repeated; each such fix is logged as an amendment.
* If a target cannot be built (data, definition, time), it is reported as not completed, with the reason, and kept in the main tables as "not evaluated".
* No new targets, gates, candidates or baselines are added after results are seen. Additional fantasy categories, if ever studied, are exploratory and out of scope for this paper.
* Priority if time runs short: SB and ERA first, then HR and WHIP.

## 15. Evidence tiers (labels used in the paper and app)

1. Original historical evidence (accepted-abstract folds 2019–2025).
2. Nested historical evaluation (original targets, 2021–2025).
3. Retrospective 2026 check (original targets).
4. **New retrospective direct fantasy-target evaluation (this protocol, 2021–2025).**
5. Retrospective 2026 direct-target check (exploratory).
6. Exploratory / post hoc analyses.
7. Illustrative or hypothetical calculations (Value Lab; selection-ranking exercise).

A frozen commit does not make an already-played season prospective.
