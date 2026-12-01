# Sloan 2027 analysis protocol (frozen before new experiments and before any 2026 data access)

Status: **FROZEN** at the git commit that first adds this file on branch `research/sloan-2027`. Any later change is appended under "Amendments" with date and reason; frozen sections are never edited in place. 2026 outcome data had **not** been downloaded, inspected, or summarized by this workflow when this file was frozen (audit: `audits/label_2026_audit.csv`). The author and assistant may have general public knowledge of the 2026 MLB season; therefore 2026 is described as a *prospective-style* holdout, not a pristine prospective test.

## 0. Scope and claims hierarchy
1. **Legacy results** — the accepted abstract and preprint (computed on outer years 2019–2025 with admission chosen on the same years). Reproduced exactly in Phase 0; reported as historical.
2. **Nested historical evidence** — admission re-run inside each training window (this protocol §2). Data were already explored by the original study, so these are *re-analysis* results, not confirmatory.
3. **2026 prospective-style holdout** — only evidence whose test labels were untouched during design (§6).
Exploratory results (threshold grids, comparators, subgroups) are labelled exploratory; no threshold or method is chosen using 2026 results.

## 1. Data, keys, populations
- Inputs: canonical panels `data/processed/*_sample.parquet` (hashes in `BUNDLE_MANIFEST_at_freeze.json`). Six targets: hitting next-season wOBA (`hitting_woba`), pitching next-season FIP (`pitching_fip`), BRef baserunning runs per 100 times on base (`baserunning_rv`), BRef fielding+catcher runs per 1,000 innings (`defense_rv`), hitter bWAR per 600 PA (`overall_war`), pitcher bWAR per 200 IP (`pitcher_war`).
- Row key: `study_id + mlbam_id + season` (feature year t); `target_year = t+1`. All prediction files carry this key; all paired comparisons join on it (never on list position).
- Primary population = canonical retrospective samples (eligibility uses t and t+1 playing time). Prospective cohort (eligibility from year t only) is a pre-declared sensitivity (§5 E8).
- Loss: weighted RMSE with the canonical weights (year-t PA, IP, or defensive innings, clipped at ≥1); unweighted RMSE and MAE reported as secondary.

## 2. Nested chronological admission (E1, primary new experiment)
- Outer test years **T ∈ {2021, 2022, 2023, 2024, 2025}**. Training rows: feature seasons ≤ T−2. Test rows: feature season T−1 (outcome year T).
- Inner admission folds: canonical expanding folds restricted to training rows with inner test years **2018 … T−1** (first inner fold trains on seasons 2015–2016). T=2021 therefore has 3 inner folds (= canonical `MIN_FOLDS_FOR_ADMISSION`); 2019–2020 are excluded as outer years because they would have fewer than 3 inner folds. Sensitivity: inner start 2017 (outer 2020–2025).
- Admission = the canonical code path, unchanged: `admit_feature` (all gates, `decide_verdict`) → `apply_post_admission_rules` (coverage refresh on training rows, greedy family representatives, identity annotations), with `EXPANDING_TEST_YEARS` set to the inner years, the sample restricted to training rows, and the seasons table restricted to seasons ≤ T−1. The strong/weak baseline choice is made on training rows. No hard-coded lists, no audited-verdict assertions.
- Selected set S_T = baseline ∪ {features with verdict Projection after the family step}. Augmented Projection is not added to the core model (canonical convention).
- Final models for every competitor: fit on all training rows; train-only median imputation for any missing value (features with <5% training coverage dropped); standardization fit on training rows; ridge α=1 (canonical) unless the estimator says otherwise; canonical weights. Every competitor predicts **every** outer-test row (identical rows across competitors).
- Reported: selected-set size and identity per (study, T); Jaccard stability across T; per-year and averaged RMSE; pooled weighted RMSE; paired player-cluster bootstrap CI (§4).

## 3. Competitors, ablations, estimators, thresholds (E4–E6)
Same outer years, rows, imputation, and weights for all.
- **Comparators (E5):** B0 history baseline; ADM nested admission (§2); FIX canonical August Projection set (look-ahead; shows optimism); KS kitchen-sink = baseline + all numeric skill candidates with ≥5% training coverage (ridge α=1); EN-KS = elastic net on KS (α ∈ {1e-4,1e-3,1e-2,0.1,1} × l1 ∈ {0.1,0.5,0.9}) tuned by inner chronological CV; CORR = KS filtered by training-only correlation redundancy (rank by |r| with target, drop |r|>0.92 with a higher-ranked kept feature); UNI = single-feature incremental-lift screen only (material + consistency/CI); FAM = best single member per family if its incremental lift is material.
- **Gate ablations (E5):** ADM minus one gate at a time: material-lift threshold; fold-consistency/CI; coefficient sign stability; coverage (Augmented treated as Projection); subgroup harm; greedy family step. (Reliability is not a gate in the canonical rule; this is reported, not ablated.)
- **Estimators (E4):** ridge α=1; ridge tuned α ∈ {0.01,0.1,1,10,100,1000}; elastic net (grid above); LightGBM (num_leaves ∈ {7,15}, n_estimators ∈ {100,300}, min_child_samples ∈ {20,50}, learning_rate 0.05, subsample 0.8 every iteration, colsample 0.8, reg_lambda 1, seed 42); random forest sensitivity (500 trees, min_samples_leaf ∈ {5,20}, max_features 0.33). Tuning: inner chronological CV on the same inner years. Feature sets B0, ADM (ridge-derived; question A), KS. Question B: a core admission (material lift + consistency/CI + ≥3 folds + coverage + greedy family step, no coefficient/subgroup gates) re-run inside each estimator's training folds for ridge, elastic net, and LightGBM.
- **Threshold sensitivity (E6), one-at-a-time around the canonical default:** material lift ∈ {0, 0.25, 0.5*, 1, 2}% of baseline RMSE; fold-improvement share ∈ {0.5, 0.6*, 0.75}; min folds ∈ {2, 3*, 4}; coverage (limited if <a, or systematic and <b) ∈ {(0.5,0.8), (0.7,0.9)*, (0.8,0.95)}; redundancy |r| ∈ {0.85, 0.92*, 0.95}; subgroup min n ∈ {100, 150*, 250}; ridge α ∈ {0.1, 1*, 10}. Outcomes: Jaccard similarity of S_T to the default, outer RMSE. No setting is selected on outer or 2026 results.

