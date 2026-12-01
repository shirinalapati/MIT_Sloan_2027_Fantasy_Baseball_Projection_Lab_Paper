/**
 * Explore Metrics: "What are you trying to predict?" → "Which statistic should I test?" → a plain
 * answer, the effect in the target's own units, one chart, and optional detail. Question 1 results
 * (single-metric contrasts, 208 evaluations) and Question 2 results (screening tests inside the
 * direct fantasy models, 201 evaluations) are kept apart: neither ever borrows the other's verdict.
 */
import { useMemo } from 'react';
import { useData } from '../data/load';
import type { DirectTargets, Evaluation, Metric, Q1Pooled, Q1PooledRow, Target } from '../data/schemas';
import { hrefFor, setParams, useRoute } from '../router';
import { Gate, PageHead } from '../components/Page';
import { Combobox, type ComboOption } from '../components/Combobox';
import { Segmented } from '../components/Segmented';
import { Disclosure, Facts, PlainBadge, WindowStrip } from '../components/Simple';
import { ForestPlot } from '../components/charts/ForestPlot';
import { ROUTES } from '../lib/routes';
import { foldsImproved, lookupDirect, primaryComparison, type DirectLookup } from '../lib/direct';
import { evaluationsForMetric, lookupEvaluation } from '../lib/lookup';
import { verdictBasisKind, BASIS_LABELS } from '../lib/labels';
import { fmtPct, fmtShare, fmtUnits, digitsFor } from '../lib/format';
import {
  BASELINE_INPUT_TEXT,
  categoryText,
  fmtPctAbs,
  fmtRange,
  inSentence,
  intervalSide,
  NOT_TESTED_TEXT,
  performanceText,
  q1Headline,
  ROLE_TEXT,
} from '../lib/simple';
import { CATEGORY_DEF, STAT_NAME } from '../lib/guide';
import { errorChange, errorSentence, fmtDiff, fmtNum, notPerPlayer, type ErrorChange } from '../lib/errorUnits';
import { directUntestedStatus, HOW_WE_PREDICT, isBaselineInput, PAIR_STATUS_LABEL } from '../lib/howWePredict';

type Group = 'fantasy' | 'performance';

/** Error before → after in baseball units, the difference, and the percentage as secondary information. */
function UnitEffect({ ch, scope }: { ch: ErrorChange; scope: string }) {
  return (
    <div className="effect effect-units">
      <span className="effect-label">Prediction error before → after · {scope}</span>
      <span className="effect-value">
        {fmtNum(ch.before, ch.digits)} → {fmtNum(ch.after, ch.digits)}
      </span>
      <span className="effect-unit">{ch.unit}</span>
      <span className="effect-diff">
        Difference: <strong>{fmtDiff(ch)}</strong> {ch.unit}
      </span>
      <span className="effect-pct">{fmtPct(ch.pct)} change in error</span>
    </div>
  );
}

const DEFAULT_METRIC: Record<string, string> = {
  hr: 'ev',
  sb: 'sprint_speed',
  era: 'k_pct',
  whip: 'k_pct',
  hitting_woba: 'xwoba_w2',
  pitching_fip: 'k_pct',
  baserunning_rv: 'sprint_speed',
  overall_war: 'ev',
};

const EXAMPLES: Array<{ label: string; group: Group; target: string; metric: string }> = [
  { label: 'Sprint speed → baserunning', group: 'performance', target: 'baserunning_rv', metric: 'sprint_speed' },
  { label: 'Sprint speed → wOBA', group: 'performance', target: 'hitting_woba', metric: 'sprint_speed' },
  { label: 'Sprint speed → stolen bases', group: 'fantasy', target: 'sb', metric: 'sprint_speed' },
  { label: 'Exit velocity → home runs', group: 'fantasy', target: 'hr', metric: 'ev' },
  { label: 'Strikeout rate → ERA', group: 'fantasy', target: 'era', metric: 'k_pct' },
  { label: 'Stuff+ → FIP', group: 'performance', target: 'pitching_fip', metric: 'stuff_plus' },
];

