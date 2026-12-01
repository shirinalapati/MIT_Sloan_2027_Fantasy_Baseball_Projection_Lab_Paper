/**
 * Zod schemas for every JSON file in public/data.
 *
 * Objects are `.strict()`: an unknown key or a missing required key is a validation error.
 * `z.number()` rejects NaN; `.finite()` also rejects ±Infinity.
 *
 * These schemas run at build time (scripts/validate-data.ts, wired to `prebuild`) and in the
 * unit tests. The browser bundle imports only the inferred *types*, so zod is not shipped.
 */
import { z } from 'zod';

const num = z.number().finite();
const int = z.number().int();
const nonNegInt = int.nonnegative();
const posInt = int.positive();
const share = num.min(0).max(1);
const corr = num.min(-1).max(1);
const text = z.string().min(1);

// ---------------------------------------------------------------- enumerations
export const EVALUATION_VERDICTS = [
  'Projection',
  'Diagnostic',
  'Exclude',
  'Context',
  'Augmented Projection',
  'Insufficient Evidence',
] as const;
export const evaluationVerdict = z.enum(EVALUATION_VERDICTS);

export const FANTASY_VERDICTS = [
  'adds information',
  'gain not robust to multiplicity',
  'no detectable gain',
  'harmful',
  'directional gain (exploratory; CI excludes 0)',
] as const;
export const fantasyVerdict = z.enum(FANTASY_VERDICTS);

export const FANTASY_KINDS = [
  'target_forecast_added',
  'admitted_vs_history_target_forecast',
  'joint_target_forecasts',
  'joint_admitted_vs_history',
  'direct_metric_added',
] as const;

export const FANTASY_SAMPLES = ['2021-2025 pooled (primary)', '2026 (exploratory)'] as const;

/** Outcome ids the fantasy pipeline can emit (fb03_bridge.py UNITS map, plus the 2026-capable points outcomes). */
export const KNOWN_FANTASY_OUTCOMES = [
  'R', 'HR', 'RBI', 'SB', 'AVG', 'AB', 'H', 'VAL_H', 'PTS_H',
  'W', 'SV', 'K', 'ERA', 'WHIP', 'IP', 'VAL_P', 'PTS_P',
] as const;

export const COMPARISON_SAMPLES = ['outer years 2021-2025 (nested)', '2026 (frozen-in-workflow, exploratory)'] as const;
export const COMPARISON_COHORTS = [
  'retrospective (canonical rule)',
  'prospective (2025 eligibility, any 2026 label)',
] as const;

export const CASE_SELECTIONS = ['largest increase', 'largest decrease', 'random sample (seed 42)'] as const;

/** `SET|estimator`, where SET is a named feature set or the history baseline plus one metric. */
export const MODEL_ID_RE = /^(B0|ADM|KS|FIX|UNI|FAM|CORR|B0\+[a-z0-9_]+)\|(ridge|ridge_tuned|enet|lgbm|rf)$/;
const modelId = z.string().regex(MODEL_ID_RE, 'model id must look like SET|estimator');

// ---------------------------------------------------------------- meta.json
export const metaSchema = z
  .object({
    schema_version: text,
    generated_at: text,
    paper: z.object({ title: text, venue: text }).strict(),
    provenance: z.object({ psl_research_root: text, fantasy_protocol_commit: text }).strict(),
    evidence_tiers: z
      .object({
        historical: text,
        'historical-2026': text,
        exploratory_fantasy: text,
        illustrative: text,
      })
      .strict(),
    ci_definition: text,
    sources_sha256: z.record(z.string().regex(/^[0-9a-f]{64}$/, 'sha256 must be 64 lowercase hex characters')),
  })
  .strict();

// ---------------------------------------------------------------- targets.json
export const targetSchema = z
  .object({
    id: text,
    short: text,
    label: text,
    group: z.enum(['hitter', 'pitcher']),
    unit: text,
    definition: text,
    denominator: text,
    eligibility: text,
    weight: text,
    baseline: text,
    why: text,
    fantasy_link: text,
    not_established: text,
    n_candidates: nonNegInt,
    n_player_seasons: posInt,
  })
  .strict();
export const targetsSchema = z.array(targetSchema).min(1);

