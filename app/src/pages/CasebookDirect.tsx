/**
 * Player Casebook, Question 2: the 20 declared fantasy-category cases (baseline → direct → realised).
 * It loads direct_targets.json on its own, so the original casebook below never waits for it.
 */
import { useMemo } from 'react';
import { useData } from '../data/load';
import type { DirectTargets, DtCase } from '../data/schemas';
import { setParams, useRoute } from '../router';
import { Callout, Gate } from '../components/Page';
import { Segmented, SelectControl } from '../components/Segmented';
import { ResultIcon } from '../components/Icons';
import { HdMark, ProvenanceLine } from '../components/Direct';
import {
  CASE_KINDS,
  CASE_KIND_LABELS,
  caseDigits,
  caseKind,
  directShort,
  directSlots,
  featuredCases,
  filterDirectCases,
  isHistoryDerivative,
  negativeForecastCases,
  resolveDirectTier,
  sourceRefs,
  type CaseKind,
  type DirectCaseFilter,
} from '../lib/direct';
import { fmt, fmtOrdinal, fmtSigned } from '../lib/format';

type FeaturedKind = Exclude<CaseKind, 'other'>;

export function DirectCasesSection() {
  const state = useData('direct_targets');
  return (
    <section className="section q2-section" aria-labelledby="q2-cases-title" style={{ marginTop: 8 }}>
      <h2 id="q2-cases-title">Fantasy category cases (Question 2)</h2>
      <Gate state={state} what="the fantasy-category cases">
        {({ direct_targets }) => <DirectCasesBody dt={direct_targets} />}
      </Gate>
    </section>
  );
}

