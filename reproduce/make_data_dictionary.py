"""Build data/DATA_DICTIONARY.csv: one row per column of every published data file.

Measured from the files: dtype, rows, missing values, an example value. Written by hand: a plain description, units or notes, and the
publication status of the file. Columns without a curated description are marked "see producing script".
Run: python reproduce/make_data_dictionary.py
"""
from __future__ import annotations

import glob
import json
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "data" / "DATA_DICTIONARY.csv"

FILES = (sorted(glob.glob("data/predictions/*.csv.gz", root_dir=REPO)) + sorted(glob.glob("data/admission/*.csv.gz", root_dir=REPO))
         + sorted(glob.glob("data/derived_inputs/*.csv", root_dir=REPO)) + sorted(glob.glob("sloan2027_fantasy/two_question/results/*.csv", root_dir=REPO))
         + ["sloan2027_fantasy/two_question/results/player_forecasts/direct_target_cases.csv"]
         + sorted(glob.glob("sloan2027_fantasy/two_question/data/*.csv", root_dir=REPO))
         + sorted(glob.glob("q1_reanalysis/sloan2027/tables/*.csv", root_dir=REPO)))

OWN_PRED = "included: this study's own forecasts; third-party columns (realized outcomes, playing-time weights) removed"
STATUS = {
    "data/predictions/q2_old_bridge_upstream_forecasts.csv.gz": "included: this study's own forecasts (no third-party columns)",
    "data/admission/": "included: this study's own metric-level feature-admission statistics",
    "data/derived_inputs/run_environment_index_mlb.csv": "included: the author's own derived index (code in a separate, non-public project)",
    "data/derived_inputs/stuff_plus_inhouse.csv": "included: this study's own model score; Statcast aggregates used to compute it removed",
    "data/derived_inputs/player_id_crosswalk_chadwick.csv": "included: third-party, Chadwick Baseball Bureau register, ODC-By 1.0 (attribution required)",
    "sloan2027_fantasy/two_question/results/player_forecasts/": "included: 20 curated named cases with public season values (non-bulk); author decision P0-1b",
    "sloan2027_fantasy/two_question/results/": "included: this study's own aggregate results (Question 2)",
    "sloan2027_fantasy/two_question/data/": "included: this study's own metadata (Question 2)",
    "q1_reanalysis/": "included: this study's own aggregate results (Question 1 reanalysis, vendored from commit 04fddeb)",
    "data/predictions/": OWN_PRED,
}

Q2_MODELS = ("A = category-history (Marcel-style) baseline; A2 = simple two-year baseline (sensitivity); B = selection-honest bridge "
             "(A + out-of-time Question 1 forecast); B_all = bridge with all Question 1 forecasts; B_old = older bridge (sensitivity); "
             "C = direct admission (A + metrics admitted in the window); D = hybrid (B + C inputs); KS_ridge / KS_ridge_tuned / KS_enet / "
             "KS_lgbm = every eligible candidate with ridge (alpha = 1), tuned ridge, tuned elastic net, tuned LightGBM; suffix |alpha1 = fixed "
             "ridge penalty, |no2020 = trained without 2020 outcomes, |train2015 = trained from feature season 2015")
Q1_MODELS = ("B0 = two-year history baseline; ADM = nested admission (selected set); FIX = original look-ahead selection; KS = every "
             "candidate (kitchen sink); UNI / FAM / CORR = simpler screens (lift only, best per family, correlation filter); B0+<metric> = "
             "baseline plus one flagship metric; after '|': ridge (alpha = 1), ridge_tuned, enet (tuned elastic net), lgbm (LightGBM), rf "
             "(random forest)")
Q1_STUDIES = ("hitting_woba = wOBA; pitching_fip = FIP; baserunning_rv = baserunning runs per 100 times on base; defense_rv = fielding "
              "runs per 1,000 innings; overall_war = hitter bWAR per 600 PA; pitcher_war = pitcher bWAR per 200 IP")
CI = "95% paired player-cluster bootstrap interval (2,000 draws, seed 42)"

