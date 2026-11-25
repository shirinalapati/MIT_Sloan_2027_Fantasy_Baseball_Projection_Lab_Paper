/**
 * Question 2 (direct fantasy targets: HR, SB, ERA, WHIP): lookups, labels and summaries.
 * Text only; every number shown in the app comes from direct_targets.json. A category or
 * comparison that is absent from the data is reported as missing, never filled in.
 */
import type {
  DirectTargets,
  DtAdmitted,
  DtCase,
  DtComparison,
  DtEligibility,
  DtEligibilityStatus,
  DtEvaluation,
  DtPerSeason,
  DtRetro2026,
  DtTarget,
  DtUnits,
  Metric,
} from '../data/schemas';
import {
  DIRECT_PRIMARY_COMPARISONS,
  DIRECT_TARGET_FALLBACK_LABELS,
  DIRECT_TARGET_IDS,
  FANTASY_TARGET_ALIASES,
  type DirectPrimaryComparison,
} from '../data/constants';
import type { FantasyTone } from '../components/Icons';

// ---------------------------------------------------------------- categories
/** "hr" → "HR". */
export function directShort(t: Pick<DtTarget, 'id'> | string): string {
  return (typeof t === 'string' ? t : t.id).toUpperCase();
}

/** "Home runs (HR)"; a label that already is the abbreviation ("ERA") stays as is. */
export function directTitle(t: Pick<DtTarget, 'id' | 'label'>): string {
  const short = directShort(t);
  return t.label.toUpperCase() === short ? t.label : `${t.label} (${short})`;
}

export interface DirectSlot {
  id: string;
  target: DtTarget | undefined;
  /** Display name: from the data when present, otherwise the registered category name. */
  label: string;
  short: string;
}

/** The registered categories in protocol order, plus any extra category the data adds. Missing ones keep a slot. */
export function directSlots(dt: Pick<DirectTargets, 'targets'> | undefined): DirectSlot[] {
  const ids: string[] = [...DIRECT_TARGET_IDS];
  for (const t of dt?.targets ?? []) if (!ids.includes(t.id)) ids.push(t.id);
  return ids.map((id) => {
    const target = dt?.targets.find((t) => t.id === id);
    return {
      id,
      target,
      label: target ? directTitle(target) : (DIRECT_TARGET_FALLBACK_LABELS[id] ?? directShort(id)),
      short: directShort(id),
    };
  });
}

/** True for an id that names a Question 2 category (registered or present in the data). */
export function isDirectTargetId(dt: Pick<DirectTargets, 'targets'> | undefined, id: string | null | undefined): boolean {
  if (!id) return false;
  return (DIRECT_TARGET_IDS as readonly string[]).includes(id) || !!dt?.targets.some((t) => t.id === id);
}

/** targets.json id of the original performance target behind a category's bridge ("up_br" → "baserunning_rv"). */
export function bridgeTargetId(t: Pick<DtTarget, 'primary_bridge'>): string | undefined {
  return FANTASY_TARGET_ALIASES[t.primary_bridge.replace(/^up_/, '')];
}

// ---------------------------------------------------------------- comparison lookups
export function primaryComparison(dt: DirectTargets, target: string, comparison: string): DtComparison | undefined {
  return dt.comparisons.find((c) => c.target === target && c.comparison === comparison && c.family === 'primary' && c.variant === 'main');
}

export function comparisonsByFamily(dt: DirectTargets, target: string, family: DtComparison['family']): DtComparison[] {
  return dt.comparisons.filter((c) => c.target === target && c.family === family);
}

/** Main-variant row for a comparison in any family (e.g. "KS_enet vs C", "D vs C"). */
export function findDirectComparison(dt: DirectTargets, target: string, comparison: string): DtComparison | undefined {
  return dt.comparisons.find((c) => c.target === target && c.comparison === comparison && c.variant === 'main');
}

export function retro2026(dt: DirectTargets, target: string, comparison: string): DtRetro2026 | undefined {
  return dt.retrospective_2026.find((r) => r.target === target && r.comparison === comparison);
}

export function perSeasonFor(dt: DirectTargets, target: string, comparison: string): DtPerSeason[] {
  return dt.per_season.filter((p) => p.target === target && p.comparison === comparison).sort((a, b) => a.season - b.season);
}

