#!/usr/bin/env node
/**
 * Export the pooled 2019–25 player-cluster bootstrap results for the 208 Question 1 evaluations
 * (the estimand the paper reports) to app/public/data/q1_pooled.json.
 *
 * Why: evaluations.json carries the published seven-fold AVERAGE ΔRMSE together with an interval
 * that belongs to a different estimand (a row bootstrap of the pooled ΔRMSE). The plain-language
 * pages must show one estimate with its own interval, so they use the pooled cluster-bootstrap
 * estimate and interval from the canonical multiplicity file.
 *
 * Source (read-only): $PSL_ROOT/sloan2027/results/multiplicity/canonical_208_tests_cluster_bh.csv
 * Set PSL_ROOT to the original study's research worktree; by default it is looked for next to this repository
 * (../Future_Predictor/.worktrees/sloan-2027), the layout used for the paper.
 * Nothing under PSL_ROOT is modified. Percentages are 100 × ΔRMSE / pooled baseline RMSE, where the
 * pooled baseline RMSE of each row is recovered from the file's own ΔRMSE and pct_of_base columns.
 *
 * Usage: node scripts/export-q1-pooled.mjs   (from app/)
 */
import { createHash } from 'node:crypto';
import { readFileSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const APP = path.resolve(HERE, '..');
const PSL_ROOT = path.resolve(process.env.PSL_ROOT ?? path.join(APP, '..', '..', 'Future_Predictor', '.worktrees', 'sloan-2027'));
const REL = 'sloan2027/results/multiplicity/canonical_208_tests_cluster_bh.csv';
const SRC = path.join(PSL_ROOT, REL);

const raw = readFileSync(SRC);
const sha256 = createHash('sha256').update(raw).digest('hex');
const lines = raw.toString('utf8').trim().split(/\r?\n/);
const header = lines[0].split(',');
const col = (name) => {
  const i = header.indexOf(name);
  if (i < 0) throw new Error(`missing column ${name} in ${REL}`);
  return i;
};
const C = Object.fromEntries(
  [
    'study_id',
    'feature',
    'verdict_canonical',
    'mean_fold_delta_canonical',
    'cluster_delta_rmse',
    'cluster_ci_low',
    'cluster_ci_high',
    'cluster_p_improve_one_sided',
    'cluster_n_rows',
    'cluster_n_players',
    'cluster_n_boot',
    'pct_of_base',
    'flagship',
    'q_bh_all',
    'q_bh_within_study',
    'holm_adjusted_p',
  ].map((n) => [n, col(n)]),
);

const num = (s) => (s === '' || s === undefined ? null : Number(s));
const rows = lines.slice(1).map((line) => {
  const f = line.split(',');
  const d = num(f[C.cluster_delta_rmse]);
  const pct = num(f[C.pct_of_base]);
  // Pooled baseline RMSE of this row, from its own ΔRMSE and percent. Undefined when both are exactly zero.
  const base = d !== null && pct !== null && pct !== 0 ? (d * 100) / pct : null;
  const toPct = (v) => (v === null || base === null ? null : (100 * v) / base);
  return {
    target: f[C.study_id],
    metric: f[C.feature],
    verdict: f[C.verdict_canonical],
    pooled_delta_rmse: d,
    pooled_ci_low: num(f[C.cluster_ci_low]),
    pooled_ci_high: num(f[C.cluster_ci_high]),
    pooled_base_rmse: base,
    pooled_pct: pct,
    pooled_ci_low_pct: toPct(num(f[C.cluster_ci_low])),
    pooled_ci_high_pct: toPct(num(f[C.cluster_ci_high])),
    p_one_sided: num(f[C.cluster_p_improve_one_sided]),
    q_bh_all: num(f[C.q_bh_all]),
    q_bh_within_target: num(f[C.q_bh_within_study]),
    holm_p_flagship: num(f[C.holm_adjusted_p]),
    flagship: f[C.flagship] || null,
    fold_mean_delta_rmse: num(f[C.mean_fold_delta_canonical]),
    n_rows: Number(f[C.cluster_n_rows]),
    n_players: Number(f[C.cluster_n_players]),
    n_boot: Number(f[C.cluster_n_boot]),
  };
});

const out = {
  source: { path: REL, sha256, research_root: 'Projection-Signal-Lab research branch (research/sloan-2027 @ 04fddeb)' },
  estimand:
    'Pooled 2019–25 out-of-time ΔRMSE (baseline + metric minus baseline) on the paired errors of all seven expanding folds; 95% interval from a paired player-cluster bootstrap with 2,000 draws.',
  rows,
};
const dest = path.join(APP, 'public', 'data', 'q1_pooled.json');
writeFileSync(dest, `${JSON.stringify(out, null, 1)}\n`);
console.log(`wrote ${path.relative(APP, dest)}: ${rows.length} rows from ${REL} (sha256 ${sha256.slice(0, 12)}…)`);