// ---------------------------------------------------------------- metrics.json
export const metricSchema = z
  .object({
    id: text,
    description: text,
    family: text,
    role: z.enum(['skill', 'demographic', 'environment']),
    process_flag: z.boolean(),
    player_types: z.array(z.enum(['hitter', 'pitcher'])).min(1),
  })
  .strict();
export const metricsSchema = z.array(metricSchema).min(1);

// ---------------------------------------------------------------- evaluations.json
export const evaluationSchema = z
  .object({
    target: text,
    metric: text,
    family: text,
    verdict: evaluationVerdict,
    reason_code: text,
    rationale: text,
    verdict_basis: text,
    delta_rmse: num,
    delta_pct: num,
    ci_low_pct: num,
    ci_high_pct: num,
    baseline_rmse: num.positive(),
    folds_improved_share: share,
    n_folds: posInt,
    fold_deltas_pct: z.array(z.object({ year: int, delta_pct: num }).strict()).min(1),
    reliability_r: corr.nullable(),
    coverage: share,
    coef_sign_changes: nonNegInt,
    max_corr_with_baseline: corr.nullable(),
    max_corr_partner: text.nullable(),
    family_redundant: z.boolean(),
    family_representative: z.boolean(),
    n_player_seasons: posInt,
    subgroups: z.array(z.object({ name: text, n: nonNegInt, delta_pct: num }).strict()),
    nested_verdicts: z
      .object({
        '2021': evaluationVerdict,
        '2022': evaluationVerdict,
        '2023': evaluationVerdict,
        '2024': evaluationVerdict,
        '2025': evaluationVerdict,
        '2026': evaluationVerdict,
      })
      .strict(),
    nested_projection_count_2021_2025: int.min(0).max(5),
    nested_projection_2026_window: z.boolean(),
    evidence_tier: z.enum(['historical', 'historical-2026']),
    seasons: text,
  })
  .strict();
export const evaluationsSchema = z.array(evaluationSchema).min(1);

// ---------------------------------------------------------------- model_comparisons.json
export const comparisonSchema = z
  .object({
    target: text,
    comparison: text,
    cohort: z.enum(COMPARISON_COHORTS).optional(),
    model_a: modelId,
    model_b: modelId,
    delta_rmse: num,
    delta_pct: num,
    ci_low_pct: num.nullable(),
    ci_high_pct: num.nullable(),
    years_a_better: nonNegInt.optional(),
    n_years: posInt.optional(),
    n_rows: posInt,
    n_players: posInt,
    sample: z.enum(COMPARISON_SAMPLES),
    evidence_tier: z.enum(['historical', 'historical-2026']),
  })
  .strict();
export const perYearSchema = z
  .object({
    study_id: text,
    model_id: modelId,
    outer_year: int,
    n: posInt,
    wrmse: num.positive(),
    rmse_unweighted: num.positive(),
    mae_unweighted: num.positive(),
  })
  .strict();
export const modelComparisonsSchema = z
  .object({
    comparisons: z.array(comparisonSchema).min(1),
    per_year: z.array(perYearSchema).min(1),
  })
  .strict();

// ---------------------------------------------------------------- q1_pooled.json
/**
 * Pooled 2019–25 player-cluster bootstrap results for the 208 Question 1 evaluations (the estimand the
 * paper reports), exported by app/scripts/export-q1-pooled.mjs from the canonical multiplicity file.
 * The plain-language pages show this estimate with its own interval; evaluations.json keeps the
 * published seven-fold average, which has no interval of its own.
 */
export const q1PooledRowSchema = z
  .object({
    target: text,
    metric: text,
    verdict: evaluationVerdict,
    pooled_delta_rmse: num,
    pooled_ci_low: num,
    pooled_ci_high: num,
    pooled_base_rmse: num.positive().nullable(),
    pooled_pct: num,
    pooled_ci_low_pct: num.nullable(),
    pooled_ci_high_pct: num.nullable(),
    p_one_sided: share,
    q_bh_all: share,
    q_bh_within_target: share,
    holm_p_flagship: share.nullable(),
    flagship: text.nullable(),
    fold_mean_delta_rmse: num,
    n_rows: posInt,
    n_players: posInt,
    n_boot: posInt,
  })
  .strict();
export const q1PooledSchema = z
  .object({
    source: z.object({ path: text, sha256: z.string().regex(/^[0-9a-f]{64}$/), research_root: text }).strict(),
    estimand: text,
    rows: z.array(q1PooledRowSchema).min(1),
  })
  .strict();

