import { useMemo } from 'react';
import { useData } from '../data/load';
import type { DirectTargets, Evaluation, Meta, Metric, Q1Pooled, Q1PooledRow, Target } from '../data/schemas';
import { NESTED_YEARS, SOURCE_FILES, nestedSourceFile } from '../data/constants';
import { setParams, useRoute } from '../router';
import { Callout, Gate, PageHead, Tile } from '../components/Page';
import { Combobox, type ComboOption } from '../components/Combobox';
import { Segmented } from '../components/Segmented';
import { VerdictBadge } from '../components/Badges';
import { VerdictIcon } from '../components/Icons';
import { ResultMeta } from '../components/ResultMeta';
import { ForestPlot, type ForestRow } from '../components/charts/ForestPlot';
import {
  buildEvaluationIndex,
  estimateOutsideCi,
  evaluationsForMetric,
  lookupEvaluation,
  metricIndex,
} from '../lib/lookup';
import { BASIS_LABELS, VERDICT_DESCRIPTIONS, metricLabel, subgroupLabel, verdictBasisKind, type VerdictKey } from '../lib/labels';
import { evaluationSummary, targetPhrase } from '../lib/wording';
import { digitsFor, fmt, fmtCI, fmtInt, fmtPct, fmtShare, fmtUnits } from '../lib/format';
import { directSlots, isDirectTargetId, numberWord } from '../lib/direct';
import {
  DIRECT_VERDICT_FILTERS,
  DirectAcross,
  DirectCandidateTable,
  DirectResultCard,
  type DirectVerdictFilter,
} from './ExplorerDirect';
import { ResearchBanner } from '../components/Page';
import { ROUTES } from '../lib/routes';

const DEFAULT_METRIC = 'sprint_speed';
const DEFAULT_TARGET = 'baserunning_rv';

const QUICK_PICKS: Array<{ metric: string; target: string; label: string }> = [
  { metric: 'sprint_speed', target: 'baserunning_rv', label: 'Sprint speed → baserunning' },
  { metric: 'sprint_speed', target: 'hitting_woba', label: 'Sprint speed → wOBA' },
  { metric: 'xwoba_w2', target: 'hitting_woba', label: 'xwOBA (2-yr) → wOBA' },
  { metric: 'ev', target: 'overall_war', label: 'Exit velocity → hitter bWAR' },
  { metric: 'stuff_plus', target: 'pitching_fip', label: 'Stuff+ → FIP' },
  { metric: 'k_pct', target: 'pitching_fip', label: 'Strikeout rate → FIP' },
  { metric: 'sprint_speed', target: 'sb', label: 'Sprint speed → SB (fantasy)' },
  { metric: 'ev', target: 'hr', label: 'Exit velocity → HR (fantasy)' },
];

const VERDICT_FILTERS = ['all', 'Projection', 'Diagnostic', 'Exclude', 'Context'] as const;
type VerdictFilter = (typeof VERDICT_FILTERS)[number];

export default function Explorer() {
  const state = useData('meta', 'targets', 'metrics', 'evaluations', 'direct_targets', 'q1_pooled');
  return (
    <>
      <PageHead eyebrow="Research view · both questions" title="Full metric evidence">
        <p className="lede">
          Pick a metric and a target: a performance target (Question 1) or a fantasy category (Question 2). You will see whether adding that
          metric to the target&apos;s history baseline made out-of-time forecasts more accurate, which role the study assigned, and on what basis.
        </p>
      </PageHead>
      <ResearchBanner plain={ROUTES.explore} plainLabel="Explore Metrics" />
      <Gate state={state} what="metric evaluations">
        {(d) => <ExplorerBody {...d} />}
      </Gate>
    </>
  );
}