/** Plain names for the original study's past-performance inputs (shown as "most similar input"). */
const Q1_INPUT_TEXT: Record<string, string> = {
  woba_w2: 'two-year wOBA',
  fip_w2: 'two-year FIP',
  br_rv_rate_w2: 'two-year baserunning value',
  def_rv_rate_w2: 'two-year fielding value',
  war_rate_w2: 'two-year WAR rate',
  pa: 'plate appearances',
  ip: 'innings pitched',
  def_inn: 'defensive innings',
  pos_group_c: 'playing catcher',
  pos_group_if: 'playing the infield',
  pos_group_of: 'playing the outfield',
};

/** A note shown with stats whose name means something different elsewhere. */
const METRIC_NOTE: Record<string, string> = {
  stuff_plus: "Stuff+ here is my own in-house pitch-quality score (100 = average), not FanGraphs' Stuff+.",
};

function inputName(id: string, metrics: Map<string, Metric>): string {
  return Q1_INPUT_TEXT[id] ?? BASELINE_INPUT_TEXT[id] ?? STAT_NAME[id]?.toLowerCase() ?? (metrics.get(id) ? inSentence(metrics.get(id)!.description) : 'an input already in the forecast');
}

/** "It is already part of …" → "it is already part of …" (every registered reason starts with It/Its/There). */
function because(sentence: string): string {
  return (sentence.charAt(0).toLowerCase() + sentence.slice(1)).replace(/\.$/, '');
}

function roleShort(verdict: string | undefined): string {
  if (verdict === 'Projection' || verdict === 'Augmented Projection') return 'earned a place';
  if (verdict === 'Context') return 'kept its fixed background role';
  if (verdict === 'Insufficient Evidence') return 'had too little data to test';
  if (!verdict) return 'was not run';
  return 'did not earn a place';
}

function ResearchLink({ metric, target, what }: { metric: string; target: string; what: string }) {
  return (
    <p className="research-link small">
      <strong>For researchers:</strong> {what} are in the <a href={hrefFor(ROUTES.metricDetails, { metric, target })}>full research view for this pair</a>.
    </p>
  );
}

export default function ExploreMetrics() {
  const state = useData('targets', 'metrics', 'evaluations', 'direct_targets', 'q1_pooled');
  const route = useRoute();
  return (
    <>
      <PageHead eyebrow="Explore metrics" title="Does this stat help predict next season?">
        <p className="lede">
          Pick what you want to predict, then a stat. You will see whether adding that stat made forecasts more accurate on later seasons the model
          had not seen, and by how much.
        </p>
      </PageHead>
      <Gate state={state} what="metrics">
        {({ targets, metrics, evaluations, direct_targets: dt, q1_pooled }) => (
          <Explorer route={route} targets={targets} metrics={metrics} evaluations={evaluations} dt={dt} pooled={q1_pooled} />
        )}
      </Gate>
    </>
  );
}