export function unitsFor(dt: DirectTargets, target: string, comparison: string): DtUnits | undefined {
  return dt.units.find((u) => u.target === target && u.comparison === comparison);
}

// ---------------------------------------------------------------- labels
const MODEL_SHORT: Record<string, string> = {
  A: 'Baseline',
  A2: 'Simple two-year baseline',
  B: 'Bridge',
  B_all: 'Full bridge',
  B_old: 'Earlier bridge (not selection-honest)',
  C: 'Direct',
  D: 'Hybrid',
  KS_ridge: 'All candidates, ridge (α = 1)',
  KS_ridge_tuned: 'All candidates, tuned ridge',
  KS_enet: 'All candidates, tuned elastic net',
  KS_lgbm: 'All candidates, tuned LightGBM',
  C_proc: 'Direct, process metrics only',
  C_proc_strict: 'Direct, strictly process-only',
};

const VARIANT_SUFFIX: Record<string, string> = {
  alpha1: 'α = 1',
  train2015: 'trained from 2015',
  no2020: 'no 2020 training rows',
};

/** Short name for a model code such as "C", "KS_enet", "C|alpha1" or "B_clip0". */
export function directModelShort(code: string): string {
  const [base, variant] = code.trim().split('|');
  let name = base;
  let clipped = false;
  if (name.endsWith('_clip0')) {
    clipped = true;
    name = name.slice(0, -'_clip0'.length);
  }
  let out = MODEL_SHORT[name] ?? name;
  const extras = [variant ? (VARIANT_SUFFIX[variant] ?? variant) : null, clipped ? 'clipped at 0' : null].filter(Boolean);
  if (extras.length) out += ` (${extras.join(', ')})`;
  return out;
}

/** "C vs A" → "Direct vs baseline". */
export function directComparisonTitle(comparison: string): string {
  const parts = comparison.split(' vs ').map(directModelShort);
  return parts.map((p, i) => (i === 0 ? p : p.charAt(0).toLowerCase() + p.slice(1))).join(' vs ');
}

export const PRIMARY_QUESTIONS: Record<DirectPrimaryComparison, string> = {
  'C vs A': 'Do metrics admitted directly for this category beat its own history?',
  'B vs A': 'Does feeding in the original performance forecast beat the category history?',
  'C vs B': 'Is going direct better than going through the performance forecast?',
};

export interface VerdictInfo {
  label: string;
  short: string;
  tone: FantasyTone;
}

/** Display for the registered verdict language. Descriptive and sensitivity rows have no verdict. */
export function directVerdictInfo(verdict: string): VerdictInfo {
  switch (verdict) {
    case 'adds information (player level)':
      return { label: 'Adds information (player level)', short: 'Better', tone: 'gain' };
    case 'worse (player level)':
      return { label: 'Worse (player level)', short: 'Worse', tone: 'harm' };
    case 'no detectable difference':
      return { label: 'No detectable difference', short: 'Tie', tone: 'null' };
    default:
      return { label: 'No verdict (not a confirmatory test)', short: 'Descriptive', tone: 'null' };
  }
}

/** Reading of an interval that carries no test (2026, descriptive rows): where it sits relative to zero. */
export function intervalReading(lo: number, hi: number): VerdictInfo {
  if (hi < 0) return { label: 'Interval below 0 (directional only)', short: 'Below 0', tone: 'directional' };
  if (lo > 0) return { label: 'Interval above 0 (directional only)', short: 'Above 0', tone: 'directional' };
  return { label: 'Interval includes 0', short: 'Includes 0', tone: 'null' };
}

export const ELIGIBILITY_STATUS_LABELS: Record<DtEligibilityStatus, string> = {
  evaluated: 'Evaluated',
  excluded_baseline_member: 'Already in the category-history baseline',
  excluded_target_alias: "The category's own history in another form",
  excluded_context_role: 'Context role: listed but not evaluated as a predictor',
  excluded_family_screen: 'Outside the a priori relevance screen',
  excluded_infeasible: 'Not evaluable: no data in the pool',
  excluded_catalog_scope: "Outside this category's candidate catalog (registered protocol §6)",
};