function ExplorerBody({
  meta,
  targets,
  metrics,
  evaluations,
  direct_targets: dt,
  q1_pooled: pooled,
}: {
  meta: Meta;
  targets: Target[];
  metrics: Metric[];
  evaluations: Evaluation[];
  direct_targets: DirectTargets;
  q1_pooled: Q1Pooled;
}) {
  const route = useRoute();
  const mIdx = useMemo(() => metricIndex(metrics), [metrics]);
  const eIdx = useMemo(() => buildEvaluationIndex(evaluations), [evaluations]);
  const metricParam = route.params.get('metric');
  const targetParam = route.params.get('target');
  const metricId = metricParam && mIdx.has(metricParam) ? metricParam : DEFAULT_METRIC;
  // Question 2: a fantasy-category id selects the direct-target view; it never falls back to a Question 1 target.
  const slots = useMemo(() => directSlots(dt), [dt]);
  const directSlot = isDirectTargetId(dt, targetParam) ? slots.find((s) => s.id === targetParam) : undefined;
  const target = targets.find((t) => t.id === targetParam) ?? targets.find((t) => t.id === DEFAULT_TARGET) ?? targets[0];
  const verdictFilter = (VERDICT_FILTERS as readonly string[]).includes(route.params.get('verdict') ?? '')
    ? (route.params.get('verdict') as VerdictFilter)
    : 'all';
  const directVerdictFilter = (DIRECT_VERDICT_FILTERS as readonly string[]).includes(route.params.get('verdict') ?? '')
    ? (route.params.get('verdict') as DirectVerdictFilter)
    : 'all';
  const metric = mIdx.get(metricId);
  const lookup = lookupEvaluation(eIdx, metricId, target.id);
  const targetOrder = targets.map((t) => t.id);
  const evaluatedFor = evaluationsForMetric(evaluations, metricId, targetOrder);

  const options: ComboOption[] = useMemo(() => {
    const byMetric = new Map<string, string[]>();
    for (const e of evaluations) byMetric.set(e.metric, [...(byMetric.get(e.metric) ?? []), e.target]);
    const byMetricQ2 = new Map<string, string[]>();
    for (const r of dt.eligibility) {
      if (r.status === 'evaluated') byMetricQ2.set(r.metric, [...(byMetricQ2.get(r.metric) ?? []), r.target.toUpperCase()]);
    }
    return [...metrics]
      .sort((a, b) => a.description.localeCompare(b.description))
      .map((m) => {
        const ts = (byMetric.get(m.id) ?? []).map((t) => targets.find((x) => x.id === t)?.short ?? t);
        const q2 = byMetricQ2.get(m.id) ?? [];
        return {
          value: m.id,
          label: m.description,
          sub: `${m.id} · ${m.family.replace(/_/g, ' ')} · evaluated for ${ts.join(', ') || 'no target'}${q2.length ? ` · fantasy: ${q2.join(', ')}` : ''}`,
          keywords: `${m.family} ${m.player_types.join(' ')}`,
        };
      });
  }, [metrics, evaluations, targets, dt]);

  const pick = (metric: string, target: string) => setParams({ metric, target });

  return (
    <>
      <div className="card" role="search" aria-label="Choose a metric and a target">
        <div className="controls" style={{ marginBottom: 12 }}>
          <Combobox
            label={`Metric (${metrics.length} in the catalog)`}
            options={options}
            value={metricId}
            onChange={(v) => setParams({ metric: v })}
            placeholder="Search, e.g. sprint, xwOBA, Stuff+"
            hint="Type to filter; use ↑ ↓ and Enter."
          />
          <div className="target-groups">
            <Segmented
              legend="Performance target (Question 1, next season)"
              value={directSlot ? '' : target.id}
              onChange={(v) => setParams({ target: v })}
              options={targets.map((t) => ({ value: t.id, label: t.short, title: t.label }))}
            />
            <div className="target-group-q2">
              <Segmented
                legend="Fantasy category (Question 2, next season)"
                value={directSlot ? directSlot.id : ''}
                onChange={(v) => setParams({ target: v })}
                options={slots.map((s) => ({ value: s.id, label: s.short, title: `${s.label} (fantasy category)` }))}
              />
            </div>
          </div>
        </div>
        <div className="chip-row" aria-label="Headline examples">
          <span className="muted small">Headline examples:</span>
          {QUICK_PICKS.map((q) => (
            <button
              key={q.label}
              type="button"
              className="btn small"
              aria-pressed={q.metric === metricId && q.target === (directSlot ? directSlot.id : target.id)}
              onClick={() => pick(q.metric, q.target)}
            >
              {q.label}
            </button>
          ))}
        </div>
      </div>

      {directSlot ? (
        <>
          <section className="section" aria-labelledby="result-title" style={{ marginTop: 20 }}>
            <DirectResultCard dt={dt} slot={directSlot} metricId={metricId} metric={metric} q1Targets={targets} onPick={pick} />
          </section>
          <DirectAcross dt={dt} metricId={metricId} metric={metric} selected={directSlot.id} onPick={(t) => setParams({ target: t })} />
          <section className="section" aria-labelledby="across-title">
            <h2 id="across-title">Same metric, different targets</h2>
            <p className="section-intro">
              The {numberWord(targets.length)} performance targets of Question 1, for comparison. Select a row to open that pair above; the two
              questions are evaluated separately.
            </p>
            <div className="card">
              <AcrossTargets metricId={metricId} metric={metric} targets={targets} eIdx={eIdx} pooled={pooled} selected="" />
            </div>
          </section>
          {directSlot.target ? (
            <section className="section" aria-labelledby="all-title">
              <h2 id="all-title">All candidates evaluated for {directSlot.label} (Question 2)</h2>
              <p className="section-intro">
                {directSlot.target.n_candidates_evaluated} candidate metrics in the full-history window, sorted from the largest average improvement to
                the largest average worsening.
              </p>
              <DirectCandidateTable
                dt={dt}
                target={directSlot.target}
                metricsIdx={mIdx}
                selectedMetric={metricId}
                verdictFilter={directVerdictFilter}
                onFilter={(v) => setParams({ verdict: v === 'all' ? null : v })}
                onPick={(m) => {
                  setParams({ metric: m });
                  document.getElementById('result-title')?.scrollIntoView?.({ block: 'start' });
                }}
              />
            </section>
          ) : null}
        </>
      ) : (
        <>
          <section className="section" aria-labelledby="result-title" style={{ marginTop: 20 }}>
            {lookup.status === 'evaluated' ? (
              <EvaluatedCard row={lookup.row} metric={metric} target={target} meta={meta} metricsIdx={mIdx} pooled={pooled} />
            ) : (
              <NotEvaluatedCard metric={metric} metricId={metricId} target={target} evaluatedFor={evaluatedFor} targets={targets} onPick={pick} meta={meta} />
            )}
          </section>

          <section className="section" aria-labelledby="across-title">
            <h2 id="across-title">Same metric, different targets</h2>
            <p className="section-intro">
              The study&apos;s central point: a metric&apos;s value depends on the job. Every target is listed; pairs that were never evaluated say so.
              Select a row to open it above.
            </p>
            <div className="card">
              <AcrossTargets metricId={metricId} metric={metric} targets={targets} eIdx={eIdx} pooled={pooled} selected={target.id} />
            </div>
          </section>

          <DirectAcross dt={dt} metricId={metricId} metric={metric} selected={null} onPick={(t) => setParams({ target: t })} />

          <section className="section" aria-labelledby="all-title">
            <h2 id="all-title">All candidates evaluated for {targetPhrase(target)}</h2>
            <p className="section-intro">
              {target.n_candidates} candidate metrics, sorted from the largest average improvement to the largest average worsening.
            </p>
            <CandidateTable
              pooled={pooled}
              target={target}
              evaluations={evaluations}
              metricsIdx={mIdx}
              selectedMetric={metricId}
              verdictFilter={verdictFilter}
              onFilter={(v) => setParams({ verdict: v === 'all' ? null : v })}
              onPick={(m) => {
                setParams({ metric: m });
                document.getElementById('result-title')?.scrollIntoView?.({ block: 'start' });
              }}
            />
          </section>
        </>
      )}
    </>
  );
}

