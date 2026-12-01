/**
 * "How I predict this": what each target's starting (baseline) model already knows, what was tested as an
 * addition, and a status for any statistic × target pair.
 *
 * Sources, checked 2026-12-01:
 * - Question 1 baselines: q1_reanalysis/src/psl/catalog.py (HITTER_BASELINE, PITCHER_BASELINE) and
 *   q1_reanalysis/src/psl/components.py (baserunning, fielding, hitter WAR, pitcher WAR); the same lists are
 *   in targets.json `baseline`. Every input is from season t or earlier.
 * - Question 2 baselines: registered protocol §5 (two_question/protocol/direct_fantasy_targets_v1.md) and
 *   direct_targets.json `targets[].baseline_features`. Projected playing time is the Marcel-style rule
 *   0.5·PA_t + 0.1·PA_t−1 + 200 (innings: 0.5·IP_t + 0.1·IP_t−1 + 60 or 25), built only from past seasons.
 */
import type { DirectTargets } from '../data/schemas';

/** Catalog metric ids that are inputs of each target's starting model (PA ↔ pa_t, pa_lag1, pa_marcel; IP ↔ ip_t, ip_lag1, ip_marcel). */
export const BASELINE_METRICS: Record<string, readonly string[]> = {
  hitting_woba: ['age', 'pa', 'woba_w2', 'park_factor'],
  pitching_fip: ['age', 'ip', 'starter_role', 'fip_w2', 'park_factor'],
  baserunning_rv: ['age', 'pa', 'br_rv_rate_w2', 'park_factor'],
  defense_rv: ['age', 'def_inn', 'def_rv_rate_w2'],
  overall_war: ['age', 'pa', 'war_rate_w2', 'park_factor'],
  pitcher_war: ['age', 'ip', 'starter_role', 'war_rate_w2', 'park_factor'],
  hr: ['age', 'pa', 'park_factor'],
  sb: ['age', 'pa'],
  era: ['age', 'ip', 'starter_role', 'gs_share', 'park_factor'],
  whip: ['age', 'ip', 'starter_role', 'gs_share', 'park_factor'],
};

export function isBaselineInput(target: string, metric: string): boolean {
  return BASELINE_METRICS[target]?.includes(metric) ?? false;
}

