import { describe, expect, it } from 'vitest';
import { directModelCodes, expectedDirectVerdict, validateDataset, type DataFileName } from '../../src/data/validate';
import { directTargetsSchema } from '../../src/data/schemas';
import { loadAll } from '../helpers/data';

const clean = loadAll() as Record<string, unknown>;

/** Corrupt a copy of direct_targets.json and validate the whole dataset. */
function corrupt(mutate: (dt: Record<string, any>) => void) {
  const d = structuredClone(clean) as Record<string, any>;
  mutate(d.direct_targets);
  return validateDataset(d as Partial<Record<DataFileName, unknown>>);
}

const has = (errors: string[], re: RegExp) => errors.some((e) => re.test(e));

describe('direct_targets.json validator (Question 2)', () => {
  it('accepts the real file with zero errors and reports its integrity summary', () => {
    const r = validateDataset(clean as Partial<Record<DataFileName, unknown>>);
    expect(r.errors).toEqual([]);
    expect(r.notes.some((n) => /direct_targets\.json: 12 primary comparisons/.test(n))).toBe(true);
    expect(directTargetsSchema.safeParse(clean.direct_targets).success).toBe(true);
  });

  it('requires the file', () => {
    const d = structuredClone(clean) as Record<string, unknown>;
    delete d.direct_targets;
    expect(has(validateDataset(d as Partial<Record<DataFileName, unknown>>).errors, /direct_targets\.json: missing required file/)).toBe(
      true,
    );
  });

  it('rejects unknown keys and wrong types', () => {
    const r = corrupt((dt) => {
      dt.targets[0].surprise = 1;
      dt.comparisons[0].delta_pct = 'small';
    });
    expect(has(r.errors, /direct_targets\.json: targets\.0: Unrecognized key/)).toBe(true);
    expect(has(r.errors, /direct_targets\.json: comparisons\.0\.delta_pct/)).toBe(true);
  });

  it('requires exactly 12 primary main comparisons', () => {
    const r = corrupt((dt) => {
      const secondary = dt.comparisons.find((c: any) => c.family === 'secondary');
      secondary.family = 'primary';
    });
    expect(has(r.errors, /expected exactly 12 primary comparisons/)).toBe(true);
  });

  it('requires an adjusted p-value on every primary row', () => {
    const r = corrupt((dt) => {
      const primary = dt.comparisons.find((c: any) => c.family === 'primary');
      primary.p_adj = null;
    });
    expect(has(r.errors, /primary comparisons need an adjusted p-value/)).toBe(true);
  });

  it('rejects any p-value on a 2026 row', () => {
    const r = corrupt((dt) => {
      dt.retrospective_2026[0].p_value = 0.03;
    });
    expect(has(r.errors, /retrospective_2026\[0\].*must not carry a p-value/)).toBe(true);
  });

  it('rejects a 2026 per-season row that is not flagged exploratory', () => {
    const r = corrupt((dt) => {
      dt.per_season.find((p: any) => p.season === 2026).exploratory = false;
    });
    expect(has(r.errors, /the 2026 season must be flagged exploratory/)).toBe(true);
  });

  it('rejects a primary or secondary interval that does not bracket its estimate', () => {
    const r = corrupt((dt) => {
      const s = dt.comparisons.find((c: any) => c.family === 'secondary');
      s.ci_low_pct = s.delta_pct + 0.1;
      s.ci_high_pct = s.delta_pct + 0.2;
    });
    expect(has(r.errors, /comparisons\[\d+\].*secondary.*does not bracket/)).toBe(true);
  });

  it('rejects a verdict that contradicts the registered rule, and verdicts or adjusted p on non-confirmatory rows', () => {
    const r = corrupt((dt) => {
      const tie = dt.comparisons.find((c: any) => c.family === 'primary' && c.verdict === 'no detectable difference');
      tie.verdict = 'adds information (player level)';
      const sens = dt.comparisons.find((c: any) => c.family === 'sensitivity');
      sens.p_adj = 0.01;
      sens.verdict = 'worse (player level)';
    });
    expect(has(r.errors, /contradicts the registered rule/)).toBe(true);
    expect(has(r.errors, /sensitivity rows are not confirmatory tests and must not carry an adjusted p-value/)).toBe(true);
    expect(has(r.errors, /sensitivity rows must not carry a verdict/)).toBe(true);
  });

  it('rejects duplicate (target, window_T, feature) evaluations', () => {
    const r = corrupt((dt) => {
      dt.evaluations.push({ ...dt.evaluations[0] });
    });
    expect(has(r.errors, /duplicate \(target, window_T, feature\)/)).toBe(true);
  });

  it('requires 20 cases whose "helped" flag matches the sign of the error change', () => {
    const r = corrupt((dt) => {
      dt.cases[0].helped = !dt.cases[0].helped;
      dt.cases.pop();
    });
    expect(has(r.errors, /"helped" disagrees with the sign of signed_change_abs_error/)).toBe(true);
    expect(has(r.errors, /expected 20 declared player cases, found 19/)).toBe(true);
  });

  it('requires the four registered categories', () => {
    const r = corrupt((dt) => {
      dt.targets = dt.targets.filter((t: any) => t.id !== 'whip');
    });
    expect(has(r.errors, /expected 4 targets/)).toBe(true);
    expect(has(r.errors, /registered category "whip" is missing/)).toBe(true);
    expect(has(r.errors, /target "whip" is not in direct_targets\.json targets/)).toBe(true);
  });

  it('keeps admitted sets, eligibility and the evaluation count consistent', () => {
    const r = corrupt((dt) => {
      dt.admitted[0].selected = [...dt.admitted[0].selected, 'made_up_metric'];
      dt.meta.n_new_evaluations += 1;
      const excluded = dt.eligibility.find((e: any) => e.status !== 'evaluated');
      excluded.reason = null;
    });
    expect(has(r.errors, /admitted\[0\].*does not match evaluations marked selected/)).toBe(true);
    expect(has(r.errors, /meta\.n_new_evaluations/)).toBe(true);
    expect(has(r.errors, /excluded row needs one/)).toBe(true);
  });

  it('encodes the registered verdict rule and parses comparison labels', () => {
    expect(expectedDirectVerdict({ p_adj: 0.01, delta_pct: -1 })).toBe('adds information (player level)');
    expect(expectedDirectVerdict({ p_adj: 0.01, delta_pct: 1 })).toBe('worse (player level)');
    expect(expectedDirectVerdict({ p_adj: 0.2, delta_pct: -1 })).toBe('no detectable difference');
    expect(expectedDirectVerdict({ p_adj: null, delta_pct: -1 })).toBe('no detectable difference');
    expect(directModelCodes('C|alpha1 vs A|alpha1')).toEqual(['C', 'A']);
    expect(directModelCodes('KS_enet vs C')).toEqual(['KS_enet', 'C']);
  });
});