## 4. Uncertainty and multiplicity (E7)
- Paired **player-cluster bootstrap**, B = 2,000, seed 42: resample players (mlbam_id) with replacement within a study across all outer years; ΔRMSE = RMSE(model) − RMSE(reference) on pooled weighted errors; 95% percentile CI; approximate one-sided p = (1 + #{Δ* ≥ 0})/(B+1) for "model improves".
- Also: per-year paired differences, number of improving years, leave-one-outer-year-out means (season-shock sensitivity).
- Multiplicity: the 208 canonical single-feature tests are re-run on canonical folds with row-level predictions saved; BH-FDR at q = 0.05 and 0.10 (all 208 and within study). Holm (family-wise α = 0.05) for the **pre-declared flagship hypotheses**: H1 xwoba_w2→wOBA; H2 ev→wOBA; H3 ev→hitter WAR rate; H4 stuff_plus→FIP; H5 sprint_speed→BR rate; H6 pitcher k_pct→FIP; H7 (contrast) sprint_speed→wOBA is expected *not* to improve. A bootstrap CI excluding zero is never described as multiplicity-adjusted significance.

## 5. Robustness (E8–E10)
- **E8 eligibility:** hitter PA floors 100/150/200 (both years); pitcher IP floors (SP/RP) 60/20, 80/30*, 100/40; drop 2020-touching rows (feature season 2019 or 2020); pre-declared strata (SP/RP; age ≤25/26–30/≥31; L/R; PA or IP tier); prospective cohort (year-t eligibility only) with attrition reported; pitcher WAR/200 IP distribution, IP floors, and train-only winsorization (1st/99th pct) as sensitivity.
- **E9 targets:** ERA vs FIP; approximate wRC+ (disclosed as a deterministic wOBA rescaling) and ISO; BR total runs and per-600 PA; fielding total runs and OAA rate; total bWAR. Direction of flagship increments only.
- **E10 negative controls:** per study, 20 within-season permutations of randomly chosen real candidates + 5 Gaussian noise features (seed 42) run through the canonical gates (canonical folds) and nested gates; report placebo Projection rate. Regime: per-year flagship ΔRMSE around 2020/2021/2023 — descriptive, no causal claims.
- **E3 leakage:** audits of joins, history features, Stuff+ windows, FIP constants, park factors, 2020 handling; synthetic-data regression tests proving that perturbing season t+1 inputs cannot change season ≤ t features. Synthetic data are never research evidence.

## 6. 2026 prospective-style holdout (E2)
- Label code is written and validated **before** any 2026 download by exactly reproducing the 2025 labels attached to 2024 feature rows from 2025 source data already in the workspace. If validation fails, 2026 is not scored.
- Test rows: 2025 feature-season players meeting canonical eligibility with 2026 playing time (primary, mirrors the original); 2025-only eligibility cohort (secondary).
- Frozen models (all trained on feature seasons ≤ 2024, i.e., outcomes ≤ 2025): **M-AUG** canonical August Projection sets (unchanged; the published hitting list also reported); **M-NEST** nested admission with inner years 2018–2025; **B0**; **KS**. Flagship single-feature contrasts H1–H7 fit the same way.
- Reported: per-target RMSE for each model, paired player-cluster bootstrap CI, flagship directions. One season is treated as a descriptive confirmation check; no thresholds, features, or models are changed after viewing it. Source vintages (download timestamps) and 2026 rule/era notes are recorded.

## 7. Player-level interpretation (E11–E12)
- Cohorts fixed in advance from nested outer predictions (2021–2025; 2026 if scored): top decile of Stuff+ (FIP); top and bottom deciles of xwOBA−wOBA (wOBA); top decile of sprint speed (BR and wOBA); plus the 10 largest forecast increases and decreases per contrast, with both improved and worsened cases shown. Group mean error change with cluster-bootstrap CI.
- Unit translations (labelled as error scales, never runs prevented): FIP ΔRMSE × 200/9 ("runs per 200 IP scale"); wOBA ΔRMSE × 600/1.2 ("approximate runs per 600 PA", wOBA scale ≈ 1.2); BR and fielding rates already in runs per 100 times on base / per 1,000 innings; WAR rates in wins.

## Amendments
(none)
