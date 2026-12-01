/**
 * "How fantasy baseball works": the three scoring formats, the platform defaults the page quotes, and the
 * arithmetic behind its small interactive examples.
 *
 * Everything computed here is educational arithmetic on hypothetical numbers. It is not a research result,
 * a projection, a ranking or advice. Each fact below comes from a page listed in FORMAT_SOURCES:
 * - Yahoo default categories and points weights: Yahoo Help, re-checked 2026-11-30.
 * - Format definitions: ESPN "Scoring Formats" and Yahoo "Head-to-Head scoring", read 2026-11-30.
 * - Rotisserie points in a 10-team league (10 for first, 1 for last) and CBS weights: CBS terms, read 2026-11-13.
 */

export type Better = 'higher' | 'lower';

export interface CategoryDef {
  id: string;
  /** Plain name, e.g. "Home runs". */
  name: string;
  better: Better;
  /** Decimal places a league displays; values are compared at this precision. */
  decimals: number;
  /** One of the four categories my study tested directly. */
  tested: boolean;
}

/** Yahoo's default 5×5 categories (the same ten are used by rotisserie and head-to-head category leagues). */
export const CATEGORIES_5X5: readonly CategoryDef[] = [
  { id: 'R', name: 'Runs', better: 'higher', decimals: 0, tested: false },
  { id: 'HR', name: 'Home runs', better: 'higher', decimals: 0, tested: true },
  { id: 'RBI', name: 'Runs batted in', better: 'higher', decimals: 0, tested: false },
  { id: 'SB', name: 'Stolen bases', better: 'higher', decimals: 0, tested: true },
  { id: 'AVG', name: 'Batting average', better: 'higher', decimals: 3, tested: false },
  { id: 'W', name: 'Wins', better: 'higher', decimals: 0, tested: false },
  { id: 'SV', name: 'Saves', better: 'higher', decimals: 0, tested: false },
  { id: 'K', name: 'Strikeouts', better: 'higher', decimals: 0, tested: false },
  { id: 'ERA', name: 'Earned run average', better: 'lower', decimals: 2, tested: true },
  { id: 'WHIP', name: 'Walks plus hits per inning', better: 'lower', decimals: 2, tested: true },
];

export const TESTED_CATEGORIES: readonly CategoryDef[] = CATEGORIES_5X5.filter((c) => c.tested);
export const UNTESTED_CATEGORIES: readonly CategoryDef[] = CATEGORIES_5X5.filter((c) => !c.tested);

/** Round to a fixed number of decimals, so numbers that look equal compare as equal (0.2620 vs 0.262). */
export function roundTo(x: number, decimals: number): number {
  const f = 10 ** decimals;
  return Math.round(x * f) / f;
}

// ---------------------------------------------------------------------------------------- rotisserie

/**
 * Rotisserie points for one category. With n teams the best team earns n points and the worst earns 1.
 * Tied teams share the average of the points they cover: two teams tied for 2nd and 3rd in a 4-team
 * league get (3 + 2) / 2 = 2.5 each. For ERA and WHIP the lowest value is best.
 */
export function rotoCategoryPoints(values: readonly number[], better: Better, decimals = 6): number[] {
  const n = values.length;
  const v = values.map((x) => roundTo(x, decimals));
  const order = v.map((_, i) => i).sort((a, b) => (better === 'higher' ? v[b] - v[a] : v[a] - v[b]));
  const points = new Array<number>(n).fill(0);
  let i = 0;
  while (i < n) {
    let j = i;
    while (j + 1 < n && v[order[j + 1]] === v[order[i]]) j += 1;
    const share = (n - i + (n - j)) / 2;
    for (let k = i; k <= j; k += 1) points[order[k]] = share;
    i = j + 1;
  }
  return points;
}

export interface RotoRow {
  team: string;
  values: number[];
  points: number[];
  total: number;
  /** 1 = first. Teams with equal totals share a place. */
  place: number;
  tied: boolean;
}

/** Season standings: points in every category, the total, and each team's place. `values[team][category]`. */
export function rotoStandings(teams: readonly string[], cats: readonly CategoryDef[], values: ReadonlyArray<ReadonlyArray<number>>): RotoRow[] {
  const perCategory = cats.map((c, ci) =>
    rotoCategoryPoints(
      values.map((row) => row[ci]),
      c.better,
      c.decimals,
    ),
  );
  const rows: RotoRow[] = teams.map((team, ti) => {
    const points = cats.map((_, ci) => perCategory[ci][ti]);
    return { team, values: [...values[ti]], points, total: points.reduce((s, p) => s + p, 0), place: 0, tied: false };
  });
  for (const r of rows) {
    r.place = 1 + rows.filter((o) => o.total > r.total).length;
    r.tied = rows.some((o) => o !== r && o.total === r.total);
  }
  return rows;
}

