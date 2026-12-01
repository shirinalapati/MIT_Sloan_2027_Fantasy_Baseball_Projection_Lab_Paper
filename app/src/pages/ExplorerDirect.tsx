/**
 * Metric Explorer, Question 2: a metric × fantasy-category pair shows its own direct-target
 * evaluation (window by window), or "Not evaluated" with the eligibility reason. A Question 1
 * verdict is never carried over.
 */
import type { DirectTargets, DtEvaluation, DtTarget, Metric, Target } from '../data/schemas';
import { hrefFor } from '../router';
import { Callout, Tile } from '../components/Page';
import { Segmented } from '../components/Segmented';
import { VerdictBadge } from '../components/Badges';
import { VerdictIcon } from '../components/Icons';
import { ResultMeta } from '../components/ResultMeta';
import { DataTable } from '../components/charts/ChartFigure';
import { HdLegend, HdMark } from '../components/Direct';
import {
  DIRECT_EVAL_VERDICT_TEXT,
  ELIGIBILITY_STATUS_LABELS,
  bridgeTargetId,
  directShort,
  directSlots,
  directTitle,
  eligibilityFor,
  evaluationWindows,
  foldsImproved,
  lookupDirect,
  resolveDirectTier,
  sourceRefs,
  type DirectLookup,
  type DirectSlot,
} from '../lib/direct';
import { metricLabel, type VerdictKey } from '../lib/labels';
import { fmt, fmtInt, fmtPct, fmtShare } from '../lib/format';
import { ROUTES } from '../lib/routes';

export const DIRECT_VERDICT_FILTERS = ['all', 'Projection', 'Diagnostic', 'Exclude', 'Insufficient Evidence'] as const;
export type DirectVerdictFilter = (typeof DIRECT_VERDICT_FILTERS)[number];

function cap(s: string): string {
  return s.charAt(0).toUpperCase() + s.slice(1);
}

function shaMap(dt: DirectTargets): Record<string, string> {
  return Object.fromEntries(dt.meta.source_files.map((s) => [s.path, s.sha256]));
}

function windowRange(windows: DtEvaluation[]): string {
  if (!windows.length) return '';
  return `${windows[0].window_T}–${windows[windows.length - 1].window_T}`;
}

function admittedYears(windows: DtEvaluation[]): string[] {
  return windows.filter((w) => w.selected).map((w) => String(w.window_T));
}

/** Result card for a metric × fantasy-category pair. */
export function DirectResultCard({
  dt,
  slot,
  metricId,
  metric,
  q1Targets,
  onPick,
}: {
  dt: DirectTargets;
  slot: DirectSlot;
  metricId: string;
  metric: Metric | undefined;
  q1Targets: Target[];
  onPick: (metric: string, target: string) => void;
}) {
  const lookup = lookupDirect(dt, metricId, slot.id, metric);
  return lookup.status === 'evaluated' && slot.target ? (
    <DirectEvaluatedCard dt={dt} target={slot.target} metricId={metricId} metric={metric} lookup={lookup} q1Targets={q1Targets} />
  ) : (
    <DirectNotEvaluatedCard dt={dt} slot={slot} metricId={metricId} metric={metric} lookup={lookup} onPick={onPick} />
  );
}