/** Plain explanation shown under the selected target: 2–4 short sentences, verified against the model code. */
export const HOW_WE_PREDICT: Record<string, { title: string; text: string }> = {
  hitting_woba: {
    title: 'How I predict wOBA',
    text:
      "The starting model uses the hitter's age, last season's plate appearances, wOBA over the last two seasons (weighted by plate appearances) and home park. " +
      'I then tested whether adding other statistics, such as exit velocity, expected stats or plate-discipline measures, made the forecast more accurate. ' +
      'Age, playing time and park appear in the results as background inputs with a fixed role, not as new skills. ' +
      'The forecast is a rate, scored on hitters who met the playing-time rule in both seasons.',
  },
  pitching_fip: {
    title: 'How I predict FIP',
    text:
      "The starting model uses the pitcher's age, last season's innings, whether the pitcher started or relieved, FIP over the last two seasons (weighted by innings) and home park. " +
      'I then tested whether adding statistics such as strikeout and walk rates, velocity, swing-and-miss or pitch-quality measures made the forecast more accurate. ' +
      'Age, innings, role and park appear in the results as background inputs with a fixed role, not as new skills.',
  },
  baserunning_rv: {
    title: 'How I predict baserunning value',
    text:
      "The starting model uses the player's age, last season's plate appearances, baserunning run value per 100 times on base over the last two seasons and home park. " +
      'I then tested whether adding statistics such as sprint speed, steal attempts or base-advancement measures made the forecast more accurate. ' +
      'Age, playing time and park appear in the results as background inputs, not as new skills.',
  },
  defense_rv: {
    title: 'How I predict fielding value',
    text:
      "The starting model uses the player's age, last season's defensive innings, position group (infield, outfield or catcher) and fielding run value per 1,000 innings over the last two seasons. It has no park adjustment. " +
      'I then tested whether adding traditional fielding stats, out-conversion rates, position or catcher measures made the forecast more accurate. ' +
      'Age and defensive innings appear in the results as background inputs, not as new skills.',
  },
  overall_war: {
    title: 'How I predict hitter WAR',
    text:
      "The starting model uses the hitter's age, last season's plate appearances, WAR per 600 plate appearances over the last two seasons and home park. " +
      'I then tested whether adding hitting, baserunning or fielding statistics, such as two-year wOBA or exit velocity, made the forecast more accurate. ' +
      'Age, playing time and park appear in the results as background inputs, not as new skills.',
  },
  pitcher_war: {
    title: 'How I predict pitcher WAR',
    text:
      "The starting model uses the pitcher's age, last season's innings, starter or reliever role, WAR per 200 innings over the last two seasons and home park. " +
      'I then tested whether adding pitching statistics such as two-year FIP or K-BB% made the forecast more accurate. ' +
      'Age, innings, role and park appear in the results as background inputs, not as new skills.',
  },
  hr: {
    title: 'How I predict home runs',
    text:
      "The starting model uses the hitter's age, plate appearances in each of the last two seasons, a projected number of plate appearances built only from those past seasons, a three-season home-run rate, last season's home runs, home park and whether the player is a catcher. " +
      'I then tested whether adding statistics such as exit velocity, barrel rate or expected stats made the forecast more accurate. ' +
      'Plate appearances, age, park and home-run history are already in the starting model, so they have no separate test. ' +
      "The model never sees next season's playing time; a hitter who doesn't play next season simply counts as zero home runs when forecasts are scored.",
  },
  sb: {
    title: 'How I predict stolen bases',
    text:
      "The starting model uses the hitter's age, plate appearances in each of the last two seasons, a projected number of plate appearances built only from those past seasons, a three-season rate of steals per time reaching first, how often the hitter reaches first, last season's steals, a marker for the 2023 rule changes and whether the player is a catcher. " +
      'I then tested whether adding statistics such as sprint speed, steal attempts or base-advancement measures made the forecast more accurate. ' +
      'Plate appearances, age and steal history are already in the starting model, so they have no separate test. ' +
      "The model never sees next season's playing time; a hitter who doesn't play next season counts as zero steals when forecasts are scored.",
  },
  era: {
    title: 'How I predict ERA',
    text:
      "The starting model uses the pitcher's age, innings in each of the last two seasons, a projected number of innings built only from those past seasons, starter role and share of starts, a three-season ERA, last season's ERA and home park. " +
      'I then tested whether adding statistics such as strikeout and walk rates, velocity, swing-and-miss or pitch-quality measures made the forecast more accurate. ' +
      'Innings, age, role, park and ERA history are already in the starting model, so they have no separate test. ' +
      'Forecasts are scored only for pitchers who threw at least 20 innings the next season; the model itself never sees that.',
  },
  whip: {
    title: 'How I predict WHIP',
    text:
      "The starting model uses the pitcher's age, innings in each of the last two seasons, a projected number of innings built only from those past seasons, starter role and share of starts, a three-season WHIP, last season's WHIP and home park. " +
      'I then tested whether adding statistics such as strikeout and walk rates, velocity, swing-and-miss or pitch-quality measures made the forecast more accurate. ' +
      'Innings, age, role, park and WHIP history are already in the starting model, so they have no separate test. ' +
      'Forecasts are scored only for pitchers who threw at least 20 innings the next season; the model itself never sees that.',
  },
};

export type PairStatus = 'baseline' | 'selected' | 'not-selected' | 'not-evaluated' | 'not-applicable';

export const PAIR_STATUS_LABEL: Record<PairStatus, string> = {
  baseline: 'Already used in the starting model',
  selected: 'Tested and selected',
  'not-selected': 'Tested but not selected',
  'not-evaluated': 'Not evaluated',
  'not-applicable': 'Not applicable',
};

/**
 * Status of an untested fantasy pair, from the registered eligibility status plus the actual baseline list.
 * The eligibility table tags PA and IP as "context" variables, but the baselines contain past and projected
 * playing time, so those pairs are reported as already used, not as untested.
 */
export function directUntestedStatus(
  dt: DirectTargets,
  target: string,
  metric: string,
  kind: 'excluded' | 'other-group' | 'no-record' | 'category-missing',
): { status: PairStatus; reason: string | null } {
  if (kind === 'other-group') return { status: 'not-applicable', reason: null };
  const el = dt.eligibility.find((e) => e.target === target && e.metric === metric);
  if (isBaselineInput(target, metric) || el?.status === 'excluded_baseline_member')
    return { status: 'baseline', reason: 'it is already one of the inputs the starting model uses, so it has no separate test as an addition' };
  if (el?.status === 'excluded_target_alias')
    return { status: 'baseline', reason: "it is the category's own history in another form, which the starting model already uses" };
  if (el?.status === 'excluded_family_screen') return { status: 'not-applicable', reason: null };
  return { status: 'not-evaluated', reason: null };
}