// ---------------------------------------------------------------- flagships.json
/** "−2.44 [−3.60, −1.35]" written with ASCII signs, e.g. "-2.44 [-3.60, -1.35]" or "+0.72 [-0.49, +1.82]". */
export const CI_STRING_RE = /^([+-]?\d+(?:\.\d+)?) \[([+-]?\d+(?:\.\d+)?), ([+-]?\d+(?:\.\d+)?)\]$/;
const ciString = z.string().regex(CI_STRING_RE, 'expected "estimate [low, high]"');
export const flagshipSchema = z
  .object({
    Hypothesis: text,
    Contrast: text,
    'Published ΔRMSE (mean of 7 folds)': num,
    '2019–25 pooled, % [cluster CI]': ciString,
    'Holm-adjusted p (H1–H6)': share.nullable(),
    'BH q (all 208)': share,
    'Nested 2021–25, %': ciString,
    '2026 holdout, %': ciString,
    '2026 n': posInt,
  })
  .strict();
export const flagshipsSchema = z.array(flagshipSchema).min(1);

// ---------------------------------------------------------------- casebook.json
export const caseSchema = z
  .object({
    contrast: text,
    target: text,
    metric: text,
    selection: z.enum(CASE_SELECTIONS),
    player: text,
    feature_season: int,
    outcome_season: int,
    metric_value: num,
    forecast_without: num,
    forecast_with: num,
    observed: num,
    forecast_change: num,
    abs_error_change: num,
    improved: z.boolean(),
  })
  .strict();
export const cohortEffectSchema = z
  .object({
    contrast: text,
    cohort: text,
    n: posInt,
    mean_feature: num,
    mean_forecast_change: num,
    mean_actual_minus_base: num,
    delta_rmse: num,
    ci_low: num,
    ci_high: num,
    share_improved: share,
  })
  .strict();
export const unitTranslationSchema = z
  .object({
    contrast: text,
    target_unit: text,
    n: posInt,
    rmse_base: num.positive(),
    rmse_aug: num.positive(),
    delta_rmse: num,
    ci_low: num,
    ci_high: num,
    pct: num,
    translated_delta: num,
    translation: text,
    median_abs_forecast_change: num.nonnegative(),
    p90_abs_forecast_change: num.nonnegative(),
    share_improved_abs_error: share,
  })
  .strict();
export const casebookSchema = z
  .object({
    cases: z.array(caseSchema).min(1),
    cohorts: z.array(cohortEffectSchema),
    unit_translation: z.array(unitTranslationSchema),
    selection_note: text,
  })
  .strict();

// ---------------------------------------------------------------- fantasy.json
export const fantasyResultSchema = z
  .object({
    group: z.enum(['hitter', 'pitcher']),
    outcome: z.enum(KNOWN_FANTASY_OUTCOMES),
    units: text,
    kind: z.enum(FANTASY_KINDS),
    target: text,
    base: text,
    aug: text,
    family: z.string().regex(/^(primary|secondary(_[a-z0-9_]+)?)$/, 'family must be primary or secondary_*'),
    sample: z.enum(FANTASY_SAMPLES),
    n_rows: posInt,
    n_players: posInt,
    rmse_base: num.nonnegative(),
    rmse_aug: num.nonnegative(),
    delta_rmse: num,
    delta_pct: num,
    ci_low_pct: num,
    ci_high_pct: num,
    season_block_ci_low_pct: num.nullable(),
    season_block_ci_high_pct: num.nullable(),
    mae_base: num.nonnegative(),
    mae_aug: num.nonnegative(),
    p_two_sided: share,
    p_adjusted: share.nullable(),
    adjustment: text.nullable(),
    years_improved: nonNegInt,
    n_years: posInt,
    verdict: fantasyVerdict,
  })
  .strict();
export const fantasyByYearSchema = z
  .object({
    group: z.enum(['hitter', 'pitcher']),
    outcome: z.enum(KNOWN_FANTASY_OUTCOMES),
    kind: z.enum(FANTASY_KINDS),
    target: text,
    base: text,
    aug: text,
    sample: z.enum(FANTASY_SAMPLES),
    outcome_season: int,
    n: posInt,
    delta_pct: num,
  })
  .strict();
