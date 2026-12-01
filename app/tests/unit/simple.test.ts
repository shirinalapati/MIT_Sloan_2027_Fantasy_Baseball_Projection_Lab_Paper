import { describe, expect, it } from 'vitest';
import type { DirectTargets, Evaluation } from '../../src/data/schemas';
import { readData } from '../helpers/data';
import {
  caseArithmetic,
  caseSelectionText,
  defaultCasePair,
  fmtRange,
  fmtSig,
  inSentence,
  intervalSide,
  nativeEffect,
  plainVerdict,
  q1Headline,
  reading2026,
} from '../../src/lib/simple';
import { primaryComparison } from '../../src/lib/direct';

const dt = readData<DirectTargets>('direct_targets');
const evaluations = readData<Evaluation[]>('evaluations');

describe('number helpers', () => {
  it('fmtSig keeps two significant digits for small differences', () => {
    expect(fmtSig(0.14882)).toBe('0.15');
    expect(fmtSig(0.03532)).toBe('0.035');
    expect(fmtSig(0.0599)).toBe('0.060');
    expect(fmtSig(-0.0114)).toBe('−0.011');
  });

  it('fmtRange writes a plain signed range', () => {
    expect(fmtRange(-3.281, -0.544)).toBe('−3.28% to −0.54%');
    expect(fmtRange(-0.07, 0.2)).toBe('−0.07% to +0.20%');
  });

  it('intervalSide classifies a 95% interval relative to zero', () => {
    expect(intervalSide(-3, -1)).toBe('below');
    expect(intervalSide(1, 3)).toBe('above');
    expect(intervalSide(-1, 1)).toBe('includes');
  });

  it('inSentence lower-cases ordinary descriptions only', () => {
    expect(inSentence('Average exit velocity')).toBe('average exit velocity');
    expect(inSentence('Statcast sprint speed')).toBe('Statcast sprint speed');
    expect(inSentence('PA-weighted 2-year xwOBA')).toBe('PA-weighted 2-year xwOBA');
    expect(inSentence('xwOBA')).toBe('xwOBA');
  });
});

describe('native-unit effects come straight from the comparison rows', () => {
  it('C vs A: before is the baseline RMSE, after is the direct RMSE, and the percent matches', () => {
    for (const t of dt.targets) {
      const r = primaryComparison(dt, t.id, 'C vs A');
      expect(r).toBeDefined();
      if (!r) continue;
      const e = nativeEffect(r);
      expect(e.before).toBe(r.rmse_b);
      expect(e.after).toBe(r.rmse_a);
      expect(e.shrink).toBeCloseTo(r.rmse_b - r.rmse_a, 12);
      // the reported percent is the RMSE change relative to the baseline RMSE
      expect(((r.rmse_a - r.rmse_b) / r.rmse_b) * 100).toBeCloseTo(r.delta_pct, 2);
    }
  });

  it('plain verdicts never call a null result harmful', () => {
    expect(plainVerdict('adds information (player level)')).toEqual({ text: 'Reliable improvement', tone: 'gain' });
    // supported verdicts whose adjusted p sits just under 0.05 say so (independent check, P-MC)
    expect(plainVerdict('adds information (player level)', 0.036)).toEqual({ text: 'Supported, but close to the line', tone: 'gain' });
    expect(plainVerdict('adds information (player level)', 0.012)).toEqual({ text: 'Reliable improvement', tone: 'gain' });
    expect(plainVerdict('no detectable difference', 0.036)).toEqual({ text: 'No reliable difference', tone: 'null' });
    expect(plainVerdict('no detectable difference').tone).toBe('null');
    expect(plainVerdict('worse (player level)').tone).toBe('harm');
  });

  it('every 2026 primary reading is inconclusive and none carries a p-value', () => {
    for (const r of dt.retrospective_2026) expect(r.p_value).toBeNull();
    const primary = dt.retrospective_2026.filter((r) => ['C vs A', 'B vs A', 'C vs B'].includes(r.comparison));
    expect(primary).toHaveLength(12);
    for (const r of primary) expect(reading2026(r)).toMatch(/^Inconclusive/);
  });
});