function DirectEvaluatedCard({
  dt,
  target,
  metricId,
  metric,
  lookup,
  q1Targets,
}: {
  dt: DirectTargets;
  target: DtTarget;
  metricId: string;
  metric: Metric | undefined;
  lookup: Extract<DirectLookup, { status: 'evaluated' }>;
  q1Targets: Target[];
}) {
  const { windows, final, eligibility } = lookup;
  const name = metric?.description ?? eligibility?.description ?? metricId;
  const short = directShort(target);
  const folds = foldsImproved(final);
  const admitted = admittedYears(windows);
  const hd = final.history_derivative || !!eligibility?.history_derivative;
  const bridgeId = bridgeTargetId(target);
  const bridgeTarget = q1Targets.find((t) => t.id === bridgeId);
  const tier = resolveDirectTier(dt.meta.tiers, 'evaluation');
  const change =
    final.delta_pct_of_baseline === null
      ? 'no out-of-time change could be computed'
      : `out-of-time RMSE changed by ${fmtPct(final.delta_pct_of_baseline)} of the baseline on average across ${final.n_folds ?? 0} folds${
          folds ? ` (${folds.k} of ${folds.n} improved)` : ''
        }`;
  const sentence = `In the full-history window (${final.window_T}, trained on seasons through ${final.window_T - 1}), adding ${name} to the ${short} category-history baseline: ${change}. Verdict: ${final.verdict}${
    final.selected ? ', so it was admitted into the direct model' : ', so it was not admitted'
  }. Admitted in ${admitted.length} of ${windows.length} windows (${windowRange(windows)})${admitted.length ? `: ${admitted.join(', ')}` : ''}.`;

  return (
    <article className="card" aria-labelledby="result-title" data-question="2">
      <div className="card-head">
        <h2 id="result-title" className="card-title">
          {name} <span className="muted">→</span> {directTitle(target)} <span className="muted small">(fantasy category, Question 2)</span>
        </h2>
        <VerdictBadge verdict={final.verdict} />
      </div>
      <p className="muted small" style={{ marginTop: -4 }}>
        Question 2: this pair&apos;s own direct-target evaluation, counted separately from the original study. No Question 1 verdict is
        carried over.
      </p>
      <p style={{ maxWidth: '88ch' }}>{sentence}</p>
      {final.rationale ? (
        <p style={{ maxWidth: '88ch' }}>
          <strong>Rationale (window {final.window_T}):</strong> {final.rationale}
        </p>
      ) : null}

      <div className="tile-row">
        <Tile
          label={`ΔRMSE, % of baseline (window ${final.window_T})`}
          value={fmtPct(final.delta_pct_of_baseline)}
          sub={`mean of ${final.n_folds ?? 0} folds; no interval reported`}
        />
        <Tile
          label="Folds improved (lift consistency)"
          value={folds ? `${folds.k} of ${folds.n}` : 'not available'}
          sub="needs ≥ 60% or a CI below 0"
        />
        <Tile
          label="Windows admitted"
          value={`${admitted.length} of ${windows.length}`}
          sub={admitted.length ? admitted.join(', ') : 'never admitted'}
        />
        <Tile label="Coverage" value={fmtShare(final.coverage)} sub="share of the modelling sample with the metric" />
        <Tile
          label="Reliability (year-to-year r)"
          value={final.reliability_pearson === null ? 'not available' : fmt(final.reliability_pearson, 2)}
          sub="reported; never blocks admission"
        />
        <Tile
          label="History-derivative"
          value={hd ? 'Yes †' : 'No'}
          sub={hd ? "re-expresses the category's own history" : 'not flagged by the protocol'}
        />
      </div>
      {hd ? (
        <p className="small">
          <HdLegend />
        </p>
      ) : null}

      <div className="section" style={{ marginTop: 18 }}>
        <h3 style={{ fontSize: '0.98rem' }}>Window-by-window verdicts, {windowRange(windows)}</h3>
        <p className="muted small" style={{ marginBottom: 4 }}>
          Each window re-ran the admission rules with only earlier seasons. The latest window uses full history; its 2026 forecasts are
          exploratory.
        </p>
        <div className="window-strip" role="list" aria-label={`Window verdicts for ${name} → ${short}`}>
          {windows.map((w, i) => {
            const latest = i === windows.length - 1;
            return (
              <div
                key={w.window_T}
                role="listitem"
                className={`window-cell${w.selected ? ' admitted' : ''}${latest ? ' latest' : ''}`}
                aria-label={`${w.window_T}${latest ? ' (full history)' : ''}: ${w.verdict}, ${w.selected ? 'admitted' : 'not admitted'}`}
              >
                <span className="yr">
                  {w.window_T}
                  {latest ? ' · full history' : ''}
                </span>
                <span className="vd">
                  <VerdictIcon verdict={w.verdict as VerdictKey} size={12} />
                  {w.verdict}
                </span>
                <span className="adm">{w.selected ? 'Admitted' : 'Not admitted'}</span>
              </div>
            );
          })}
        </div>
        <details className="data-table">
          <summary>Show data table</summary>
          <DataTable
            caption={`${name} → ${short}: evaluation in each window`}
            rows={windows}
            rowKey={(w) => String(w.window_T)}
            columns={[
              { key: 'w', label: 'Window', render: (w) => String(w.window_T) },
              { key: 'v', label: 'Verdict', render: (w) => w.verdict },
              { key: 'a', label: 'Admitted', render: (w) => (w.selected ? 'Yes' : 'No') },
              { key: 'd', label: 'ΔRMSE % of baseline', num: true, render: (w) => fmtPct(w.delta_pct_of_baseline) },
              {
                key: 'f',
                label: 'Folds improved',
                num: true,
                render: (w) => {
                  const f = foldsImproved(w);
                  return f ? `${f.k}/${f.n}` : '—';
                },
              },
              { key: 'c', label: 'Coverage', num: true, render: (w) => fmtShare(w.coverage) },
              { key: 'r', label: 'Reliability r', num: true, render: (w) => fmt(w.reliability_pearson, 2) },
            ]}
          />
        </details>
      </div>
      <div className="section" style={{ marginTop: 22 }}>
        <h3 style={{ fontSize: '0.98rem' }}>Statistical verdict and human-assigned labels</h3>
        <dl className="meta">
          <dt>Statistical verdict</dt>
          <dd>
            <VerdictBadge verdict={final.verdict} size="sm" /> {DIRECT_EVAL_VERDICT_TEXT[final.verdict] ?? ''} (admission rules, window{' '}
            {final.window_T})
          </dd>
          <dt>Admitted</dt>
          <dd>{final.selected ? 'Yes: part of the direct model (C) for this window' : 'No'}</dd>
          <dt>Coefficient sign changes</dt>
          <dd>{final.coef_sign_changes === null ? 'not available' : `${final.coef_sign_changes} (2 or more blocks admission)`}</dd>
          <dt>Most correlated baseline input</dt>
          <dd>{final.max_corr_partner ? <code>{final.max_corr_partner}</code> : 'not reported'}</dd>
          <dt>Human-assigned: role</dt>
          <dd>
            {eligibility?.role ?? metric?.role ?? 'unknown'}{' '}
            <span className="muted">(catalog role; a domain label, not a statistical finding)</span>
          </dd>
          <dt>Human-assigned: process flag</dt>
          <dd>
            {metric ? (metric.process_flag ? 'Process metric' : 'Not a process metric') : 'unknown'}{' '}
            <span className="muted">(catalog flag; it can turn a failed test into “Diagnostic”)</span>
          </dd>
          <dt>Human-assigned: history-derivative</dt>
          <dd>
            {hd ? (
              <>
                Yes <HdMark />
              </>
            ) : (
              'No'
            )}{' '}
            <span className="muted">(protocol §6 list, fixed before fitting)</span>
          </dd>
          <dt>Family</dt>
          <dd>
            <code>{final.family}</code>
          </dd>
        </dl>
      </div>

      {bridgeTarget ? (
        <Callout kind="note" title="Not the Question 1 result">
          <p>
            The {short} bridge uses the {target.bridge_label}. How {name} fared for{' '}
            {bridgeTarget.label.charAt(0).toLowerCase() + bridgeTarget.label.slice(1)} is a separate evaluation:{' '}
            <a href={hrefFor(ROUTES.metricDetails, { metric: metricId, target: bridgeTarget.id })}>open it in Question 1</a>. Category results for{' '}
            {short}: <a href={hrefFor(ROUTES.fantasyDetails, { target: target.id })}>Fantasy Targets</a>.
          </p>
        </Callout>
      ) : null}

      <ResultMeta
        targetDefinition={
          <>
            Next-season {target.definition}. <span className="muted">Unit: {target.unit}.</span>
          </>
        }
        population={`${cap(target.cohort)}; ${target.missing_policy}.`}
        seasons={`Windows ${windowRange(windows)}; ${dt.meta.primary_years}. The latest window uses full history through ${final.window_T - 1}.`}
        method={`Original admission engine, unchanged, run inside each window with the ${short} category-history baseline (${target.baseline_features.length} inputs) as the reference; ${target.n_candidates_evaluated} candidates.`}
        ciType="None for single-metric admission tests: they are gates, not hypothesis tests. Intervals exist for the model-level comparisons on Fantasy Targets."
        tier={{ key: 'direct', label: tier.label }}
        sources={sourceRefs(dt, ['evaluations', 'eligibility', 'admitted']).map((s) => s.path)}
        sha256={shaMap(dt)}
      />
    </article>
  );
}