export const level1Schema = z
  .object({
    group: z.enum(['hitter', 'pitcher']),
    target_forecast: text,
    fantasy_outcome: z.enum(KNOWN_FANTASY_OUTCOMES),
    n_2021_2025: posInt,
    spearman_2021_2025: corr,
    ci_low: corr,
    ci_high: corr,
    rho_2021: corr.nullable(),
    rho_2022: corr.nullable(),
    rho_2023: corr.nullable(),
    rho_2024: corr.nullable(),
    rho_2025: corr.nullable(),
    rho_2026: corr.nullable(),
    note: text,
  })
  .strict();
export const fantasyCohortSchema = z
  .object({
    player_group: z.enum(['hitter', 'pitcher']),
    outcome_season: int,
    pool_size: posInt,
    share_any_T_appearance: share,
    share_zero_counting_outcome: share,
    'share_meeting_canonical_t+1_rule': share.nullable(),
    share_meeting_rate_floor: share,
    status: z.enum(['training only', 'primary', 'exploratory']),
  })
  .strict();
export const decisionSchema = z
  .object({
    group: z.enum(['hitter', 'pitcher']),
    format: text,
    k: posInt,
    league_size_equivalent: text.nullable(),
    mean_realized_value_of_picks_base: num,
    mean_realized_value_of_picks_aug: num,
    delta_mean_realized_value: num,
    ci_low: num,
    ci_high: num,
    seasons_aug_better: nonNegInt.nullable(),
    spearman_base: corr,
    spearman_aug: corr,
    delta_spearman: num,
    spearman_ci_low: num,
    spearman_ci_high: num,
    topk_overlap_base: share,
    topk_overlap_aug: share,
    sample: text,
  })
  .strict();
export const fantasySchema = z
  .object({
    results: z.array(fantasyResultSchema).min(1),
    by_year: z.array(fantasyByYearSchema),
    level1: z.array(level1Schema),
    cohorts: z.array(fantasyCohortSchema),
    decision: z.array(decisionSchema),
    protocol: text,
  })
  .strict();

// ---------------------------------------------------------------- scoring.json (optional)
/**
 * scoring.json is a direct dump of the research repo's scoring_weights.json. The research
 * pipeline (fb03_bridge.py) reads `batters` and `pitchers` as {stat: weight}; everything else is
 * provenance metadata (source, date, ...), which is allowed but not interpreted.
 */
export const scoringSchema = z
  .object({
    batters: z.record(num),
    pitchers: z.record(num),
  })
  .passthrough();

// ---------------------------------------------------------------- direct_targets.json (Question 2)
/**
 * Question 2: the same admission procedure applied directly to four fantasy categories
 * (HR, SB, ERA, WHIP). Written by sloan2027_fantasy/two_question/experiments/tq10_export_app.py.
 * Its 201 metric × target evaluations are counted separately from the 208 in evaluations.json.
 */
export const DT_FAMILIES = ['primary', 'secondary', 'descriptive', 'sensitivity'] as const;
/** Registered verdict language (protocol §10.7). Descriptive and sensitivity rows carry no verdict (""). */
export const DT_VERDICTS = ['adds information (player level)', 'no detectable difference', 'worse (player level)'] as const;
export const DT_ELIGIBILITY_STATUSES = [
  'evaluated',
  'excluded_baseline_member',
  'excluded_target_alias',
  'excluded_context_role',
  'excluded_family_screen',
  'excluded_infeasible',
  'excluded_catalog_scope',
] as const;
export const DT_COHORT_STATUSES = ['training only', 'primary', 'retrospective exploratory'] as const;

const sha256Hex = z.string().regex(/^[0-9a-f]{64}$/, 'sha256 must be 64 lowercase hex characters');
const playerGroup = z.enum(['hitter', 'pitcher']);

export const dtMetaSchema = z
  .object({
    built_utc: text,
    repo_head_at_export: text,
    protocol: z.object({ file: text, registered_commit: text, amendments: z.array(text) }).strict(),
    primary_years: text,
    exploratory_years: text,
    multiplicity: text,
    interval: text,
    model_names: z.record(text),
    source_files: z.array(z.object({ key: text, path: text, sha256: sha256Hex }).strict()).min(1),
    tiers: z.array(text).min(1),
    n_new_evaluations: posInt,
  })
  .strict();