// ------------------------------------------------------------------------- evaluated pair
function pooledRow(pooled: Q1Pooled, metric: string, target: string): Q1PooledRow | undefined {
  return pooled.rows.find((r) => r.metric === metric && r.target === target);
}

function EvaluatedCard({
  row,
  metric,
  target,
  meta,
  metricsIdx,
  pooled,
}: {
  row: Evaluation;
  metric: Metric | undefined;
  target: Target;
  meta: Meta;
  metricsIdx: Map<string, Metric>;
  pooled: Q1Pooled;
}) {
  const name = metric?.description ?? row.metric;
  const pr = pooledRow(pooled, row.metric, row.target);
  const basis = verdictBasisKind(row);
  const nImproved = Math.round(row.folds_improved_share * row.n_folds);
  const outside = estimateOutsideCi(row);
  const allZero = row.fold_deltas_pct.every((f) => f.delta_pct === 0);
  const unitDigits = digitsFor([row.delta_rmse, row.baseline_rmse]);
  const nestedProjection = row.nested_projection_count_2021_2025;

  const foldRows: ForestRow[] = [
    ...row.fold_deltas_pct.map((f) => ({
      key: String(f.year),
      label: String(f.year),
      labelText: `Fold with outcome season ${f.year}`,
      est: f.delta_pct,
      lo: null,
      hi: null,
      tone: 'ink' as const,
      valueText: fmtPct(f.delta_pct),
      group: 'Per fold, by outcome season (point estimates)',
    })),
    ...(pr
      ? [
          {
            key: 'pooled',
            label: 'Pooled 2019–25',
            labelText: 'Pooled 2019–25 change with its 95% player-cluster bootstrap interval',
            sub: `95% player-cluster interval, ${fmtInt(pr.n_boot)} draws`,
            est: pr.pooled_pct,
            lo: pr.pooled_ci_low_pct,
            hi: pr.pooled_ci_high_pct,
            valueText: fmtPct(pr.pooled_pct),
            valueSub: pr.pooled_ci_low_pct !== null && pr.pooled_ci_high_pct !== null ? fmtCI(pr.pooled_ci_low_pct, pr.pooled_ci_high_pct) : 'interval in target units only',
            group: 'Summary',
          },
        ]
      : []),
    {
      key: 'mean',
      label: `Seven-fold average (as published)`,
      labelText: `Average of the ${row.n_folds} fold changes, as published (no interval of its own)`,
      sub: 'mean of the fold changes; no interval of its own',
      est: row.delta_pct,
      lo: null,
      hi: null,
      tone: 'ink' as const,
      valueText: fmtPct(row.delta_pct),
      group: 'Summary',
    },
  ];

  const subgroupRows: ForestRow[] = row.subgroups.map((s) => ({
    key: s.name,
    label: subgroupLabel(s.name),
    labelText: `${subgroupLabel(s.name)} (n = ${s.n})`,
    sub: `n = ${fmtInt(s.n)} player-seasons`,
    est: s.delta_pct,
    lo: null,
    hi: null,
    tone: 'ink' as const,
    valueText: fmtPct(s.delta_pct),
    tableExtra: { n: fmtInt(s.n) },
  }));

  return (
    <article className="card" aria-labelledby="result-title">
      <div className="card-head">
        <h2 id="result-title" className="card-title">
          {name} <span className="muted">→</span> {target.label}
        </h2>
        <VerdictBadge verdict={row.verdict} />
      </div>
      <p style={{ maxWidth: '85ch' }}>
        {evaluationSummary(row, name, target, pr ? { pct: pr.pooled_pct, lo: pr.pooled_ci_low_pct, hi: pr.pooled_ci_high_pct } : undefined)}
      </p>

      <Callout kind="note" title="Two summaries, kept apart">
        <p>
          The pooled 2019–25 change{pr ? ` (${fmtPct(pr.pooled_pct)})` : ''} is estimated on the paired errors of all {row.n_folds} folds together and
          carries its own 95% player-cluster bootstrap interval. The published seven-fold average ({fmtPct(row.delta_pct)}) is the mean of the
          fold-level changes; it has no interval of its own, so none is shown beside it.
          {outside ? ' For this pair the seven-fold average lies outside the pooled interval, which is possible because they are different summaries.' : ''}
        </p>
      </Callout>
      {allZero ? (
        <Callout kind="note" title="All fold deltas are zero at reported precision">
          <p>
            Every fold delta rounds to 0.000%, so the share of folds counted as improved ({fmtShare(row.folds_improved_share)}) reflects
            differences below display precision. The verdict for this pair is a human-specified role, not a statistical finding.
          </p>
        </Callout>
      ) : null}

      <div className="tile-row">
        {pr ? (
          <Tile
            label="ΔRMSE, pooled 2019–25"
            value={fmtPct(pr.pooled_pct)}
            sub={
              pr.pooled_ci_low_pct !== null && pr.pooled_ci_high_pct !== null
                ? `95% player-cluster interval ${fmtCI(pr.pooled_ci_low_pct, pr.pooled_ci_high_pct)}`
                : 'interval in target units only'
            }
          />
        ) : null}
        <Tile label={`Seven-fold average (as published)`} value={fmtPct(row.delta_pct)} sub="mean of fold changes; no interval of its own" />
        {pr && pr.pooled_base_rmse !== null ? (
          <Tile
            label="Pooled ΔRMSE in target units"
            value={fmtUnits(pr.pooled_delta_rmse, unitDigits)}
            sub={`baseline RMSE ${fmtUnits(pr.pooled_base_rmse, unitDigits)}`}
          />
        ) : (
          <Tile label="ΔRMSE in target units (fold average)" value={fmtUnits(row.delta_rmse, unitDigits)} sub={`baseline RMSE ${fmtUnits(row.baseline_rmse, unitDigits)}`} />
        )}
        <Tile label="Folds improved (lift consistency)" value={`${nImproved} of ${row.n_folds}`} sub="needs ≥ 60% or a CI below 0" />
        <Tile
          label="Reliability (year-to-year r)"
          value={row.reliability_r === null ? 'not available' : fmt(row.reliability_r, 2)}
          sub="reported; never blocks admission"
        />
        <Tile label="Coverage" value={fmtShare(row.coverage)} sub="share of modelling sample with the metric" />
        <Tile label="Coefficient sign changes" value={String(row.coef_sign_changes)} sub="2 or more blocks Projection" />
      </div>

      <div className="grid-2" style={{ alignItems: 'start' }}>
        <ForestPlot
          headingLevel="h3"
          title="Fold-by-year ΔRMSE %"
          subtitle="Each fold trains on earlier seasons and forecasts the next one."
          rows={foldRows}
          axisLabel="ΔRMSE, % of baseline RMSE"
          betterLabel="more accurate with the metric"
          worseLabel="less accurate"
          unit="%"
          tableCaption={`Fold-by-year ΔRMSE for ${name} → ${target.short}`}
        />
        <div>
          <h3 style={{ fontSize: '0.98rem' }}>Why this verdict</h3>
          <dl className="meta">
            <dt>Verdict</dt>
            <dd>
              <VerdictBadge verdict={row.verdict} size="sm" /> {VERDICT_DESCRIPTIONS[row.verdict]}
            </dd>
            <dt>Reason code</dt>
            <dd>{row.reason_code}</dd>
            <dt>Verdict basis</dt>
            <dd>
              <strong>{BASIS_LABELS[basis]}.</strong> <span className="muted">({row.verdict_basis})</span>
            </dd>
            <dt>Rationale</dt>
            <dd>{row.rationale}</dd>
            <dt>Redundancy</dt>
            <dd>
              {row.max_corr_partner ? (
                <>
                  Most correlated baseline input: {metricLabel(row.max_corr_partner, metricsIdx)} (<code>{row.max_corr_partner}</code>), r ={' '}
                  {fmt(row.max_corr_with_baseline, 2)}.
                </>
              ) : (
                'No baseline correlation reported.'
              )}{' '}
              Redundancy family: <code>{row.family}</code>
              {row.family_representative ? ' (family representative)' : ''}
              {row.family_redundant ? '; redundant with a kept family member' : ''}.
            </dd>
            <dt>Nested windows</dt>
            <dd>
              Projection in {nestedProjection} of 5 nested windows (2021–2025); 2026 window:{' '}
              {row.nested_projection_2026_window ? 'Projection' : row.nested_verdicts['2026']}.
            </dd>
          </dl>
        </div>
      </div>

      <div className="section" style={{ marginTop: 24 }}>
        <h3 style={{ fontSize: '0.98rem' }}>Nested window verdicts, 2021–2026</h3>
        <p className="muted small" style={{ marginBottom: 4 }}>
          For each outer year the admission rules were re-run using only earlier seasons. 2026 is the frozen-in-workflow check (exploratory).
        </p>
        <div className="nested-strip" role="list" aria-label="Nested window verdicts">
          {NESTED_YEARS.map((y) => {
            const v = row.nested_verdicts[y];
            return (
              <div
                key={y}
                role="listitem"
                className={`nested-cell${v === 'Projection' ? ' v-projection' : ''}${y === '2026' ? ' y2026' : ''}`}
                aria-label={`${y}${y === '2026' ? ' (exploratory)' : ''}: ${v}`}
              >
                <span className="yr">
                  {y}
                  {y === '2026' ? ' · exploratory' : ''}
                </span>
                <span className="vd">
                  <VerdictIcon verdict={v} size={12} />
                  {v}
                </span>
              </div>
            );
          })}
        </div>
      </div>

      <div className="section" style={{ marginTop: 24 }}>
        <ForestPlot
          headingLevel="h3"
          title="ΔRMSE % by subgroup"
          subtitle="Point estimates only (no subgroup intervals were published). The Projection test requires no harm in most large subgroups."
          rows={subgroupRows}
          axisLabel="ΔRMSE, % of baseline RMSE"
          betterLabel="more accurate with the metric"
          worseLabel="less accurate"
          unit="%"
          extraColumns={[{ key: 'n', label: 'Player-seasons', num: true }]}
          tableCaption={`Subgroup ΔRMSE for ${name} → ${target.short}`}
        />
      </div>

      <ResultMeta
        targetDefinition={
          <>
            {target.definition} <span className="muted">Unit: {target.unit}.</span>
          </>
        }
        population={`${target.eligibility}; ${fmtInt(row.n_player_seasons)} player-seasons, weighted by ${target.weight}.`}
        seasons={`${row.seasons}; nested windows 2021–2025 and a 2026 window.`}
        method={`Ridge regression. History baseline (${target.baseline}) versus baseline + ${name}; out-of-time RMSE, training seasons always precede the forecast season.`}
        ciType={`${meta.ci_definition} Point estimate: mean of the fold deltas.`}
        tier={{ key: 'historical', label: meta.evidence_tiers[row.evidence_tier] }}
        sources={[SOURCE_FILES.evaluations, ...NESTED_YEARS.map((y) => nestedSourceFile(target.id, y))]}
        sha256={meta.sources_sha256}
      />
    </article>
  );
}