function DirectNotEvaluatedCard({
  dt,
  slot,
  metricId,
  metric,
  lookup,
  onPick,
}: {
  dt: DirectTargets;
  slot: DirectSlot;
  metricId: string;
  metric: Metric | undefined;
  lookup: DirectLookup;
  onPick: (metric: string, target: string) => void;
}) {
  const name = metric?.description ?? metricId;
  const target = slot.target;
  const el = lookup.status === 'not-evaluated' ? lookup.eligibility : undefined;
  const reason = lookup.status === 'not-evaluated' ? lookup.reason : '';
  const missing = lookup.status === 'not-evaluated' && lookup.kind === 'category-missing';
  const evaluatedFor = directSlots(dt).filter((s) => s.target && evaluationWindows(dt, s.id, metricId).length > 0);
  const tier = resolveDirectTier(dt.meta.tiers, 'evaluation');
  return (
    <article className="card" aria-labelledby="result-title" data-question="2">
      <div className="card-head">
        <h2 id="result-title" className="card-title">
          {name} <span className="muted">→</span> {slot.label} <span className="muted small">(fantasy category, Question 2)</span>
        </h2>
        <VerdictBadge verdict="Not evaluated" />
      </div>
      <p>
        {missing
          ? `${slot.label} has not been evaluated yet: it is not in direct_targets.json, so no verdict exists for any metric.`
          : `This metric was not among the ${target?.n_candidates_evaluated ?? ''} candidates evaluated for ${slot.short} in Question 2. No verdict exists for this pair, and the lab does not infer one from Question 1.`}
      </p>
      <dl className="meta">
        <dt>Eligibility</dt>
        <dd>
          {el ? <strong>{ELIGIBILITY_STATUS_LABELS[el.status]}. </strong> : null}
          {reason}
        </dd>
        <dt>Metric catalog</dt>
        <dd>
          <code>{metricId}</code> · player types: {metric?.player_types.join(', ') ?? 'unknown'} · family: {metric?.family ?? 'unknown'} ·
          role: {metric?.role ?? 'unknown'}
        </dd>
        {target ? (
          <>
            <dt>Category pool</dt>
            <dd>{cap(target.cohort)}</dd>
          </>
        ) : null}
      </dl>
      {evaluatedFor.length ? (
        <>
          <h3 style={{ fontSize: '0.98rem', marginTop: 16 }}>Evaluated in Question 2 for</h3>
          <div className="chip-row">
            {evaluatedFor.map((s) => {
              const w = evaluationWindows(dt, s.id, metricId);
              const last = w[w.length - 1];
              return (
                <button key={s.id} type="button" className="btn small" onClick={() => onPick(metricId, s.id)}>
                  <VerdictIcon verdict={last.verdict as VerdictKey} size={12} />
                  {s.short}: {last.verdict}
                </button>
              );
            })}
          </div>
        </>
      ) : null}
      <ResultMeta
        targetDefinition={target ? `Next-season ${target.definition}. Unit: ${target.unit}.` : `${slot.label}: not evaluated yet.`}
        population={target ? `${cap(target.cohort)}.` : 'Not applicable.'}
        seasons="Not applicable: this pair has no evaluation."
        method={
          target
            ? `Candidates for ${slot.short} were screened by the registered eligibility rules (player type, baseline members and aliases, context roles, an a priori family screen, data availability); this metric was not evaluated.`
            : 'Not applicable.'
        }
        ciType="None: no estimate exists for this pair."
        tier={{ key: 'direct', label: tier.label }}
        sources={sourceRefs(dt, ['eligibility']).map((s) => s.path)}
        sha256={shaMap(dt)}
        extra={[['Lookup result', el ? `Eligibility status "${el.status}"` : 'No eligibility record for this metric × category']]}
      />
    </article>
  );
}