export const dtTargetSchema = z
  .object({
    id: text,
    label: text,
    unit: text,
    group: playerGroup,
    definition: text,
    cohort: text,
    missing_policy: text,
    weights: text,
    baseline_features: z.array(text).min(1),
    simple_baseline_features: z.array(text).min(1),
    primary_bridge: text,
    bridge_label: text,
    n_candidates_evaluated: posInt,
    why_chosen: text,
    what_it_misses: text,
  })
  .strict();

export const dtCohortSchema = z
  .object({
    player_group: playerGroup,
    outcome_season: int,
    pool_rows: posInt,
    returned_share: share,
    status: z.enum(DT_COHORT_STATUSES),
    zero_hr_share: share.nullable(),
    zero_sb_share: share.nullable(),
    mean_hr: num.nonnegative().nullable(),
    mean_sb: num.nonnegative().nullable(),
    cov_up_woba: share.nullable(),
    cov_up_br: share.nullable(),
    cov_up_fld: share.nullable(),
    cov_up_hwar: share.nullable(),
    ratio_cohort_rows: num.nonnegative().nullable(),
    attrition_share_ip_lt_20: share.nullable(),
    ip_weighted_era: num.nonnegative().nullable(),
    cov_up_fip: share.nullable(),
    cov_up_pwar: share.nullable(),
  })
  .strict();

export const dtAttritionSchema = z
  .object({
    outcome_season: int,
    pool: posInt,
    ip_ge_20: nonNegInt,
    attrition_share: share,
    no_mlb_innings_share: share,
    mean_A_forecast_era_retained: num,
    mean_A_forecast_era_attrited: num,
    mean_A_forecast_whip_retained: num,
    mean_A_forecast_whip_attrited: num,
    starter_share_retained: share,
    starter_share_attrited: share,
    mean_age_retained: num,
    mean_age_attrited: num,
  })
  .strict();

export const dtComparisonSchema = z
  .object({
    target: text,
    comparison: text,
    model_a: text,
    model_b: text,
    model_a_name: text,
    model_b_name: text,
    family: z.enum(DT_FAMILIES),
    variant: text,
    unit: text,
    years: text,
    rmse_a: num.positive(),
    rmse_b: num.positive(),
    delta_rmse: num,
    delta_pct: num,
    ci_low_pct: num,
    ci_high_pct: num,
    mae_a: num.positive(),
    mae_b: num.positive(),
    delta_mae: num,
    p_two_sided: share,
    p_adj: share.nullable(),
    adjustment: text,
    verdict: z.union([z.enum(DT_VERDICTS), z.literal('')]),
    seasons_improved: nonNegInt,
    n_seasons: posInt,
    season_t_low_pct: num,
    season_t_high_pct: num,
    loso_min_pct: num,
    loso_max_pct: num,
    n_rows: posInt,
    n_players: posInt,
    weights: text,
    tier: text,
  })
  .strict();

export const dtRetro2026Schema = z
  .object({
    target: text,
    comparison: text,
    unit: text,
    outcome_season: int,
    rmse_a: num.positive(),
    rmse_b: num.positive(),
    delta_rmse: num,
    delta_pct: num,
    ci_low_pct: num,
    ci_high_pct: num,
    delta_mae: num,
    n_rows: posInt,
    n_players: posInt,
    ci_type: text,
    tier: text,
    // Must be null (checked in validate.ts): 2026 is exploratory and gets no p-values.
    p_value: share.nullable(),
  })
  .strict();

export const dtPerSeasonSchema = z
  .object({
    target: text,
    comparison: text,
    season: int,
    n: posInt,
    delta: num,
    delta_pct: num,
    exploratory: z.boolean(),
  })
  .strict();

export const dtPerYearRmseSchema = z
  .object({
    target: text,
    model_id: text,
    outcome_season: int,
    n: posInt,
    wrmse: num.positive(),
    mae: num.positive(),
    tier: text,
  })
  .strict();

export const dtUnitsSchema = z
  .object({
    target: text,
    comparison: text,
    unit: text,
    n_rows: posInt,
    rmse_b: num.positive(),
    rmse_a: num.positive(),
    mae_b: num.positive(),
    mae_a: num.positive(),
    outcome_mean: num,
    outcome_sd: num.nonnegative(),
    abs_shift_median: num.nonnegative(),
    abs_shift_q25: num.nonnegative(),
    abs_shift_q75: num.nonnegative(),
    abs_shift_p90: num.nonnegative(),
    abs_shift_max: num.nonnegative(),
    mean_signed_shift: num,
    share_helped: share,
    share_hurt: share,
    share_unchanged: share,
    mean_abs_error_change_when_helped: num,
    mean_abs_error_change_when_hurt: num,
  })
  .strict();

