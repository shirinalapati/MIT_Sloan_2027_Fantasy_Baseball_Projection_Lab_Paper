/**
 * Cross-file data validation. Pure TypeScript (no DOM, no Node APIs) so it runs in the
 * build-time script, in Vitest, and anywhere else.
 */
import type { ZodError, ZodTypeAny } from 'zod';
import {
  CI_STRING_RE,
  casebookSchema,
  directTargetsSchema,
  evaluationsSchema,
  fantasySchema,
  flagshipsSchema,
  metaSchema,
  metricsSchema,
  modelComparisonsSchema,
  scoringSchema,
  targetsSchema,
  type Casebook,
  type DirectTargets,
  type DtComparison,
  type Evaluation,
  type Fantasy,
  type FantasyResult,
  type Flagship,
  type Meta,
  type Metric,
  type ModelComparisons,
  type Target,
  q1PooledSchema,
  type Q1Pooled,
} from './schemas';
import {
  DIRECT_CASE_COUNT,
  DIRECT_PRIMARY_COMPARISONS,
  DIRECT_PRIMARY_FAMILY_SIZE,
  DIRECT_TARGET_IDS,
  FANTASY_TARGET_ALIASES,
  TARGET_IDS,
} from './constants';
import { isPinnedCiException } from './knownExceptions';

export const REQUIRED_FILES = [
  'meta',
  'targets',
  'metrics',
  'evaluations',
  'model_comparisons',
  'flagships',
  'casebook',
  'fantasy',
  'direct_targets',
  'q1_pooled',
] as const;
export const OPTIONAL_FILES = ['scoring'] as const;
export type DataFileName = (typeof REQUIRED_FILES)[number] | (typeof OPTIONAL_FILES)[number];

export interface ValidationReport {
  errors: string[];
  warnings: string[];
  notes: string[];
}

const SCHEMAS: Record<DataFileName, ZodTypeAny> = {
  meta: metaSchema,
  targets: targetsSchema,
  metrics: metricsSchema,
  evaluations: evaluationsSchema,
  model_comparisons: modelComparisonsSchema,
  flagships: flagshipsSchema,
  casebook: casebookSchema,
  fantasy: fantasySchema,
  direct_targets: directTargetsSchema,
  q1_pooled: q1PooledSchema,
  scoring: scoringSchema,
};

const MAX_ISSUES_PER_FILE = 25;

function zodIssues(file: string, err: ZodError): string[] {
  const out = err.issues.slice(0, MAX_ISSUES_PER_FILE).map((i) => {
    const where = i.path.length ? i.path.join('.') : '(root)';
    const extra =
      i.code === 'unrecognized_keys' ? ` (${(i as { keys?: string[] }).keys?.join(', ')})` : '';
    return `${file}.json: ${where}: ${i.message}${extra}`;
  });
  if (err.issues.length > MAX_ISSUES_PER_FILE) {
    out.push(`${file}.json: ... ${err.issues.length - MAX_ISSUES_PER_FILE} more schema issues`);
  }
  return out;
}

/** True when lo <= est <= hi (with a tiny tolerance for float rounding in the source files). */
export function brackets(lo: number, est: number, hi: number, tol = 1e-9): boolean {
  return lo - tol <= est && est <= hi + tol;
}

/** Parse "est [lo, hi]" strings used in flagships.json. */
export function parseCiString(s: string): { est: number; lo: number; hi: number } | null {
  const m = CI_STRING_RE.exec(s);
  if (!m) return null;
  return { est: Number(m[1]), lo: Number(m[2]), hi: Number(m[3]) };
}

/** Expected fantasy verdict under the pre-registered protocol rule (experiment_protocol.md §7). */
export function expectedFantasyVerdict(r: Pick<FantasyResult, 'ci_low_pct' | 'ci_high_pct' | 'p_adjusted' | 'sample'>): string {
  if (r.ci_low_pct > 0) return 'harmful';
  if (r.ci_high_pct < 0) {
    if (r.sample === '2026 (exploratory)') return 'directional gain (exploratory; CI excludes 0)';
    return r.p_adjusted !== null && r.p_adjusted < 0.05 ? 'adds information' : 'gain not robust to multiplicity';
  }
  return 'no detectable gain';
}

/**
 * Expected Question 2 verdict under the registered rule (direct_fantasy_targets_v1.md §10.7):
 * adjusted p < 0.05 and Δ < 0 → adds information; adjusted p < 0.05 and Δ > 0 → worse;
 * otherwise no detectable difference.
 */
export function expectedDirectVerdict(r: Pick<DtComparison, 'p_adj' | 'delta_pct'>): string {
  if (r.p_adj !== null && r.p_adj < 0.05) {
    if (r.delta_pct < 0) return 'adds information (player level)';
    if (r.delta_pct > 0) return 'worse (player level)';
  }
  return 'no detectable difference';
}