# column -> (description, unit_or_notes); a key "file|column" overrides for one file (match on the file name's ending)
D = {
    # identifiers and time
    "target": ("What is predicted. Question 2: hr, sb, era, whip. Question 1 forecasts: woba, fip, br (baserunning), fld (fielding), hwar, pwar.", ""),
    "study_id": ("Question 1 target.", Q1_STUDIES),
    "mlbam_id": ("MLB Advanced Media player ID (a public identifier).", "join key"),
    "key_mlbam": ("MLB Advanced Media player ID.", "join key"),
    "key_bbref": ("Baseball-Reference player ID.", ""), "key_fangraphs": ("FanGraphs player ID.", ""), "key_retro": ("Retrosheet player ID.", ""),
    "name_first": ("Player first name.", ""), "name_last": ("Player last name.", ""),
    "player": ("Player name.", ""), "player_name": ("Player name as listed by the source.", ""),
    "season": ("Feature season t: the season whose information the forecast uses.", "year"),
    "feature_season": ("Feature season t.", "year"),
    "outcome_season": ("Outcome season t+1: the season being forecast.", "year"),
    "target_year": ("Outcome season (feature season + 1).", "year"),
    "window_T": ("Yearly window = the outcome season forecast; metric selection and model fitting for window T use only outcomes up to T-1.",
                 "2021-2025 nested historical; 2026 retrospective, exploratory"),
    "outer_year": ("Question 1 outer (test) season forecast.", "2021-2025 nested historical; 2026 frozen check"),
    "group": ("Player group.", "hitter or pitcher"), "player_group": ("Player group.", "hitter or pitcher"),
    "player_type": ("Player group.", "hitter or pitcher"),
    "team_id": ("MLB team ID.", ""),
    # forecasts
    "model_id": ("Model that made the forecast.", Q2_MODELS),
    "q1_nested_predictions_default.csv.gz|model_id": ("Model that made the forecast.", Q1_MODELS),
    "q1_nested_predictions_inner2017.csv.gz|model_id": ("Model that made the forecast.", Q1_MODELS),
    "q1_robustness_predictions.csv.gz|model_id": ("Model that made the forecast.", Q1_MODELS),
    "q1_frozen_predictions_2026.csv.gz|model_id": ("Model that made the forecast (frozen before 2026 outcomes were downloaded).", Q1_MODELS),
    "pred": ("This study's forecast of the outcome, at full precision.", "unit of the target: HR or SB count; ERA = earned runs per 9 IP; WHIP; Question 1 rates"),
    "forecast": ("This study's out-of-time Question 1 forecast, used as a bridge input.", "unit of the Question 1 target"),
    "model": ("Model that made the forecast.", "Question 1 forecasts: ADM = admitted (selected) model, B0 = history baseline"),
    "linkage_downstream_predictions.csv.gz|model": ("Model in the earlier exploratory linkage.",
        "BF = category-history baseline; BF+<x> = baseline plus one Question 1 forecast (woba, br, fld, hwar, fip, pwar; _B0 = history-baseline "
        "forecast) or one raw metric (sprint_speed, barrel_pct, xwoba_w2, k_pct, k_bb_pct, stuff_plus); BF+joint = all; BF@fld = fielding sample"),
    "linkage_downstream_predictions.csv.gz|outcome": ("Fantasy outcome forecast in the earlier exploratory linkage (Appendix D).",
        "R, HR, RBI, SB, H and AB (for AVG), W, SV, K, ER and IP (for ERA), BBH and IP (for WHIP), PTS_H / PTS_P (points), VAL_H / VAL_P (5x5 value)"),
    "outcome": ("Outcome forecast.", ""),
    "n_features": ("Number of inputs in the fitted model.", ""), "params": ("Fitted hyperparameters, chosen on inner training folds only.", "text"),
    "alpha": ("Ridge penalty of the fitted model.", ""), "n_train": ("Training rows.", ""), "n_test": ("Test rows.", ""),
    "variant": ("Analysis variant.", "comparisons: main; realised-IP weights; IP >= 50 cohort"),
    "q1_robustness_predictions.csv.gz|variant": ("Robustness variant.",
        "primary; population floors (pa_floor_*, ip_floor_*); drop_2020_touching; prospective_t_only; alternative targets (target_y_*); winsorized_train_target_1_99"),
    "in_canonical_sample": ("Row is in the original study's outcome-observed sample.", "True/False"),
    # feature-admission statistics
    "window_file": ("Window the row comes from: <target>_T<window>[_<tag>].", "tags: default, inner2017, and gate or threshold variants used by the ablations"),
    "stage": ("raw = metric evaluations before the family-redundancy step; final = after it.", ""),
    "feature": ("Candidate metric code.", "plain names: app/public/data/metrics.json; catalog: q1_reanalysis/src/psl/data/registry.py"),
    "metric": ("Candidate metric code.", "plain names: app/public/data/metrics.json"),
    "family": ("Human-defined metric family used by the redundancy step.", "human choice"),
    "role": ("Human-specified catalog role.", "human choice; for derived_inputs/stuff_plus: SP or RP"),
    "process": ("Human process flag: an interpretable process metric. A failed process metric is labelled Diagnostic rather than Exclude.", "human choice"),
    "component": ("Catalog component the metric describes.", ""),
    "oos_rmse_delta": ("Change in out-of-time RMSE when the metric is added to the baseline, over the inner folds.", "target units; negative = the metric helped"),
    "oos_mae_delta": ("Change in out-of-time mean absolute error when the metric is added.", "target units"),
    "oos_rmse_ci_low": ("Lower 95% bound of the RMSE change (engine row bootstrap, 400 draws).", "target units"),
    "oos_rmse_ci_high": ("Upper 95% bound of the RMSE change (engine row bootstrap, 400 draws).", "gate: below zero, or at least 60% of folds improved"),
    "folds_improved": ("Inner chronological folds in which adding the metric lowered RMSE.", "count (compare n_folds), or a share when the file's values are at most 1"),
    "n_folds": ("Number of inner chronological folds.", "gate: at least 3"),
    "fold_rmse_deltas": ("RMSE change in each inner fold.", "JSON list; target units"),
    "reliability_pearson": ("Year-to-year correlation of the metric itself (same player, t and t+1).", "reported; never a gate"),
    "reliability_spearman": ("Year-to-year rank correlation of the metric itself.", "reported; never a gate"),
    "reliability_n": ("Player pairs behind the reliability figures.", ""),
    "coef_mean": ("Mean standardized coefficient of the metric across folds.", ""),
    "coef_sign_changes": ("Number of times the metric's coefficient changed sign across folds.", "gate: fewer than 2"),
    "coef_path": ("Coefficient in each fold.", "JSON list"),
    "max_corr_with_baseline": ("Largest absolute correlation with a baseline input.", ""),
    "max_corr_partner": ("Baseline input with that largest correlation.", ""),
    "vif": ("Variance inflation factor with the baseline inputs.", ""),
    "nested_rmse_delta": ("RMSE change in the engine's nested check.", "target units"),
    "coverage": ("Share of player-seasons where the metric is available.", "gate: at least 70% (90% when missingness is systematic)"),
    "coverage_by_season": ("Coverage by season.", "JSON"), "coverage_by_pa_tier": ("Coverage by playing-time tier.", "JSON"),
    "coverage_by_role": ("Coverage by role.", "JSON"),
    "missing_systematic": ("Missingness judged systematic (stricter coverage gate).", "True/False"),
    "same_pop_n": ("Rows in the same-population comparison.", ""), "full_pop_n": ("Rows in the full population.", ""),
    "subgroup": ("RMSE change by subgroup (age, playing time, handedness, role).", "JSON; gate: no material harm in at least half of subgroups with n >= 150"),
    "in_sample_rmse_delta": ("In-sample RMSE change (not used for admission).", "target units"),
    "baseline_rmse": ("Baseline model's RMSE in the inner folds.", "target units"),
    "verdict": ("Label or verdict.",
        "metric labels: Projection (passed every statistical gate), Diagnostic (failed; human-flagged process metric), Exclude (failed; no process "
        "flag), Context (human-assigned role), Augmented Projection / Insufficient Evidence (defined, rarely or never triggered); comparison "
        "verdicts: adds information (player level) / no detectable difference / worse (player level)"),
    "rationale": ("Plain-text reason for the label.", ""), "extra": ("Additional engine diagnostics.", "JSON"),
    "family_representative": ("Kept as its family's representative.", "True/False"),
    "family_redundant": ("Redundant with a kept member of its family.", "True/False"),
    "delta_pct_of_baseline": ("oos_rmse_delta as a percentage of the baseline RMSE.", "%; negative = helped"),
    "tier": ("Evidence tier.", "nested historical / retrospective 2026 / exploratory / post hoc / illustrative"),
    "history_derivative": ("The metric shares the target's counted events (for example ISO for home runs): evaluated, never presented as a new process discovery.", "True/False"),
    "selected": ("Admitted in this window.", "True/False; in direct_selected_sets.csv: comma-separated admitted metrics"),
    "inner_years": ("Inner test years used for selection in the window.", ""),
    "n_candidates": ("Candidates evaluated.", ""), "n_selected": ("Metrics admitted.", ""),
    "verdict_counts": ("Number of candidates with each label.", "text"), "seconds": ("Run time.", "seconds"),
    # comparisons
    "comparison": ("Comparison 'first vs second' (for example 'C vs A').", "model codes: see model_id"),
    "model_a": ("First model (code).", ""), "model_b": ("Second model (code).", ""),
    "model_a_name": ("First model (plain name).", ""), "model_b_name": ("Second model (plain name).", ""),
    "family": ("Human-defined metric family used by the redundancy step.", "human choice"),
    "nested_target_model_comparisons.csv|family": ("Multiplicity family.", "primary (Holm over 12) / secondary (Benjamini-Hochberg within target) / descriptive / sensitivity"),
    "unit": ("Unit of the target.", ""), "years": ("Outcome seasons pooled.", ""),
    "rmse_a": ("RMSE of the first model.", "target units; ERA and WHIP errors weighted by feature-season innings"),
    "rmse_b": ("RMSE of the second model.", "target units; ERA and WHIP errors weighted by feature-season innings"),
    "delta_rmse": ("RMSE of the first model minus RMSE of the second.", "target units; negative favours the first model"),
    "delta_pct": ("(rmse_a - rmse_b) / rmse_b x 100.", "%; negative favours the first model"),
    "ci_low": ("Lower bound of the RMSE difference.", CI + "; target units"), "ci_high": ("Upper bound of the RMSE difference.", CI + "; target units"),
    "ci_low_pct": ("Lower bound of delta_pct.", CI), "ci_high_pct": ("Upper bound of delta_pct.", CI),
    "mae_a": ("Mean absolute error of the first model.", "target units"), "mae_b": ("Mean absolute error of the second model.", "target units"),
    "delta_mae": ("MAE of the first model minus MAE of the second.", "target units"),
    "mae_ci_low": ("Lower bound of the MAE difference.", CI), "mae_ci_high": ("Upper bound of the MAE difference.", CI),
    "p_two_sided": ("Two-sided bootstrap p-value.", "floor about 0.001 at 2,000 draws"),
    "p_adj": ("Multiplicity-adjusted p-value.", "Holm for primary, Benjamini-Hochberg for secondary; empty otherwise; never reported for 2026"),
    "adjustment": ("Multiplicity adjustment applied.", ""), "n_rows": ("Player-seasons compared.", ""), "n_players": ("Distinct players compared.", ""),
    "n_boot": ("Bootstrap draws.", ""), "seasons_improved": ("Outcome seasons in which the first model had lower RMSE.", "of n_seasons"),
    "n_seasons": ("Outcome seasons.", ""), "season_mean_delta_pct": ("Mean of the per-season delta_pct values.", "%"),
    "season_t_low_pct": ("Lower bound of a t-interval over the per-season delta_pct values.", "%; t(4) for five seasons"),
    "season_t_high_pct": ("Upper bound of that t-interval.", "%"),
    "loso_min_pct": ("Smallest delta_pct when one outcome season is left out.", "%"), "loso_max_pct": ("Largest delta_pct when one season is left out.", "%"),
    "per_season": ("delta_pct in each outcome season.", "text"), "ci_type": ("Interval construction.", ""), "weights": ("Error weights.", ""),
    "p_value": ("p-value.", "2026 rows: not reported (exploratory; the season had already been played)"),
    "status": ("Status.", ""), "note": ("Note.", ""),
    "metric_target_eligibility.csv|status": ("Eligibility of the metric for the target.",
        "evaluated, or excluded_* : baseline_member, target_alias, context_role, family_screen, infeasible (empty column), catalog_scope (outside the target's candidate catalog)"),
    "reason": ("Reason for the eligibility status.", ""), "pool_coverage": ("Share of the pool with the metric available.", ""),
    "description": ("Plain description.", ""),
    # per season / units
    "n": ("Rows.", ""), "wrmse": ("Weighted RMSE.", "target units"), "mae": ("Mean absolute error.", "target units"),
    "uncertainty.csv|delta": ("Per-season RMSE difference (first minus second model).", "target units"),
    "outcome_mean": ("Mean realized outcome in the compared rows.", "target units"), "outcome_sd": ("Standard deviation of the realized outcome.", "target units"),
    "abs_shift_median": ("Median absolute change of an individual forecast between the two models.", "target units"),
    "abs_shift_q25": ("25th percentile of that change.", "target units"), "abs_shift_q75": ("75th percentile of that change.", "target units"),
    "abs_shift_p90": ("90th percentile of that change.", "target units"), "abs_shift_max": ("Largest change.", "target units"),
    "mean_signed_shift": ("Mean signed change of the forecast.", "target units"),
    "share_helped": ("Share of player-seasons whose forecast moved closer to the outcome.", "0-1"),
    "share_hurt": ("Share whose forecast moved farther from the outcome.", "0-1"), "share_unchanged": ("Share unchanged.", "0-1"),
    "mean_abs_error_change_when_helped": ("Mean change in absolute error when the forecast improved.", "target units"),
    "mean_abs_error_change_when_hurt": ("Mean change in absolute error when the forecast worsened.", "target units"),
    # decision exercise
    "policy": ("Ranking policy (the model whose forecasts rank the players).", "A, B, C, D (see model_id)"), "pool": ("Players in the season's pool.", ""),
    "top_n": ("Players selected.", "150 hitters / 100 pitchers"),
    "realised_value_selected": ("Sum of realized season-pool category z-scores of the selected players.", "z-units"),
    "mean_realised_z_selected": ("Mean realized z-score of the selected players.", "z-units"),
    "spearman_proj_vs_realised": ("Rank correlation between forecast and realized value in the whole pool.", ""),
    "share_selected_with_zero_outcome": ("Share of selected players with no realized output.", "0-1"),
    "realised_hr_selected": ("Home runs of the selected hitters.", "HR"), "realised_sb_selected": ("Stolen bases of the selected hitters.", "SB"),
    "overlap_with_A_top_n": ("Selected players shared with the baseline's selection.", ""),
    "realised_runs_saved_selected": ("Earned runs saved by the selected pitchers relative to the pool's reference ERA.", "runs"),
    "realised_baserunners_saved_selected": ("Walks plus hits saved relative to the pool's reference WHIP.", ""),
    "realised_ip_selected": ("Innings pitched by the selected pitchers.", "IP"),
    "vs": ("Reference policy.", ""), "mean_diff_realised_value": ("Mean per-season difference in realized value, policy minus reference.", "z-units"),
    "t_low": ("Lower bound of a t-interval over the five season differences.", "descriptive"), "t_high": ("Upper bound of that t-interval.", "descriptive"),
    "mean_diff_hr": ("Mean per-season difference in home runs of the selected hitters.", "HR"), "mean_diff_sb": ("Same for stolen bases.", "SB"),
    "mean_diff_runs_saved": ("Mean per-season difference in earned runs saved.", "runs"),
    "mean_diff_baserunners_saved": ("Mean per-season difference in walks plus hits saved.", ""), "mean_diff_ip": ("Mean per-season difference in innings.", "IP"),
    "seasons_better": ("Seasons in which the policy beat the reference.", "of 5"), "seasons_worse": ("Seasons in which it did worse.", "of 5"),
    "per_season_diff": ("Difference in each season.", "text"), "mean_spearman_policy": ("Mean rank correlation of the policy.", ""),
    "mean_spearman_A": ("Mean rank correlation of the baseline.", ""), "mean_overlap_with_A": ("Mean shared selections with the baseline.", ""),
    "interval": ("Interval construction.", ""),
    # attrition and cohorts
    "ip_ge_20": ("Pool pitchers with at least 20 innings in the outcome season.", ""), "attrition_share": ("Share of the pool below 20 innings.", "0-1"),
    "no_mlb_innings_share": ("Share of the pool with no MLB innings in the outcome season.", "0-1"),
    "mean_A_forecast_era_retained": ("Mean baseline ERA forecast of pitchers who stayed in the accuracy cohort.", "ER/9"),
    "mean_A_forecast_era_attrited": ("Mean baseline ERA forecast of pitchers who fell out.", "ER/9"),
    "mean_A_forecast_whip_retained": ("Mean baseline WHIP forecast of pitchers who stayed.", ""), "mean_A_forecast_whip_attrited": ("Same for pitchers who fell out.", ""),
    "starter_share_retained": ("Share of starters among those who stayed.", "0-1"), "starter_share_attrited": ("Share of starters among those who fell out.", "0-1"),
    "mean_age_retained": ("Mean age of those who stayed.", "years"), "mean_age_attrited": ("Mean age of those who fell out.", "years"),
    "pool_rows": ("Player-seasons in the forecast-date pool.", ""), "returned_share": ("Share of the pool that played in the outcome season.", "0-1"),
    "zero_hr_share": ("Share of pool hitters with no home runs in the outcome season (non-returners included).", "0-1"),
    "zero_sb_share": ("Share with no stolen bases.", "0-1"), "mean_hr": ("Mean outcome-season home runs in the pool.", "HR"),
    "mean_sb": ("Mean outcome-season stolen bases in the pool.", "SB"), "ratio_cohort_rows": ("Pitchers in the ERA/WHIP accuracy cohort (IP >= 20).", ""),
    "attrition_share_ip_lt_20": ("Share of pool pitchers below 20 innings in the outcome season.", "0-1"),
    "ip_weighted_era": ("Innings-weighted ERA of the cohort.", "ER/9"),
    "cov_up_woba": ("Coverage of the upstream wOBA forecast.", "0-1"), "cov_up_br": ("Coverage of the upstream baserunning forecast.", "0-1"),
    "cov_up_fld": ("Coverage of the upstream fielding forecast.", "0-1"), "cov_up_hwar": ("Coverage of the upstream hitter WAR forecast.", "0-1"),
    "cov_up_fip": ("Coverage of the upstream FIP forecast.", "0-1"), "cov_up_pwar": ("Coverage of the upstream pitcher WAR forecast.", "0-1"),
    # player cases
    "selection": ("Declared rule that picked the case.", "extreme improvement / extreme harm / random draw (seed 42) / median absolute forecast shift"),
    "lead_metric": ("Metric fixed in advance to describe the case.", ""), "lead_metric_value": ("Its value in the feature season.", ""),
    "lead_metric_pool_percentile": ("Its percentile in the feature-season pool.", "0-100"),
    "admitted_metrics_in_window": ("Metrics admitted in that window.", ""), "history_context": ("Player's recent history in plain text.", ""),
    "baseline_forecast": ("Category-history baseline forecast (model A).", "target units"), "direct_forecast": ("Direct-admission forecast (model C).", "target units"),
    "realised": ("Realized outcome-season value (public season statistic; curated case).", "target units"),
    "signed_shift": ("Direct minus baseline forecast.", "target units"), "abs_error_baseline": ("Absolute error of the baseline forecast.", "target units"),
    "abs_error_direct": ("Absolute error of the direct forecast.", "target units"),
    "signed_change_abs_error": ("abs_error_direct - abs_error_baseline.", "target units; negative = the metrics helped"),
    "helped": ("The direct forecast was closer to the outcome.", "True/False"), "mechanism": ("Why the metrics moved the forecast.", ""),
    "what_it_misses": ("What the inputs cannot see.", ""), "repeated_player_note": ("Note when the same player appears in several seasons.", ""),
    # model specs, post hoc, registry
    "feature_set": ("Feature set of the model.", ""), "estimator": ("Estimator.", ""), "train_variant": ("Training variant.", ""),
    "train_feature_seasons": ("Feature seasons used for training.", ""), "n_features_used": ("Inputs used.", ""), "features": ("Inputs.", "comma-separated codes"),
    "admitted": ("Metrics admitted in the window.", ""), "history_derivative_admitted": ("Admitted metrics flagged history-derivative.", ""),
    "process_only_set": ("Admitted set without history-derivative metrics (post hoc).", ""), "strict_process_set": ("Strict process-only set (post hoc).", ""),
    "label": ("Target label.", ""), "definition": ("Target definition.", ""), "cohort": ("Population or cohort definition.", ""),
    "missing_policy": ("How missing outcomes are handled.", ""), "baseline_BF": ("Inputs of the category-history baseline.", ""),
    "baseline_A2": ("Inputs of the simple two-year baseline.", ""), "primary_bridge": ("Question 1 forecast used as the bridge input.", ""),
    "n_candidates_evaluated": ("Candidate metrics evaluated.", ""),
    "file": ("File name.", ""), "sha256": ("SHA-256 checksum of the file.", ""), "bytes": ("File size.", "bytes"),
    # derived inputs
    "park_factor": ("Same-season team run-environment index used as the 'park' input.", "1.0 = league average; includes the player's own team"),
    "park_n": ("Observations behind the index.", ""),
    "stuff_plus_inhouse": ("In-house Stuff+: expanding-window expected-whiff model of velocity, movement, spin, extension and location, fitted on seasons up to t.", "100 = average; not FanGraphs' Stuff+"),
    # Question 1 tables (column names are already descriptive)
    "contrast": ("Contrast (target:metric).", ""), "mean_feature": ("Mean metric value in the cohort.", ""),
    "mean_forecast_change": ("Mean change in the forecast when the metric is added.", "target units"),
    "mean_actual_minus_base": ("Mean of realized minus baseline forecast.", "target units"),
    "share_improved": ("Share of forecasts that became more accurate.", "0-1"), "target_unit": ("Unit of the target.", ""),
    "rmse_base": ("RMSE without the metric.", "target units"), "rmse_aug": ("RMSE with the metric.", "target units"),
    "pct": ("Change in RMSE as a percentage.", "%"), "translated_delta": ("RMSE change translated into a familiar unit.", ""),
    "translation": ("Unit of that translation.", ""), "median_abs_forecast_change": ("Median absolute change in a forecast.", "target units"),
    "p90_abs_forecast_change": ("90th percentile of that change.", "target units"), "share_improved_abs_error": ("Share of forecasts whose absolute error fell.", "0-1"),
    "eligible_2025": ("Players eligible in 2025.", ""), "with_2026_label": ("Of those, players with a 2026 outcome.", ""),
    "retrospective_sample": ("Rows in the 2026 retrospective sample.", ""), "attrition_no_label_pct": ("Share without a 2026 outcome.", "%"),
    "pct_failing_2026_playing_time_rule": ("Share failing the 2026 playing-time rule.", "%"), "reason_code": ("Reason code for the label.", ""),
    "rows": ("Number of evaluations.", ""),
}
Q1_TABLE_NOTE = "Question 1 table as printed in the paper; see the table caption"