function Explorer({
  route,
  targets,
  metrics,
  evaluations,
  dt,
  pooled,
}: {
  route: ReturnType<typeof useRoute>;
  targets: Target[];
  metrics: Metric[];
  evaluations: Evaluation[];
  dt: DirectTargets;
  pooled: Q1Pooled;
}) {
  const fantasyIds = dt.targets.map((t) => t.id);
  const perfIds = targets.map((t) => t.id);
  const pTarget = route.params.get('target') ?? '';
  const pGroup = route.params.get('group');
  const group: Group =
    pGroup === 'performance' || pGroup === 'fantasy' ? pGroup : perfIds.includes(pTarget) ? 'performance' : 'fantasy';
  const groupIds = group === 'fantasy' ? fantasyIds : perfIds;
  const target = groupIds.includes(pTarget) ? pTarget : groupIds[group === 'fantasy' ? 0 : 2] ?? groupIds[0];
  const metricIndex = useMemo(() => new Map(metrics.map((m) => [m.id, m])), [metrics]);
  const firstEvaluated = (t: string) =>
    group === 'fantasy'
      ? dt.evaluations.find((e) => e.target === t)?.feature
      : evaluations.filter((e) => e.target === t).sort((a, b) => a.delta_pct - b.delta_pct)[0]?.metric;
  const pMetric = route.params.get('metric') ?? '';
  const metricId = metricIndex.has(pMetric) ? pMetric : (DEFAULT_METRIC[target] ?? firstEvaluated(target) ?? metrics[0].id);
  const metric = metricIndex.get(metricId);

  const testedForTarget = useMemo(() => {
    if (group === 'fantasy') return new Set(dt.evaluations.filter((e) => e.target === target).map((e) => e.feature));
    return new Set(evaluations.filter((e) => e.target === target).map((e) => e.metric));
  }, [group, target, dt, evaluations]);

  const options: ComboOption[] = useMemo(() => {
    const opts = metrics.map((m) => ({
      value: m.id,
      label: m.description,
      sub: testedForTarget.has(m.id) ? 'tested for this prediction' : 'not tested for this prediction',
      keywords: `${m.family} ${m.id}`,
    }));
    return opts.sort((a, b) => Number(testedForTarget.has(b.value)) - Number(testedForTarget.has(a.value)) || a.label.localeCompare(b.label));
  }, [metrics, testedForTarget]);

  const admittedNow = group === 'fantasy' ? dt.admitted.filter((a) => a.target === target).sort((a, b) => b.window_T - a.window_T)[0] : undefined;
  const suggestions =
    group === 'fantasy'
      ? (admittedNow?.selected ?? []).slice(0, 6)
      : evaluations
          .filter((e) => e.target === target && e.verdict === 'Projection')
          .sort((a, b) => a.delta_pct - b.delta_pct)
          .slice(0, 6)
          .map((e) => e.metric);

  return (
    <>
      <section className="section explore-controls" aria-label="Choose what to predict and which stat to test">
        <div className="step">
          <h2 className="step-title">
            <span className="step-num">1</span> What are you trying to predict?
          </h2>
          <Segmented<Group>
            legend="Kind of outcome"
            hideLegend
            value={group}
            onChange={(g) => setParams({ group: g, target: g === 'fantasy' ? fantasyIds[0] : perfIds[2] ?? perfIds[0] })}
            options={[
              { value: 'fantasy', label: 'Fantasy categories' },
              { value: 'performance', label: 'Baseball performance' },
            ]}
          />
          <div className="chip-row" role="group" aria-label={group === 'fantasy' ? 'Fantasy category' : 'Performance target'}>
            {groupIds.map((id) => (
              <button
                key={id}
                type="button"
                className={`chip${id === target ? ' selected' : ''}`}
                aria-pressed={id === target}
                onClick={() => setParams({ group, target: id })}
              >
                {group === 'fantasy' ? categoryText(id).title : performanceText(targets.find((t) => t.id === id) ?? { id, label: id, short: id }).short}
              </button>
            ))}
          </div>
          <p className="small muted step-note">
            {group === 'fantasy' ? (
              <>
                Fantasy extension: four of the ten standard 5×5 categories forecast directly (201 tests, counted separately), not every category or
                league format. <a href={hrefFor(ROUTES.fantasyBasics)}>How fantasy baseball works</a>
              </>
            ) : (
              'Original study: six measures of underlying performance (208 tests of 163 metrics). None of these is a fantasy category.'
            )}
          </p>
          <p className="small target-def">
            {group === 'fantasy' ? (
              <>
                <strong>{categoryText(target).title}:</strong> {CATEGORY_DEF[target] ?? categoryText(target).unitLong}.
              </>
            ) : (
              (() => {
                const tt = performanceText(targets.find((t) => t.id === target) ?? { id: target, label: target, short: target });
                return (
                  <>
                    <strong>{tt.name}:</strong> {tt.plain}.
                  </>
                );
              })()
            )}
          </p>
          {HOW_WE_PREDICT[target] ? (
            <div className="how-predict" aria-live="polite">
              <p className="how-predict-title">{HOW_WE_PREDICT[target].title}</p>
              <p className="how-predict-text">{HOW_WE_PREDICT[target].text}</p>
            </div>
          ) : null}
        </div>
        <div className="step">
          <h2 className="step-title">
            <span className="step-num">2</span> Which statistic should I test?
          </h2>
          <Combobox
            label={`Statistic (${metrics.length} in the catalog)`}
            options={options}
            value={metricId}
            onChange={(v) => setParams({ group, target, metric: v })}
            placeholder="Search, e.g. sprint speed"
            hint="Stats I tested for this prediction are listed first. You can also pick one I did not test."
          />
          {suggestions.length ? (
            <div className="chip-row" role="group" aria-label={group === 'fantasy' ? 'Statistics used in the latest forecast' : 'Stats that earned a place'}>
              <span className="chip-row-label">{group === 'fantasy' ? 'Used in the latest forecast:' : 'Earned a place:'}</span>
              {suggestions.map((m) => (
                <button
                  key={m}
                  type="button"
                  className={`chip small${m === metricId ? ' selected' : ''}`}
                  aria-pressed={m === metricId}
                  onClick={() => setParams({ group, target, metric: m })}
                >
                  {metricIndex.get(m)?.description ?? m}
                </button>
              ))}
            </div>
          ) : null}
          <div className="chip-row" role="group" aria-label="Examples">
            <span className="chip-row-label">Examples:</span>
            {EXAMPLES.map((x) => (
              <button
                key={x.label}
                type="button"
                className={`chip small${x.target === target && x.metric === metricId ? ' selected' : ''}`}
                aria-pressed={x.target === target && x.metric === metricId}
                onClick={() => setParams({ group: x.group, target: x.target, metric: x.metric })}
              >
                {x.label}
              </button>
            ))}
          </div>
        </div>
      </section>

      {metric ? (
        group === 'fantasy' ? (
          <FantasyResultCard dt={dt} metric={metric} targetId={target} evaluations={evaluations} targets={targets} pooled={pooled} metricIndex={metricIndex} />
        ) : (
          <PerformanceResultCard
            metricIndex={metricIndex}
            pooled={pooled}
            evaluations={evaluations}
            targets={targets}
            dt={dt}
            metric={metric}
            target={targets.find((t) => t.id === target) as Target}
          />
        )
      ) : (
        <p>Pick a statistic to see its result.</p>
      )}
    </>
  );
}