describe('player-case arithmetic is recomputed from full-precision values', () => {
  it('matches the stored absolute errors and the helped flag for all declared cases', () => {
    expect(dt.cases).toHaveLength(20);
    for (const c of dt.cases) {
      const a = caseArithmetic(c);
      expect(a.errorBefore).toBeCloseTo(c.abs_error_baseline, 4);
      expect(a.errorAfter).toBeCloseTo(c.abs_error_direct, 4);
      expect(a.change).toBeCloseTo(c.signed_change_abs_error, 4);
      expect(a.helped).toBe(c.helped);
    }
  });

  it('labels extremes as non-representative and the median case as typical', () => {
    expect(caseSelectionText('median absolute forecast shift')).toMatchObject({ label: 'Typical case', typical: true });
    expect(caseSelectionText('extreme (largest error reduction; chosen for illustration)').typical).toBe(false);
    expect(caseSelectionText('extreme (largest error increase; chosen for illustration)').typical).toBe(false);
  });

  it('the default Player Stories pair is one typical case that helped and one that hurt, from different player groups', () => {
    const order = dt.targets.map((t) => t.id);
    const groupOf = (id: string) => dt.targets.find((t) => t.id === id)?.group ?? 'hitter';
    const [helped, hurt] = defaultCasePair(dt.cases, order, groupOf);
    expect(helped && caseArithmetic(helped).helped).toBe(true);
    expect(hurt && caseArithmetic(hurt).helped).toBe(false);
    expect(helped && /median/.test(helped.selection)).toBe(true);
    expect(hurt && /median/.test(hurt.selection)).toBe(true);
    expect(groupOf(helped!.target)).not.toBe(groupOf(hurt!.target));
  });
});

describe('Question 1 plain headlines', () => {
  const row = (metric: string, target: string) => evaluations.find((e) => e.metric === metric && e.target === target)!;

  it('sprint speed → baserunning is a clear yes; sprint speed → wOBA is inconclusive, never "useless"', () => {
    expect(q1Headline(row('sprint_speed', 'baserunning_rv'), 'Statcast sprint speed', 'baserunning')).toMatchObject({ tone: 'gain' });
    const w = q1Headline(row('sprint_speed', 'hitting_woba'), 'Statcast sprint speed', 'wOBA');
    expect(w.tone).toBe('null');
    expect(w.headline).toMatch(/couldn't establish a reliable improvement/);
    expect(w.headline).not.toMatch(/useless|no effect/i);
  });
});

describe('audit follow-ups', () => {
  it('flags only supported primary verdicts whose adjusted p sits just under 0.05', async () => {
    const { nearThresholdNote } = await import('../../src/lib/simple');
    const rows = (t: string) => ['C vs A', 'B vs A', 'C vs B'].map((c) => primaryComparison(dt, t, c)!);
    const hr = nearThresholdNote(rows('hr'));
    expect(hr).toMatch(/C vs A \(adjusted p 0\.036\) and B vs A \(adjusted p 0\.036\)/);
    expect(nearThresholdNote(rows('sb'))).toMatch(/C vs A \(adjusted p 0\.036\)/);
    expect(nearThresholdNote(rows('era'))).toBeNull();
    expect(nearThresholdNote(rows('whip'))).toBeNull();
  });

  it('q1_pooled matches the published pooled flagship contrasts (one estimand, one interval)', () => {
    const pooled = readData<{ rows: Array<{ target: string; metric: string; pooled_pct: number; pooled_ci_low_pct: number | null; pooled_ci_high_pct: number | null }> }>('q1_pooled');
    const flagships = readData<Array<Record<string, unknown>>>('flagships');
    const pairs: Array<[string, string, string]> = [
      ['H5', 'baserunning_rv', 'sprint_speed'],
      ['H7', 'hitting_woba', 'sprint_speed'],
      ['H6', 'pitching_fip', 'k_pct'],
    ];
    for (const [h, target, metric] of pairs) {
      const f = flagships.find((x) => x.Hypothesis === h)!;
      const m = /^([+-]?\d+(?:\.\d+)?) \[([+-]?\d+(?:\.\d+)?), ([+-]?\d+(?:\.\d+)?)\]$/.exec(String(f['2019–25 pooled, % [cluster CI]']))!;
      const r = pooled.rows.find((x) => x.target === target && x.metric === metric)!;
      expect(r.pooled_pct).toBeCloseTo(Number(m[1]), 2);
      expect(r.pooled_ci_low_pct!).toBeCloseTo(Number(m[2]), 2);
      expect(r.pooled_ci_high_pct!).toBeCloseTo(Number(m[3]), 2);
    }
    expect(pooled.rows).toHaveLength(208);
  });
});