/** Plain-language meaning of an admission verdict in Question 2 (the original engine's labels). */
export const DIRECT_EVAL_VERDICT_TEXT: Record<string, string> = {
  Projection: 'Passed the admission rules in this window: material, consistent out-of-time lift beyond the category baseline.',
  Diagnostic:
    'Not admitted. The engine labels a metric Diagnostic when it fails the lift test but the catalog flags it as a process metric, or when another member of its family already carries the signal.',
  Exclude: 'Not admitted: no conditional value for this category given its baseline. It does not mean the metric is useless.',
  'Insufficient Evidence': 'Too few windows or too little coverage to run the admission test.',
  Context: 'A human-assigned role (environment, demographic or playing time), whatever its predictive value.',
  'Augmented Projection': 'Defined in the rules; adds value only on a covered sub-population.',
};

// ---------------------------------------------------------------- evidence tiers and provenance
export type DirectTierKind = 'evaluation' | '2026' | 'posthoc' | 'illustrative';

const TIER_PATTERNS: Record<DirectTierKind, RegExp> = {
  evaluation: /direct fantasy-target evaluation/i,
  '2026': /2026 direct-target/i,
  posthoc: /post hoc/i,
  illustrative: /illustrative/i,
};

export interface ResolvedTier {
  number: string | null;
  text: string;
  label: string;
}

/** Find the meta.tiers entry for a kind of Question 2 result ("4 new retrospective …" → tier 4). */
export function resolveDirectTier(tiers: string[], kind: DirectTierKind, fallback?: string): ResolvedTier {
  const hit = tiers.find((t) => TIER_PATTERNS[kind].test(t));
  if (!hit) {
    const text = fallback ?? kind;
    return { number: null, text, label: text };
  }
  const m = /^(\d+)\s+(.*)$/.exec(hit);
  const number = m ? m[1] : null;
  const text = m ? m[2] : hit;
  return { number, text, label: number ? `${number} of ${tiers.length} · ${text}` : text };
}

export interface SourceRef {
  key: string;
  path: string;
  sha256: string;
}

export function sourceRefs(dt: DirectTargets, keys: string[]): SourceRef[] {
  return keys.map((k) => dt.meta.source_files.find((s) => s.key === k)).filter((s): s is SourceRef => !!s);
}

// ---------------------------------------------------------------- summary across categories
export interface Grouped {
  better: DtTarget[];
  tie: DtTarget[];
  worse: DtTarget[];
  missing: string[];
}

function groupVerdicts(dt: DirectTargets, find: (t: string) => DtComparison | undefined): Grouped {
  const out: Grouped = { better: [], tie: [], worse: [], missing: [] };
  for (const t of dt.targets) {
    const row = find(t.id);
    if (!row) out.missing.push(t.id);
    else if (row.verdict === 'adds information (player level)') out.better.push(t);
    else if (row.verdict === 'worse (player level)') out.worse.push(t);
    else out.tie.push(t);
  }
  return out;
}

export interface DirectSummary {
  slots: DirectSlot[];
  cVsA: Grouped;
  bVsA: Grouped;
  cVsB: Grouped;
  /** Tuned elastic net on all candidates vs direct admission ("better" = elastic net more accurate). */
  enetVsC: Grouped;
  /** Hybrid vs direct ("better" = hybrid more accurate). */
  hybridVsC: Grouped;
  /** 2026 rows for the three primary comparisons of every category. */
  r2026: DtRetro2026[];
  all2026IncludeZero: boolean;
}

export function summarizeDirect(dt: DirectTargets): DirectSummary {
  const primary = (cmp: string) => groupVerdicts(dt, (t) => primaryComparison(dt, t, cmp));
  const secondary = (cmp: string) =>
    groupVerdicts(dt, (t) =>
      dt.comparisons.find((c) => c.target === t && c.comparison === cmp && c.family === 'secondary' && c.variant === 'main'),
    );
  const r2026 = dt.retrospective_2026.filter((r) => (DIRECT_PRIMARY_COMPARISONS as readonly string[]).includes(r.comparison));
  return {
    slots: directSlots(dt),
    cVsA: primary('C vs A'),
    bVsA: primary('B vs A'),
    cVsB: primary('C vs B'),
    enetVsC: secondary('KS_enet vs C'),
    hybridVsC: secondary('D vs C'),
    r2026,
    all2026IncludeZero: r2026.length > 0 && r2026.every((r) => r.ci_low_pct <= 0 && r.ci_high_pct >= 0),
  };
}

/** "A", "A and B", "A, B and C". */
export function listPhrase(items: string[]): string {
  if (items.length <= 1) return items.join('');
  return `${items.slice(0, -1).join(', ')} and ${items[items.length - 1]}`;
}