// ------------------------------------------------------------------ Question 1: single-metric contrast
function pooledFor(pooled: Q1Pooled, metric: string, target: string): Q1PooledRow | undefined {
  return pooled.rows.find((r) => r.metric === metric && r.target === target);
}

function PerformanceResultCard({
  pooled,
  evaluations,
  targets,
  dt,
  metric,
  target,
  metricIndex,
}: {
  pooled: Q1Pooled;
  evaluations: Evaluation[];
  targets: Target[];
  dt: DirectTargets;
  metric: Metric;
  target: Target;
  metricIndex: Map<string, Metric>;
}) {
  const tt = performanceText(target);
  const look = lookupEvaluation(evaluations, metric.id, target.id);
  const others = evaluationsForMetric(evaluations, metric.id, targets.map((t) => t.id));
  if (look.status === 'not-evaluated') {
    const mismatch = !metric.player_types.includes(target.group);
    const inBase = isBaselineInput(target.id, metric.id);
    const q1Status = inBase ? 'baseline' : mismatch ? 'not-applicable' : 'not-evaluated';
    return (
      <article className="card result-card" aria-labelledby="res-h" data-status="not-evaluated" data-pair-status={q1Status}>
        <p className="result-kicker">Original study · {tt.short}</p>
        <h2 id="res-h">
          {metric.description} → {tt.name}
        </h2>
        <p>
          <PlainBadge tone="info">{PAIR_STATUS_LABEL[q1Status]}</PlainBadge>
        </p>
        <p className="answer">
          I did not test this statistic as an addition for this prediction because{' '}
          {inBase
            ? 'it is already one of the inputs the starting model uses.'
            : mismatch
              ? `${inSentence(metric.description)} is a ${metric.player_types.join(' and ')} stat, and ${tt.short} is a ${target.group} target.`
              : `it was not one of the ${target.n_candidates} candidate stats in the original study's ${tt.inline} test.`}
        </p>
        <p>{inBase ? 'It still shapes every forecast, because the starting model includes it.' : 'So there is no result: not a positive one and not a negative one.'}</p>
        <WhereElse metric={metric} others={others} targets={targets} dt={dt} pooled={pooled} metricIndex={metricIndex} />
      </article>
    );
  }
  const row = look.row;
  // The plain layer shows ONE estimand with its OWN interval: the pooled 2019–25 change with its
  // player-cluster bootstrap interval. The published seven-fold average appears only in research details.
  const pr = pooledFor(pooled, metric.id, target.id);
  const side = pr ? intervalSide(pr.pooled_ci_low, pr.pooled_ci_high) : 'includes';
  const h = q1Headline(
    { verdict: row.verdict, delta_pct: pr?.pooled_pct ?? 0, ci_low_pct: pr?.pooled_ci_low ?? -1, ci_high_pct: pr?.pooled_ci_high ?? 1 },
    inSentence(metric.description),
    tt.inline,
  );
  const base = pr?.pooled_base_rmse ?? null;
  const after = base !== null && pr ? base + pr.pooled_delta_rmse : null;
  const dg = digitsFor([base ?? row.baseline_rmse, after ?? row.baseline_rmse, pr?.pooled_delta_rmse ?? row.delta_rmse]);
  // matched pooled pair (same rows, same estimand as the percentage and its interval)
  const ch = pr ? errorChange(target.id, pr.pooled_base_rmse, pr.pooled_delta_rmse) : null;
  const folds = Math.round(row.folds_improved_share * row.n_folds);
  const nestedCount = row.nested_projection_count_2021_2025;
  const basis = verdictBasisKind(row);
  return (
    <article className="card result-card" aria-labelledby="res-h" data-status="evaluated">
      <p className="result-kicker">Original study · one stat added at a time · {tt.short}</p>
      <h2 id="res-h">
        {metric.description} → {tt.name}
      </h2>
      <p className="tested-line">I tested this statistic for this prediction.</p>
      {isBaselineInput(target.id, metric.id) ? (
        <p className="small muted baseline-note">
          <strong>{PAIR_STATUS_LABEL.baseline}.</strong> This is one of the inputs the {tt.inline} forecast starts from; the original study still lists it in
          the results with a fixed role.
        </p>
      ) : null}
      {METRIC_NOTE[metric.id] ? <p className="small muted">{METRIC_NOTE[metric.id]}</p> : null}
      <p className="result-question">Did this statistic help predict {tt.inline}?</p>
      <p className="answer">{h.headline}</p>
      {ch ? <p className="answer-units">{errorSentence(ch, tt.inline)}</p> : null}
      {ch ? (
        <UnitEffect ch={ch} scope="typical prediction error, test seasons 2019–2025 combined" />
      ) : pr && base !== null && after !== null ? (
        <div className="effect">
          <span className="effect-label">Typical prediction error, test seasons 2019–2025 combined</span>
          <span className="effect-value">
            {fmtUnits(base, dg)} → {fmtUnits(after, dg)}
          </span>
          <span className="effect-unit">{target.unit}</span>
          <span className="effect-pct">{fmtPct(pr.pooled_pct)} change in error</span>
        </div>
      ) : (
        <p className="small muted">The matched error values for this test are not available, so no baseball-unit figure is shown.</p>
      )}
      {ch ? <p className="small muted">{notPerPlayer(ch.unit)}</p> : null}
      <p>
        <PlainBadge tone={h.tone === 'gain' ? 'gain' : h.tone === 'harm' ? 'harm' : h.tone === 'context' ? 'context' : 'null'}>
          {row.verdict === 'Projection' ? 'Earned a place in the forecast' : row.verdict === 'Context' ? 'Background variable, not tested as a skill' : 'Did not earn a place'}
        </PlainBadge>
      </p>
      <p className="uncertainty">
        {pr && pr.pooled_ci_low_pct !== null && pr.pooled_ci_high_pct !== null
          ? `Uncertainty range ${fmtRange(pr.pooled_ci_low_pct, pr.pooled_ci_high_pct)}`
          : pr
            ? `Uncertainty range ${fmtUnits(pr.pooled_ci_low, dg)} to ${fmtUnits(pr.pooled_ci_high, dg)} ${target.unit}`
            : 'No pooled interval exported'}
        {side === 'includes' ? ', which includes no change: inconclusive in this test' : side === 'below' ? ', entirely below zero' : ', entirely above zero'}.
        Better in {folds} of {row.n_folds} test seasons.
      </p>
      <ForestPlot
        title="Change in forecast error, by test season"
        subtitle="Each season was forecast by a model trained only on earlier seasons. Left of zero = more accurate with the stat."
        rows={row.fold_deltas_pct.map((f) => ({
          key: String(f.year),
          label: String(f.year),
          labelText: `Test season ${f.year}`,
          est: f.delta_pct,
          lo: null,
          hi: null,
          tone: 'ink',
          valueText: fmtPct(f.delta_pct),
        }))}
        axisLabel="Change in error, % of the past-performance forecast's error"
        betterLabel="more accurate with the stat"
        worseLabel="less accurate"
        unit="%"
        legend="none"
        tableCaption={`Change in error by test season: ${metric.description} for ${tt.short}`}
        headingLevel="h3"
      />
      <Disclosure summary="Why this result?">
        <Facts
          items={[
            ['What was predicted', `${target.label}: ${tt.plain}.`],
            ['What the forecast already knew', target.baseline],
            ['What the result means', ROLE_TEXT[row.verdict] ?? '—'],
            ['How it was decided', BASIS_LABELS[basis]],
            ['Summary of the decision', row.rationale],
            [
              'Overlap with what the model knew',
              row.max_corr_partner
                ? `Most similar input already in the forecast: ${inputName(row.max_corr_partner, metricIndex)} (correlation ${row.max_corr_with_baseline?.toFixed(2) ?? '—'}).`
                : 'No close overlap recorded.',
            ],
          ]}
        />
      </Disclosure>
      <Disclosure summary="How reliable was it?">
        <Facts
          items={[
            ['Test seasons improved', `${folds} of ${row.n_folds} (outcomes 2019–2025)`],
            [
              'Re-selected each year (2021–2025)',
              `Passed the rules in ${nestedCount} of 5 years when only earlier seasons were used to decide.`,
            ],
            ['2026 (exploratory)', `In the 2026 check it ${roleShort(row.nested_verdicts['2026'])}. 2026 had already been played; no p-value is reported.`],
            [
              'Year-to-year stability of the stat',
              row.reliability_r === null
                ? 'Not available'
                : `Season-to-season correlation ${row.reliability_r.toFixed(2)} (a stable stat can still add nothing to a forecast)`,
            ],
            ['Coverage', `${fmtShare(row.coverage)} of the modelling sample had this stat`],
          ]}
        />
      </Disclosure>
      <Disclosure summary="Same stat, other targets">
        <WhereElse metric={metric} others={others} targets={targets} dt={dt} pooled={pooled} current={target.id} metricIndex={metricIndex} />
      </Disclosure>
      <ResearchLink
        metric={metric.id}
        target={target.id}
        what="the pooled change with its exact interval, p-values and multiple-testing adjustments, the published seven-fold average, reason codes and data sources"
      />
    </article>
  );
}