// ------------------------------------------------------------------------- never-evaluated pair
function NotEvaluatedCard({
  metric,
  metricId,
  target,
  evaluatedFor,
  targets,
  onPick,
  meta,
}: {
  metric: Metric | undefined;
  metricId: string;
  target: Target;
  evaluatedFor: Evaluation[];
  targets: Target[];
  onPick: (metric: string, target: string) => void;
  meta: Meta;
}) {
  const name = metric?.description ?? metricId;
  return (
    <article className="card" aria-labelledby="result-title">
      <div className="card-head">
        <h2 id="result-title" className="card-title">
          {name} <span className="muted">→</span> {target.label}
        </h2>
        <VerdictBadge verdict="Not evaluated" />
      </div>
      <p>
        This metric was not among the {target.n_candidates} candidates evaluated for {targetPhrase(target)}. No verdict exists for this
        pair, and the lab does not infer one.
      </p>
      <dl className="meta">
        <dt>Metric catalog</dt>
        <dd>
          <code>{metricId}</code> · player types: {metric?.player_types.join(', ') ?? 'unknown'} · family: {metric?.family ?? 'unknown'}
        </dd>
        <dt>Target population</dt>
        <dd>
          {target.group === 'hitter' ? 'Hitters' : 'Pitchers'}: {target.eligibility}
        </dd>
      </dl>
      {evaluatedFor.length ? (
        <>
          <h3 style={{ fontSize: '0.98rem', marginTop: 16 }}>Evaluated for</h3>
          <div className="chip-row">
            {evaluatedFor.map((e) => (
              <button key={e.target} type="button" className="btn small" onClick={() => onPick(metricId, e.target)}>
                <VerdictIcon verdict={e.verdict} size={12} />
                {targets.find((t) => t.id === e.target)?.short ?? e.target}: {e.verdict}
              </button>
            ))}
          </div>
        </>
      ) : (
        <p className="muted">This metric has no evaluations in the canonical set.</p>
      )}
      <ResultMeta
        targetDefinition={
          <>
            {target.definition} <span className="muted">Unit: {target.unit}.</span>
          </>
        }
        population={`${target.eligibility}; ${fmtInt(target.n_player_seasons)} player-seasons.`}
        seasons="Not applicable: this pair has no evaluation."
        method={`Candidate metrics for this target were tested against its history baseline (${target.baseline}); this metric was not one of them.`}
        ciType="None: no estimate exists for this pair."
        tier={{ key: 'historical', label: meta.evidence_tiers.historical }}
        sources={[SOURCE_FILES.evaluations]}
        sha256={meta.sources_sha256}
        extra={[['Lookup result', 'Pair absent from the 208 canonical evaluations']]}
      />
    </article>
  );
}

