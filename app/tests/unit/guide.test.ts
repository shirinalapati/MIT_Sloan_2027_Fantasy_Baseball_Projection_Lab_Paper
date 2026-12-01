import { describe, expect, it } from 'vitest';
import type { DirectTargets } from '../../src/data/schemas';
import { readData } from '../helpers/data';
import { buildGuide, echoesHistory, EVIDENCE_TEXT, POPULAR } from '../../src/lib/guide';
import { primaryComparison } from '../../src/lib/direct';

const dt = readData<DirectTargets>('direct_targets');

describe('category guide: every statement comes from the exported data', () => {
  it('counts yearly selections exactly as the admitted sets record them', () => {
    for (const t of dt.targets) {
      const g = buildGuide(dt, t.id);
      const wins = dt.admitted.filter((a) => a.target === t.id);
      expect(g.windows).toBe(wins.length);
      for (const s of [...g.consistent, ...g.occasional, ...g.historyEcho]) {
        expect(s.kept).toBe(wins.filter((w) => w.selected.includes(s.id)).length);
      }
      // consistent = kept in at least half the years, and never a stat that only echoes the category's history
      for (const s of g.consistent) expect(s.kept * 2).toBeGreaterThanOrEqual(g.windows);
      for (const s of g.occasional) expect(s.kept * 2).toBeLessThan(g.windows);
      for (const s of [...g.consistent, ...g.occasional]) expect(echoesHistory(dt, t.id, s.id)).toBe(false);
    }
  });

  it('home runs: exit velocity is kept every year; ISO and OPS splits are reported as history, not discoveries', () => {
    const g = buildGuide(dt, 'hr');
    expect(g.consistent[0]).toMatchObject({ id: 'ev', kept: g.windows });
    expect(g.historyEcho.map((s) => s.id)).toEqual(expect.arrayContaining(['iso', 'ops_vs_rhp']));
    const barrel = g.misses.find((m) => m.id === 'barrel_pct');
    expect(barrel?.reason).toMatch(/added nothing once exit velocity was already in the forecast/);
    expect(g.misses.find((m) => m.id === 'max_ev')).toMatchObject({ tested: false });
  });

  it('stolen bases: sprint speed is the only stat kept; attempt rate only repeats steal history', () => {
    const g = buildGuide(dt, 'sb');
    expect([...g.consistent, ...g.occasional].map((s) => s.id)).toEqual(['sprint_speed']);
    expect(g.misses.find((m) => m.id === 'attempt_rate')?.reason).toMatch(/repeats the player's own stolen-base record/);
    expect(g.misses.find((m) => m.id === 'hp_to_1b')?.reason).toMatch(/did not improve forecasts by a meaningful amount/);
  });

  it('ratio categories: the broad elastic-net reality check and the popular stats that did not add', () => {
    for (const id of ['era', 'whip']) {
      const g = buildGuide(dt, id);
      expect(g.broaderModelBetter).toBe(true);
      expect(g.misses.length).toBeGreaterThan(0);
      for (const m of g.misses) expect(POPULAR[id]).toContain(m.id);
    }
    expect(buildGuide(dt, 'whip').misses.find((m) => m.id === 'stuff_plus')?.reason).toMatch(/Kept in only 2 of 6 yearly tests/);
  });

  it('evidence words follow the registered verdict and the near-threshold band', () => {
    for (const t of dt.targets) {
      const g = buildGuide(dt, t.id);
      const r = primaryComparison(dt, t.id, 'C vs A')!;
      expect(g.effect?.before).toBe(r.rmse_b);
      expect(g.effect?.after).toBe(r.rmse_a);
      expect(EVIDENCE_TEXT[g.evidence]).toBeTruthy();
    }
    expect(buildGuide(dt, 'hr').evidence).toBe('near-line');
    expect(buildGuide(dt, 'sb').evidence).toBe('near-line');
    expect(buildGuide(dt, 'era').evidence).toBe('clear');
    expect(buildGuide(dt, 'whip').evidence).toBe('clear');
  });

  it('counting categories report how many top picks the better forecasts shared with the history-only ranking', () => {
    const g = buildGuide(dt, 'hr');
    const s = dt.decision.summary.find((r) => r.group === 'hitter' && r.policy === 'C' && r.vs === 'A')!;
    expect(g.sharedPicks).toEqual({ shared: Math.round(s.mean_overlap_with_A), topN: s.top_n });
    expect(buildGuide(dt, 'era').sharedPicks).toBeNull();
  });
});