/** The metric's Question 2 status in every fantasy category (a table; rows open the pair). */
export function DirectAcross({
  dt,
  metricId,
  metric,
  selected,
  onPick,
}: {
  dt: DirectTargets;
  metricId: string;
  metric: Metric | undefined;
  selected: string | null;
  onPick: (target: string) => void;
}) {
  const name = metric?.description ?? metricId;
  const slots = directSlots(dt);
  return (
    <section className="section" aria-labelledby="across-q2-title">
      <h2 id="across-q2-title">Same metric, fantasy categories (Question 2)</h2>
      <p className="section-intro">
        Each fantasy category&apos;s own direct-target evaluation of {name}, from the latest (full-history) window. They are counted
        separately from the performance-target (Question 1) evaluations, and no verdict carries over between the two questions.
      </p>
      <div className="table-scroll" role="region" aria-label={`${name} in each fantasy category`} tabIndex={0}>
        <table>
          <caption className="sr-only">{name}: Question 2 verdict and evidence in each fantasy category</caption>
          <thead>
            <tr>
              <th scope="col">Fantasy category</th>
              <th scope="col">Full-history verdict</th>
              <th scope="col" className="num">
                ΔRMSE % of baseline
              </th>
              <th scope="col" className="num">
                Folds improved
              </th>
              <th scope="col" className="num">
                Windows admitted
              </th>
              <th scope="col">Eligibility</th>
            </tr>
          </thead>
          <tbody>
            {slots.map((s) => {
              const lookup = lookupDirect(dt, metricId, s.id, metric);
              const isSel = s.id === selected;
              const open = (
                <button type="button" className="link-button" onClick={() => onPick(s.id)} aria-current={isSel ? 'true' : undefined}>
                  {s.label}
                </button>
              );
              if (lookup.status !== 'evaluated') {
                return (
                  <tr key={s.id} className={isSel ? 'selected' : undefined}>
                    <th scope="row" style={{ fontWeight: 500 }}>
                      {open}
                    </th>
                    <td>
                      <VerdictBadge verdict="Not evaluated" size="sm" />
                    </td>
                    <td className="num">—</td>
                    <td className="num">—</td>
                    <td className="num">—</td>
                    <td className="small">{lookup.reason}</td>
                  </tr>
                );
              }
              const f = foldsImproved(lookup.final);
              const adm = lookup.windows.filter((w) => w.selected).length;
              return (
                <tr key={s.id} className={isSel ? 'selected' : undefined}>
                  <th scope="row" style={{ fontWeight: 500 }}>
                    {open}
                  </th>
                  <td>
                    <VerdictBadge verdict={lookup.final.verdict} size="sm" />
                  </td>
                  <td className="num">{fmtPct(lookup.final.delta_pct_of_baseline)}</td>
                  <td className="num">{f ? `${f.k}/${f.n}` : '—'}</td>
                  <td className="num">
                    {adm} of {lookup.windows.length}
                  </td>
                  <td className="small">Evaluated{lookup.final.history_derivative ? <HdMark /> : null}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </section>
  );
}

/** Every Question 2 candidate for one fantasy category, latest window, with a verdict filter. */
export function DirectCandidateTable({
  dt,
  target,
  metricsIdx,
  selectedMetric,
  verdictFilter,
  onFilter,
  onPick,
}: {
  dt: DirectTargets;
  target: DtTarget;
  metricsIdx: Map<string, Metric>;
  selectedMetric: string;
  verdictFilter: DirectVerdictFilter;
  onFilter: (v: DirectVerdictFilter) => void;
  onPick: (metric: string) => void;
}) {
  const latestWindow = Math.max(...dt.evaluations.filter((e) => e.target === target.id).map((e) => e.window_T));
  const all = dt.evaluations
    .filter((e) => e.target === target.id && e.window_T === latestWindow)
    .sort((a, b) => (a.delta_pct_of_baseline ?? Infinity) - (b.delta_pct_of_baseline ?? Infinity));
  const counts = new Map<string, number>();
  for (const e of all) counts.set(e.verdict, (counts.get(e.verdict) ?? 0) + 1);
  const rows = verdictFilter === 'all' ? all : all.filter((e) => e.verdict === verdictFilter);
  const short = directShort(target);
  const windowsAdmitted = (feature: string) => evaluationWindows(dt, target.id, feature).filter((w) => w.selected).length;
  const nWindows = new Set(dt.evaluations.filter((e) => e.target === target.id).map((e) => e.window_T)).size;
  const anyHd = all.some((e) => e.history_derivative);
  return (
    <div className="card">
      <Segmented<DirectVerdictFilter>
        legend="Show verdicts (full-history window)"
        value={verdictFilter}
        onChange={onFilter}
        options={DIRECT_VERDICT_FILTERS.filter((v) => v === 'all' || counts.has(v)).map((v) => ({
          value: v,
          label: v === 'all' ? `All (${all.length})` : `${v} (${counts.get(v) ?? 0})`,
        }))}
      />
      <p className="muted small" role="status" style={{ margin: '10px 0' }}>
        Showing {rows.length} of {all.length} candidates for {short}.
      </p>
      {anyHd ? (
        <p className="small">
          <HdLegend />
        </p>
      ) : null}
      <div className="table-scroll" role="region" aria-label={`Question 2 candidates for ${directTitle(target)}`} tabIndex={0}>
        <table>
          <caption className="sr-only">
            Question 2 candidate metrics for {directTitle(target)}: verdict and change in forecast error
          </caption>
          <thead>
            <tr>
              <th scope="col">Metric</th>
              <th scope="col">Verdict ({latestWindow})</th>
              <th scope="col" className="num">
                ΔRMSE % of baseline
              </th>
              <th scope="col" className="num">
                Folds improved
              </th>
              <th scope="col" className="num">
                Windows admitted (of {nWindows})
              </th>
              <th scope="col" className="num">
                Reliability r
              </th>
            </tr>
          </thead>
          <tbody>
            {rows.map((e) => {
              const f = foldsImproved(e);
              return (
                <tr key={e.feature} className={e.feature === selectedMetric ? 'selected' : undefined}>
                  <th scope="row" style={{ fontWeight: 500 }}>
                    <button
                      type="button"
                      className="link-button"
                      onClick={() => onPick(e.feature)}
                      aria-current={e.feature === selectedMetric ? 'true' : undefined}
                    >
                      {eligibilityFor(dt, target.id, e.feature)?.description ?? metricLabel(e.feature, metricsIdx)}
                    </button>
                    {e.history_derivative ? <HdMark /> : null}
                    <div className="muted small">
                      <code>{e.feature}</code>
                    </div>
                  </th>
                  <td>
                    <VerdictBadge verdict={e.verdict} size="sm" />
                  </td>
                  <td className="num">{fmtPct(e.delta_pct_of_baseline)}</td>
                  <td className="num">{f ? `${f.k}/${f.n}` : '—'}</td>
                  <td className="num">{fmtInt(windowsAdmitted(e.feature))}</td>
                  <td className="num">{e.reliability_pearson === null ? '—' : fmt(e.reliability_pearson, 2)}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
