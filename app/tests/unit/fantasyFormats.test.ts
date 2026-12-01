import { describe, expect, it } from 'vitest';
import {
  CATEGORIES_5X5,
  EXAMPLE_HITTER,
  EXAMPLE_PITCHER,
  FORMAT_SOURCES,
  H2H_EXAMPLE,
  HITTER_POINTS,
  PITCHER_POINTS,
  ROTO_EXAMPLE,
  STRIKEOUT_WEIGHTS,
  TESTED_CATEGORIES,
  fmtInnings,
  h2hOutcome,
  h2hRecord,
  h2hSingleResult,
  impliedRatios,
  pointsBreakdown,
  roundTo,
  rotoCategoryPoints,
  rotoStandings,
  yahooWeights,
} from '../../src/lib/fantasyFormats';

describe('the facts the guide quotes', () => {
  it('uses the ten Yahoo default 5×5 categories, of which the study tested HR, SB, ERA and WHIP', () => {
    expect(CATEGORIES_5X5.map((c) => c.id)).toEqual(['R', 'HR', 'RBI', 'SB', 'AVG', 'W', 'SV', 'K', 'ERA', 'WHIP']);
    expect(TESTED_CATEGORIES.map((c) => c.id)).toEqual(['HR', 'SB', 'ERA', 'WHIP']);
    expect(CATEGORIES_5X5.filter((c) => c.better === 'lower').map((c) => c.id)).toEqual(['ERA', 'WHIP']);
  });

  it("matches Yahoo's default points weights (Yahoo Help, checked 2026-11-30)", () => {
    expect(yahooWeights(HITTER_POINTS)).toEqual({ '1B': 2.6, '2B': 5.2, '3B': 7.8, HR: 10.4, R: 1.9, RBI: 1.9, BB: 2.6, HBP: 2.6, SB: 4.2 });
    expect(yahooWeights(PITCHER_POINTS)).toEqual({ OUT: 1, K: 3, W: 8, SV: 8, ER: -3, H: -1.3, BB: -1.3, HBP: -1.3 });
    expect(STRIKEOUT_WEIGHTS).toEqual({ Yahoo: 3, ESPN: 1, CBS: 0.5 });
  });

  it('lists a dated https source for every fact', () => {
    expect(FORMAT_SOURCES.length).toBeGreaterThanOrEqual(5);
    for (const s of FORMAT_SOURCES) {
      expect(s.url).toMatch(/^https:\/\//);
      expect(s.accessed).toMatch(/November 2026$/);
    }
  });
});

describe('rotisserie points', () => {
  it('gives n points to the best team and 1 to the worst', () => {
    expect(rotoCategoryPoints([250, 230, 210, 190], 'higher')).toEqual([4, 3, 2, 1]);
    expect(rotoCategoryPoints([10, 9, 8, 7, 6, 5, 4, 3, 2, 1], 'higher')).toEqual([10, 9, 8, 7, 6, 5, 4, 3, 2, 1]);
  });

  it('treats the lowest ERA or WHIP as best', () => {
    expect(rotoCategoryPoints([3.9, 4.1, 3.7, 4.3], 'lower')).toEqual([3, 2, 4, 1]);
  });

  it('splits points between tied teams', () => {
    expect(rotoCategoryPoints([230, 250, 210, 230], 'higher')).toEqual([2.5, 4, 1, 2.5]);
    expect(rotoCategoryPoints([5, 5, 5, 1], 'higher')).toEqual([3, 3, 3, 1]);
    expect(rotoCategoryPoints([1, 1, 1, 1], 'lower')).toEqual([2.5, 2.5, 2.5, 2.5]);
  });

  it('compares at the displayed precision', () => {
    expect(rotoCategoryPoints([3.901, 3.899], 'lower', 2)).toEqual([1.5, 1.5]);
  });

  it('reproduces the example standings, including the shared second-and-third place in home runs', () => {
    const rows = rotoStandings(ROTO_EXAMPLE.teams, ROTO_EXAMPLE.categories, ROTO_EXAMPLE.values);
    expect(rows.map((r) => r.total)).toEqual([11.5, 9, 13, 6.5]);
    expect(rows.map((r) => r.place)).toEqual([2, 3, 1, 4]);
    expect(rows[0].points).toEqual([2.5, 3, 3, 3]);
    // every category hands out 4 + 3 + 2 + 1 = 10 points
    expect(rows.reduce((s, r) => s + r.total, 0)).toBe(10 * ROTO_EXAMPLE.categories.length);
  });

  it('shares a place when totals tie', () => {
    const cats = ROTO_EXAMPLE.categories.slice(0, 1);
    const rows = rotoStandings(['A', 'B', 'C'], cats, [[5], [5], [1]]);
    expect(rows.map((r) => [r.place, r.tied])).toEqual([
      [1, true],
      [1, true],
      [3, false],
    ]);
  });
});

describe('head-to-head categories', () => {
  it('scores each category as a win, loss or tie, with lower ERA and WHIP winning', () => {
    expect(h2hOutcome(9, 11, 'higher')).toBe('loss');
    expect(h2hOutcome(3.45, 3.9, 'lower')).toBe('win');
    expect(h2hOutcome(0.262, 0.262, 'higher', 3)).toBe('tie');
    expect(h2hOutcome(0.2621, 0.2619, 'higher', 3)).toBe('tie');
  });

  it('reproduces the 6–3–1 example week from ESPN’s definition', () => {
    const outcomes = CATEGORIES_5X5.map((c) => h2hOutcome(H2H_EXAMPLE.mine[c.id], H2H_EXAMPLE.theirs[c.id], c.better, c.decimals));
    const rec = h2hRecord(outcomes);
    expect(rec).toEqual({ wins: 6, losses: 3, ties: 1 });
    expect(h2hSingleResult(rec)).toBe('win');
    expect(h2hSingleResult({ wins: 4, losses: 4, ties: 2 })).toBe('tie');
    expect(h2hSingleResult({ wins: 3, losses: 6, ties: 1 })).toBe('loss');
  });
});

describe('head-to-head points', () => {
  it('adds season total × weight for the example hitter and pitcher', () => {
    expect(pointsBreakdown(HITTER_POINTS, EXAMPLE_HITTER, yahooWeights(HITTER_POINTS)).total).toBeCloseTo(1216.1, 6);
    expect(pointsBreakdown(PITCHER_POINTS, EXAMPLE_PITCHER, yahooWeights(PITCHER_POINTS)).total).toBeCloseTo(685.2, 6);
  });

  it('responds to an edited weight: an ESPN-style strikeout (1 point) takes 360 points off the example pitcher', () => {
    const w = { ...yahooWeights(PITCHER_POINTS), K: STRIKEOUT_WEIGHTS.ESPN };
    expect(pointsBreakdown(PITCHER_POINTS, EXAMPLE_PITCHER, w).total).toBeCloseTo(685.2 - 2 * 180, 6);
  });

  it('counts missing or non-numeric entries as zero and shows no floating-point dust', () => {
    const r = pointsBreakdown(HITTER_POINTS, { HR: 3 }, { HR: 0.1, SB: Number.NaN });
    expect(r.total).toBe(0.3);
    expect(r.rows.find((x) => x.id === 'SB')?.points).toBe(0);
  });

  it('turns the example pitcher line into category ratios', () => {
    const r = impliedRatios(EXAMPLE_PITCHER);
    expect(r?.ip).toBe(180);
    expect(roundTo(r!.era, 2)).toBe(3.5);
    expect(roundTo(r!.whip, 3)).toBe(1.167);
    expect(impliedRatios({ OUT: 0 })).toBeNull();
  });

  it('writes innings in baseball notation', () => {
    expect(fmtInnings(180)).toBe('180');
    expect(fmtInnings(541 / 3)).toBe('180⅓');
    expect(fmtInnings(542 / 3)).toBe('180⅔');
  });
});
