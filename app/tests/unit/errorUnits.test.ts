import { describe, expect, it } from 'vitest';
import { readData } from '../helpers/data';
import type { DirectTargets, Q1Pooled } from '../../src/data/schemas';
import { errorChange, errorSentence, notPerPlayer, unitFor } from '../../src/lib/errorUnits';

const SCALE: Record<string, number> = { hitting_woba: 1000 };

/** Every displayed value must come from the matched pair and reproduce the published percentage. */
function checkPair(target: string, base: number, delta: number, publishedPct: number) {
  const ch = errorChange(target, base, delta)!;
  const s = SCALE[target] ?? 1;
  const tol = 10 ** -ch.digits;
  expect(ch).not.toBeNull();
  // the shown difference is exactly shown-after minus shown-before
  expect(Math.abs(ch.diff - (ch.after - ch.before))).toBeLessThan(1e-9);
  // and within display rounding of the experiment's own baseline, augmented RMSE and ΔRMSE
  expect(Math.abs(ch.before - base * s)).toBeLessThanOrEqual(tol / 2 + 1e-9);
  expect(Math.abs(ch.after - (base + delta) * s)).toBeLessThanOrEqual(tol / 2 + 1e-9);
  expect(Math.abs(ch.diff - delta * s)).toBeLessThanOrEqual(tol + 1e-9);
  expect(Math.abs(ch.pct - publishedPct)).toBeLessThan(1e-3);
}

describe('baseball-unit prediction errors match the experiments', () => {
  it('Question 1: every pooled metric × target pair', () => {
    const rows = readData<Q1Pooled>('q1_pooled').rows.filter((r) => r.pooled_base_rmse !== null);
    expect(rows.length).toBeGreaterThan(200);
    for (const r of rows) checkPair(r.target, r.pooled_base_rmse!, r.pooled_delta_rmse, r.pooled_pct);
  });

  it('Question 2: every window evaluation that has a percentage', () => {
    const ev = readData<DirectTargets>('direct_targets').evaluations.filter((e) => e.delta_pct_of_baseline !== null);
    expect(ev.length).toBeGreaterThan(1000);
    for (const e of ev) checkPair(e.target, e.baseline_rmse!, e.oos_rmse_delta!, e.delta_pct_of_baseline!);
  });

  it('returns null instead of inventing a conversion when the pair is missing', () => {
    expect(errorChange('hr', null, -0.1)).toBeNull();
    expect(errorChange('hr', 8, null)).toBeNull();
    expect(errorChange('hr', 0, -0.1)).toBeNull();
  });

  it('uses the stated unit for every target', () => {
    expect(unitFor('hr')).toBe('home runs');
    expect(unitFor('hitting_woba')).toBe('wOBA points');
    expect(unitFor('baserunning_rv')).toMatch(/per 100 times on base/);
    expect(unitFor('defense_rv')).toMatch(/per 1,000 defensive innings/);
    expect(unitFor('overall_war')).toBe('WAR per 600 plate appearances');
    expect(unitFor('pitcher_war')).toBe('WAR per 200 innings pitched');
  });

  it('describes small, negative and no-change results honestly, never as a player gain', () => {
    expect(errorSentence(errorChange('hr', 8.436, -0.0979)!, 'home-run')).toBe(
      'Adding it reduced the typical home-run prediction error from 8.436 to 8.338 home runs, an improvement of 0.098 home runs (1.16% less error). That is a small improvement.',
    );
    expect(errorSentence(errorChange('sb', 6.0, 0.02)!, 'stolen-base')).toMatch(/^Essentially no change/);
    expect(errorSentence(errorChange('era', 1.3, 0.02)!, 'ERA')).toMatch(/^Adding it made forecasts slightly worse/);
    expect(notPerPlayer('home runs')).toMatch(/does not mean any player gained or lost home runs/);
  });
});
