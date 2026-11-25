import { describe, expect, it } from 'vitest';
import type { DirectTargets } from '../../src/data/schemas';
import { DIRECT_TARGET_IDS } from '../../src/data/constants';
import {
  attritionRange,
  bridgeTargetId,
  caseDigits,
  caseKind,
  countPhrase,
  directComparisonTitle,
  directModelShort,
  directSlots,
  directTitle,
  directVerdictInfo,
  featuredCases,
  filterDirectCases,
  foldsImproved,
  intervalReading,
  isDirectTargetId,
  listPhrase,
  lookupDirect,
  negativeForecastCases,
  numberWord,
  primaryComparison,
  resolveDirectTier,
  summarizeDirect,
  zeroShareRange,
} from '../../src/lib/direct';
import { lookupEvaluation, metricIndex } from '../../src/lib/lookup';
import { fmtOrdinal } from '../../src/lib/format';
import { loadAll } from '../helpers/data';

const data = loadAll();
const dt = data.direct_targets as DirectTargets;
const mIdx = metricIndex(data.metrics);
const without = (id: string): DirectTargets => ({ ...dt, targets: dt.targets.filter((t) => t.id !== id) });

describe('Question 2 categories', () => {
  it('lists the registered categories in protocol order, each with its data row', () => {
    const slots = directSlots(dt);
    expect(slots.map((s) => s.id)).toEqual([...DIRECT_TARGET_IDS]);
    expect(slots.every((s) => s.target)).toBe(true);
    expect(slots.map((s) => s.short)).toEqual(['HR', 'SB', 'ERA', 'WHIP']);
    expect(directTitle(dt.targets[0])).toBe('Home runs (HR)');
    expect(directTitle(dt.targets.find((t) => t.id === 'era')!)).toBe('ERA');
  });

  it('keeps a slot for a category missing from the data, with no target row (never fabricated)', () => {
    const slots = directSlots(without('whip'));
    const whip = slots.find((s) => s.id === 'whip');
    expect(whip).toBeDefined();
    expect(whip!.target).toBeUndefined();
    expect(whip!.label).toBe('WHIP');
    expect(isDirectTargetId(without('whip'), 'whip')).toBe(true);
    expect(isDirectTargetId(dt, 'hitting_woba')).toBe(false);
    expect(isDirectTargetId(dt, null)).toBe(false);
  });

  it('maps each bridge to its Question 1 target', () => {
    const ids = Object.fromEntries(dt.targets.map((t) => [t.id, bridgeTargetId(t)]));
    expect(ids).toEqual({ hr: 'hitting_woba', sb: 'baserunning_rv', era: 'pitching_fip', whip: 'pitching_fip' });
  });
});

describe('Question 2 summary', () => {
  it('derives the headline groups from the registered verdicts', () => {
    const s = summarizeDirect(dt);
    const ids = (xs: { id: string }[]) => xs.map((x) => x.id);
    for (const t of dt.targets) {
      const row = primaryComparison(dt, t.id, 'C vs A')!;
      expect(ids(s.cVsA.better).includes(t.id)).toBe(row.verdict === 'adds information (player level)');
    }
    expect(ids(s.cVsA.better)).toEqual(['hr', 'sb', 'era', 'whip']);
    expect(ids(s.cVsB.tie)).toEqual(['hr', 'sb', 'era']);
    expect(ids(s.cVsB.better)).toEqual(['whip']);
    expect(ids(s.enetVsC.better)).toEqual(['era', 'whip']);
    expect(s.r2026).toHaveLength(12);
    expect(s.all2026IncludeZero).toBe(true);
  });

  it('reports a missing category as missing instead of guessing', () => {
    const s = summarizeDirect(without('whip'));
    expect(s.cVsA.better.map((t) => t.id)).toEqual(['hr', 'sb', 'era']);
    expect(s.slots.find((x) => x.id === 'whip')?.target).toBeUndefined();
  });

  it('phrases lists and counts', () => {
    expect(listPhrase(['HR'])).toBe('HR');
    expect(listPhrase(['HR', 'SB'])).toBe('HR and SB');
    expect(listPhrase(['HR', 'SB', 'ERA'])).toBe('HR, SB and ERA');
    expect(countPhrase(4, 4)).toBe('all four categories');
    expect(countPhrase(3, 4)).toBe('three of the four categories');
    expect(numberWord(6)).toBe('six');
    expect(numberWord(208)).toBe('208');
  });
});