export const dtAdmittedSchema = z
  .object({
    target: text,
    window_T: int,
    n_train: posInt,
    n_candidates: posInt,
    selected: z.array(text),
    tier: text,
  })
  .strict();

export const dtEvaluationSchema = z
  .object({
    target: text,
    window_T: int,
    feature: text,
    family: text,
    verdict: evaluationVerdict,
    rationale: text.nullable(),
    delta_pct_of_baseline: num.nullable(),
    /** Mean baseline RMSE over the window's inner test seasons, in the category's units (same rows as the percentage). */
    baseline_rmse: num.nullable(),
    /** Mean change in RMSE from adding this one metric, same folds; delta_pct_of_baseline = 100 × this / baseline_rmse. */
    oos_rmse_delta: num.nullable(),
    folds_improved: share.nullable(),
    n_folds: posInt.nullable(),
    coverage: share,
    reliability_pearson: corr.nullable(),
    coef_sign_changes: nonNegInt.nullable(),
    max_corr_partner: text.nullable(),
    history_derivative: z.boolean(),
    selected: z.boolean(),
  })
  .strict();

export const dtEligibilitySchema = z
  .object({
    target: text,
    metric: text,
    family: text,
    role: z.enum(['skill', 'demographic', 'environment']),
    status: z.enum(DT_ELIGIBILITY_STATUSES),
    reason: text.nullable(),
    history_derivative: z.boolean(),
    pool_coverage: share,
    description: text,
  })
  .strict();

export const dtCaseSchema = z
  .object({
    target: text,
    selection: text,
    player: text,
    mlbam_id: posInt,
    feature_season: int,
    outcome_season: int,
    lead_metric: text,
    lead_metric_value: num,
    lead_metric_pool_percentile: num.min(0).max(100),
    admitted_metrics_in_window: z.string(),
    history_context: text,
    baseline_forecast: num,
    direct_forecast: num,
    realised: num,
    signed_shift: num,
    abs_error_baseline: num.nonnegative(),
    abs_error_direct: num.nonnegative(),
    signed_change_abs_error: num,
    helped: z.boolean(),
    unit: text,
    mechanism: text,
    what_it_misses: text,
    repeated_player_note: text.nullable(),
  })
  .strict();

export const dtDecisionSeasonSchema = z
  .object({
    outcome_season: int,
    group: playerGroup,
    policy: text,
    pool: posInt,
    top_n: posInt,
    realised_value_selected: num,
    mean_realised_z_selected: num,
    spearman_proj_vs_realised: corr,
    share_selected_with_zero_outcome: share,
    realised_hr_selected: num.nullable(),
    realised_sb_selected: num.nullable(),
    overlap_with_A_top_n: nonNegInt,
    realised_runs_saved_selected: num.nullable(),
    realised_baserunners_saved_selected: num.nullable(),
    realised_ip_selected: num.nullable(),
    tier: text,
  })
  .strict();

export const dtDecisionSummarySchema = z
  .object({
    group: playerGroup,
    policy: text,
    vs: text,
    mean_diff_realised_value: num,
    t_low: num,
    t_high: num,
    mean_diff_hr: num.nullable(),
    mean_diff_sb: num.nullable(),
    seasons_better: nonNegInt,
    seasons_worse: nonNegInt,
    per_season_diff: text,
    mean_spearman_policy: corr,
    mean_spearman_A: corr,
    mean_overlap_with_A: num.nonnegative(),
    top_n: posInt,
    unit: text,
    interval: text,
    mean_diff_runs_saved: num.nullable(),
    mean_diff_baserunners_saved: num.nullable(),
    mean_diff_ip: num.nullable(),
  })
  .strict();

export const dtPosthocSchema = z
  .object({
    target: text,
    comparison: text,
    rmse_a: num.positive(),
    rmse_b: num.positive(),
    delta_rmse: num,
    delta_pct: num,
    ci_low_pct: num,
    ci_high_pct: num,
    delta_mae: num,
    n_rows: posInt,
    status: text,
    note: text.nullable(),
  })
  .strict();