/** Model codes inside a comparison label such as "C|alpha1 vs A|alpha1" or "KS_enet vs C". */
export function directModelCodes(comparison: string): string[] {
  return comparison.split(' vs ').map((s) => s.split('|')[0].trim());
}

/**
 * Integrity checks for direct_targets.json (Question 2). `metricIds`, when given, is the
 * metrics.json catalog: every evaluated feature must be a catalog metric.
 */
export function validateDirectTargets(
  dt: DirectTargets,
  ctx: { metricIds?: Map<string, Metric> } = {},
): { errors: string[]; notes: string[] } {
  const F = 'direct_targets.json';
  const errors: string[] = [];
  const notes: string[] = [];

  // ------------------------------------------------------------ targets
  const ids = new Set<string>();
  dt.targets.forEach((t, i) => {
    if (ids.has(t.id)) errors.push(`${F} targets[${i}]: duplicate target id "${t.id}"`);
    ids.add(t.id);
  });
  if (dt.targets.length !== DIRECT_TARGET_IDS.length) {
    errors.push(`${F}: expected ${DIRECT_TARGET_IDS.length} targets (${DIRECT_TARGET_IDS.join(', ')}), found ${dt.targets.length}`);
  }
  for (const id of DIRECT_TARGET_IDS) {
    if (!ids.has(id)) errors.push(`${F}: registered category "${id}" is missing from targets`);
  }
  const known = (id: string) => ids.has(id);
  const unknown = (at: string, id: string) => errors.push(`${at}: target "${id}" is not in direct_targets.json targets`);

  // ------------------------------------------------------------ meta
  const sourceKeys = new Set<string>();
  dt.meta.source_files.forEach((s, i) => {
    if (sourceKeys.has(s.key)) errors.push(`${F} meta.source_files[${i}]: duplicate key "${s.key}"`);
    sourceKeys.add(s.key);
  });
  const nCandidates = dt.targets.reduce((s, t) => s + t.n_candidates_evaluated, 0);
  if (nCandidates !== dt.meta.n_new_evaluations) {
    errors.push(`${F}: meta.n_new_evaluations is ${dt.meta.n_new_evaluations} but the targets list ${nCandidates} evaluated candidates`);
  }

  // ------------------------------------------------------------ model comparisons
  const primaryMain = dt.comparisons.filter((c) => c.family === 'primary' && c.variant === 'main');
  if (primaryMain.length !== DIRECT_PRIMARY_FAMILY_SIZE) {
    errors.push(`${F}: expected exactly ${DIRECT_PRIMARY_FAMILY_SIZE} primary comparisons (variant "main"), found ${primaryMain.length}`);
  }
  const seenComparison = new Set<string>();
  dt.comparisons.forEach((c, i) => {
    const at = `${F} comparisons[${i}] (${c.target}: ${c.comparison}, ${c.family}${c.variant === 'main' ? '' : `, ${c.variant}`})`;
    if (!known(c.target)) unknown(at, c.target);
    const key = [c.target, c.comparison, c.family, c.variant].join('|');
    if (seenComparison.has(key)) errors.push(`${at}: duplicate comparison row`);
    seenComparison.add(key);
    if (c.ci_low_pct > c.ci_high_pct) errors.push(`${at}: CI low ${c.ci_low_pct} > CI high ${c.ci_high_pct}`);
    if (c.seasons_improved > c.n_seasons) errors.push(`${at}: seasons_improved > n_seasons`);
    const confirmatory = c.family === 'primary' || c.family === 'secondary';
    if (confirmatory) {
      if (!brackets(c.ci_low_pct, c.delta_pct, c.ci_high_pct)) {
        errors.push(`${at}: CI [${c.ci_low_pct}, ${c.ci_high_pct}] does not bracket the point estimate ${c.delta_pct}`);
      }
      if (c.p_adj === null) errors.push(`${at}: ${c.family} comparisons need an adjusted p-value (p_adj is null)`);
      const expected = expectedDirectVerdict(c);
      if (c.verdict !== expected) errors.push(`${at}: verdict "${c.verdict}" contradicts the registered rule (expected "${expected}")`);
      for (const code of directModelCodes(c.comparison)) {
        if (!(code in dt.meta.model_names)) errors.push(`${at}: model "${code}" has no name in meta.model_names`);
      }
    } else {
      if (c.p_adj !== null) errors.push(`${at}: ${c.family} rows are not confirmatory tests and must not carry an adjusted p-value`);
      if (c.verdict !== '') errors.push(`${at}: ${c.family} rows must not carry a verdict`);
    }
  });
  for (const id of ids) {
    for (const cmp of DIRECT_PRIMARY_COMPARISONS) {
      if (!primaryMain.some((c) => c.target === id && c.comparison === cmp)) {
        errors.push(`${F}: primary comparison "${cmp}" is missing for "${id}"`);
      }
    }
  }

  // ------------------------------------------------------------ 2026 (exploratory: intervals only, never p-values)
  dt.retrospective_2026.forEach((r, i) => {
    const at = `${F} retrospective_2026[${i}] (${r.target}: ${r.comparison})`;
    if (!known(r.target)) unknown(at, r.target);
    if (r.p_value !== null) errors.push(`${at}: 2026 rows are exploratory and must not carry a p-value (found ${r.p_value})`);
    if (r.outcome_season !== 2026) errors.push(`${at}: outcome_season must be 2026`);
    if (r.ci_low_pct > r.ci_high_pct || !brackets(r.ci_low_pct, r.delta_pct, r.ci_high_pct)) {
      errors.push(`${at}: CI [${r.ci_low_pct}, ${r.ci_high_pct}] does not bracket ${r.delta_pct}`);
    }
  });
  dt.per_season.forEach((p, i) => {
    const at = `${F} per_season[${i}] (${p.target}: ${p.comparison}, ${p.season})`;
    if (!known(p.target)) unknown(at, p.target);
    if (p.season === 2026 && !p.exploratory) errors.push(`${at}: the 2026 season must be flagged exploratory`);
    if (!primaryMain.some((c) => c.target === p.target && c.comparison === p.comparison)) {
      errors.push(`${at}: no matching primary comparison`);
    }
  });
  for (const c of primaryMain) {
    const seasons = dt.per_season.filter((p) => p.target === c.target && p.comparison === c.comparison && !p.exploratory);
    if (seasons.length !== c.n_seasons) continue;
    const improved = seasons.filter((p) => p.delta_pct < 0).length;
    if (improved !== c.seasons_improved) {
      errors.push(`${F} comparisons (${c.target}: ${c.comparison}): seasons_improved=${c.seasons_improved} but ${improved} per-season deltas are negative`);
    }
  }

  // ------------------------------------------------------------ eligibility and evaluations
  const eligibility = new Map<string, DirectTargets['eligibility'][number]>();
  dt.eligibility.forEach((r, i) => {
    const at = `${F} eligibility[${i}] (${r.metric} × ${r.target})`;
    if (!known(r.target)) unknown(at, r.target);
    const key = `${r.target}|${r.metric}`;
    if (eligibility.has(key)) errors.push(`${at}: duplicate metric × target row`);
    eligibility.set(key, r);
    if ((r.status === 'evaluated') !== (r.reason === null)) {
      errors.push(`${at}: an evaluated row has no exclusion reason and an excluded row needs one (status "${r.status}")`);
    }
  });
  for (const t of dt.targets) {
    const n = dt.eligibility.filter((r) => r.target === t.id && r.status === 'evaluated').length;
    if (n !== t.n_candidates_evaluated) {
      errors.push(`${F} targets (${t.id}): n_candidates_evaluated=${t.n_candidates_evaluated} but ${n} eligibility rows are "evaluated"`);
    }
  }
  const seenEvaluation = new Set<string>();
  dt.evaluations.forEach((e, i) => {
    const at = `${F} evaluations[${i}] (${e.feature} × ${e.target}, window ${e.window_T})`;
    if (!known(e.target)) unknown(at, e.target);
    const key = `${e.target}|${e.window_T}|${e.feature}`;
    if (seenEvaluation.has(key)) errors.push(`${at}: duplicate (target, window_T, feature)`);
    seenEvaluation.add(key);
    const el = eligibility.get(`${e.target}|${e.feature}`);
    if (!el) errors.push(`${at}: no eligibility record for this metric × target`);
    else if (el.status !== 'evaluated') errors.push(`${at}: eligibility status is "${el.status}", not "evaluated"`);
    if (ctx.metricIds && !ctx.metricIds.has(e.feature)) errors.push(`${at}: feature "${e.feature}" is not in metrics.json`);
    // The baseball-unit display uses these two numbers; they must reproduce the published percentage exactly.
    if (e.delta_pct_of_baseline !== null) {
      if (e.baseline_rmse === null || e.oos_rmse_delta === null) errors.push(`${at}: a percentage without its matched baseline RMSE and ΔRMSE`);
      else if (!(e.baseline_rmse > 0)) errors.push(`${at}: baseline RMSE must be positive`);
      else if (Math.abs((100 * e.oos_rmse_delta) / e.baseline_rmse - e.delta_pct_of_baseline) > 1e-3)
        errors.push(`${at}: delta_pct_of_baseline is not 100 × oos_rmse_delta / baseline_rmse`);
    }
  });
  const pairs = new Set(dt.evaluations.map((e) => `${e.target}|${e.feature}`));
  if (pairs.size !== dt.meta.n_new_evaluations) {
    errors.push(`${F}: ${pairs.size} distinct metric × target pairs are evaluated but meta.n_new_evaluations is ${dt.meta.n_new_evaluations}`);
  }
  dt.admitted.forEach((a, i) => {
    const at = `${F} admitted[${i}] (${a.target}, window ${a.window_T})`;
    if (!known(a.target)) unknown(at, a.target);
    const fromEvaluations = new Set(
      dt.evaluations.filter((e) => e.target === a.target && e.window_T === a.window_T && e.selected).map((e) => e.feature),
    );
    const listed = new Set(a.selected);
    if (fromEvaluations.size !== listed.size || [...listed].some((f) => !fromEvaluations.has(f))) {
      errors.push(`${at}: selected set [${a.selected.join(', ')}] does not match evaluations marked selected [${[...fromEvaluations].join(', ')}]`);
    }
  });

  // ------------------------------------------------------------ declared player cases
  if (dt.cases.length !== DIRECT_CASE_COUNT) {
    errors.push(`${F}: expected ${DIRECT_CASE_COUNT} declared player cases, found ${dt.cases.length}`);
  }
  dt.cases.forEach((c, i) => {
    const at = `${F} cases[${i}] (${c.player}, ${c.target})`;
    if (!known(c.target)) unknown(at, c.target);
    if (c.helped !== c.signed_change_abs_error < 0) errors.push(`${at}: "helped" disagrees with the sign of signed_change_abs_error`);
    if (c.outcome_season !== c.feature_season + 1) errors.push(`${at}: outcome_season must be feature_season + 1`);
    const tol = 1e-3;
    if (
      Math.abs(Math.abs(c.baseline_forecast - c.realised) - c.abs_error_baseline) > tol ||
      Math.abs(Math.abs(c.direct_forecast - c.realised) - c.abs_error_direct) > tol
    ) {
      errors.push(`${at}: absolute errors are inconsistent with the forecasts and the realised value`);
    }
    if (Math.abs(c.abs_error_direct - c.abs_error_baseline - c.signed_change_abs_error) > tol) {
      errors.push(`${at}: signed_change_abs_error does not equal abs_error_direct − abs_error_baseline`);
    }
    if (Math.abs(c.direct_forecast - c.baseline_forecast - c.signed_shift) > tol) {
      errors.push(`${at}: signed_shift does not equal direct_forecast − baseline_forecast`);
    }
  });

  // ------------------------------------------------------------ remaining target references and intervals
  dt.units.forEach((u, i) => !known(u.target) && unknown(`${F} units[${i}]`, u.target));
  dt.per_year_rmse.forEach((p, i) => !known(p.target) && unknown(`${F} per_year_rmse[${i}]`, p.target));
  dt.posthoc.forEach((p, i) => {
    const at = `${F} posthoc[${i}] (${p.target}: ${p.comparison})`;
    if (!known(p.target)) unknown(at, p.target);
    if (p.ci_low_pct > p.ci_high_pct || !brackets(p.ci_low_pct, p.delta_pct, p.ci_high_pct)) {
      errors.push(`${at}: CI [${p.ci_low_pct}, ${p.ci_high_pct}] does not bracket ${p.delta_pct}`);
    }
  });

  const nSecondary = dt.comparisons.filter((c) => c.family === 'secondary').length;
  notes.push(
    `${F}: ${primaryMain.length} primary comparisons (Holm), ${nSecondary} secondary (BH within target), ` +
      `${dt.retrospective_2026.length} exploratory 2026 rows without p-values, ${pairs.size} new metric × target evaluations ` +
      `(${dt.evaluations.length} window rows, counted separately from the original study), ${dt.cases.length} declared player cases`,
  );
  return { errors, notes };
}