function WhereElse({
  metric,
  others,
  targets,
  dt,
  pooled,
  current,
}: {
  metric: Metric;
  others: Evaluation[];
  targets: Target[];
  dt: DirectTargets;
  pooled: Q1Pooled;
  current?: string;
  metricIndex?: Map<string, Metric>;
}) {
  const q2 = dt.targets.map((t) => ({ t, look: lookupDirect(dt, metric.id, t.id, metric) }));
  return (
    <div className="where-else">
      <h3 className="small-heading">Original study (performance targets)</h3>
      <ul className="tight-list">
        {targets.map((t) => {
          const e = others.find((o) => o.target === t.id);
          const p = pooledFor(pooled, metric.id, t.id);
          return (
            <li key={t.id}>
              <a href={hrefFor(ROUTES.explore, { group: 'performance', target: t.id, metric: metric.id })} aria-current={t.id === current ? 'true' : undefined}>
                {performanceText(t).short}
              </a>
              : {e ? `${e.verdict === 'Projection' ? 'earned a place' : e.verdict === 'Context' ? 'background variable' : 'did not earn a place'}${p ? ` (${fmtPct(p.pooled_pct)} error)` : ''}` : 'not tested'}
            </li>
          );
        })}
      </ul>
      <h3 className="small-heading">Fantasy extension (separate tests)</h3>
      <ul className="tight-list">
        {q2.map(({ t, look }) => (
          <li key={t.id}>
            <a href={hrefFor(ROUTES.explore, { group: 'fantasy', target: t.id, metric: metric.id })} aria-current={t.id === current ? 'true' : undefined}>
              {categoryText(t.id).title}
            </a>
            : {look.status === 'evaluated' ? (look.final.selected ? 'used in the latest forecast' : 'tested, not used in the latest forecast') : 'not tested'}
          </li>
        ))}
      </ul>
    </div>
  );
}

