/**
 * "What to look at for each fantasy category": a plain-language guide built only from the study's exported
 * data (yearly selections, per-window evaluations, eligibility, the primary comparison and the illustrative
 * selection exercise). The one editorial choice is which popular stats to discuss under "did not add"
 * (POPULAR); every status, count and number shown comes from app/public/data/direct_targets.json.
 */
import type { DirectTargets } from '../data/schemas';
import { admittedFor, eligibilityFor, findDirectComparison, primaryComparison } from './direct';
import { categoryText, inSentence, isNearLine, nativeEffect, NOT_TESTED_TEXT, type NativeEffect } from './simple';

/** Friendly display names for metric codes that appear in the guide (falls back to the catalog description). */
export const STAT_NAME: Record<string, string> = {
  ev: 'Exit velocity',
  ev_w2: 'Exit velocity (two-year)',
  xwoba_w2: 'Expected wOBA, xwOBA (two-year)',
  xwoba: 'Expected wOBA, xwOBA',
  xiso: 'Expected isolated power',
  xslg: 'Expected slugging',
  ld_pct: 'Line-drive rate',
  barrel_pct: 'Barrel rate',
  hard_hit_pct: 'Hard-hit rate',
  la: 'Launch angle',
  max_ev: 'Maximum exit velocity',
  iso: 'Isolated power (ISO)',
  ops_vs_rhp: 'OPS against right-handed pitchers',
  woba: 'wOBA',
  woba_w3: 'wOBA (three-year)',
  wrc_plus: 'wRC+',
  sprint_speed: 'Sprint speed',
  attempt_rate: 'Steal attempts per time on base',
  hp_to_1b: 'Home-to-first time',
  sb_pct: 'Stolen-base success rate',
  br_rv_rate_w2: 'Baserunning run value (two-year)',
  k_pct: 'Strikeout rate',
  k_bb_pct: 'Strikeout-minus-walk rate',
  k_bb_pct_w2: 'Strikeout-minus-walk rate (two-year)',
  k_bb_pct_w3: 'Strikeout-minus-walk rate (three-year)',
  k_bb_pct_z: 'Strikeout-minus-walk rate (league-adjusted)',
  k_bb_vs_rhb: 'Strikeout-minus-walk rate against right-handed batters',
  k_bb_vs_lhb: 'Strikeout-minus-walk rate against left-handed batters',
  whiff_rate: 'Whiff (swing-and-miss) rate',
  whiff_fb: 'Fastball whiff rate',
  csw_rate: 'Called strikes plus whiffs',
  strike_pct: 'Strike rate',
  z_contact_pct: 'Contact allowed on pitches in the zone',
  ff_velo: 'Four-seam fastball velocity',
  offspeed_velo: 'Off-speed velocity',
  avg_spin: 'Spin rate',
  extension: 'Release extension',
  stuff_plus: 'Stuff+ (my in-house pitch-quality score)',
  xba: 'Expected batting average allowed',
  xwoba_against: 'Expected wOBA allowed',
  fip_w2: 'FIP (two-year)',
  fip_w3: 'FIP (three-year)',
  bb_pct: 'Walk rate',
  babip: 'Batting average on balls in play (BABIP) allowed',
  xfip: 'xFIP',
  siera: 'SIERA',
};

/** What each category measures, in a phrase a non-fantasy reader can follow. */
export const CATEGORY_DEF: Record<string, string> = {
  hr: 'how many home runs a hitter hits in a season',
  sb: 'how many bases a runner steals in a season',
  era: 'earned runs a pitcher allows per nine innings (lower is better)',
  whip: 'walks plus hits a pitcher allows per inning (lower is better)',
};

/** A stat name inside running prose: "Line-drive rate" → "line-drive rate"; acronyms and Stuff+ unchanged. */
export function proseName(name: string): string {
  return name.startsWith('Stuff+') ? name : inSentence(name);
}

/** Popular stats people ask about for each category; the guide reports what the data say about each one. */
export const POPULAR: Record<string, string[]> = {
  hr: ['barrel_pct', 'hard_hit_pct', 'la', 'max_ev'],
  sb: ['attempt_rate', 'hp_to_1b', 'sb_pct'],
  era: ['fip_w3', 'bb_pct', 'babip', 'xfip'],
  whip: ['bb_pct', 'babip', 'stuff_plus', 'siera'],
};

/** Material-gain threshold of the admission rule: an added stat must cut error by at least 0.5% of the baseline's. */
export const MATERIAL_PCT = -0.5;

export interface GuideStat {
  id: string;
  name: string;
  kept: number;
  windows: number;
}

export interface GuideMiss {
  id: string;
  name: string;
  tested: boolean;
  reason: string;
}

export type GuideEvidence = 'clear' | 'near-line' | 'none' | 'worse';

export interface CategoryGuide {
  target: string;
  windows: number;
  firstWindow: number | null;
  lastWindow: number | null;
  /** Process stats kept in at least half of the yearly selections. */
  consistent: GuideStat[];
  /** Process stats kept at least once, but in fewer than half of the yearly selections. */
  occasional: GuideStat[];
  /** Kept stats that re-express the category's own history (not new information). */
  historyEcho: GuideStat[];
  misses: GuideMiss[];
  effect: NativeEffect | null;
  evidence: GuideEvidence;
  /** A tuned elastic net on every available statistic was more accurate than the selected stats (interval below zero). */
  broaderModelBetter: boolean;
  broaderModelPct: number | null;
  /** Illustrative selection exercise (counting categories): picks shared with the history-only ranking. */
  sharedPicks: { shared: number; topN: number } | null;
}