/** A hypothetical 4-team league scored only on the four categories I tested, to keep the example small. */
export const ROTO_EXAMPLE = {
  teams: ['Your team', 'Team B', 'Team C', 'Team D'],
  categories: TESTED_CATEGORIES,
  // HR, SB, ERA, WHIP season totals (made-up numbers)
  values: [
    [230, 120, 3.9, 1.22],
    [250, 90, 4.1, 1.25],
    [210, 140, 3.7, 1.18],
    [230, 100, 4.3, 1.3],
  ],
} as const;

// ---------------------------------------------------------------------------------------- head-to-head categories

export type Outcome = 'win' | 'loss' | 'tie';

/** One category of a weekly matchup, from your team's side. */
export function h2hOutcome(mine: number, theirs: number, better: Better, decimals = 6): Outcome {
  const a = roundTo(mine, decimals);
  const b = roundTo(theirs, decimals);
  if (a === b) return 'tie';
  const mineBetter = better === 'higher' ? a > b : a < b;
  return mineBetter ? 'win' : 'loss';
}

export interface Record3 {
  wins: number;
  losses: number;
  ties: number;
}

/** "Each category" scoring: every category is its own win, loss or tie (e.g. 6–3–1). */
export function h2hRecord(outcomes: readonly Outcome[]): Record3 {
  return {
    wins: outcomes.filter((o) => o === 'win').length,
    losses: outcomes.filter((o) => o === 'loss').length,
    ties: outcomes.filter((o) => o === 'tie').length,
  };
}

/** "Most categories" (ESPN) or "one win" (Yahoo) scoring: the whole week counts as a single result. */
export function h2hSingleResult(r: Record3): Outcome {
  if (r.wins > r.losses) return 'win';
  if (r.wins < r.losses) return 'loss';
  return 'tie';
}

/** One hypothetical week. Totals are made up; they give the 6–3–1 example used in ESPN's definition. */
export const H2H_EXAMPLE: { mine: Record<string, number>; theirs: Record<string, number> } = {
  mine: { R: 32, HR: 9, RBI: 30, SB: 4, AVG: 0.262, W: 4, SV: 3, K: 58, ERA: 3.45, WHIP: 1.18 },
  theirs: { R: 28, HR: 11, RBI: 30, SB: 6, AVG: 0.255, W: 3, SV: 2, K: 61, ERA: 3.9, WHIP: 1.21 },
};

// ---------------------------------------------------------------------------------------- head-to-head points

export interface PointStat {
  id: string;
  label: string;
  /** Yahoo's default weight (Yahoo Help, default league settings). */
  yahoo: number;
}

export const HITTER_POINTS: readonly PointStat[] = [
  { id: '1B', label: 'Singles', yahoo: 2.6 },
  { id: '2B', label: 'Doubles', yahoo: 5.2 },
  { id: '3B', label: 'Triples', yahoo: 7.8 },
  { id: 'HR', label: 'Home runs', yahoo: 10.4 },
  { id: 'R', label: 'Runs', yahoo: 1.9 },
  { id: 'RBI', label: 'Runs batted in', yahoo: 1.9 },
  { id: 'BB', label: 'Walks', yahoo: 2.6 },
  { id: 'HBP', label: 'Hit by pitch', yahoo: 2.6 },
  { id: 'SB', label: 'Stolen bases', yahoo: 4.2 },
];

export const PITCHER_POINTS: readonly PointStat[] = [
  { id: 'OUT', label: 'Outs recorded', yahoo: 1 },
  { id: 'K', label: 'Strikeouts', yahoo: 3 },
  { id: 'W', label: 'Wins', yahoo: 8 },
  { id: 'SV', label: 'Saves', yahoo: 8 },
  { id: 'ER', label: 'Earned runs allowed', yahoo: -3 },
  { id: 'H', label: 'Hits allowed', yahoo: -1.3 },
  { id: 'BB', label: 'Walks allowed', yahoo: -1.3 },
  { id: 'HBP', label: 'Hit batters', yahoo: -1.3 },
];

/** Made-up, round-number season lines for the calculator. Not real players. */
export const EXAMPLE_HITTER: Readonly<Record<string, number>> = { '1B': 100, '2B': 30, '3B': 2, HR: 25, R: 85, RBI: 80, BB: 60, HBP: 5, SB: 10 };
export const EXAMPLE_PITCHER: Readonly<Record<string, number>> = { OUT: 540, K: 180, W: 12, SV: 0, ER: 70, H: 160, BB: 50, HBP: 6 };