const NUMBER_WORDS = ['no', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten'];

/** 4 → "four"; numbers above ten stay as digits. */
export function numberWord(n: number): string {
  return NUMBER_WORDS[n] ?? String(n);
}

/** "all four categories" / "three of the four categories". */
export function countPhrase(n: number, total: number): string {
  if (n === total) return total === 2 ? 'both categories' : `all ${numberWord(total)} categories`;
  return `${numberWord(n)} of the ${numberWord(total)} categories`;
}

// ---------------------------------------------------------------- metric evaluations (Explorer)
export function evaluationWindows(dt: DirectTargets, target: string, feature: string): DtEvaluation[] {
  return dt.evaluations.filter((e) => e.target === target && e.feature === feature).sort((a, b) => a.window_T - b.window_T);
}

export function eligibilityFor(dt: DirectTargets, target: string, metric: string): DtEligibility | undefined {
  return dt.eligibility.find((r) => r.target === target && r.metric === metric);
}

export type DirectLookup =
  | { status: 'evaluated'; windows: DtEvaluation[]; final: DtEvaluation; eligibility: DtEligibility | undefined }
  | {
      status: 'not-evaluated';
      kind: 'excluded' | 'other-group' | 'no-record' | 'category-missing';
      reason: string;
      eligibility: DtEligibility | undefined;
    };

/**
 * A metric × category pair in Question 2: its own window-by-window evaluations, or "not evaluated"
 * with the eligibility table's reason. Never inherits a Question 1 verdict.
 */
export function lookupDirect(dt: DirectTargets, metricId: string, targetId: string, metric?: Metric): DirectLookup {
  const target = dt.targets.find((t) => t.id === targetId);
  const eligibility = eligibilityFor(dt, targetId, metricId);
  if (!target) {
    return {
      status: 'not-evaluated',
      kind: 'category-missing',
      reason: 'This category has not been evaluated yet: it is absent from direct_targets.json.',
      eligibility,
    };
  }
  const windows = evaluationWindows(dt, targetId, metricId);
  if (windows.length) return { status: 'evaluated', windows, final: windows[windows.length - 1], eligibility };
  if (eligibility) {
    return {
      status: 'not-evaluated',
      kind: 'excluded',
      reason: eligibility.reason ?? ELIGIBILITY_STATUS_LABELS[eligibility.status],
      eligibility,
    };
  }
  if (metric && !metric.player_types.includes(target.group)) {
    return {
      status: 'not-evaluated',
      kind: 'other-group',
      reason: `No eligibility record. The catalog lists this as a ${metric.player_types.join(' and ')} metric, and ${directShort(target)} is a ${target.group} category.`,
      eligibility,
    };
  }
  return {
    status: 'not-evaluated',
    kind: 'no-record',
    reason: `No eligibility record was exported for this metric and ${directShort(target)}, so the lab shows no reason and no verdict.`,
    eligibility,
  };
}

/** Folds improved as a whole number ("7 of 8"), or null when the window had no folds. */
export function foldsImproved(e: Pick<DtEvaluation, 'folds_improved' | 'n_folds'>): { k: number; n: number } | null {
  if (e.folds_improved === null || e.n_folds === null) return null;
  return { k: Math.round(e.folds_improved * e.n_folds), n: e.n_folds };
}

// ---------------------------------------------------------------- admitted metrics by window
export function admittedFor(dt: DirectTargets, target: string): DtAdmitted[] {
  return dt.admitted.filter((a) => a.target === target).sort((a, b) => a.window_T - b.window_T);
}

/** Every metric admitted in at least one window, in order of first admission. */
export function admittedUnion(windows: DtAdmitted[]): string[] {
  const out: string[] = [];
  for (const w of windows) for (const m of w.selected) if (!out.includes(m)) out.push(m);
  return out;
}

/** True when the category's eligibility table flags a metric as history-derivative (protocol §6). */
export function isHistoryDerivative(dt: DirectTargets, target: string, metric: string): boolean {
  return !!eligibilityFor(dt, target, metric)?.history_derivative;
}

// ---------------------------------------------------------------- declared player cases
export type CaseKind = 'extreme-reduction' | 'extreme-increase' | 'random' | 'median' | 'other';
export const CASE_KINDS: Exclude<CaseKind, 'other'>[] = ['median', 'extreme-reduction', 'extreme-increase', 'random'];

/** Classify the declared selection rule written in each case. */
export function caseKind(selection: string): CaseKind {
  const s = selection.toLowerCase();
  if (s.includes('largest error reduction')) return 'extreme-reduction';
  if (s.includes('largest error increase')) return 'extreme-increase';
  if (s.includes('random')) return 'random';
  if (s.includes('median')) return 'median';
  return 'other';
}

export const CASE_KIND_LABELS: Record<CaseKind, string> = {
  median: 'Typical (median forecast shift)',
  'extreme-reduction': 'Extreme: largest error reduction',
  'extreme-increase': 'Extreme: largest error increase',
  random: 'Random draw (seed 42)',
  other: 'Other',
};

export interface DirectCaseFilter {
  target: string;
  kind: CaseKind | 'all';
  result: 'all' | 'helped' | 'hurt';
  query: string;
}

function normalize(s: string): string {
  return s.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().replace(/\s+/g, ' ').trim();
}

export function filterDirectCases(cases: DtCase[], f: DirectCaseFilter): DtCase[] {
  const q = normalize(f.query);
  return cases.filter(
    (c) =>
      (f.target === 'all' || c.target === f.target) &&
      (f.kind === 'all' || caseKind(c.selection) === f.kind) &&
      (f.result === 'all' || (f.result === 'helped' ? c.helped : !c.helped)) &&
      (!q || normalize(c.player).includes(q)),
  );
}

/** One case per category for a selection rule (the first in data order), in category order. */
export function featuredCases(cases: DtCase[], kind: CaseKind, targetOrder: string[]): DtCase[] {
  const out: DtCase[] = [];
  for (const t of targetOrder) {
    const c = cases.find((x) => x.target === t && caseKind(x.selection) === kind);
    if (c) out.push(c);
  }
  return out;
}

/** Decimals for a category's forecasts: counts get 1, ERA-scale values 2, WHIP-scale values 3. */
export function caseDigits(cases: DtCase[], target: string): number {
  const vals = cases
    .filter((c) => c.target === target)
    .flatMap((c) => [c.baseline_forecast, c.direct_forecast, c.realised])
    .map((v) => Math.abs(v));
  const m = vals.length ? Math.max(...vals) : 0;
  if (m >= 10) return 1;
  if (m >= 2) return 2;
  return 3;
}

/** Cases where a linear model forecast a negative count. */
export function negativeForecastCases(cases: DtCase[]): DtCase[] {
  return cases.filter((c) => c.baseline_forecast < 0 || c.direct_forecast < 0);
}

// ---------------------------------------------------------------- cohorts and attrition
export function primarySeasons(dt: DirectTargets): number[] {
  return [...new Set(dt.cohorts.filter((c) => c.status === 'primary').map((c) => c.outcome_season))].sort((a, b) => a - b);
}

export interface Range {
  min: number;
  max: number;
  first: number;
  last: number;
}

function rangeOf(pairs: Array<{ season: number; v: number }>): Range | null {
  if (!pairs.length) return null;
  const vs = pairs.map((p) => p.v);
  const seasons = pairs.map((p) => p.season);
  return { min: Math.min(...vs), max: Math.max(...vs), first: Math.min(...seasons), last: Math.max(...seasons) };
}

/** Share of the hitter pool with a zero count in the outcome season (e.g. zero_hr_share), over the primary seasons. */
export function zeroShareRange(dt: DirectTargets, target: DtTarget): Range | null {
  const key = `zero_${target.id}_share` as keyof DirectTargets['cohorts'][number];
  const seasons = new Set(primarySeasons(dt));
  const pairs = dt.cohorts
    .filter((c) => c.player_group === target.group && seasons.has(c.outcome_season))
    .map((c) => ({ season: c.outcome_season, v: c[key] }))
    .filter((p): p is { season: number; v: number } => typeof p.v === 'number');
  return rangeOf(pairs);
}

/** Share of the pitcher pool below 20 IP in the outcome season, over the primary seasons. */
export function attritionRange(dt: DirectTargets): Range | null {
  const seasons = new Set(primarySeasons(dt));
  return rangeOf(
    dt.attrition.filter((a) => seasons.has(a.outcome_season)).map((a) => ({ season: a.outcome_season, v: a.attrition_share })),
  );
}
