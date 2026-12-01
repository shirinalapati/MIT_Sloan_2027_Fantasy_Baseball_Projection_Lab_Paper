/**
 * Prediction error in baseball units, for one metric × target result in Explore Metrics.
 *
 * Every conversion uses the matched pair from the same experiment:
 * - Question 1: the pooled 2019–2025 baseline RMSE and the pooled ΔRMSE for that one metric (q1_pooled.json);
 *   the published percentage is exactly 100 × ΔRMSE / baseline RMSE (checked by validate-data).
 * - Question 2: the window's mean baseline RMSE and mean ΔRMSE over the same inner test seasons
 *   (direct_targets.json evaluations); again percentage = 100 × ΔRMSE / baseline RMSE.
 * Nothing here uses the combined gain of the full selected set, and no value is invented: when the
 * pair is missing, errorChange returns null and the page keeps the percentage alone.
 *
 * RMSE is the typical size of forecast misses across many player-seasons. A smaller RMSE is not extra
 * home runs, steals or WAR for any player.
 */
import { MINUS } from './format';

interface UnitSpec {
  /** Unit words used after a number ("8.89 home runs"). */
  unit: string;
  /** Multiply raw RMSE by this to reach the display unit (wOBA → wOBA points). */
  scale: number;
}

const UNITS: Record<string, UnitSpec> = {
  // Question 2 fantasy categories
  hr: { unit: 'home runs', scale: 1 },
  sb: { unit: 'stolen bases', scale: 1 },
  era: { unit: 'earned runs per nine innings', scale: 1 },
  whip: { unit: 'walks plus hits per inning', scale: 1 },
  // Question 1 performance targets (denominators as defined in targets.json)
  hitting_woba: { unit: 'wOBA points', scale: 1000 },
  pitching_fip: { unit: 'runs per nine innings (FIP scale)', scale: 1 },
  baserunning_rv: { unit: 'baserunning runs per 100 times on base', scale: 1 },
  defense_rv: { unit: 'fielding runs per 1,000 defensive innings', scale: 1 },
  overall_war: { unit: 'WAR per 600 plate appearances', scale: 1 },
  pitcher_war: { unit: 'WAR per 200 innings pitched', scale: 1 },
};

export function unitFor(target: string): string {
  return UNITS[target]?.unit ?? 'units of the predicted statistic';
}

export interface ErrorChange {
  /** Display values, already scaled and rounded to `digits`; diff = after − before exactly as shown. */
  before: number;
  after: number;
  diff: number;
  /** Exact percentage from the unrounded pair (equals the published percentage). */
  pct: number;
  unit: string;
  digits: number;
}

/** Decimals that keep the difference readable to two significant figures (between 2 and 4). */
function digitsForDiff(diff: number): number {
  const a = Math.abs(diff);
  if (!(a > 0)) return 2;
  return Math.min(4, Math.max(2, Math.ceil(-Math.log10(a)) + 1));
}

function roundTo(x: number, d: number): number {
  const f = 10 ** d;
  return Math.round(x * f) / f;
}

/** Matched baseline RMSE + ΔRMSE → before/after/difference in baseball units, or null when the pair is missing. */
export function errorChange(target: string, baselineRmse: number | null | undefined, deltaRmse: number | null | undefined): ErrorChange | null {
  if (baselineRmse === null || baselineRmse === undefined || deltaRmse === null || deltaRmse === undefined) return null;
  if (!(baselineRmse > 0) || !Number.isFinite(deltaRmse)) return null;
  const spec = UNITS[target] ?? { unit: unitFor(target), scale: 1 };
  const digits = digitsForDiff(deltaRmse * spec.scale);
  const before = roundTo(baselineRmse * spec.scale, digits);
  const after = roundTo((baselineRmse + deltaRmse) * spec.scale, digits);
  return { before, after, diff: roundTo(after - before, digits), pct: (100 * deltaRmse) / baselineRmse, unit: spec.unit, digits };
}

export function fmtNum(x: number, digits: number): string {
  const s = Math.abs(x).toFixed(digits);
  if (Number(s) === 0) return s;
  return (x < 0 ? MINUS : '') + s;
}

/** Signed difference for tables: "−0.13 HR"-style, using the full unit words. */
export function fmtDiff(ch: ErrorChange): string {
  const s = fmtNum(ch.diff, ch.digits);
  return `${ch.diff > 0 ? '+' : ''}${s}`;
}

/** Materiality used across the site: changes smaller than 0.5% of the baseline error are "essentially no change". */
export const TINY_PCT = 0.5;

/**
 * One plain sentence in baseball units. `what` is the adjective for the predicted statistic
 * ("home-run", "wOBA"). Never says a player gained anything.
 */
export function errorSentence(ch: ErrorChange, what: string): string {
  const b = fmtNum(ch.before, ch.digits);
  const a = fmtNum(ch.after, ch.digits);
  const d = fmtNum(Math.abs(ch.diff), ch.digits);
  const pct = Math.abs(ch.pct).toFixed(2);
  if (Math.abs(ch.pct) < TINY_PCT)
    return `Essentially no change: adding it moved the typical ${what} prediction error from ${b} to ${a} ${ch.unit} (${pct}%).`;
  if (ch.pct < 0) {
    const small = Math.abs(ch.pct) < 2 ? ' That is a small improvement.' : '';
    return `Adding it reduced the typical ${what} prediction error from ${b} to ${a} ${ch.unit}, an improvement of ${d} ${ch.unit} (${pct}% less error).${small}`;
  }
  return `Adding it made forecasts slightly worse: the typical ${what} prediction error rose from ${b} to ${a} ${ch.unit}, ${d} ${ch.unit} more (${pct}% more error).`;
}

/** What RMSE is not. Shown under every baseball-unit result. */
export function notPerPlayer(unit: string): string {
  return `This is how far forecasts typically miss across many player-seasons. It does not mean any player gained or lost ${unit}.`;
}