/**
 * Validate a full dataset. `files` maps a file name (without .json) to its parsed JSON value.
 * A key that is absent means the file is missing. `parseErrors` carries JSON syntax errors
 * (for example NaN or Infinity tokens, which are not valid JSON).
 */
export function validateDataset(
  files: Partial<Record<DataFileName, unknown>>,
  parseErrors: Partial<Record<DataFileName, string>> = {},
): ValidationReport {
  const errors: string[] = [];
  const warnings: string[] = [];
  const notes: string[] = [];
  const parsed: Partial<Record<DataFileName, unknown>> = {};

  for (const name of REQUIRED_FILES) {
    if (parseErrors[name]) {
      errors.push(`${name}.json: invalid JSON (${parseErrors[name]})`);
      continue;
    }
    if (!(name in files) || files[name] === undefined) {
      errors.push(`${name}.json: missing required file`);
      continue;
    }
    const res = SCHEMAS[name].safeParse(files[name]);
    if (res.success) parsed[name] = res.data;
    else errors.push(...zodIssues(name, res.error));
  }

  for (const name of OPTIONAL_FILES) {
    if (parseErrors[name]) {
      errors.push(`${name}.json: invalid JSON (${parseErrors[name]})`);
      continue;
    }
    if (!(name in files) || files[name] === undefined) {
      notes.push(`${name}.json: not present (optional; the Value Lab falls back to example weights)`);
      continue;
    }
    const res = SCHEMAS[name].safeParse(files[name]);
    if (res.success) {
      parsed[name] = res.data;
      const meta = Object.keys(res.data as object).filter((k) => k !== 'batters' && k !== 'pitchers');
      if (meta.length === 0) warnings.push('scoring.json: no provenance fields (source/date) besides the weights');
    } else errors.push(...zodIssues(name, res.error));
  }

  const meta = parsed.meta as Meta | undefined;
  const targets = parsed.targets as Target[] | undefined;
  const metrics = parsed.metrics as Metric[] | undefined;
  const evaluations = parsed.evaluations as Evaluation[] | undefined;
  const comparisons = parsed.model_comparisons as ModelComparisons | undefined;
  const flagships = parsed.flagships as Flagship[] | undefined;
  const casebook = parsed.casebook as Casebook | undefined;
  const fantasy = parsed.fantasy as Fantasy | undefined;
  const direct = parsed.direct_targets as DirectTargets | undefined;
  const pooled = parsed.q1_pooled as Q1Pooled | undefined;

  const targetIds = new Set<string>();
  const targetGroup = new Map<string, string>();
  if (targets) {
    for (const t of targets) {
      if (targetIds.has(t.id)) errors.push(`targets.json: duplicate target id "${t.id}"`);
      targetIds.add(t.id);
      targetGroup.set(t.id, t.group);
    }
    for (const id of TARGET_IDS) {
      if (!targetIds.has(id)) errors.push(`targets.json: required study target "${id}" is missing`);
    }
  }
  const metricIds = new Map<string, Metric>();
  if (metrics) {
    for (const m of metrics) {
      if (metricIds.has(m.id)) errors.push(`metrics.json: duplicate metric id "${m.id}"`);
      metricIds.set(m.id, m);
    }
  }
  const knownTarget = (id: string) => !targets || targetIds.has(id);
  const knownMetric = (id: string) => !metrics || metricIds.has(id);

  // ------------------------------------------------------------ evaluations
  if (evaluations) {
    const seen = new Set<string>();
    let pinned = 0;
    evaluations.forEach((r, i) => {
      const at = `evaluations.json[${i}] (${r.metric} × ${r.target})`;
      if (!knownTarget(r.target)) errors.push(`${at}: target "${r.target}" is not in targets.json`);
      if (!knownMetric(r.metric)) errors.push(`${at}: metric "${r.metric}" is not in metrics.json`);
      const key = `${r.target}|${r.metric}`;
      if (seen.has(key)) errors.push(`${at}: duplicate metric × target pair`);
      seen.add(key);
      if (r.fold_deltas_pct.length !== r.n_folds) {
        errors.push(`${at}: n_folds=${r.n_folds} but ${r.fold_deltas_pct.length} fold deltas`);
      }
      const years = r.fold_deltas_pct.map((f) => f.year);
      if (new Set(years).size !== years.length) errors.push(`${at}: duplicate fold years`);
      const mean = r.fold_deltas_pct.reduce((s, f) => s + f.delta_pct, 0) / r.fold_deltas_pct.length;
      if (Math.abs(mean - r.delta_pct) > 1e-3) {
        errors.push(`${at}: delta_pct ${r.delta_pct} is not the mean of its fold deltas (${mean.toFixed(6)})`);
      }
      if (r.ci_low_pct > r.ci_high_pct) errors.push(`${at}: CI low ${r.ci_low_pct} > CI high ${r.ci_high_pct}`);
      else if (!brackets(r.ci_low_pct, r.delta_pct, r.ci_high_pct)) {
        if (isPinnedCiException(r)) pinned += 1;
        else {
          errors.push(
            `${at}: CI [${r.ci_low_pct}, ${r.ci_high_pct}] does not bracket the point estimate ${r.delta_pct}`,
          );
        }
      }
      const projCount = (['2021', '2022', '2023', '2024', '2025'] as const).filter(
        (y) => r.nested_verdicts[y] === 'Projection',
      ).length;
      if (projCount !== r.nested_projection_count_2021_2025) {
        errors.push(`${at}: nested_projection_count_2021_2025 does not match nested_verdicts`);
      }
      if ((r.nested_verdicts['2026'] === 'Projection') !== r.nested_projection_2026_window) {
        errors.push(`${at}: nested_projection_2026_window does not match nested_verdicts.2026`);
      }
      if (!r.reason_code.startsWith(r.verdict)) {
        errors.push(`${at}: reason_code "${r.reason_code}" does not match verdict "${r.verdict}"`);
      }
      if (meta && !(r.evidence_tier in meta.evidence_tiers)) {
        errors.push(`${at}: evidence_tier "${r.evidence_tier}" is not defined in meta.json`);
      }
      if (r.max_corr_partner !== null && !knownMetric(r.max_corr_partner)) {
        errors.push(`${at}: max_corr_partner "${r.max_corr_partner}" is not in metrics.json`);
      }
    });
    if (pinned > 0) {
      notes.push(
        `evaluations.json: ${pinned} audited row(s) where the fold-mean ΔRMSE% lies outside its bootstrap CI (pinned in src/data/knownExceptions.ts; shown with a note in the app)`,
      );
    }
  }

  // ------------------------------------------------------------ model comparisons
  if (comparisons) {
    const checkModel = (at: string, id: string) => {
      const set = id.split('|')[0];
      if (set.startsWith('B0+')) {
        const m = set.slice(3);
        if (!knownMetric(m)) errors.push(`${at}: model "${id}" references unknown metric "${m}"`);
      }
    };
    comparisons.comparisons.forEach((c, i) => {
      const at = `model_comparisons.json comparisons[${i}] (${c.target}: ${c.comparison})`;
      if (!knownTarget(c.target)) errors.push(`${at}: target "${c.target}" is not in targets.json`);
      checkModel(at, c.model_a);
      checkModel(at, c.model_b);
      if ((c.ci_low_pct === null) !== (c.ci_high_pct === null)) errors.push(`${at}: only one CI bound is null`);
      if (c.ci_low_pct === null || c.ci_high_pct === null) {
        if (c.delta_pct !== 0 || c.delta_rmse !== 0) {
          errors.push(`${at}: CI is missing although the models differ (delta_pct=${c.delta_pct})`);
        }
      } else if (c.ci_low_pct > c.ci_high_pct) {
        errors.push(`${at}: CI low > CI high`);
      } else if (!brackets(c.ci_low_pct, c.delta_pct, c.ci_high_pct)) {
        errors.push(`${at}: CI [${c.ci_low_pct}, ${c.ci_high_pct}] does not bracket ${c.delta_pct}`);
      }
      const nested = c.sample === 'outer years 2021-2025 (nested)';
      if (nested && (c.years_a_better === undefined || c.n_years === undefined || c.cohort !== undefined)) {
        errors.push(`${at}: nested rows need years_a_better and n_years and no cohort`);
      }
      if (!nested && (c.cohort === undefined || c.years_a_better !== undefined || c.n_years !== undefined)) {
        errors.push(`${at}: 2026 rows need a cohort and no per-year counts`);
      }
      if (c.years_a_better !== undefined && c.n_years !== undefined && c.years_a_better > c.n_years) {
        errors.push(`${at}: years_a_better > n_years`);
      }
    });
    const seen = new Set<string>();
    comparisons.per_year.forEach((p, i) => {
      const at = `model_comparisons.json per_year[${i}]`;
      if (!knownTarget(p.study_id)) errors.push(`${at}: study_id "${p.study_id}" is not in targets.json`);
      checkModel(at, p.model_id);
      const key = `${p.study_id}|${p.model_id}|${p.outer_year}`;
      if (seen.has(key)) errors.push(`${at}: duplicate study/model/year`);
      seen.add(key);
    });
  }

  // ------------------------------------------------------------ flagships
  if (flagships) {
    flagships.forEach((f, i) => {
      for (const col of ['2019–25 pooled, % [cluster CI]', 'Nested 2021–25, %', '2026 holdout, %'] as const) {
        const ci = parseCiString(f[col]);
        if (!ci) errors.push(`flagships.json[${i}] ${col}: unparseable "${f[col]}"`);
        else if (!brackets(ci.lo, ci.est, ci.hi)) {
          errors.push(`flagships.json[${i}] ${col}: CI does not bracket its estimate ("${f[col]}")`);
        }
      }
    });
  }

  // ------------------------------------------------------------ casebook
  if (casebook) {
    const contrasts = new Set<string>();
    const checkContrast = (at: string, contrast: string) => {
      const [t, m, ...rest] = contrast.split(':');
      if (!t || !m || rest.length) {
        errors.push(`${at}: contrast "${contrast}" must be "target:metric"`);
        return;
      }
      if (!knownTarget(t)) errors.push(`${at}: contrast "${contrast}" references unknown target "${t}"`);
      if (!knownMetric(m)) errors.push(`${at}: contrast "${contrast}" references unknown metric "${m}"`);
    };
    casebook.cases.forEach((c, i) => {
      const at = `casebook.json cases[${i}] (${c.player})`;
      checkContrast(at, c.contrast);
      if (c.contrast !== `${c.target}:${c.metric}`) errors.push(`${at}: contrast does not match target/metric`);
      if (!knownTarget(c.target)) errors.push(`${at}: unknown target "${c.target}"`);
      if (!knownMetric(c.metric)) errors.push(`${at}: unknown metric "${c.metric}"`);
      contrasts.add(c.contrast);
      if (c.outcome_season !== c.feature_season + 1) errors.push(`${at}: outcome_season must be feature_season + 1`);
      if (Math.abs(c.forecast_with - c.forecast_without - c.forecast_change) > 1e-4) {
        errors.push(`${at}: forecast_change does not equal forecast_with − forecast_without`);
      }
      const aec = Math.abs(c.forecast_with - c.observed) - Math.abs(c.forecast_without - c.observed);
      if (Math.abs(aec - c.abs_error_change) > 1e-4) errors.push(`${at}: abs_error_change is inconsistent`);
      if (c.improved !== c.abs_error_change < 0) errors.push(`${at}: improved flag disagrees with abs_error_change`);
    });
    casebook.cohorts.forEach((c, i) => {
      const at = `casebook.json cohorts[${i}] (${c.contrast} / ${c.cohort})`;
      checkContrast(at, c.contrast);
      if (!contrasts.has(c.contrast)) errors.push(`${at}: contrast has no curated cases`);
      if (c.ci_low > c.ci_high || !brackets(c.ci_low, c.delta_rmse, c.ci_high)) {
        errors.push(`${at}: CI [${c.ci_low}, ${c.ci_high}] does not bracket ${c.delta_rmse}`);
      }
    });
    casebook.unit_translation.forEach((u, i) => {
      const at = `casebook.json unit_translation[${i}] (${u.contrast})`;
      checkContrast(at, u.contrast);
      if (!contrasts.has(u.contrast)) errors.push(`${at}: contrast has no curated cases`);
      if (u.ci_low > u.ci_high || !brackets(u.ci_low, u.delta_rmse, u.ci_high)) {
        errors.push(`${at}: CI [${u.ci_low}, ${u.ci_high}] does not bracket ${u.delta_rmse}`);
      }
    });
  }

  // ------------------------------------------------------------ fantasy
  if (fantasy) {
    const keyOf = (r: { group: string; outcome: string; kind: string; target: string; base: string; aug: string; sample: string }) =>
      [r.group, r.outcome, r.kind, r.target, r.base, r.aug, r.sample].join('|');
    const resultKeys = new Set<string>();
    fantasy.results.forEach((r, i) => {
      const at = `fantasy.json results[${i}] (${r.target} → ${r.outcome}, ${r.kind}, ${r.sample})`;
      const key = keyOf(r);
      if (resultKeys.has(key)) errors.push(`${at}: duplicate result`);
      resultKeys.add(key);
      if (r.kind === 'direct_metric_added') {
        const m = metricIds.get(r.target);
        if (metrics && !m) errors.push(`${at}: direct metric "${r.target}" is not in metrics.json`);
        else if (m && !m.player_types.includes(r.group)) {
          errors.push(`${at}: metric "${r.target}" is not a ${r.group} metric`);
        }
      } else {
        for (const part of r.target.split('+')) {
          const tid = FANTASY_TARGET_ALIASES[part];
          if (!tid) errors.push(`${at}: unknown target forecast "${part}"`);
          else if (!knownTarget(tid)) errors.push(`${at}: target forecast "${part}" maps to unknown target "${tid}"`);
          else if (targets && targetGroup.get(tid) !== r.group) {
            errors.push(`${at}: target forecast "${part}" is not a ${r.group} target`);
          }
        }
      }
      if (!r.base.startsWith('BF') || !r.aug.startsWith('BF')) errors.push(`${at}: base/aug must be built on BF`);
      if (r.ci_low_pct > r.ci_high_pct || !brackets(r.ci_low_pct, r.delta_pct, r.ci_high_pct)) {
        errors.push(`${at}: CI [${r.ci_low_pct}, ${r.ci_high_pct}] does not bracket ${r.delta_pct}`);
      }
      const sbLo = r.season_block_ci_low_pct;
      const sbHi = r.season_block_ci_high_pct;
      if ((sbLo === null) !== (sbHi === null)) errors.push(`${at}: only one season-block CI bound is null`);
      if (sbLo !== null && sbHi !== null && (sbLo > sbHi || !brackets(sbLo, r.delta_pct, sbHi))) {
        errors.push(`${at}: season-block CI [${sbLo}, ${sbHi}] does not bracket ${r.delta_pct}`);
      }
      if ((r.p_adjusted === null) !== (r.adjustment === null)) {
        errors.push(`${at}: p_adjusted and adjustment must both be present or both be null`);
      }
      if (r.years_improved > r.n_years) errors.push(`${at}: years_improved > n_years`);
      const expected = expectedFantasyVerdict(r);
      if (expected !== r.verdict) {
        errors.push(`${at}: verdict "${r.verdict}" contradicts the protocol rule (expected "${expected}")`);
      }
    });
    fantasy.by_year.forEach((b, i) => {
      if (!resultKeys.has(keyOf(b))) {
        errors.push(`fantasy.json by_year[${i}] (${b.target} → ${b.outcome}, ${b.outcome_season}): no matching result row`);
      }
    });
    fantasy.level1.forEach((l, i) => {
      const at = `fantasy.json level1[${i}] (${l.target_forecast} → ${l.fantasy_outcome})`;
      if (!FANTASY_TARGET_ALIASES[l.target_forecast]) errors.push(`${at}: unknown target forecast`);
      if (l.ci_low > l.ci_high || !brackets(l.ci_low, l.spearman_2021_2025, l.ci_high)) {
        errors.push(`${at}: CI does not bracket the Spearman estimate`);
      }
    });
    fantasy.decision.forEach((d, i) => {
      const at = `fantasy.json decision[${i}] (${d.group}, k=${d.k}, ${d.sample})`;
      if (d.ci_low > d.ci_high || !brackets(d.ci_low, d.delta_mean_realized_value, d.ci_high)) {
        errors.push(`${at}: value CI does not bracket its estimate`);
      }
      if (d.spearman_ci_low > d.spearman_ci_high || !brackets(d.spearman_ci_low, d.delta_spearman, d.spearman_ci_high)) {
        errors.push(`${at}: Spearman CI does not bracket its estimate`);
      }
    });
  }

  // ------------------------------------------------------------ direct fantasy targets (Question 2)
  if (direct) {
    const r = validateDirectTargets(direct, { metricIds: metrics ? metricIds : undefined });
    errors.push(...r.errors);
    notes.push(...r.notes);
  }

  // ------------------------------------------------------------ q1_pooled (pooled cluster-bootstrap estimand)
  if (pooled) {
    const F = 'q1_pooled.json';
    const seen = new Set<string>();
    const evalByKey = new Map((evaluations ?? []).map((e) => [`${e.target}|${e.metric}`, e]));
    let nullPct = 0;
    pooled.rows.forEach((r, i) => {
      const at = `${F}[${i}] (${r.metric} × ${r.target})`;
      const key = `${r.target}|${r.metric}`;
      if (seen.has(key)) errors.push(`${at}: duplicate metric × target pair`);
      seen.add(key);
      if (r.pooled_ci_low > r.pooled_ci_high) errors.push(`${at}: interval low > high`);
      if (r.pooled_ci_low_pct === null || r.pooled_ci_high_pct === null || r.pooled_base_rmse === null) nullPct += 1;
      else if (Math.abs((100 * r.pooled_delta_rmse) / r.pooled_base_rmse - r.pooled_pct) > 1e-6)
        errors.push(`${at}: pooled_pct is not 100 × ΔRMSE / baseline RMSE`);
      const e = evalByKey.get(key);
      if (evaluations && !e) errors.push(`${at}: no matching row in evaluations.json`);
      if (e) {
        if (e.verdict !== r.verdict) errors.push(`${at}: verdict ${r.verdict} differs from evaluations.json (${e.verdict})`);
        if (Math.abs(e.delta_rmse - r.fold_mean_delta_rmse) > Math.max(1e-6, Math.abs(e.delta_rmse) * 1e-3))
          errors.push(`${at}: seven-fold average ${r.fold_mean_delta_rmse} differs from evaluations.json (${e.delta_rmse})`);
      }
    });
    if (evaluations && seen.size !== evaluations.length)
      errors.push(`${F}: ${seen.size} pairs, but evaluations.json has ${evaluations.length}`);
    notes.push(
      `${F}: ${pooled.rows.length} pooled player-cluster estimates (${pooled.rows[0]?.n_boot ?? '?'} draws); ${nullPct} row(s) without a percent scale (ΔRMSE and percent both exactly zero)`,
    );
  }

  return { errors, warnings, notes };
}