export const directTargetsSchema = z
  .object({
    meta: dtMetaSchema,
    targets: z.array(dtTargetSchema).min(1),
    cohorts: z.array(dtCohortSchema),
    attrition: z.array(dtAttritionSchema),
    comparisons: z.array(dtComparisonSchema).min(1),
    retrospective_2026: z.array(dtRetro2026Schema),
    per_season: z.array(dtPerSeasonSchema),
    per_year_rmse: z.array(dtPerYearRmseSchema),
    units: z.array(dtUnitsSchema),
    admitted: z.array(dtAdmittedSchema),
    evaluations: z.array(dtEvaluationSchema),
    eligibility: z.array(dtEligibilitySchema),
    cases: z.array(dtCaseSchema),
    decision: z
      .object({
        per_season: z.array(dtDecisionSeasonSchema),
        summary: z.array(dtDecisionSummarySchema),
        note: text,
      })
      .strict(),
    posthoc: z.array(dtPosthocSchema),
    negative_findings_md: text,
  })
  .strict();

export type Meta = z.infer<typeof metaSchema>;
export type Target = z.infer<typeof targetSchema>;
export type Metric = z.infer<typeof metricSchema>;
export type Evaluation = z.infer<typeof evaluationSchema>;
export type EvaluationVerdict = z.infer<typeof evaluationVerdict>;
export type Comparison = z.infer<typeof comparisonSchema>;
export type PerYear = z.infer<typeof perYearSchema>;
export type ModelComparisons = z.infer<typeof modelComparisonsSchema>;
export type Flagship = z.infer<typeof flagshipSchema>;
export type Case = z.infer<typeof caseSchema>;
export type CohortEffect = z.infer<typeof cohortEffectSchema>;
export type UnitTranslation = z.infer<typeof unitTranslationSchema>;
export type Casebook = z.infer<typeof casebookSchema>;
export type FantasyResult = z.infer<typeof fantasyResultSchema>;
export type FantasyByYear = z.infer<typeof fantasyByYearSchema>;
export type Level1 = z.infer<typeof level1Schema>;
export type FantasyCohort = z.infer<typeof fantasyCohortSchema>;
export type Decision = z.infer<typeof decisionSchema>;
export type Fantasy = z.infer<typeof fantasySchema>;
export type FantasyVerdict = z.infer<typeof fantasyVerdict>;
export type FantasyKind = (typeof FANTASY_KINDS)[number];
export type FantasySample = (typeof FANTASY_SAMPLES)[number];
export type FantasyOutcome = (typeof KNOWN_FANTASY_OUTCOMES)[number];
export type CaseSelection = (typeof CASE_SELECTIONS)[number];
export type Scoring = z.infer<typeof scoringSchema>;
export type DirectTargets = z.infer<typeof directTargetsSchema>;
export type Q1Pooled = z.infer<typeof q1PooledSchema>;
export type Q1PooledRow = z.infer<typeof q1PooledRowSchema>;
export type DtMeta = z.infer<typeof dtMetaSchema>;
export type DtTarget = z.infer<typeof dtTargetSchema>;
export type DtCohort = z.infer<typeof dtCohortSchema>;
export type DtAttrition = z.infer<typeof dtAttritionSchema>;
export type DtComparison = z.infer<typeof dtComparisonSchema>;
export type DtRetro2026 = z.infer<typeof dtRetro2026Schema>;
export type DtPerSeason = z.infer<typeof dtPerSeasonSchema>;
export type DtPerYearRmse = z.infer<typeof dtPerYearRmseSchema>;
export type DtUnits = z.infer<typeof dtUnitsSchema>;
export type DtAdmitted = z.infer<typeof dtAdmittedSchema>;
export type DtEvaluation = z.infer<typeof dtEvaluationSchema>;
export type DtEligibility = z.infer<typeof dtEligibilitySchema>;
export type DtCase = z.infer<typeof dtCaseSchema>;
export type DtDecisionSeason = z.infer<typeof dtDecisionSeasonSchema>;
export type DtDecisionSummary = z.infer<typeof dtDecisionSummarySchema>;
export type DtPosthoc = z.infer<typeof dtPosthocSchema>;
export type DtVerdict = (typeof DT_VERDICTS)[number];
export type DtFamily = (typeof DT_FAMILIES)[number];
export type DtEligibilityStatus = (typeof DT_ELIGIBILITY_STATUSES)[number];
