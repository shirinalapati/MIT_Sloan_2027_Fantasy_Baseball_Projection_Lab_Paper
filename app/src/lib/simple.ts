/**
 * Plain-language helpers for the five public destinations. Text and arithmetic only: every number
 * comes from the JSON data files, and every derived number (differences, recomputed errors) is
 * computed here at full precision and rounded only when displayed.
 */
import type { DtCase, DtComparison, DtRetro2026, Evaluation, Target } from '../data/schemas';
import { MINUS } from './format';

// ---------------------------------------------------------------- numbers
/** Two significant digits for small differences: 0.1488 → "0.15", 0.0353 → "0.035", 0.0599 → "0.060". */
export function fmtSig(x: number, sig = 2): string {
  if (!Number.isFinite(x)) return '—';
  if (x === 0) return '0';
  const a = Math.abs(x);
  const digits = Math.max(0, sig - 1 - Math.floor(Math.log10(a)));
  const s = a.toFixed(Math.min(digits, 6));
  return (x < 0 ? MINUS : '') + s;
}

/** Plain range for the visible layer: "−3.28% to −0.54%". */
export function fmtRange(lo: number, hi: number, digits = 2): string {
  const f = (x: number) => {
    const s = Math.abs(x).toFixed(digits);
    if (Number(s) === 0) return `${s}%`;
    return `${x < 0 ? MINUS : '+'}${s}%`;
  };
  return `${f(lo)} to ${f(hi)}`;
}

const PROPER_FIRST_WORDS = new Set(['Statcast', 'Baseball-Reference', 'Baseball', 'MLB', 'FanGraphs']);