describe('Question 2 labels', () => {
  it('names models and comparisons', () => {
    expect(directComparisonTitle('C vs A')).toBe('Direct vs baseline');
    expect(directComparisonTitle('C vs B')).toBe('Direct vs bridge');
    expect(directComparisonTitle('KS_enet vs C')).toBe('All candidates, tuned elastic net vs direct');
    expect(directComparisonTitle('C|alpha1 vs A|alpha1')).toBe('Direct (α = 1) vs baseline (α = 1)');
    expect(directModelShort('C_clip0')).toBe('Direct (clipped at 0)');
    expect(directModelShort('UNKNOWN')).toBe('UNKNOWN');
  });

  it('shows verdicts as text with a tone, and readings for untested intervals', () => {
    expect(directVerdictInfo('adds information (player level)')).toMatchObject({ short: 'Better', tone: 'gain' });
    expect(directVerdictInfo('worse (player level)')).toMatchObject({ short: 'Worse', tone: 'harm' });
    expect(directVerdictInfo('no detectable difference')).toMatchObject({ short: 'Tie', tone: 'null' });
    expect(directVerdictInfo('').label).toMatch(/not a confirmatory test/);
    expect(intervalReading(-3.1, 2.7).short).toBe('Includes 0');
    expect(intervalReading(-2.6, -0.3).short).toBe('Below 0');
    expect(intervalReading(0.2, 1.1).short).toBe('Above 0');
  });

  it('resolves evidence tiers from meta.tiers', () => {
    expect(resolveDirectTier(dt.meta.tiers, 'evaluation').number).toBe('4');
    expect(resolveDirectTier(dt.meta.tiers, '2026').number).toBe('5');
    expect(resolveDirectTier(dt.meta.tiers, 'posthoc').number).toBe('6');
    expect(resolveDirectTier(dt.meta.tiers, 'illustrative').number).toBe('7');
    expect(resolveDirectTier([], 'evaluation', 'fallback text')).toEqual({ number: null, text: 'fallback text', label: 'fallback text' });
  });
});

describe('Question 2 metric lookups (Explorer)', () => {
  it('sprint speed × SB has its own window-by-window evaluation', () => {
    const l = lookupDirect(dt, 'sprint_speed', 'sb', mIdx.get('sprint_speed'));
    expect(l.status).toBe('evaluated');
    if (l.status === 'evaluated') {
      expect(l.windows.map((w) => w.window_T)).toEqual([2021, 2022, 2023, 2024, 2025, 2026]);
      expect(l.final.window_T).toBe(2026);
      expect(l.final.verdict).toBe('Projection');
      expect(l.windows.filter((w) => w.selected).map((w) => w.window_T)).toEqual([2023, 2024, 2025, 2026]);
      expect(foldsImproved(l.final)).toEqual({ k: 7, n: 8 });
    }
  });

  it('never inherits the Question 1 label', () => {
    const q1 = lookupEvaluation(data.evaluations, 'stuff_plus', 'pitching_fip');
    expect(q1.status === 'evaluated' && q1.row.verdict).toBe('Projection');
    const q2 = lookupDirect(dt, 'stuff_plus', 'whip', mIdx.get('stuff_plus'));
    expect(q2.status === 'evaluated' && q2.final.verdict).toBe('Diagnostic');
  });

  it('explains every pair that was not evaluated, without inventing a reason', () => {
    const screened = lookupDirect(dt, 'sprint_speed', 'hr', mIdx.get('sprint_speed'));
    expect(screened).toMatchObject({ status: 'not-evaluated', kind: 'excluded' });
    if (screened.status === 'not-evaluated') expect(screened.reason).toMatch(/outside the a priori relevance screen for HR/);

    const otherGroup = lookupDirect(dt, 'stuff_plus', 'hr', mIdx.get('stuff_plus'));
    expect(otherGroup).toMatchObject({ status: 'not-evaluated', kind: 'other-group' });

    // A metric from a catalog outside the category's candidate pool carries an explicit out-of-scope record.
    const outOfScope = lookupDirect(dt, 'war', 'era', mIdx.get('war'));
    expect(outOfScope).toMatchObject({ status: 'not-evaluated', kind: 'excluded' });
    if (outOfScope.status === 'not-evaluated') expect(outOfScope.reason).toMatch(/candidate pool uses the FIP \(pitching\) catalog/);

    // If a record were ever missing, the app says so instead of inventing a reason.
    const withoutRecord = { ...dt, eligibility: dt.eligibility.filter((r) => !(r.metric === 'war' && r.target === 'era')) };
    const noRecord = lookupDirect(withoutRecord, 'war', 'era', mIdx.get('war'));
    expect(noRecord).toMatchObject({ status: 'not-evaluated', kind: 'no-record' });
    if (noRecord.status === 'not-evaluated') expect(noRecord.reason).toMatch(/No eligibility record was exported/);

    const missing = lookupDirect(without('whip'), 'k_pct', 'whip', mIdx.get('k_pct'));
    expect(missing).toMatchObject({ status: 'not-evaluated', kind: 'category-missing' });
  });

  it('every catalog metric × category cell is an evaluation or "not evaluated"', () => {
    let evaluated = 0;
    for (const m of data.metrics) {
      for (const t of dt.targets) if (lookupDirect(dt, m.id, t.id, m).status === 'evaluated') evaluated += 1;
    }
    expect(evaluated).toBe(dt.meta.n_new_evaluations);
  });
});