export function statName(dt: DirectTargets, target: string, id: string): string {
  return STAT_NAME[id] ?? eligibilityFor(dt, target, id)?.description ?? id;
}

/**
 * Re-expresses the category's own history. The exported eligibility flag, plus the paper's rule that OPS splits
 * re-express home-run history (they contain slugging; Table 10 of the manuscript marks them the same way).
 */
export function echoesHistory(dt: DirectTargets, target: string, id: string): boolean {
  return !!eligibilityFor(dt, target, id)?.history_derivative || (target === 'hr' && id.startsWith('ops_vs'));
}

export function buildGuide(dt: DirectTargets, target: string): CategoryGuide {
  const c = categoryText(target);
  const wins = admittedFor(dt, target);
  const n = wins.length;
  const counts = new Map<string, number>();
  for (const w of wins) for (const m of w.selected) counts.set(m, (counts.get(m) ?? 0) + 1);
  const stats: GuideStat[] = [...counts.entries()]
    .map(([id, kept]) => ({ id, name: statName(dt, target, id), kept, windows: n }))
    .sort((a, b) => b.kept - a.kept || a.name.localeCompare(b.name));
  const process = stats.filter((s) => !echoesHistory(dt, target, s.id));
  const years = wins.map((w) => w.window_T);
  const latest = years.length ? Math.max(...years) : null;
  const latestEvals = dt.evaluations.filter((e) => e.target === target && e.window_T === latest);

  const misses: GuideMiss[] = [];
  for (const id of POPULAR[target] ?? []) {
    const kept = counts.get(id) ?? 0;
    if (kept * 2 >= n && n > 0) continue; // kept in at least half the years: it belongs to "what helped"
    const el = eligibilityFor(dt, target, id);
    if (!el) continue;
    const name = statName(dt, target, id);
    if (el.status !== 'evaluated') {
      misses.push({ id, name, tested: false, reason: `Not tested. ${NOT_TESTED_TEXT[el.status] ?? 'It was not part of the candidate list.'}` });
      continue;
    }
    if (kept > 0) {
      misses.push({ id, name, tested: true, reason: `Kept in only ${kept} of ${n} yearly tests, so the evidence is inconsistent.` });
      continue;
    }
    const ev = latestEvals.find((e) => e.feature === id);
    let reason: string;
    if (echoesHistory(dt, target, id)) {
      reason = `Never kept: it mostly repeats the player's own ${c.adj} record, which the forecast already uses.`;
    } else if (ev?.rationale?.startsWith('Family representative')) {
      const partner = latestEvals.find((e) => e.selected && e.family === ev.family && e.feature !== id);
      reason = partner
        ? `Helped a little on its own, but added nothing once ${statName(dt, target, partner.feature).toLowerCase()} was already in the forecast.`
        : 'Helped a little on its own, but added nothing once a closely related stat was already in the forecast.';
    } else if (ev && ev.delta_pct_of_baseline !== null && ev.delta_pct_of_baseline > MATERIAL_PCT) {
      reason = `Never kept: it did not improve forecasts by a meaningful amount beyond the player's past ${c.name}.`;
    } else {
      reason = 'Never kept: its gain was not consistent across seasons.';
    }
    misses.push({ id, name, tested: true, reason });
  }

  const ca = primaryComparison(dt, target, 'C vs A');
  const evidence: GuideEvidence = !ca
    ? 'none'
    : ca.verdict === 'adds information (player level)'
      ? isNearLine(ca.p_adj)
        ? 'near-line'
        : 'clear'
      : ca.verdict === 'worse (player level)'
        ? 'worse'
        : 'none';
  const en = findDirectComparison(dt, target, 'KS_enet vs C');
  const t = dt.targets.find((x) => x.id === target);
  const dec = t?.group === 'hitter' ? dt.decision.summary.find((r) => r.group === 'hitter' && r.policy === 'C' && r.vs === 'A') : undefined;
  return {
    target,
    windows: n,
    firstWindow: years.length ? Math.min(...years) : null,
    lastWindow: latest,
    consistent: process.filter((s) => s.kept * 2 >= n),
    occasional: process.filter((s) => s.kept * 2 < n),
    historyEcho: stats.filter((s) => echoesHistory(dt, target, s.id)),
    misses,
    effect: ca ? nativeEffect(ca) : null,
    evidence,
    broaderModelBetter: !!en && en.ci_high_pct < 0,
    broaderModelPct: en ? en.delta_pct : null,
    sharedPicks: dec && dec.mean_overlap_with_A !== null && dec.top_n !== null ? { shared: Math.round(dec.mean_overlap_with_A), topN: dec.top_n } : null,
  };
}

/** Plain words for the strength of evidence behind the primary comparison. */
export const EVIDENCE_TEXT: Record<GuideEvidence, string> = {
  clear: 'Clear improvement in the historical tests',
  'near-line': 'Improvement supported, but close to the statistical line',
  none: 'No reliable improvement in the historical tests',
  worse: 'Forecasts got worse',
};