/** A catalog description inside a sentence: "Average exit velocity" → "average exit velocity"; "PA-weighted …", "Statcast …" unchanged. */
export function inSentence(name: string): string {
  const first = name.split(/[\s(]/)[0] ?? '';
  if (PROPER_FIRST_WORDS.has(first)) return name;
  if (name.length > 1 && name[1] === name[1].toUpperCase() && /[A-Za-z]/.test(name[1])) return name;
  return name.charAt(0).toLowerCase() + name.slice(1);
}

/** Percent with two decimals and no sign (the paper's convention): 1.887 → "1.89%". */
export function fmtPctAbs(x: number, digits = 2): string {
  if (!Number.isFinite(x)) return '—';
  return `${Math.abs(x).toFixed(digits)}%`;
}

/** "estimate [low, high]" strings in flagships.json (ASCII signs). Parsed locally so the browser bundle never imports zod. */
export function parseCi(s: string): { est: number; lo: number; hi: number } | null {
  const m = /^([+-]?\d+(?:\.\d+)?) \[([+-]?\d+(?:\.\d+)?), ([+-]?\d+(?:\.\d+)?)\]$/.exec(s.trim());
  if (!m) return null;
  return { est: Number(m[1]), lo: Number(m[2]), hi: Number(m[3]) };
}

export type IntervalSide = 'below' | 'above' | 'includes';

/** Where a 95% interval of a change in error sits: entirely below zero (better), above (worse), or straddling zero. */
export function intervalSide(lo: number, hi: number): IntervalSide {
  if (hi < 0) return 'below';
  if (lo > 0) return 'above';
  return 'includes';
}

// ---------------------------------------------------------------- fantasy categories
export interface CategoryText {
  /** "home runs" */
  name: string;
  /** Adjective form: "home-run forecasts", "stolen-base forecasts", "ERA forecasts". */
  adj: string;
  /** "Home runs" */
  title: string;
  /** "HR" */
  short: string;
  /** Unit used after numbers: "HR", "SB", "ERA", "WHIP". */
  unit: string;
  /** Plain description of the unit for definitions. */
  unitLong: string;
  /** Decimals for forecasts and RMSE values. */
  digits: number;
  /** True for ratio categories, where a lower value is better for a fantasy team. */
  lowerIsBetter: boolean;
  kind: 'count' | 'ratio';
}

export const CATEGORY_TEXT: Record<string, CategoryText> = {
  hr: { name: 'home runs', adj: 'home-run', title: 'Home runs', short: 'HR', unit: 'HR', unitLong: 'home runs in a season', digits: 2, lowerIsBetter: false, kind: 'count' },
  sb: { name: 'stolen bases', adj: 'stolen-base', title: 'Stolen bases', short: 'SB', unit: 'SB', unitLong: 'stolen bases in a season', digits: 2, lowerIsBetter: false, kind: 'count' },
  era: {
    name: 'ERA',
    adj: 'ERA',
    title: 'ERA (earned-run average)',
    short: 'ERA',
    unit: 'ERA',
    unitLong: 'earned runs allowed per nine innings',
    digits: 3,
    lowerIsBetter: true,
    kind: 'ratio',
  },
  whip: {
    name: 'WHIP',
    adj: 'WHIP',
    title: 'WHIP (walks + hits per inning)',
    short: 'WHIP',
    unit: 'WHIP',
    unitLong: 'walks plus hits allowed per inning pitched',
    digits: 3,
    lowerIsBetter: true,
    kind: 'ratio',
  },
};

export function categoryText(id: string): CategoryText {
  return (
    CATEGORY_TEXT[id] ?? {
      name: id.toUpperCase(),
      adj: id.toUpperCase(),
      title: id.toUpperCase(),
      short: id.toUpperCase(),
      unit: id.toUpperCase(),
      unitLong: id.toUpperCase(),
      digits: 3,
      lowerIsBetter: false,
      kind: 'count',
    }
  );
}

/** Forecast error before → after for a comparison row ("C vs A": first-named model's RMSE is rmse_a). */
export interface NativeEffect {
  before: number;
  after: number;
  /** before − after: positive when the error shrank. */
  shrink: number;
  pct: number;
}

export function nativeEffect(row: Pick<DtComparison, 'rmse_a' | 'rmse_b' | 'delta_pct'>): NativeEffect {
  return { before: row.rmse_b, after: row.rmse_a, shrink: row.rmse_b - row.rmse_a, pct: row.delta_pct };
}

/**
 * Adjusted p-values in this band pass the 0.05 rule but sit close to it. The independent check
 * (final_review/independent_check/claims_check.csv, row P-MC) found that verdicts with adjusted p = 0.036
 * flip for about 1 in 20 bootstrap seeds at 2,000 draws, while those at 0.012 never did.
 */
export const NEAR_LINE_P: readonly [number, number] = [0.02, 0.05];

export function isNearLine(pAdj: number | null | undefined): boolean {
  return pAdj !== null && pAdj !== undefined && pAdj > NEAR_LINE_P[0] && pAdj < NEAR_LINE_P[1];
}

/**
 * Plain verdict for a registered Question 2 comparison. Null results are "no reliable difference", never "harmful".
 * Pass the row's adjusted p-value so that supported results close to the 0.05 line are labelled as such.
 */
export function plainVerdict(verdict: string, pAdj?: number | null): { text: string; tone: 'gain' | 'null' | 'harm' } {
  switch (verdict) {
    case 'adds information (player level)':
      return { text: isNearLine(pAdj) ? 'Supported, but close to the line' : 'Reliable improvement', tone: 'gain' };
    case 'worse (player level)':
      return { text: 'Less accurate', tone: 'harm' };
    case 'no detectable difference':
      return { text: 'No reliable difference', tone: 'null' };
    default:
      return { text: 'Descriptive only (no test)', tone: 'null' };
  }
}

/**
 * Plain names for the past-performance (baseline) inputs, from the registered protocol
 * (sloan2027_fantasy/two_question/protocol/direct_fantasy_targets_v1.md §5). Unknown codes are shown as is.
 */
export const BASELINE_INPUT_TEXT: Record<string, string> = {
  age: 'age',
  age_c2: 'age curve ((age − 28)²)',
  pa_t: 'plate appearances last season',
  pa_lag1: 'plate appearances two seasons ago',
  pa_marcel: 'projected plate appearances (Marcel-style)',
  hr_rate_m3: 'home runs per plate appearance, three seasons weighted 5/4/3 and regressed to the league',
  hr_proj_m3: 'projected home runs (that rate × projected plate appearances)',
  hr_t: 'home runs last season',
  hr_rate_w2: 'home runs per plate appearance over two seasons',
  sb_opp_rate_m3: 'steals per time reaching first without an extra-base hit, three seasons weighted and regressed',
  opp_per_pa_m3: 'times reaching first (singles, walks, hit by pitch) per plate appearance, three seasons weighted',
  sb_proj_m3: 'projected stolen bases',
  sb_t: 'stolen bases last season',
  sb_rate_w2: 'steals per plate appearance over two seasons',
  sb_rules_era: 'indicator for the 2023 rule changes (bigger bases, pickoff limits, pitch timer)',
  is_catcher: 'catcher',
  park_factor: 'home park run environment',
  ip_t: 'innings last season',
  ip_lag1: 'innings two seasons ago',
  ip_marcel: 'projected innings (Marcel-style)',
  starter_role: 'starter or reliever',
  gs_share: 'share of appearances that were starts',
  era_m3: 'ERA, three seasons weighted 3/2/1 and regressed to the league',
  era_t: 'ERA last season',
  era_w2: 'ERA over two seasons',
  whip_m3: 'WHIP, three seasons weighted 3/2/1 and regressed to the league',
  whip_t: 'WHIP last season',
  whip_w2: 'WHIP over two seasons',
};

export function baselineInputText(code: string): string {
  return BASELINE_INPUT_TEXT[code] ?? code;
}

/** Plain reason a metric × fantasy-category pair was not tested (registered eligibility status). */
export const NOT_TESTED_TEXT: Record<string, string> = {
  excluded_baseline_member: 'It is already part of the past-performance forecast, so it cannot be tested as an addition.',
  excluded_target_alias: "It is the category's own history in another form, so it cannot count as new information.",
  excluded_context_role: 'It is a context variable (age, park or playing time): listed, but not tested as a skill.',
  excluded_family_screen: 'Its family of stats was screened out before testing as not plausibly related to this category.',
  excluded_infeasible: 'There was no usable data for it in the player pool.',
  excluded_catalog_scope: "It is outside this category's list of candidate stats, which was fixed before testing.",
};

/**
 * Research-details sentence for supported verdicts whose adjusted p-value sits just under 0.05.
 * Derived from each row's own adjusted p; null when no primary verdict is that close to the line.
 */
export function nearThresholdNote(rows: Array<Pick<DtComparison, 'comparison' | 'p_adj' | 'verdict'>>): string | null {
  const close = rows.filter((r) => r.verdict === 'adds information (player level)' && isNearLine(r.p_adj));
  if (!close.length) return null;
  const list = close.map((r) => `${r.comparison} (adjusted p ${(r.p_adj as number).toFixed(3)})`);
  const joined = list.length === 1 ? list[0] : `${list.slice(0, -1).join(', ')} and ${list[list.length - 1]}`;
  return `Close to the line: ${joined} ${close.length === 1 ? 'is' : 'are'} statistically supported, but an independent re-run with more bootstrap draws and other random seeds showed that verdicts this near 0.05 can occasionally flip (final_review/independent_check/claims_check.csv). The other primary verdicts are not close to the threshold.`;
}

/** One-sentence reading of a 2026 row (no p-value exists for 2026). */
export function reading2026(r: Pick<DtRetro2026, 'ci_low_pct' | 'ci_high_pct'>): string {
  const side = intervalSide(r.ci_low_pct, r.ci_high_pct);
  if (side === 'includes') return 'Inconclusive: the uncertainty range includes no change.';
  if (side === 'below') return 'Directional only: the range sits below zero, but 2026 is a single, already-played season.';
  return 'Directional only: the range sits above zero (less accurate), but 2026 is a single, already-played season.';
}

// ---------------------------------------------------------------- player cases
export interface CaseArithmetic {
  errorBefore: number;
  errorAfter: number;
  /** errorAfter − errorBefore: negative when the forecast moved closer. */
  change: number;
  helped: boolean;
}

/** Recompute a case's absolute errors from its three full-precision values. */
export function caseArithmetic(c: Pick<DtCase, 'baseline_forecast' | 'direct_forecast' | 'realised'>): CaseArithmetic {
  const errorBefore = Math.abs(c.baseline_forecast - c.realised);
  const errorAfter = Math.abs(c.direct_forecast - c.realised);
  const change = errorAfter - errorBefore;
  return { errorBefore, errorAfter, change, helped: change < 0 };
}

/** Plain description of how a case was chosen, and whether it is representative. */
export function caseSelectionText(selection: string): { label: string; typical: boolean; note: string } {
  const s = selection.toLowerCase();
  if (s.includes('median'))
    return {
      label: 'Typical case',
      typical: true,
      note: 'Chosen because adding the metrics moved this forecast by the median amount for the category (a typical shift).',
    };
  if (s.includes('largest error reduction'))
    return {
      label: 'Extreme case: biggest improvement',
      typical: false,
      note: 'The single largest reduction in error for the category. Chosen for illustration; not representative.',
    };
  if (s.includes('largest error increase'))
    return {
      label: 'Extreme case: biggest worsening',
      typical: false,
      note: 'The single largest increase in error for the category. Chosen for illustration; not representative.',
    };
  if (s.includes('random'))
    return {
      label: 'Random draw',
      typical: true,
      note: 'Drawn at random (seed 42) among player-seasons whose forecast moved.',
    };
  return { label: 'Declared case', typical: false, note: selection };
}

/** The default pair for Player Stories: one typical case that improved and one that got worse, preferring different player groups. */
export function defaultCasePair(cases: DtCase[], order: string[], groupOf: (target: string) => string): [DtCase | undefined, DtCase | undefined] {
  const typical = order.flatMap((t) => cases.filter((c) => c.target === t && caseSelectionText(c.selection).label === 'Typical case'));
  const hurt = typical.find((c) => !caseArithmetic(c).helped);
  const helpedAll = typical.filter((c) => caseArithmetic(c).helped);
  const helped = (hurt && helpedAll.find((c) => groupOf(c.target) !== groupOf(hurt.target))) ?? helpedAll[0];
  return [helped, hurt];
}

// ---------------------------------------------------------------- Question 1 (performance targets)
export const PERFORMANCE_TEXT: Record<string, { name: string; short: string; inline: string; plain: string }> = {
  hitting_woba: {
    name: 'wOBA (weighted on-base average)',
    short: 'wOBA',
    inline: 'wOBA',
    plain: 'how much a hitter contributes at the plate per plate appearance, weighting each way of reaching base by its run value',
  },
  pitching_fip: {
    name: 'FIP (fielding-independent pitching)',
    short: 'FIP',
    inline: 'FIP',
    plain: 'runs a pitcher allows based only on strikeouts, walks, hit batters and home runs, on an ERA-like scale',
  },
  baserunning_rv: { name: 'Baserunning value', short: 'Baserunning', inline: 'baserunning', plain: 'runs added on the bases per 100 times on base (Baseball-Reference)' },
  defense_rv: { name: 'Fielding value', short: 'Fielding', inline: 'fielding', plain: 'fielding and catcher runs per 1,000 defensive innings (Baseball-Reference)' },
  overall_war: {
    name: 'Hitter WAR (Baseball-Reference)',
    short: 'Hitter WAR',
    inline: 'hitter WAR',
    plain: 'Baseball-Reference wins above replacement per 600 plate appearances (bWAR, not FanGraphs fWAR)',
  },
  pitcher_war: {
    name: 'Pitcher WAR (Baseball-Reference)',
    short: 'Pitcher WAR',
    inline: 'pitcher WAR',
    plain: 'Baseball-Reference pitcher wins above replacement per 200 innings (bWAR, not FanGraphs fWAR)',
  },
};

export function performanceText(t: Pick<Target, 'id' | 'label' | 'short'>): { name: string; short: string; inline: string; plain: string } {
  return PERFORMANCE_TEXT[t.id] ?? { name: t.label, short: t.short, inline: t.short, plain: t.label };
}

/** Friendly meaning of a role label, shown next to the exact taxonomy term. */
export const ROLE_TEXT: Record<string, string> = {
  Projection: 'Earned a place: it improved forecasts on later, unseen seasons and passed every rule.',
  Diagnostic: 'Describes the player, but did not reliably improve this forecast beyond what the model already knew.',
  Exclude: 'Not supported as an added input for this target, given this baseline. Not a judgement that the stat is useless.',
  Context: 'A context variable (age, park, playing time) given a fixed role by the researchers, not tested as a skill.',
  'Augmented Projection': 'Adds value only for a covered subset of players.',
  'Insufficient Evidence': 'Too little data to run the test.',
  'Not evaluated': 'This pair was never tested, so there is no result.',
};

export type Q1Headline = { headline: string; tone: 'gain' | 'null' | 'harm' | 'context' };

/** Plain one-sentence answer for a single-metric contrast (Question 1). */
export function q1Headline(row: Pick<Evaluation, 'verdict' | 'delta_pct' | 'ci_low_pct' | 'ci_high_pct'>, metric: string, target: string): Q1Headline {
  if (row.verdict === 'Context') {
    return {
      headline: `${metric} is a context variable for ${target} forecasts: the researchers assigned it a fixed role rather than testing it as a skill.`,
      tone: 'context',
    };
  }
  const side = intervalSide(row.ci_low_pct, row.ci_high_pct);
  if (row.verdict === 'Projection' || row.verdict === 'Augmented Projection') {
    if (side === 'below') {
      return { headline: `Yes: adding ${metric} made ${target} forecasts more accurate on later seasons the model had not seen.`, tone: 'gain' };
    }
    return {
      headline: `Adding ${metric} improved ${target} forecasts in most test seasons and passed our rules, although the uncertainty range still includes no change.`,
      tone: 'gain',
    };
  }
  if (side === 'above') {
    return { headline: `No: adding ${metric} made ${target} forecasts slightly less accurate in our tests.`, tone: 'harm' };
  }
  if (side === 'below') {
    return {
      headline: `Adding ${metric} trimmed ${target} forecast error a little, but not by enough, or consistently enough, to earn a place under our rules.`,
      tone: 'null',
    };
  }
  return {
    headline: `We couldn't establish a reliable improvement from adding ${metric} to ${target} forecasts, once recent history was known.`,
    tone: 'null',
  };
}