function DirectCasesBody({ dt }: { dt: DirectTargets }) {
  const route = useRoute();
  const slots = useMemo(() => directSlots(dt), [dt]);
  const order = slots.map((s) => s.id);
  const label = (id: string) => slots.find((s) => s.id === id)?.label ?? directShort(id);

  const fParam = route.params.get('q2f') ?? '';
  const featured: FeaturedKind = (CASE_KINDS as readonly string[]).includes(fParam) ? (fParam as FeaturedKind) : 'median';
  const tParam = route.params.get('q2t') ?? '';
  const kParam = route.params.get('q2rule') ?? '';
  const rParam = route.params.get('q2res') ?? '';
  const filter: DirectCaseFilter = {
    target: order.includes(tParam) ? tParam : 'all',
    kind: (CASE_KINDS as readonly string[]).includes(kParam) ? (kParam as CaseKind) : 'all',
    result: rParam === 'helped' || rParam === 'hurt' ? rParam : 'all',
    query: route.params.get('q2q') ?? '',
  };
  const rows = filterDirectCases(dt.cases, filter);
  const cards = featuredCases(dt.cases, featured, order);
  const negatives = negativeForecastCases(dt.cases);
  const clipNotes = [
    ...new Set(
      dt.posthoc.filter((p) => p.comparison.endsWith('_clip0 vs A_clip0') && p.note).map((p) => `${directShort(p.target)}: ${p.note}`),
    ),
  ];
  const tier = resolveDirectTier(dt.meta.tiers, 'evaluation');
  const helped = rows.filter((c) => c.helped).length;

  return (
    <>
      <p className="section-intro">
        Declared before results were seen (protocol §12). For each category: the single largest reduction and the single largest increase in
        absolute error (extremes, chosen for illustration), random draws (seed 42) among forecasts that moved, and the case at the median
        forecast shift. <strong>Baseline</strong> is the category-history model (A); <strong>direct</strong> adds the metrics admitted in
        that window (C).
      </p>
      <div className="card" role="search" aria-label="Choose featured fantasy-category cases">
        <Segmented<FeaturedKind>
          legend="Featured cases: one per category, by selection rule"
          value={featured}
          onChange={(v) => setParams({ q2f: v === 'median' ? null : v })}
          options={CASE_KINDS.map((k) => ({ value: k, label: CASE_KIND_LABELS[k] }))}
        />
      </div>
      <div className="q2-case-grid" style={{ marginTop: 14 }}>
        {cards.map((c) => (
          <CaseCard key={`${c.target}-${c.player}-${c.outcome_season}`} c={c} dt={dt} targetLabel={label(c.target)} />
        ))}
      </div>
      <Callout kind="note" title="Negative count forecasts can happen">
        <p>
          The forecasts are linear (ridge) models, so a count forecast can fall below zero
          {negatives.length
            ? `: ${negatives
                .map(
                  (c) =>
                    `${c.player}'s ${c.outcome_season} ${directShort(c.target)} forecast was ${fmt(Math.min(c.baseline_forecast, c.direct_forecast), caseDigits(dt.cases, c.target))}`,
                )
                .join('; ')}`
            : ''}
          .{clipNotes.length ? ` Before clipping, ${clipNotes.join('; ')}.` : ''} A post hoc sensitivity that clips HR and SB forecasts at
          zero leaves every primary conclusion unchanged.
        </p>
      </Callout>

      <h3 style={{ marginTop: 20 }}>All {dt.cases.length} declared cases</h3>
      <div className="card" role="search" aria-label="Filter the fantasy-category cases">
        <div className="controls" style={{ marginBottom: 0 }}>
          <SelectControl
            label="Category"
            value={filter.target}
            onChange={(v) => setParams({ q2t: v === 'all' ? null : v })}
            options={[{ value: 'all', label: 'All categories' }, ...slots.map((s) => ({ value: s.id, label: s.label }))]}
          />
          <SelectControl
            label="Selection rule"
            value={filter.kind}
            onChange={(v) => setParams({ q2rule: v === 'all' ? null : v })}
            options={[{ value: 'all', label: 'All rules' }, ...CASE_KINDS.map((k) => ({ value: k, label: CASE_KIND_LABELS[k] }))]}
          />
          <SelectControl
            label="Effect on the error"
            value={filter.result}
            onChange={(v) => setParams({ q2res: v === 'all' ? null : v })}
            options={[
              { value: 'all', label: 'Any' },
              { value: 'helped', label: 'Direct forecast closer (helped)' },
              { value: 'hurt', label: 'Direct forecast further (hurt)' },
            ]}
          />
          <div className="control">
            <label className="control-label" htmlFor="q2-case-player">
              Player name
            </label>
            <input
              id="q2-case-player"
              type="search"
              value={filter.query}
              placeholder="e.g. Judge"
              onChange={(e) => setParams({ q2q: e.target.value || null })}
            />
          </div>
        </div>
      </div>
      <div className="chip-row" role="status" aria-live="polite" style={{ margin: '12px 0 10px' }}>
        <span>
          Listing <strong>{rows.length}</strong> of {dt.cases.length} fantasy-category cases:
        </span>
        <span className="badge sm f-gain">
          <ResultIcon improved size={12} /> {helped} helped
        </span>
        <span className="badge sm f-harm">
          <ResultIcon improved={false} size={12} /> {rows.length - helped} hurt
        </span>
      </div>
      {rows.length ? (
        <div className="table-scroll" role="region" aria-label="Fantasy-category cases (scrolls horizontally)" tabIndex={0}>
          <table>
            <caption className="sr-only">
              Baseline forecast, direct forecast, realised value and change in absolute error for each declared case
            </caption>
            <thead>
              <tr>
                <th scope="col">Player</th>
                <th scope="col">Category</th>
                <th scope="col">Seasons</th>
                <th scope="col">Selection</th>
                <th scope="col">Lead metric (pool percentile)</th>
                <th scope="col" className="num">
                  Baseline
                </th>
                <th scope="col" className="num">
                  Direct
                </th>
                <th scope="col" className="num">
                  Realised
                </th>
                <th scope="col" className="num">
                  Abs. error change
                </th>
                <th scope="col">Result</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((c) => {
                const d = caseDigits(dt.cases, c.target);
                return (
                  <tr key={`${c.target}-${c.player}-${c.outcome_season}-${c.selection}`}>
                    <th scope="row" style={{ fontWeight: 550, whiteSpace: 'nowrap' }}>
                      {c.player}
                    </th>
                    <td style={{ whiteSpace: 'nowrap' }}>{directShort(c.target)}</td>
                    <td style={{ whiteSpace: 'nowrap' }}>
                      {c.feature_season} → {c.outcome_season}
                    </td>
                    <td>{CASE_KIND_LABELS[caseKind(c.selection)]}</td>
                    <td>
                      {c.lead_metric} {fmt(c.lead_metric_value, c.lead_metric_value < 1 ? 3 : 1)}{' '}
                      <span className="muted">({fmtOrdinal(c.lead_metric_pool_percentile)})</span>
                    </td>
                    <td className="num">{fmt(c.baseline_forecast, d)}</td>
                    <td className="num">{fmt(c.direct_forecast, d)}</td>
                    <td className="num">{fmt(c.realised, d)}</td>
                    <td className="num">{fmtSigned(c.signed_change_abs_error, d)}</td>
                    <td>
                      <span className="chip-row" style={{ flexWrap: 'nowrap', whiteSpace: 'nowrap' }}>
                        <ResultIcon improved={c.helped} size={13} />
                        {c.helped ? 'Helped' : 'Hurt'}
                      </span>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      ) : (
        <p className="card">No fantasy-category cases match these filters.</p>
      )}
      <ProvenanceLine tier={tier} sources={sourceRefs(dt, ['cases', 'admitted', 'eligibility'])} />
    </>
  );
}

function CaseCard({ c, dt, targetLabel }: { c: DtCase; dt: DirectTargets; targetLabel: string }) {
  const d = caseDigits(dt.cases, c.target);
  const admitted = c.admitted_metrics_in_window
    .split(',')
    .map((m) => m.trim())
    .filter(Boolean);
  const id = `q2c-${c.target}-${c.mlbam_id}-${c.outcome_season}`;
  return (
    <article className="card q2-case" aria-labelledby={id} data-case-target={c.target}>
      <div className="card-head" style={{ marginBottom: 0 }}>
        <h3 id={id}>{c.player}</h3>
        <span className={`badge sm ${c.helped ? 'f-gain' : 'f-harm'}`}>
          <ResultIcon improved={c.helped} size={12} /> {c.helped ? 'Direct forecast closer' : 'Direct forecast further'}
        </span>
      </div>
      <p className="muted small" style={{ margin: 0 }}>
        {targetLabel} · features {c.feature_season} → outcome {c.outcome_season}
      </p>
      <p className="small" style={{ margin: 0 }}>
        <strong>Selection rule:</strong> {c.selection}
      </p>
      <div className="q2-path">
        <div>
          <span className="lbl">Baseline forecast</span>
          <span className="val">{fmt(c.baseline_forecast, d)}</span>
        </div>
        <div>
          <span className="lbl">Direct forecast</span>
          <span className="val">{fmt(c.direct_forecast, d)}</span>
        </div>
        <div>
          <span className="lbl">Realised</span>
          <span className="val">{fmt(c.realised, d)}</span>
        </div>
      </div>
      <p className="small" style={{ margin: 0 }}>
        Absolute error {fmt(c.abs_error_baseline, d)} → {fmt(c.abs_error_direct, d)} {c.unit} ({fmtSigned(c.signed_change_abs_error, d)}):{' '}
        {c.helped ? 'the direct forecast was closer to what happened.' : 'the direct forecast was further from what happened.'}
      </p>
      <dl className="meta">
        <dt>Lead metric</dt>
        <dd>
          {c.lead_metric}: {fmt(c.lead_metric_value, c.lead_metric_value < 1 ? 3 : 1)} ({fmtOrdinal(c.lead_metric_pool_percentile)}{' '}
          percentile of the pool)
        </dd>
        <dt>Admitted that window</dt>
        <dd>
          {admitted.length
            ? admitted.map((m, i) => (
                <span key={m}>
                  {i ? ', ' : ''}
                  <code>{m}</code>
                  {isHistoryDerivative(dt, c.target, m) ? <HdMark /> : null}
                </span>
              ))
            : 'nothing (direct equals the baseline)'}
        </dd>
        <dt>History</dt>
        <dd>{c.history_context}</dd>
        <dt>Mechanism</dt>
        <dd>{c.mechanism}</dd>
        <dt>What it misses</dt>
        <dd>{c.what_it_misses}</dd>
        {c.repeated_player_note ? (
          <>
            <dt>Repeated player</dt>
            <dd>{c.repeated_player_note}</dd>
          </>
        ) : null}
      </dl>
    </article>
  );
}