// ------------------------------------------------------------------------- across targets
function AcrossTargets({
  metricId,
  metric,
  targets,
  eIdx,
  pooled,
  selected,
}: {
  metricId: string;
  metric: Metric | undefined;
  targets: Target[];
  eIdx: ReturnType<typeof buildEvaluationIndex>;
  pooled: Q1Pooled;
  selected: string;
}) {
  const name = metric?.description ?? metricId;
  const rows: ForestRow[] = targets.map((t) => {
    const l = lookupEvaluation(eIdx, metricId, t.id);
    const verdict: VerdictKey = l.status === 'evaluated' ? l.row.verdict : 'Not evaluated';
    const common = {
      key: t.id,
      label: (
        <>
          {t.label} <VerdictBadge verdict={verdict} size="sm" />
        </>
      ),
      labelText: `${t.label}: ${verdict}`,
      selected: t.id === selected,
      onSelect: () => setParams({ target: t.id }),
    };
    if (l.status !== 'evaluated') {
      return { ...common, est: null, lo: null, hi: null, valueText: 'Not evaluated', missingText: 'Not evaluated' };
    }
    const pr = pooledRow(pooled, metricId, t.id);
    return {
      ...common,
      est: pr ? pr.pooled_pct : null,
      lo: pr ? pr.pooled_ci_low_pct : null,
      hi: pr ? pr.pooled_ci_high_pct : null,
      valueText: pr ? fmtPct(pr.pooled_pct) : '—',
      valueSub: pr && pr.pooled_ci_low_pct !== null && pr.pooled_ci_high_pct !== null ? fmtCI(pr.pooled_ci_low_pct, pr.pooled_ci_high_pct) : undefined,
      tableExtra: {
        verdict,
        folds: `${Math.round(l.row.folds_improved_share * l.row.n_folds)}/${l.row.n_folds}`,
        foldavg: fmtPct(l.row.delta_pct),
      },
    };
  });
  return (
    <ForestPlot
      headingLevel="h3"
      title={`${name}: ΔRMSE % for each target`}
      subtitle="Pooled 2019–25 change with its 95% player-cluster bootstrap interval (2,000 draws)."
      rows={rows}
      axisLabel="ΔRMSE, % of baseline RMSE"
      betterLabel="more accurate with the metric"
      worseLabel="less accurate"
      unit="%"
      selectLabel="Open target"
      extraColumns={[
        { key: 'verdict', label: 'Verdict' },
        { key: 'folds', label: 'Folds improved', num: true },
        { key: 'foldavg', label: 'Seven-fold average (as published)', num: true },
      ]}
      tableCaption={`${name} across targets`}
    />
  );
}