def describe(fname: str, col: str) -> tuple[str, str]:
    for k, v in D.items():
        if "|" in k:
            f, c = k.split("|", 1)
            if fname.endswith(f) and col == c:
                return v
    if col in D:
        return D[col]
    if fname.startswith("q1_reanalysis/") and "/tables/" in fname:
        return (col, Q1_TABLE_NOTE)
    return ("see producing script", "")


def status(fname: str) -> str:
    for prefix, s in STATUS.items():
        if fname.startswith(prefix):
            return s
    return ""


def main():
    rows = []
    for f in FILES:
        d = pd.read_csv(REPO / f, low_memory=False)
        for c in d.columns:
            s = d[c]
            nn = s.dropna()
            ex = "" if nn.empty else str(nn.iloc[0])
            ex = ex if len(ex) <= 60 else ex[:57] + "..."
            desc, unit = describe(f, c)
            if c == "folds_improved" and not nn.empty and pd.api.types.is_numeric_dtype(nn) and float(nn.max()) <= 1:
                unit = "share of inner folds (0-1)"
            rows.append({"file": f, "column": c, "dtype": str(s.dtype), "rows": len(d), "missing": int(s.isna().sum()), "example": ex,
                         "description": desc, "unit_or_notes": unit, "status": status(f)})
        print(f"{f}: {len(d.columns)} columns, {len(d):,} rows")
    out = pd.DataFrame(rows)
    out.to_csv(OUT, index=False)
    print(f"wrote {OUT.relative_to(REPO)}: {len(out)} rows; uncurated: {(out.description == 'see producing script').sum()}")


if __name__ == "__main__":
    main()