// ------------------------------------------------------------------ Question 2: screening inside the direct model
function FantasyResultCard({
  dt,
  metric,
  targetId,
  evaluations,
  targets,
  pooled,
  metricIndex,
}: {
  dt: DirectTargets;
  metric: Metric;
  targetId: string;
  evaluations: Evaluation[];
  targets: Target[];
  pooled: Q1Pooled;
  metricIndex: Map<string, Metric>;
}) {
  const c = categoryText(targetId);
  const look: DirectLookup = lookupDirect(dt, metric.id, targetId, metric);
  const others = evaluationsForMetric(evaluations, metric.id, targets.map((t) => t.id));
  const model = primaryComparison(dt, targetId, 'C vs A');
  if (look.status === 'not-evaluated') {
    const st = directUntestedStatus(dt, targetId, metric.id, look.kind);
    return (
      <article className="card result-card" aria-labelledby="res-h" data-status="not-evaluated" data-pair-status={st.status}>
        <p className="result-kicker">Fantasy extension · {c.short}</p>
        <h2 id="res-h">
          {metric.description} → {c.title}
        </h2>
        <p>
          <PlainBadge tone="info">{PAIR_STATUS_LABEL[st.status]}</PlainBadge>
        </p>
        <p className="answer">
          I did not test this statistic as an addition for this prediction because{' '}
          {st.reason
            ? `${st.reason}.`
            : look.kind === 'other-group'
            ? `${inSentence(metric.description)} is a ${metric.player_types.join(' and ')} stat, and ${c.name} is a ${dt.targets.find((x) => x.id === targetId)?.group ?? ''} category.`
            : look.eligibility && NOT_TESTED_TEXT[look.eligibility.status]
              ? `${because(NOT_TESTED_TEXT[look.eligibility.status])}.`
              : 'it was not on the list of candidate stats for this category.'}
        </p>
        <p>
          {st.status === 'baseline'
            ? `It still shapes every ${c.adj} forecast, because the starting model includes it.`
            : `So there is no result for ${c.name}: not a positive one and not a negative one.`}
        </p>
        <WhereElse metric={metric} others={others} targets={targets} dt={dt} pooled={pooled} current={targetId} metricIndex={metricIndex} />
        <ResearchLink metric={metric.id} target={targetId} what="the registered reason this pair was not tested and the full candidate list" />
      </article>
    );
  }
  const windows = look.windows;
  const final = look.final;
  const admittedCount = windows.filter((w) => w.selected).length;
  const hd = windows.some((w) => w.history_derivative) || !!look.eligibility?.history_derivative;
  const f = foldsImproved(final);
  // matched pair from the same window and folds as the percentage (never the whole selected set's gain)
  const chFinal = errorChange(targetId, final.baseline_rmse, final.oos_rmse_delta);
  const mName = inSentence(metric.description);
  const verdictText = final.selected
    ? `Yes: in the latest yearly test, ${mName} passed my prediction tests for ${c.name} and was used in the forecast.`
    : `No: in the latest yearly test, ${mName} did not pass my prediction tests for ${c.name}.`;
  return (
    <article className="card result-card" aria-labelledby="res-h" data-status="evaluated">
      <p className="result-kicker">Fantasy extension · prediction test inside the direct forecast · {c.short}</p>
      <h2 id="res-h">
        {metric.description} → {c.title}
      </h2>
      <p className="tested-line">I tested this statistic for this prediction.</p>
      {METRIC_NOTE[metric.id] ? <p className="small muted">{METRIC_NOTE[metric.id]}</p> : null}
      <p className="result-question">Did this statistic help predict {c.name}?</p>
      <p className="answer">{verdictText}</p>
      {chFinal ? <p className="answer-units">{errorSentence(chFinal, c.adj)}</p> : null}
      {chFinal ? (
        <UnitEffect
          ch={chFinal}
          scope={`this statistic alone, yearly test for the ${final.window_T} forecast (average over the earlier seasons used to decide it${
            final.window_T === 2026 ? '; 2026 is exploratory' : ''
          })`}
        />
      ) : null}
      {chFinal ? (
        <p className="small muted">
          {notPerPlayer(chFinal.unit)} {f ? `Better in ${f.k} of ${f.n} of those earlier seasons.` : ''}
        </p>
      ) : null}
      <p>
        <PlainBadge tone={final.selected ? 'gain' : 'null'}>{final.selected ? 'Kept in the forecast' : 'Not kept'}</PlainBadge>{' '}
        <span className="muted small">
          Kept in {admittedCount} of {windows.length} yearly tests ({windows[0]?.window_T}–{windows[windows.length - 1]?.window_T}).
        </span>
      </p>
      {!chFinal && final.delta_pct_of_baseline !== null ? (
        <div className="effect">
          <span className="effect-label">Prediction test: this statistic alone</span>
          <span className="effect-value">{fmtPct(final.delta_pct_of_baseline)}</span>
          <span className="effect-unit">change in error</span>
          <span className="effect-pct">{f ? `better in ${f.k} of ${f.n} earlier test seasons` : 'no folds recorded'}</span>
        </div>
      ) : null}
      <WindowStrip
        label="Result of each yearly test (each decided with earlier seasons only)"
        cells={windows.map((w) => ({
          year: w.window_T,
          admitted: w.selected,
          change: w.delta_pct_of_baseline === null ? 'no test' : `${fmtPct(w.delta_pct_of_baseline)} error`,
          exploratory: w.window_T === 2026,
        }))}
      />
      {windows.some((w) => w.window_T === 2026) ? <p className="small muted">* 2026: exploratory; that season had already been played.</p> : null}
      {hd ? (
        <p className="note-line">
          † This stat mostly repeats the player&apos;s own {c.adj} record{targetId === 'hr' ? ' (ISO, wOBA and OPS all contain home runs)' : ''}. It was
          tested, but it is reported separately and not counted as a new discovery.
        </p>
      ) : null}
      <div className="callout note">
        <p style={{ margin: 0 }}>
          <strong>Selected statistics work as a team.</strong> The direct {c.adj} forecast uses every selected statistic together
          {model ? `; as a set they cut the typical miss by ${fmtPctAbs(model.delta_pct)} in 2021–2025` : ''}. That gain cannot be credited to {mName}{' '}
          alone. <a href={hrefFor(ROUTES.results, { category: targetId })}>See the {c.name} result</a>
        </p>
      </div>
      <Disclosure summary="Year by year">
        <div className="table-scroll" role="region" aria-label="Prediction-test result by year" tabIndex={0}>
          <table>
            <caption className="sr-only">
              Prediction-test result for {metric.description} and {c.short} in each yearly test
            </caption>
            <thead>
              <tr>
                <th scope="col">Season forecast</th>
                <th scope="col">Kept?</th>
                <th scope="col" className="num">
                  Change in error
                </th>
                <th scope="col" className="num">
                  In {c.name}
                </th>
                <th scope="col" className="num">
                  Earlier seasons better
                </th>
                <th scope="col">Why</th>
              </tr>
            </thead>
            <tbody>
              {windows.map((w) => {
                const fw = foldsImproved(w);
                return (
                  <tr key={w.window_T}>
                    <th scope="row">
                      {w.window_T}
                      {w.window_T === 2026 ? ' (exploratory)' : ''}
                    </th>
                    <td>{w.selected ? 'Yes' : 'No'}</td>
                    <td className="num">{w.delta_pct_of_baseline === null ? '—' : fmtPct(w.delta_pct_of_baseline)}</td>
                    <td className="num">
                      {(() => {
                        const cw = errorChange(targetId, w.baseline_rmse, w.oos_rmse_delta);
                        return cw ? `${fmtNum(cw.before, cw.digits)} → ${fmtNum(cw.after, cw.digits)} (${fmtDiff(cw)})` : '—';
                      })()}
                    </td>
                    <td className="num">{fw ? `${fw.k} of ${fw.n}` : '—'}</td>
                    <td>{windowWhy(w)}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
        <p className="small muted">
          Each yearly test decides using only seasons before the year it forecasts. Negative change = more accurate with the stat.
        </p>
      </Disclosure>
      <Disclosure summary="Same stat, other targets">
        <WhereElse metric={metric} others={others} targets={targets} dt={dt} pooled={pooled} current={targetId} metricIndex={metricIndex} />
      </Disclosure>
      <ResearchLink
        metric={metric.id}
        target={targetId}
        what="the study's exact labels and rationale, coverage, stability, the most similar input, eligibility status and data sources"
      />
    </article>
  );
}

/** Plain reason for one yearly test result (the exact label and rationale stay in the research view). */
function windowWhy(w: { selected: boolean; verdict: string; rationale?: string | null }): string {
  if (w.selected) return 'Passed every rule';
  if (w.verdict === 'Insufficient Evidence') return 'Too little data';
  if (w.rationale?.startsWith('Family representative')) return 'A closely related stat was kept instead';
  if (w.verdict === 'Exclude') return 'Not supported as an addition';
  return 'No reliable gain beyond past performance';
}