// ------------------------------------------------------------------------- candidate table
function CandidateTable({
  pooled,
  target,
  evaluations,
  metricsIdx,
  selectedMetric,
  verdictFilter,
  onFilter,
  onPick,
}: {
  pooled: Q1Pooled;
  target: Target;
  evaluations: Evaluation[];
  metricsIdx: Map<string, Metric>;
  selectedMetric: string;
  verdictFilter: VerdictFilter;
  onFilter: (v: VerdictFilter) => void;
  onPick: (metric: string) => void;
}) {
  const all = evaluations.filter((e) => e.target === target.id).sort((a, b) => a.delta_pct - b.delta_pct);
  const counts = new Map<string, number>();
  for (const e of all) counts.set(e.verdict, (counts.get(e.verdict) ?? 0) + 1);
  const rows = verdictFilter === 'all' ? all : all.filter((e) => e.verdict === verdictFilter);
  return (
    <div className="card">
      <Segmented<VerdictFilter>
        legend="Show verdicts"
        value={verdictFilter}
        onChange={onFilter}
        options={VERDICT_FILTERS.map((v) => ({
          value: v,
          label: v === 'all' ? `All (${all.length})` : `${v} (${counts.get(v) ?? 0})`,
        }))}
      />
      <p className="muted small" role="status" style={{ margin: '10px 0' }}>
        Showing {rows.length} of {all.length} candidates for {target.short}.
      </p>
      <div className="table-scroll" role="region" aria-label={`Candidates for ${target.label}`} tabIndex={0}>
        <table>
          <caption className="sr-only">
            Candidate metrics for {target.label}: verdict and change in forecast error
          </caption>
          <thead>
            <tr>
              <th scope="col">Metric</th>
              <th scope="col">Verdict</th>
              <th scope="col" className="num">
                ΔRMSE %, pooled 2019–25
              </th>
              <th scope="col" className="num">
                95% player-cluster interval
              </th>
              <th scope="col" className="num">
                Seven-fold average (as published)
              </th>
              <th scope="col" className="num">
                Folds improved
              </th>
              <th scope="col" className="num">
                Reliability r
              </th>
              <th scope="col" className="num">
                Nested Projection (of 5)
              </th>
            </tr>
          </thead>
          <tbody>
            {rows.map((e) => (
              <tr key={e.metric} className={e.metric === selectedMetric ? 'selected' : undefined}>
                <th scope="row" style={{ fontWeight: 500 }}>
                  <button type="button" className="link-button" onClick={() => onPick(e.metric)} aria-current={e.metric === selectedMetric ? 'true' : undefined}>
                    {metricLabel(e.metric, metricsIdx)}
                  </button>
                  <div className="muted small">
                    <code>{e.metric}</code>
                  </div>
                </th>
                <td>
                  <VerdictBadge verdict={e.verdict} size="sm" />
                </td>
                <PooledCells pr={pooledRow(pooled, e.metric, e.target)} />
                <td className="num">{fmtPct(e.delta_pct)}</td>
                <td className="num">
                  {Math.round(e.folds_improved_share * e.n_folds)}/{e.n_folds}
                </td>
                <td className="num">{e.reliability_r === null ? '—' : fmt(e.reliability_r, 2)}</td>
                <td className="num">{e.nested_projection_count_2021_2025}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function PooledCells({ pr }: { pr: Q1PooledRow | undefined }) {
  if (!pr) {
    return (
      <>
        <td className="num">—</td>
        <td className="num">—</td>
      </>
    );
  }
  return (
    <>
      <td className="num">{fmtPct(pr.pooled_pct)}</td>
      <td className="num">{pr.pooled_ci_low_pct !== null && pr.pooled_ci_high_pct !== null ? fmtCI(pr.pooled_ci_low_pct, pr.pooled_ci_high_pct) : '—'}</td>
    </>
  );
}