/** Strikeout weights on three platforms; an inning is worth 3 points on all three (Yahoo: 3 outs × 1). */
export const STRIKEOUT_WEIGHTS = { Yahoo: 3, ESPN: 1, CBS: 0.5 } as const;

export function yahooWeights(stats: readonly PointStat[]): Record<string, number> {
  return Object.fromEntries(stats.map((s) => [s.id, s.yahoo]));
}

export interface PointsLine {
  id: string;
  label: string;
  count: number;
  weight: number;
  points: number;
}

/** Points = Σ (season total × weight). Missing or non-numeric entries count as 0. */
export function pointsBreakdown(
  stats: readonly PointStat[],
  counts: Readonly<Record<string, number>>,
  weights: Readonly<Record<string, number>>,
): { rows: PointsLine[]; total: number } {
  const rows = stats.map((s) => {
    const count = Number.isFinite(counts[s.id]) ? counts[s.id] : 0;
    const weight = Number.isFinite(weights[s.id]) ? weights[s.id] : 0;
    return { id: s.id, label: s.label, count, weight, points: count * weight };
  });
  // round once at the end so 0.1-weight sums do not show floating-point dust
  return { rows, total: roundTo(rows.reduce((s, r) => s + r.points, 0), 6) };
}

/** The same pitcher line in category terms: innings = outs / 3, ERA = 9 × ER / IP, WHIP = (BB + H) / IP. */
export function impliedRatios(line: Readonly<Record<string, number>>): { ip: number; era: number; whip: number } | null {
  const outs = line.OUT ?? 0;
  if (!(outs > 0)) return null;
  const ip = outs / 3;
  return { ip, era: (9 * (line.ER ?? 0)) / ip, whip: ((line.BB ?? 0) + (line.H ?? 0)) / ip };
}

/** Innings in baseball notation: 180 outs → "60", 541 outs → "180⅓". */
export function fmtInnings(ip: number): string {
  const outs = Math.round(ip * 3);
  const whole = Math.floor(outs / 3);
  const rest = outs % 3;
  return `${whole}${rest === 1 ? '⅓' : rest === 2 ? '⅔' : ''}`;
}

// ---------------------------------------------------------------------------------------- sources

export interface FormatSource {
  label: string;
  url: string;
  used_for: string;
  accessed: string;
}

export const FORMAT_SOURCES: readonly FormatSource[] = [
  {
    label: 'Yahoo Help: Default league settings in Fantasy Baseball',
    url: 'https://help.yahoo.com/kb/default-league-settings-fantasy-baseball-sln6785.html',
    used_for: 'Default 5×5 categories, default points weights, and head-to-head points as the default scoring type for private leagues.',
    accessed: '30 November 2026',
  },
  {
    label: 'Yahoo Help: Head-to-Head scoring in Yahoo Fantasy',
    url: 'https://help.yahoo.com/kb/head-to-head-scoring-yahoo-fantasy-sln6212.html',
    used_for: 'How weekly head-to-head points, categories and one-win matchups are decided.',
    accessed: '30 November 2026',
  },
  {
    label: 'ESPN Fan Support: Scoring Formats (fantasy baseball)',
    url: 'https://support.espn.com/hc/en-us/articles/360003913632-Scoring-Formats',
    used_for: 'Definitions of rotisserie, head-to-head points, each category and most categories (page updated 9 November 2026).',
    accessed: '30 November 2026',
  },
  {
    label: 'Yahoo Sports: Yahoo Fantasy Baseball 101 guide for the 2026 MLB season',
    url: 'https://sports.yahoo.com/fantasy/article/yahoo-fantasy-baseball-a-101-guide-on-how-to-play-for-the-2026-mlb-season-162443777.html',
    used_for: 'Head-to-head points became the default for newly created leagues in 2026 (published 10 February 2026).',
    accessed: '13 November 2026',
  },
  {
    label: 'ESPN Fan Support: Standard Scoring for Public Baseball leagues',
    url: 'https://support.espn.com/hc/en-us/articles/360057163871-Standard-Scoring-for-Public-Baseball-leagues',
    used_for: 'ESPN points: 3 per inning pitched and 1 per strikeout.',
    accessed: '13 November 2026',
  },
  {
    label: 'CBS Sports: 2026 CBSSports.com Free Fantasy Baseball Leagues Terms',
    url: 'https://cbssports.com/fantasy/baseball/games/free/rules',
    used_for: 'Rotisserie points in a 10-team league (10 for first, 1 for last); points: 3 per inning and 0.5 per strikeout.',
    accessed: '13 November 2026',
  },
];
