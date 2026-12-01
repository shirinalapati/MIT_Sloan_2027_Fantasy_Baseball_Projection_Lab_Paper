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

/** Percent with one decimal and no sign: 1.887 → "1.9%". */
export function fmtPctAbs(x: number, digits = 1): string {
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

/** Plain verdict for a registered Question 2 comparison. Null results are "no reliable difference", never "harmful". */
export function plainVerdict(verdict: string): { text: string; tone: 'gain' | 'null' | 'harm' } {
  switch (verdict) {
    case 'adds information (player level)':
      return { text: 'Reliable improvement', tone: 'gain' };
    case 'worse (player level)':
      return { text: 'Less accurate', tone: 'harm' };
    case 'no detectable difference':
      return { text: 'No reliable difference', tone: 'null' };
    default:
      return { text: 'Descriptive only (no test)', tone: 'null' };
  }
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