describe('Question 2 player cases', () => {
  it('classifies the declared selection rules', () => {
    const counts: Record<string, number> = {};
    for (const c of dt.cases) counts[caseKind(c.selection)] = (counts[caseKind(c.selection)] ?? 0) + 1;
    expect(counts).toEqual({ 'extreme-reduction': 4, 'extreme-increase': 4, random: 8, median: 4 });
  });

  it('filters by category, rule, effect and accent-insensitive player name', () => {
    const base = { target: 'all', kind: 'all' as const, result: 'all' as const, query: '' };
    expect(filterDirectCases(dt.cases, base)).toHaveLength(20);
    expect(filterDirectCases(dt.cases, { ...base, target: 'sb' })).toHaveLength(5);
    expect(filterDirectCases(dt.cases, { ...base, target: 'sb', kind: 'random' })).toHaveLength(2);
    const helped = filterDirectCases(dt.cases, { ...base, result: 'helped' });
    expect(helped.every((c) => c.helped)).toBe(true);
    expect(filterDirectCases(dt.cases, { ...base, query: 'diaz' }).map((c) => c.player)).toEqual(['Edwin Díaz']);
  });

  it('features one case per category and picks sensible decimals', () => {
    const median = featuredCases(dt.cases, 'median', [...DIRECT_TARGET_IDS]);
    expect(median.map((c) => c.target)).toEqual(['hr', 'sb', 'era', 'whip']);
    expect(['hr', 'sb', 'era', 'whip'].map((t) => caseDigits(dt.cases, t))).toEqual([1, 1, 2, 3]);
  });

  it('finds the negative count forecasts a linear model can produce', () => {
    const neg = negativeForecastCases(dt.cases);
    expect(neg.length).toBeGreaterThan(0);
    expect(neg.every((c) => c.direct_forecast < 0 || c.baseline_forecast < 0)).toBe(true);
  });

  it('formats pool percentiles as ordinals', () => {
    expect([1, 2, 3, 4, 11, 12, 13, 22, 53, 100].map(fmtOrdinal)).toEqual([
      '1st',
      '2nd',
      '3rd',
      '4th',
      '11th',
      '12th',
      '13th',
      '22nd',
      '53rd',
      '100th',
    ]);
    expect(fmtOrdinal(null)).toBe('—');
  });
});

describe('Question 2 cohorts', () => {
  it('summarises genuine zeros and ERA/WHIP attrition over the primary seasons', () => {
    const hr = dt.targets.find((t) => t.id === 'hr')!;
    const zeros = zeroShareRange(dt, hr)!;
    expect(zeros.first).toBe(2021);
    expect(zeros.last).toBe(2025);
    expect(zeros.min).toBeGreaterThanOrEqual(0);
    expect(zeros.max).toBeLessThanOrEqual(1);
    const attr = attritionRange(dt)!;
    expect(attr.first).toBe(2021);
    expect(attr.last).toBe(2025);
    expect(attr.min).toBeGreaterThan(0.2);
    expect(attr.max).toBeLessThan(0.3);
  });
});
