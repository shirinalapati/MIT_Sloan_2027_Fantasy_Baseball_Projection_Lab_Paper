import { useMemo } from 'react';
import { useData } from '../data/load';
import type { DirectTargets, DtComparison, DtTarget, Metric, Target } from '../data/schemas';
import { DIRECT_PRIMARY_COMPARISONS, type DirectPrimaryComparison } from '../data/constants';
import { hrefFor, setParams, useRoute } from '../router';
import { Callout, Gate, PageHead } from '../components/Page';
import { Segmented } from '../components/Segmented';
import { ResultMeta } from '../components/ResultMeta';
import { FlaskIcon, InfoIcon } from '../components/Icons';
import { ForestPlot, type ForestRow } from '../components/charts/ForestPlot';
import { DataTable } from '../components/charts/ChartFigure';
import { DirectVerdictBadge, ExploratoryTag, HdLegend, HdMark, IntervalBadge, ProvenanceLine } from '../components/Direct';
import {
  PRIMARY_QUESTIONS,
  admittedFor,
  admittedUnion,
  attritionRange,
  bridgeTargetId,
  comparisonsByFamily,
  countPhrase,
  directComparisonTitle,
  directModelShort,
  directShort,
  directTitle,
  directVerdictInfo,
  eligibilityFor,
  findDirectComparison,
  intervalReading,
  isHistoryDerivative,
  listPhrase,
  perSeasonFor,
  primaryComparison,
  resolveDirectTier,
  retro2026,
  sourceRefs,
  summarizeDirect,
  unitsFor,
  zeroShareRange,
  type DirectSlot,
  type DirectSummary,
  type ResolvedTier,
} from '../lib/direct';
import { metricIndex } from '../lib/lookup';
import { metricLabel } from '../lib/labels';
import { digitsFor, fmt, fmtCI, fmtInt, fmtP, fmtPct, fmtShare, fmtSigned, fmtUnits } from '../lib/format';
import { ResearchBanner } from '../components/Page';
import { nearThresholdNote } from '../lib/simple';
import { ROUTES } from '../lib/routes';

const DEFAULT_SEASON_CMP: DirectPrimaryComparison = 'C vs A';

interface Tiers {
  evaluation: ResolvedTier;
  y2026: ResolvedTier;
  posthoc: ResolvedTier;
  illustrative: ResolvedTier;
}

/** "2021-2025" → "2021–2025". */
function yearsText(s: string): string {
  return s.replace(/(\d{4})-(\d{4})/g, '$1–$2');
}

/** "7.885 → 7.737" with a shared number of decimals. */
function arrow(from: number, to: number): string {
  const d = digitsFor([from, to]);
  return `${fmtUnits(from, d)} → ${fmtUnits(to, d)}`;
}

/** "5" when both ends agree, otherwise "2–4". */
function rangeText(a: number, b: number): string {
  return a === b ? String(a) : `${a}–${b}`;
}

function cap(s: string): string {
  return s.charAt(0).toUpperCase() + s.slice(1);
}

function shaMap(dt: DirectTargets): Record<string, string> {
  return Object.fromEntries(dt.meta.source_files.map((s) => [s.path, s.sha256]));
}

function sourcePaths(dt: DirectTargets, keys: string[]): string[] {
  return sourceRefs(dt, keys).map((s) => s.path);
}

export default function TargetsPage() {
  const state = useData('targets', 'metrics', 'direct_targets');
  return (
    <>
      <PageHead eyebrow="Research view · Question 2 · registered before fitting · retrospective evidence" title="Fantasy results: full research details">
        <p className="lede">
          Which public metrics help forecast what fantasy leagues actually score? Question 2 applies the same admission procedure as
          Question 1 directly to fantasy categories, and compares the result on identical players with a category-history baseline and with
          a two-stage bridge through the original performance forecasts.
        </p>
      </PageHead>
      <ResearchBanner plain={ROUTES.results} plainLabel="Fantasy Results" />
      <Gate state={state} what="direct fantasy-target results">
        {(d) => <TargetsBody {...d} />}
      </Gate>
    </>
  );
}

function TargetsBody({ targets, metrics, direct_targets: dt }: { targets: Target[]; metrics: Metric[]; direct_targets: DirectTargets }) {
  const route = useRoute();
  const mIdx = useMemo(() => metricIndex(metrics), [metrics]);
  const summary = useMemo(() => summarizeDirect(dt), [dt]);
  const slots = summary.slots;
  const tParam = route.params.get('target');
  const slot = slots.find((s) => s.id === tParam) ?? slots.find((s) => s.target) ?? slots[0];
  const cParam = route.params.get('cmp') ?? '';
  const seasonCmp = (DIRECT_PRIMARY_COMPARISONS as readonly string[]).includes(cParam)
    ? (cParam as DirectPrimaryComparison)
    : DEFAULT_SEASON_CMP;
  const tiers: Tiers = {
    evaluation: resolveDirectTier(dt.meta.tiers, 'evaluation', dt.comparisons[0]?.tier),
    y2026: resolveDirectTier(dt.meta.tiers, '2026', dt.retrospective_2026[0]?.tier),
    posthoc: resolveDirectTier(dt.meta.tiers, 'posthoc', dt.posthoc[0]?.status),
    illustrative: resolveDirectTier(dt.meta.tiers, 'illustrative', dt.decision.per_season[0]?.tier),
  };
  const open = (id: string) => {
    setParams({ target: id });
    document.getElementById('tq-detail')?.scrollIntoView?.({ block: 'start' });
  };

  return (
    <>
      <ShortAnswer dt={dt} summary={summary} tiers={tiers} />

      <section className="section" aria-labelledby="tq-glance">
        <h2 id="tq-glance">Categories at a glance</h2>
        <p className="section-intro">
          Direct admission versus the category-history baseline, pooled over the nested seasons, in each category&apos;s own units. Open a
          category for the full evidence.
        </p>
        <div className="tq-overview-grid">
          {slots.map((s) => (
            <OverviewCard key={s.id} dt={dt} slot={s} selected={s.id === slot.id} onOpen={() => open(s.id)} />
          ))}
        </div>
      </section>

      <section className="section" id="tq-detail" aria-labelledby="tq-card-title">
        <div className="card tq-picker" role="search" aria-label="Choose a fantasy category">
          <Segmented
            legend="Fantasy category (next season)"
            value={slot.id}
            onChange={(v) => setParams({ target: v })}
            options={slots.map((s) => ({ value: s.id, label: s.short, title: s.label }))}
          />
        </div>
        {slot.target ? (
          <TargetCard dt={dt} target={slot.target} q1Targets={targets} mIdx={mIdx} seasonCmp={seasonCmp} tiers={tiers} />
        ) : (
          <NotEvaluatedYet slot={slot} />
        )}
      </section>

      <DecisionSection dt={dt} tier={tiers.illustrative} />
      <FindingsSection dt={dt} summary={summary} tiers={tiers} />
      <CohortSection dt={dt} tier={tiers.evaluation} q1Targets={targets} />
    </>
  );
}

// ------------------------------------------------------------------------- the short answer
function ShortAnswer({ dt, summary, tiers }: { dt: DirectTargets; summary: DirectSummary; tiers: Tiers }) {
  const s = summary;
  const n = dt.targets.length;
  const pr = (id: string, cmp: string) => primaryComparison(dt, id, cmp);
  const names = (ts: DtTarget[]) => listPhrase(ts.map(directShort));

  const better = [...s.cVsA.better].sort((a, b) => (pr(a.id, 'C vs A')?.delta_pct ?? 0) - (pr(b.id, 'C vs A')?.delta_pct ?? 0));
  const gains = better.map((t) => `${directShort(t)} ${fmtPct(pr(t.id, 'C vs A')?.delta_pct)}`);
  const smallest = better[better.length - 1];
  const smallRow = smallest ? pr(smallest.id, 'C vs A') : undefined;
  const others: string[] = [];
  if (s.cVsA.tie.length) others.push(`It tied the baseline for ${names(s.cVsA.tie)}.`);
  if (s.cVsA.worse.length) others.push(`It was worse than the baseline for ${names(s.cVsA.worse)}.`);
  const s1 = better.length
    ? `Adding metrics admitted directly for each category beat its category-history baseline for ${countPhrase(better.length, n)} (forecast error, RMSE: ${listPhrase(gains)})${
        smallRow && smallest
          ? `; the smallest gain, for ${directShort(smallest)}, is only ${fmtUnits(Math.abs(smallRow.delta_rmse), digitsFor([smallRow.delta_rmse]))} ${smallest.unit} of RMSE`
          : ''
      }. ${others.join(' ')}`.trim()
    : `Adding directly admitted metrics did not beat the category-history baseline for any category. ${others.join(' ')}`.trim();

  const cvb: string[] = [];
  if (s.cVsB.tie.length) cvb.push(`a statistical tie for ${names(s.cVsB.tie)}`);
  if (s.cVsB.better.length) cvb.push(`better${s.cVsB.tie.length ? ' only' : ''} for ${names(s.cVsB.better)}`);
  if (s.cVsB.worse.length) cvb.push(`worse for ${names(s.cVsB.worse)}`);
  const s2 = cvb.length
    ? `Compared with the bridge (the original performance forecast fed into the category model), going direct was ${listPhrase(cvb)}.`
    : '';

  const hyb = s.hybridVsC;
  const hybDelta = (t: DtTarget) => findDirectComparison(dt, t.id, 'D vs C')?.delta_pct;
  const hybParts: string[] = [];
  if (hyb.better.length)
    hybParts.push(`better than direct alone only for ${listPhrase(hyb.better.map((t) => `${directShort(t)} (${fmtPct(hybDelta(t))})`))}`);
  if (hyb.worse.length) hybParts.push(`worse for ${listPhrase(hyb.worse.map((t) => `${directShort(t)} (${fmtPct(hybDelta(t))})`))}`);
  if (hyb.tie.length) hybParts.push(`no different for ${names(hyb.tie)}`);
  const enet = s.enetVsC.better.length
    ? `A tuned elastic net on all candidates beat direct selection for ${names(s.enetVsC.better)}`
    : 'No tuned elastic net on all candidates beat direct selection';
  const s3 = `${enet}${hybParts.length ? `, and the hybrid (bridge + direct) was ${listPhrase(hybParts)}` : ''}.`;

  const zeroCount = s.r2026.filter((r) => r.ci_low_pct <= 0 && r.ci_high_pct >= 0).length;
  const s4 = !s.r2026.length
    ? ''
    : s.all2026IncludeZero
      ? `The retrospective 2026 season did not confirm these gains: all ${s.r2026.length} of its primary intervals include zero (2026 carries no p-values).`
      : `In the retrospective 2026 season, ${zeroCount} of ${s.r2026.length} primary intervals include zero (2026 carries no p-values).`;

  const rows: ForestRow[] = DIRECT_PRIMARY_COMPARISONS.flatMap((cmp) =>
    s.slots.map((slot) => {
      const row = slot.target ? pr(slot.id, cmp) : undefined;
      const group = `${directComparisonTitle(cmp)} (${cmp})`;
      if (!row) {
        return {
          key: `${cmp}-${slot.id}`,
          group,
          label: slot.label,
          labelText: `${group}, ${slot.label}: not evaluated yet`,
          est: null,
          lo: null,
          hi: null,
          valueText: 'Not evaluated yet',
          missingText: 'not evaluated yet',
        } satisfies ForestRow;
      }
      const v = directVerdictInfo(row.verdict);
      return {
        key: `${cmp}-${slot.id}`,
        group,
        label: slot.label,
        labelText: `${group}, ${slot.label}`,
        sub: `${v.label} · ${row.seasons_improved} of ${row.n_seasons} seasons`,
        est: row.delta_pct,
        lo: row.ci_low_pct,
        hi: row.ci_high_pct,
        valueText: fmtPct(row.delta_pct),
        valueSub: fmtCI(row.ci_low_pct, row.ci_high_pct),
        tableExtra: {
          rmse: `${arrow(row.rmse_b, row.rmse_a)} ${row.unit}`,
          p: fmtP(row.p_adj),
          seasons: `${row.seasons_improved} of ${row.n_seasons}`,
          verdict: v.label,
        },
      } satisfies ForestRow;
    }),
  );
  const first = dt.comparisons.find((c) => c.family === 'primary');

  return (
    <section className="section" style={{ marginTop: 8 }} aria-labelledby="tq-answer">
      <h2 id="tq-answer">The short answer</h2>
      <div className="prose tq-answer">
        <p className="tq-answer-lead">{s1}</p>
        {s2 ? <p>{s2}</p> : null}
        <p>{s3}</p>
        {s4 ? <p>{s4}</p> : null}
      </div>
      <Callout kind="caution" title="What this is, and what it is not">
        <ul className="tight-list">
          <li>
            Retrospective evidence. The protocol was registered at commit <code>{dt.meta.protocol.registered_commit}</code> before any
            direct-target model was fit, but the seasons it scores, {yearsText(dt.meta.primary_years)}, had already been analysed for
            Question 1.
          </li>
          <li>{yearsText(dt.meta.exploratory_years)}: shown separately, with intervals only and no p-values.</li>
          <li>No 2027 forecasts are published. Accuracy is player-level; whether it wins leagues is a different question.</li>
        </ul>
      </Callout>
      <div className="card">
        <ForestPlot
          title="Primary comparisons, every category"
          subtitle={`ΔRMSE % of the second-named model, pooled ${first ? yearsText(first.years) : ''}; 95% player-cluster bootstrap interval. Negative = the first-named model was more accurate. Holm-adjusted across these ${rows.length} comparisons.`}
          rows={rows}
          axisLabel="ΔRMSE, % of the second-named model's RMSE"
          betterLabel="first-named model more accurate"
          worseLabel="less accurate"
          unit="%"
          extraColumns={[
            { key: 'rmse', label: 'RMSE, second → first (native units)' },
            { key: 'p', label: 'Holm-adjusted p', num: true },
            { key: 'seasons', label: 'Seasons improved', num: true },
            { key: 'verdict', label: 'Verdict (registered rule)' },
          ]}
          tableCaption="Primary comparisons for every category: estimate, interval, native-unit RMSE, Holm-adjusted p and verdict"
        />
        <ProvenanceLine tier={tiers.evaluation} sources={sourceRefs(dt, ['comparisons'])} />
      </div>
    </section>
  );
}

// ------------------------------------------------------------------------- overview cards
function OverviewCard({ dt, slot, selected, onOpen }: { dt: DirectTargets; slot: DirectSlot; selected: boolean; onOpen: () => void }) {
  const t = slot.target;
  if (!t) {
    return (
      <article className="card tq-overview" aria-labelledby={`tq-ov-${slot.id}`}>
        <h3 id={`tq-ov-${slot.id}`}>{slot.label}</h3>
        <p className="badge v-not-evaluated">Not evaluated yet</p>
        <p className="muted small">This category is not in direct_targets.json, so the lab shows no result for it.</p>
      </article>
    );
  }
  const cva = primaryComparison(dt, t.id, 'C vs A');
  const cvb = primaryComparison(dt, t.id, 'C vs B');
  const r26 = retro2026(dt, t.id, 'C vs A');
  return (
    <article className={`card tq-overview${selected ? ' selected' : ''}`} aria-labelledby={`tq-ov-${t.id}`} data-target={t.id}>
      <h3 id={`tq-ov-${t.id}`}>{directTitle(t)}</h3>
      <p className="muted small tq-overview-def">
        Next-season {t.definition} · {t.group} pool
      </p>
      {cva ? (
        <>
          <p className="tq-overview-big">
            <span className="tq-overview-num">{fmtPct(cva.delta_pct)}</span>
            <span className="muted small"> direct vs baseline, 95% CI {fmtCI(cva.ci_low_pct, cva.ci_high_pct)}</span>
          </p>
          <DirectVerdictBadge verdict={cva.verdict} size="sm" />
          <dl className="tq-mini">
            <dt>RMSE, baseline → direct</dt>
            <dd>
              {arrow(cva.rmse_b, cva.rmse_a)} {t.unit}
            </dd>
            <dt>Direct vs bridge</dt>
            <dd>{cvb ? `${fmtPct(cvb.delta_pct)} · ${directVerdictInfo(cvb.verdict).label}` : 'not evaluated yet'}</dd>
            <dt>2026 (exploratory)</dt>
            <dd>
              {r26
                ? `${fmtPct(r26.delta_pct)} ${fmtCI(r26.ci_low_pct, r26.ci_high_pct)} · ${intervalReading(r26.ci_low_pct, r26.ci_high_pct).short}`
                : 'no 2026 row'}
            </dd>
          </dl>
        </>
      ) : (
        <p className="muted">Primary comparison not evaluated yet.</p>
      )}
      <button type="button" className="btn small" aria-pressed={selected} onClick={onOpen}>
        {selected ? `${directShort(t)} details shown below` : `Open ${directShort(t)} details`}
      </button>
    </article>
  );
}

function NotEvaluatedYet({ slot }: { slot: DirectSlot }) {
  return (
    <article className="card" aria-labelledby="tq-card-title">
      <div className="card-head">
        <h2 id="tq-card-title" className="card-title">
          {slot.label}
        </h2>
        <span className="badge v-not-evaluated">Not evaluated yet</span>
      </div>
      <p>
        The registered protocol lists this category, but direct_targets.json has no results for it. The protocol keeps a category that could
        not be built in the tables as &ldquo;not evaluated&rdquo;; the lab does not fill one in.
      </p>
    </article>
  );
}

// ------------------------------------------------------------------------- one category in detail
function TargetCard({
  dt,
  target: t,
  q1Targets,
  mIdx,
  seasonCmp,
  tiers,
}: {
  dt: DirectTargets;
  target: DtTarget;
  q1Targets: Target[];
  mIdx: Map<string, Metric>;
  seasonCmp: DirectPrimaryComparison;
  tiers: Tiers;
}) {
  const short = directShort(t);
  const cva = primaryComparison(dt, t.id, 'C vs A');
  const cvb = primaryComparison(dt, t.id, 'C vs B');
  const bva = primaryComparison(dt, t.id, 'B vs A');
  const windows = admittedFor(dt, t.id);
  const latest = windows[windows.length - 1];
  const firstEvaluated = dt.eligibility.find((r) => r.target === t.id && r.status === 'evaluated')?.metric;
  const leadMetric = latest?.selected[0] ?? firstEvaluated;
  const bridgeId = bridgeTargetId(t);
  const bridgeTarget = q1Targets.find((x) => x.id === bridgeId);
  const zeros = t.group === 'hitter' ? zeroShareRange(dt, t) : null;
  const attr = t.group === 'pitcher' ? attritionRange(dt) : null;

  const sentence = cva
    ? `Across ${yearsText(cva.years)}, direct admission changed ${short} forecast error by ${fmtPct(cva.delta_pct)} (95% CI ${fmtCI(cva.ci_low_pct, cva.ci_high_pct)}) versus the category-history baseline: RMSE ${arrow(cva.rmse_b, cva.rmse_a)} ${t.unit}, better in ${cva.seasons_improved} of ${cva.n_seasons} seasons. ${
        cvb
          ? `Against the ${t.bridge_label} bridge it was ${fmtPct(cvb.delta_pct)} ${fmtCI(cvb.ci_low_pct, cvb.ci_high_pct)} (${directVerdictInfo(cvb.verdict).label.toLowerCase()}).`
          : ''
      }`
    : 'The primary comparison for this category is not evaluated yet.';

  return (
    <article className="card tq-card" aria-labelledby="tq-card-title">
      <div className="card-head">
        <h2 id="tq-card-title" className="card-title">
          {directTitle(t)}: direct-target evidence
        </h2>
        {cva ? <DirectVerdictBadge verdict={cva.verdict} /> : <span className="badge v-not-evaluated">Not evaluated yet</span>}
      </div>
      <p className="tq-lead">{sentence}</p>

      <div className="grid-2 tq-facts">
        <section aria-labelledby="tq-what">
          <h3 id="tq-what">What is forecast</h3>
          <dl className="meta">
            <dt>Definition</dt>
            <dd>Next-season {t.definition}</dd>
            <dt>Unit</dt>
            <dd>{t.unit}</dd>
            <dt>Cohort</dt>
            <dd>{cap(t.cohort)}</dd>
            <dt>Missing / zero policy</dt>
            <dd>{cap(t.missing_policy)}</dd>
            {zeros ? (
              <>
                <dt>Genuine zeros</dt>
                <dd>
                  {fmtShare(zeros.min, 1)}–{fmtShare(zeros.max, 1)} of the pool recorded zero {short} in an outcome season ({zeros.first}–
                  {zeros.last}), including players who never returned; they stay in the accuracy cohort.
                </dd>
              </>
            ) : null}
            {attr ? (
              <>
                <dt>Conditional cohort</dt>
                <dd>
                  Accuracy is scored only for pitchers with at least 20 IP the next season: {fmtShare(attr.min, 1)}–{fmtShare(attr.max, 1)}{' '}
                  of the pool fell short each season ({attr.first}–{attr.last}). See &ldquo;Cohorts and attrition&rdquo; below.
                </dd>
              </>
            ) : null}
            <dt>Error weights</dt>
            <dd>{cap(t.weights)}</dd>
            <dt>Candidates evaluated</dt>
            <dd>{t.n_candidates_evaluated} metrics (counted separately from the original study&apos;s evaluations)</dd>
          </dl>
        </section>
        <section aria-labelledby="tq-baseline">
          <h3 id="tq-baseline">Baseline inputs</h3>
          <p className="muted small">
            <strong>Baseline / history inputs, not discoveries.</strong> Model A uses only the category&apos;s own history, opportunity,
            age, role and environment. These inputs are never candidates for admission.
          </p>
          <ul className="chip-list" aria-label={`Category-history baseline inputs for ${short}`}>
            {t.baseline_features.map((f) => (
              <li key={f}>
                <code>{f}</code>
              </li>
            ))}
          </ul>
          <p className="muted small" style={{ marginTop: 10 }}>
            Simple two-year baseline (A2, a sensitivity check):{' '}
            {t.simple_baseline_features.map((f, i) => (
              <span key={f}>
                {i ? ', ' : ''}
                <code>{f}</code>
              </span>
            ))}
            .
          </p>
          <p className="muted small">
            <strong>Why this category:</strong> {t.why_chosen}
          </p>
          <p className="muted small">
            <strong>What the model misses:</strong> {t.what_it_misses}
          </p>
        </section>
      </div>

      <PrimarySection dt={dt} target={t} tier={tiers.evaluation} />
      <SeasonSection dt={dt} target={t} cmp={seasonCmp} tiers={tiers} />
      <Section2026 dt={dt} target={t} tier={tiers.y2026} />
      <DirectVsIndirect
        dt={dt}
        target={t}
        cva={cva}
        bva={bva}
        cvb={cvb}
        bridgeTarget={bridgeTarget}
        leadMetric={leadMetric}
        tier={tiers.evaluation}
      />
      <AdmittedSection dt={dt} target={t} mIdx={mIdx} tier={tiers.evaluation} />
      <OtherComparisons dt={dt} target={t} tiers={tiers} />

      <section className="tq-sub" aria-labelledby="tq-links">
        <h3 id="tq-links">Go deeper</h3>
        <ul className="tq-links">
          <li>
            <a href={hrefFor(ROUTES.cases, { q2t: t.id })}>Declared player cases for {short}</a> (Player Casebook)
          </li>
          {leadMetric ? (
            <li>
              <a href={hrefFor(ROUTES.metricDetails, { metric: leadMetric, target: t.id })}>
                {short} evaluations in the Metric Explorer, starting with {metricLabel(leadMetric, mIdx)}
              </a>
            </li>
          ) : null}
          {bridgeTarget && leadMetric ? (
            <li>
              <a href={hrefFor(ROUTES.metricDetails, { metric: leadMetric, target: bridgeTarget.id })}>
                Question 1: the same metric for {bridgeTarget.label.charAt(0).toLowerCase() + bridgeTarget.label.slice(1)}
              </a>{' '}
              (a separate evaluation; its verdict does not carry over)
            </li>
          ) : null}
          <li>
            <a href={hrefFor(ROUTES.technical)}>Protocol, evidence tiers and source checksums</a> (Methods &amp; Sources)
          </li>
        </ul>
      </section>

      <ResultMeta
        targetDefinition={
          <>
            Next-season {t.definition}. <span className="muted">Unit: {t.unit}.</span>
          </>
        }
        population={`${cap(t.cohort)}. ${cap(t.missing_policy)}.${cva ? ` ${fmtInt(cva.n_rows)} rows from ${fmtInt(cva.n_players)} players in the primary comparisons.` : ''}`}
        seasons={`${dt.meta.primary_years}. ${dt.meta.exploratory_years}.`}
        method={`Models scored on identical out-of-time rows: A, the category-history baseline (${t.baseline_features.length} inputs); B, A plus the out-of-time ${t.bridge_label}; C, A plus the metrics admitted for ${short} inside each training window; D, B plus C; and broad models on all ${t.n_candidates_evaluated} candidates.`}
        ciType={dt.meta.interval}
        tier={{ key: 'direct', label: tiers.evaluation.label }}
        sources={sourcePaths(dt, [
          'comparisons',
          'per_season',
          'retrospective_2026',
          'units',
          'admitted',
          'evaluations',
          'eligibility',
          'registry',
        ])}
        sha256={shaMap(dt)}
        extra={[
          ['Multiplicity', dt.meta.multiplicity],
          ['Protocol', `${dt.meta.protocol.file} (registered at commit ${dt.meta.protocol.registered_commit})`],
          ['App data', `exported ${dt.meta.built_utc} at repository commit ${dt.meta.repo_head_at_export}`],
        ]}
      />
    </article>
  );
}

function PrimarySection({ dt, target: t, tier }: { dt: DirectTargets; target: DtTarget; tier: ResolvedTier }) {
  const u = unitsFor(dt, t.id, 'C vs A');
  const ud = u ? digitsFor([u.abs_shift_median, u.abs_shift_q75]) : 2;
  return (
    <section className="tq-sub" aria-labelledby="tq-primary">
      <h3 id="tq-primary">
        Primary comparisons (registered; Holm-adjusted across all {DIRECT_PRIMARY_COMPARISONS.length * dt.targets.length})
      </h3>
      <p className="muted small">
        Pooled out-of-time rows; errors in {t.unit}. Negative ΔRMSE means the first-named model was more accurate. Each card shows the
        reference model&apos;s error first.
      </p>
      <div className="tq-cmp-grid">
        {DIRECT_PRIMARY_COMPARISONS.map((cmp) => (
          <ComparisonCard key={cmp} cmp={cmp} row={primaryComparison(dt, t.id, cmp)} unit={t.unit} />
        ))}
      </div>
      {(() => {
        const note = nearThresholdNote(
          DIRECT_PRIMARY_COMPARISONS.map((cmp) => primaryComparison(dt, t.id, cmp)).filter((r): r is DtComparison => !!r),
        );
        return note ? <p className="small">{note}</p> : null;
      })()}
      {u ? (
        <p className="tq-units">
          <strong>In native units:</strong> direct admission moved the typical {directShort(t)} forecast by{' '}
          {fmtUnits(u.abs_shift_median, ud)} {t.unit} (median absolute shift; middle half {fmtUnits(u.abs_shift_q25, ud)}–
          {fmtUnits(u.abs_shift_q75, ud)}, 90th percentile {fmtUnits(u.abs_shift_p90, ud)}). Its error shrank for {fmtShare(u.share_helped)}{' '}
          of player-seasons and grew for {fmtShare(u.share_hurt)}
          {u.share_unchanged > 0.005 ? `; ${fmtShare(u.share_unchanged)} were unchanged (nothing admitted in that window)` : ''}.
        </p>
      ) : null}
      <ProvenanceLine tier={tier} sources={sourceRefs(dt, ['comparisons', 'units'])} />
    </section>
  );
}

function ComparisonCard({ cmp, row, unit }: { cmp: DirectPrimaryComparison; row: DtComparison | undefined; unit: string }) {
  const title = directComparisonTitle(cmp);
  if (!row) {
    return (
      <div className="tq-cmp" data-comparison={cmp}>
        <h4 className="tq-cmp-title">
          {title} <span className="muted">({cmp})</span>
        </h4>
        <p className="badge v-not-evaluated">Not evaluated yet</p>
      </div>
    );
  }
  const rd = digitsFor([row.rmse_a, row.rmse_b]);
  const md = digitsFor([row.mae_a, row.mae_b]);
  const [first, second] = cmp.split(' vs ').map(directModelShort);
  return (
    <div className="tq-cmp" data-comparison={cmp}>
      <h4 className="tq-cmp-title">
        {title} <span className="muted">({cmp})</span>
      </h4>
      <p className="muted small tq-cmp-q">{PRIMARY_QUESTIONS[cmp]}</p>
      <p className="tq-cmp-value">
        <span className="tq-cmp-num">{fmtPct(row.delta_pct)}</span>
        <span className="muted small">ΔRMSE · 95% CI {fmtCI(row.ci_low_pct, row.ci_high_pct)}</span>
      </p>
      <DirectVerdictBadge verdict={row.verdict} size="sm" />
      <dl className="tq-dl">
        <dt>RMSE</dt>
        <dd>
          {second} {fmtUnits(row.rmse_b, rd)} → {first.toLowerCase()} {fmtUnits(row.rmse_a, rd)}
        </dd>
        <dt>MAE</dt>
        <dd>
          {fmtUnits(row.mae_b, md)} → {fmtUnits(row.mae_a, md)} ({fmtSigned(row.delta_mae, digitsFor([row.delta_mae]))} {unit})
        </dd>
        <dt>Holm-adjusted p</dt>
        <dd>{fmtP(row.p_adj)}</dd>
        <dt>Seasons improved</dt>
        <dd>
          {row.seasons_improved} of {row.n_seasons}
        </dd>
        <dt>Rows</dt>
        <dd>
          {fmtInt(row.n_rows)} ({fmtInt(row.n_players)} players)
        </dd>
      </dl>
    </div>
  );
}

function SeasonSection({ dt, target: t, cmp, tiers }: { dt: DirectTargets; target: DtTarget; cmp: DirectPrimaryComparison; tiers: Tiers }) {
  const row = primaryComparison(dt, t.id, cmp);
  const seasons = perSeasonFor(dt, t.id, cmp);
  const r26 = retro2026(dt, t.id, cmp);
  const rows: ForestRow[] = [
    ...seasons
      .filter((p) => !p.exploratory)
      .map((p) => ({
        key: `s${p.season}`,
        label: String(p.season),
        labelText: `Outcome season ${p.season} (n = ${p.n})`,
        sub: `n = ${fmtInt(p.n)}`,
        est: p.delta_pct,
        lo: null,
        hi: null,
        tone: 'ink' as const,
        valueText: fmtPct(p.delta_pct),
        group: 'By season (point estimates)',
        tableExtra: { note: 'point estimate' },
      })),
    ...(row
      ? [
          {
            key: 'pooled',
            label: `${yearsText(row.years)} pooled`,
            labelText: `${yearsText(row.years)} pooled with 95% CI`,
            sub: `n = ${fmtInt(row.n_rows)} rows`,
            est: row.delta_pct,
            lo: row.ci_low_pct,
            hi: row.ci_high_pct,
            valueText: fmtPct(row.delta_pct),
            valueSub: fmtCI(row.ci_low_pct, row.ci_high_pct),
            group: 'Pooled (primary)',
            tableExtra: { note: `primary; Holm-adjusted p ${fmtP(row.p_adj)}` },
          },
        ]
      : []),
    ...(r26
      ? [
          {
            key: 'y2026',
            label: '2026 (exploratory)',
            labelText: `2026 exploratory (n = ${r26.n_rows}), interval only`,
            sub: `n = ${fmtInt(r26.n_rows)} · no p-value`,
            est: r26.delta_pct,
            lo: r26.ci_low_pct,
            hi: r26.ci_high_pct,
            hollow: true,
            valueText: fmtPct(r26.delta_pct),
            valueSub: fmtCI(r26.ci_low_pct, r26.ci_high_pct),
            group: '2026 (exploratory; no p-value)',
            tableExtra: { note: 'exploratory: interval only, no p-value' },
          },
        ]
      : []),
  ];
  return (
    <section className="tq-sub" aria-labelledby="tq-seasons">
      <h3 id="tq-seasons">Season by season</h3>
      <Segmented<DirectPrimaryComparison>
        legend="Comparison"
        value={cmp}
        onChange={(v) => setParams({ cmp: v === DEFAULT_SEASON_CMP ? null : v })}
        options={DIRECT_PRIMARY_COMPARISONS.map((c) => ({ value: c, label: directComparisonTitle(c), title: c }))}
      />
      <div style={{ marginTop: 12 }}>
        <ForestPlot
          headingLevel="h4"
          title={`${directShort(t)}: ${directComparisonTitle(cmp)} (${cmp}), ΔRMSE % by outcome season`}
          subtitle="Per-season values are point estimates; the pooled row and the exploratory 2026 row show 95% intervals."
          rows={rows}
          axisLabel="ΔRMSE, % of the second-named model's RMSE"
          betterLabel="first-named model more accurate"
          worseLabel="less accurate"
          unit="%"
          extraColumns={[{ key: 'note', label: 'Note' }]}
          tableCaption={`${directShort(t)} ${cmp}: ΔRMSE by season`}
        />
      </div>
      {row ? (
        <p className="muted small" style={{ marginTop: 8 }}>
          Season-level t-interval for the ΔRMSE % over the {row.n_seasons} seasons (coarse, {row.n_seasons - 1} df):{' '}
          {fmtCI(row.season_t_low_pct, row.season_t_high_pct)}. Leaving out one season at a time, the pooled ΔRMSE ranges from{' '}
          {fmtPct(row.loso_min_pct)} to {fmtPct(row.loso_max_pct)}.
        </p>
      ) : null}
      <ProvenanceLine tier={tiers.evaluation} sources={sourceRefs(dt, ['per_season', 'comparisons'])} />
    </section>
  );
}

function Section2026({ dt, target: t, tier }: { dt: DirectTargets; target: DtTarget; tier: ResolvedTier }) {
  const rows = dt.retrospective_2026.filter((r) => r.target === t.id);
  const order = (c: string) => {
    const i = (DIRECT_PRIMARY_COMPARISONS as readonly string[]).indexOf(c);
    return i < 0 ? 10 : i;
  };
  const sorted = [...rows].sort((a, b) => order(a.comparison) - order(b.comparison));
  return (
    <section className="tq-sub tq-2026" aria-labelledby="tq-2026-title" data-exploratory="2026">
      <h3 id="tq-2026-title">
        2026 retrospective check <ExploratoryTag />
      </h3>
      <p className="small">
        {yearsText(dt.meta.exploratory_years)}. One season ({sorted[0] ? `${fmtInt(sorted[0].n_rows)} players` : 'no rows'}), scored with
        intervals only: no p-values and no multiplicity claims. Read an interval that includes zero as &ldquo;no clear difference&rdquo;.
        RMSE runs from the second-named model to the first.
      </p>
      {sorted.length ? (
        <DataTable
          caption={`${directShort(t)}: 2026 exploratory comparisons (intervals only)`}
          rows={sorted}
          rowKey={(r) => r.comparison}
          columns={[
            {
              key: 'c',
              label: 'Comparison',
              render: (r) => (
                <>
                  {directComparisonTitle(r.comparison)}{' '}
                  <span className="muted small">
                    ({r.comparison}
                    {order(r.comparison) < 10 ? ', primary' : ''})
                  </span>
                </>
              ),
            },
            {
              key: 'd',
              label: 'ΔRMSE % (95% CI)',
              num: true,
              render: (r) => (
                <>
                  {fmtPct(r.delta_pct)}
                  <span className="cell-sub">{fmtCI(r.ci_low_pct, r.ci_high_pct)}</span>
                </>
              ),
            },
            {
              key: 'rmse',
              label: `RMSE (${t.unit})`,
              num: true,
              render: (r) => (
                <>
                  {arrow(r.rmse_b, r.rmse_a)}
                  <span className="cell-sub">ΔMAE {fmtSigned(r.delta_mae, digitsFor([r.delta_mae]))}</span>
                </>
              ),
            },
            { key: 'read', label: 'Reading', render: (r) => <IntervalBadge lo={r.ci_low_pct} hi={r.ci_high_pct} size="sm" /> },
          ]}
        />
      ) : (
        <p className="muted">No 2026 rows for this category.</p>
      )}
      <ProvenanceLine tier={tier} sources={sourceRefs(dt, ['retrospective_2026'])} />
    </section>
  );
}

function DirectVsIndirect({
  dt,
  target: t,
  cva,
  bva,
  cvb,
  bridgeTarget,
  leadMetric,
  tier,
}: {
  dt: DirectTargets;
  target: DtTarget;
  cva: DtComparison | undefined;
  bva: DtComparison | undefined;
  cvb: DtComparison | undefined;
  bridgeTarget: Target | undefined;
  leadMetric: string | undefined;
  tier: ResolvedTier;
}) {
  const short = directShort(t);
  const u = unitsFor(dt, t.id, 'C vs B');
  const ud = u ? digitsFor([u.abs_shift_median, u.abs_shift_q75]) : 2;
  const dvc = findDirectComparison(dt, t.id, 'D vs C');
  const dvb = findDirectComparison(dt, t.id, 'D vs B');
  const ball = findDirectComparison(dt, t.id, 'B_all vs A');
  const line = (r: DtComparison | undefined) =>
    r ? `${fmtPct(r.delta_pct)} ${fmtCI(r.ci_low_pct, r.ci_high_pct)} · ${directVerdictInfo(r.verdict).label}` : 'not evaluated yet';
  return (
    <section className="tq-sub" aria-labelledby="tq-dvi">
      <h3 id="tq-dvi">Direct or through the performance forecast?</h3>
      <div className="tq-paths">
        <div className="tq-path">
          <h4>Two-stage bridge (model B)</h4>
          <p className="small">
            Baseline plus the out-of-time <strong>{t.bridge_label}</strong>
            {bridgeTarget ? ` (Question 1 target: ${bridgeTarget.label.charAt(0).toLowerCase() + bridgeTarget.label.slice(1)})` : ''}. That
            forecast&apos;s own metric set was chosen only with outcomes from before each row&apos;s season, so no row helps select its own
            inputs (selection-honest).
          </p>
          <p className="small">
            <strong>Bridge vs baseline:</strong> {line(bva)}
          </p>
        </div>
        <div className="tq-path">
          <h4>Direct admission (model C)</h4>
          <p className="small">
            Baseline plus the metrics admitted for <strong>{short}</strong> inside each training window, from {t.n_candidates_evaluated}{' '}
            eligible candidates.
          </p>
          <p className="small">
            <strong>Direct vs baseline:</strong> {line(cva)}
          </p>
        </div>
      </div>
      <p className="tq-verdict-line">
        <strong>Head to head, direct vs bridge (C vs B):</strong>{' '}
        {cvb ? (
          <>
            {fmtPct(cvb.delta_pct)} {fmtCI(cvb.ci_low_pct, cvb.ci_high_pct)}, Holm-adjusted p {fmtP(cvb.p_adj)}, {cvb.seasons_improved} of{' '}
            {cvb.n_seasons} seasons favour direct. <DirectVerdictBadge verdict={cvb.verdict} size="sm" />
          </>
        ) : (
          'not evaluated yet'
        )}
      </p>
      {u ? (
        <p className="small">
          The two forecasts differ by a median of {fmtUnits(u.abs_shift_median, ud)} {t.unit} per player-season (middle half{' '}
          {fmtUnits(u.abs_shift_q25, ud)}–{fmtUnits(u.abs_shift_q75, ud)}); direct was closer to the outcome for {fmtShare(u.share_helped)}{' '}
          of player-seasons.
        </p>
      ) : null}
      <ul className="small tight-list">
        <li>
          <strong>Hybrid (bridge + direct, D) vs direct:</strong> {line(dvc)} (BH-adjusted p {fmtP(dvc?.p_adj)})
        </li>
        <li>
          <strong>Hybrid vs bridge:</strong> {line(dvb)} (BH-adjusted p {fmtP(dvb?.p_adj)})
        </li>
        <li>
          <strong>Full bridge (every same-group performance forecast) vs baseline:</strong> {line(ball)}
        </li>
      </ul>
      <p className="small">
        {bridgeTarget && leadMetric ? (
          <>
            <a href={hrefFor(ROUTES.metricDetails, { metric: leadMetric, target: bridgeTarget.id })}>Question 1 evidence for the bridge target</a>{' '}
            ·{' '}
          </>
        ) : null}
        <a href={hrefFor(ROUTES.bridge)}>The earlier exploratory bridge to ten categories (Fantasy Linkage, a separate analysis)</a>
      </p>
      <ProvenanceLine tier={tier} sources={sourceRefs(dt, ['comparisons', 'units'])} />
    </section>
  );
}

function AdmittedSection({
  dt,
  target: t,
  mIdx,
  tier,
}: {
  dt: DirectTargets;
  target: DtTarget;
  mIdx: Map<string, Metric>;
  tier: ResolvedTier;
}) {
  const windows = admittedFor(dt, t.id);
  const metrics = admittedUnion(windows);
  const last = windows[windows.length - 1];
  const empty = windows.filter((w) => w.selected.length === 0).map((w) => String(w.window_T));
  const anyHd = metrics.some((m) => isHistoryDerivative(dt, t.id, m));
  const describe = (m: string) => eligibilityFor(dt, t.id, m)?.description ?? metricLabel(m, mIdx);
  return (
    <section className="tq-sub" aria-labelledby="tq-admitted">
      <h3 id="tq-admitted">Metrics admitted by window</h3>
      <p className="muted small">
        Each window re-runs the admission rules using only seasons before it; the latest window uses full history and produced the
        exploratory 2026 forecasts.{' '}
        {empty.length
          ? `Nothing was admitted in the ${listPhrase(empty)} window${empty.length > 1 ? 's' : ''}, so direct equals the baseline there.`
          : ''}
      </p>
      {anyHd ? (
        <p className="small">
          <HdLegend />
        </p>
      ) : null}
      {windows.length ? (
        <div className="table-scroll" role="region" aria-label={`Metrics admitted for ${directShort(t)} by window`} tabIndex={0}>
          <table className="tq-admit">
            <caption className="sr-only">Metrics admitted for {directShort(t)} in each training window</caption>
            <thead>
              <tr>
                <th scope="col">Metric</th>
                {windows.map((w) => (
                  <th key={w.window_T} scope="col" className="num">
                    {w.window_T}
                    {w === last ? <span className="th-sub">full history</span> : null}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {metrics.map((m) => (
                <tr key={m}>
                  <th scope="row">
                    <span className="tq-metric-name">
                      {describe(m)}
                      {isHistoryDerivative(dt, t.id, m) ? <HdMark /> : null}
                    </span>
                    <span className="muted small tq-metric-id">
                      <code>{m}</code>
                    </span>
                  </th>
                  {windows.map((w) =>
                    w.selected.includes(m) ? (
                      <td key={w.window_T} className="num tq-yes">
                        Yes
                      </td>
                    ) : (
                      <td key={w.window_T} className="num muted">
                        <span aria-hidden="true">—</span>
                        <span className="sr-only">No</span>
                      </td>
                    ),
                  )}
                </tr>
              ))}
              {metrics.length === 0 ? (
                <tr>
                  <td colSpan={windows.length + 1}>No metric was admitted in any window.</td>
                </tr>
              ) : null}
            </tbody>
            <tfoot>
              <tr>
                <th scope="row">Admitted (of candidates)</th>
                {windows.map((w) => (
                  <td key={w.window_T} className="num">
                    {w.selected.length} of {w.n_candidates}
                  </td>
                ))}
              </tr>
            </tfoot>
          </table>
        </div>
      ) : (
        <p className="muted">No admission windows recorded for this category.</p>
      )}
      <p className="muted small" style={{ marginTop: 8 }}>
        Training rows per window: {windows.map((w) => `${w.window_T}: ${fmtInt(w.n_train)}`).join(' · ')}.
      </p>
      <ProvenanceLine tier={tier} sources={sourceRefs(dt, ['admitted', 'eligibility'])} />
    </section>
  );
}

function OtherComparisons({ dt, target: t, tiers }: { dt: DirectTargets; target: DtTarget; tiers: Tiers }) {
  const secondary = comparisonsByFamily(dt, t.id, 'secondary');
  const other = [...comparisonsByFamily(dt, t.id, 'descriptive'), ...comparisonsByFamily(dt, t.id, 'sensitivity')];
  const posthoc = dt.posthoc.filter((p) => p.target === t.id);
  return (
    <details className="tq-details">
      <summary>
        Secondary, descriptive and sensitivity comparisons ({secondary.length + other.length + posthoc.length} rows): hybrid, broad models
        (elastic net, LightGBM, tuned and α = 1 ridge) and robustness checks
      </summary>
      <div className="tq-details-body">
        <h4>Secondary comparisons (Benjamini–Hochberg within {directShort(t)})</h4>
        <p className="muted small">
          &ldquo;All candidates&rdquo; models use every eligible metric with no admission step. Positive values favour the second-named
          model.
        </p>
        <DataTable
          caption={`${directShort(t)}: secondary comparisons`}
          rows={secondary}
          rowKey={(r) => r.comparison}
          columns={[
            {
              key: 'c',
              label: 'Comparison',
              render: (r) => (
                <>
                  {directComparisonTitle(r.comparison)} <span className="muted small">({r.comparison})</span>
                </>
              ),
            },
            { key: 'd', label: 'ΔRMSE %', num: true, render: (r) => fmtPct(r.delta_pct) },
            { key: 'ci', label: '95% CI', num: true, render: (r) => fmtCI(r.ci_low_pct, r.ci_high_pct) },
            { key: 'rmse', label: `RMSE, second → first (${t.unit})`, num: true, render: (r) => arrow(r.rmse_b, r.rmse_a) },
            { key: 'p', label: 'BH-adjusted p', num: true, render: (r) => fmtP(r.p_adj) },
            { key: 's', label: 'Seasons improved', num: true, render: (r) => `${r.seasons_improved} of ${r.n_seasons}` },
            { key: 'v', label: 'Verdict', render: (r) => <DirectVerdictBadge verdict={r.verdict} size="sm" /> },
          ]}
        />
        <h4 style={{ marginTop: 18 }}>Descriptive and sensitivity rows (not confirmatory; no adjusted p-values)</h4>
        <DataTable
          caption={`${directShort(t)}: descriptive and sensitivity comparisons`}
          rows={other}
          rowKey={(r) => `${r.comparison}|${r.variant}|${r.family}`}
          columns={[
            {
              key: 'c',
              label: 'Comparison',
              render: (r) => (
                <>
                  {directComparisonTitle(r.comparison)} <span className="muted small">({r.comparison})</span>
                </>
              ),
            },
            { key: 'k', label: 'Kind', render: (r) => `${r.family}${r.variant === 'main' ? '' : `: ${r.variant}`}` },
            { key: 'd', label: 'ΔRMSE %', num: true, render: (r) => fmtPct(r.delta_pct) },
            { key: 'ci', label: '95% CI', num: true, render: (r) => fmtCI(r.ci_low_pct, r.ci_high_pct) },
            { key: 's', label: 'Seasons improved', num: true, render: (r) => `${r.seasons_improved} of ${r.n_seasons}` },
            { key: 'w', label: 'Weights', render: (r) => r.weights },
          ]}
        />
        {posthoc.length ? (
          <>
            <h4 style={{ marginTop: 18 }}>Post hoc amendments (exploratory; unadjusted)</h4>
            <DataTable
              caption={`${directShort(t)}: post hoc comparisons`}
              rows={posthoc}
              rowKey={(r) => r.comparison}
              columns={[
                {
                  key: 'c',
                  label: 'Comparison',
                  render: (r) => (
                    <>
                      {directComparisonTitle(r.comparison)} <span className="muted small">({r.comparison})</span>
                    </>
                  ),
                },
                { key: 'd', label: 'ΔRMSE %', num: true, render: (r) => fmtPct(r.delta_pct) },
                { key: 'ci', label: '95% CI', num: true, render: (r) => fmtCI(r.ci_low_pct, r.ci_high_pct) },
                { key: 'st', label: 'Status', render: (r) => r.status },
                { key: 'n', label: 'Note', render: (r) => r.note ?? '—' },
              ]}
            />
            <ProvenanceLine tier={tiers.posthoc} sources={sourceRefs(dt, ['posthoc'])} />
          </>
        ) : null}
        <ProvenanceLine tier={tiers.evaluation} sources={sourceRefs(dt, ['comparisons'])} />
      </div>
    </details>
  );
}

// ------------------------------------------------------------------------- illustrative selection exercise
function DecisionSection({ dt, tier }: { dt: DirectTargets; tier: ResolvedTier }) {
  const rows = dt.decision.summary;
  if (!rows.length) return null;
  const nSeasons = (r: (typeof rows)[number]) => r.per_season_diff.split(';').filter((x) => x.trim()).length;
  const sentence = (group: 'hitter' | 'pitcher') => {
    const g = rows.filter((r) => r.group === group);
    if (!g.length) return null;
    const who = group === 'hitter' ? 'Hitters' : 'Pitchers';
    const policies = listPhrase(g.map((r) => directModelShort(r.policy).toLowerCase()));
    const top = g[0].top_n;
    if (g.every((r) => r.t_low > 0)) {
      const runs = g.filter((r) => r.mean_diff_runs_saved !== null).map((r) => r.mean_diff_runs_saved as number);
      // Volume: extra innings thrown by each policy's picks versus the history-only picks, averaged over seasons.
      const ipDiffs = g
        .map((r) => {
          const seasons = [...new Set(dt.decision.per_season.filter((x) => x.group === group).map((x) => x.outcome_season))];
          const d = seasons
            .map((y) => {
              const pol = dt.decision.per_season.find((x) => x.group === group && x.outcome_season === y && x.policy === r.policy);
              const base = dt.decision.per_season.find((x) => x.group === group && x.outcome_season === y && x.policy === r.vs);
              return pol?.realised_ip_selected != null && base?.realised_ip_selected != null ? pol.realised_ip_selected - base.realised_ip_selected : null;
            })
            .filter((v): v is number => v !== null);
          return d.length ? d.reduce((a, v) => a + v, 0) / d.length : null;
        })
        .filter((v): v is number => v !== null);
      return `${who}: the ${policies} top ${top} each realised more value than the history-only baseline's top ${top} in ${rangeText(Math.min(...g.map((r) => r.seasons_better)), Math.max(...g.map((r) => r.seasons_better)))} of ${nSeasons(g[0])} seasons${
        runs.length
          ? `, and their picks saved ${fmt(Math.min(...runs), 0)}–${fmt(Math.max(...runs), 0)} more runs per season than the history-only picks (runs saved are each measured against the pool's reference ERA, so this is a difference between two sets of picks, not runs below that reference)`
          : ''
      }${
        ipDiffs.length
          ? `. Part of this is volume: those picks also threw about ${fmtInt(Math.min(...ipDiffs))}–${fmtInt(Math.max(...ipDiffs))} more innings per season`
          : ''
      }. Illustrative only: no ADP, positions or replacement level.`;
    }
    if (g.every((r) => r.t_low <= 0 && r.t_high >= 0)) {
      return `${who}: no policy reliably improved the selections. The ${policies} top ${top} beat the baseline's in ${rangeText(Math.min(...g.map((r) => r.seasons_better)), Math.max(...g.map((r) => r.seasons_better)))} of ${nSeasons(g[0])} seasons, and every interval includes zero.`;
    }
    return `${who}: mixed results across policies (see the table).`;
  };
  return (
    <section className="section" aria-labelledby="tq-decision">
      <h2 id="tq-decision">Did better forecasts pick better players? (illustrative)</h2>
      <Callout kind="illustrative" icon={<FlaskIcon />} title={`Evidence tier ${tier.number ?? ''}: ${tier.text}`}>
        <p>{dt.decision.note}</p>
      </Callout>
      <div className="prose">
        {(['pitcher', 'hitter'] as const).map((g) => {
          const s = sentence(g);
          return s ? <p key={g}>{s}</p> : null;
        })}
      </div>
      <div className="card">
        <DataTable
          caption="Illustrative selection exercise: realised value of each policy's picks minus the baseline's, averaged over seasons"
          rows={rows}
          rowKey={(r) => `${r.group}-${r.policy}`}
          columns={[
            {
              key: 'g',
              label: 'Policy vs baseline',
              render: (r) =>
                `${r.group === 'hitter' ? 'Hitters' : 'Pitchers'} (top ${fmtInt(r.top_n)}): ${directModelShort(r.policy)} vs ${directModelShort(r.vs).toLowerCase()}`,
            },
            {
              key: 'd',
              label: 'Mean value difference (t-interval)',
              num: true,
              render: (r) => `${fmtSigned(r.mean_diff_realised_value, 2)} ${fmtCI(r.t_low, r.t_high)}`,
            },
            { key: 's', label: 'Seasons better / worse', num: true, render: (r) => `${r.seasons_better} / ${r.seasons_worse}` },
            {
              key: 'x',
              label: 'Category totals vs baseline',
              render: (r) =>
                r.group === 'pitcher'
                  ? `${fmtSigned(r.mean_diff_runs_saved, 0)} runs saved, ${fmtSigned(r.mean_diff_baserunners_saved, 0)} baserunners saved`
                  : `${fmtSigned(r.mean_diff_hr, 1)} HR, ${fmtSigned(r.mean_diff_sb, 1)} SB`,
            },
            {
              key: 'r',
              label: 'Rank correlation ρ',
              num: true,
              render: (r) => `${fmt(r.mean_spearman_policy, 3)} vs ${fmt(r.mean_spearman_A, 3)}`,
            },
            { key: 'o', label: 'Overlap with baseline picks', num: true, render: (r) => fmt(r.mean_overlap_with_A, 1) },
          ]}
        />
        <p className="muted small" style={{ marginTop: 8 }}>
          Value unit: {rows[0].unit}. Interval: {rows[0].interval}. Rank correlation: Spearman ρ between projected and realised value over
          the full pool, policy vs baseline.
        </p>
        <ProvenanceLine tier={tier} sources={sourceRefs(dt, ['decision_summary', 'decision_per_season'])} illustrative />
      </div>
    </section>
  );
}

// ------------------------------------------------------------------------- negative, null and uncertain findings
function FindingsSection({ dt, summary, tiers }: { dt: DirectTargets; summary: DirectSummary; tiers: Tiers }) {
  const items: Array<{ key: string; text: string; source: string }> = [];
  const names = (ts: DtTarget[]) => listPhrase(ts.map(directShort));

  // smallest direct gain, in units, and windows that admitted nothing
  const better = summary.cVsA.better
    .map((t) => ({ t, r: primaryComparison(dt, t.id, 'C vs A') }))
    .filter((x): x is { t: DtTarget; r: DtComparison } => !!x.r)
    .sort((a, b) => Math.abs(a.r.delta_pct) - Math.abs(b.r.delta_pct));
  if (better.length) {
    const { t, r } = better[0];
    const empty = admittedFor(dt, t.id)
      .filter((w) => w.selected.length === 0)
      .map((w) => String(w.window_T));
    items.push({
      key: 'smallest',
      source: 'comparisons',
      text: `The smallest direct gain is ${directShort(t)}: ${fmtPct(r.delta_pct)} ${fmtCI(r.ci_low_pct, r.ci_high_pct)}, RMSE ${arrow(r.rmse_b, r.rmse_a)} ${t.unit} (${fmtUnits(Math.abs(r.delta_rmse), digitsFor([r.delta_rmse]))} ${t.unit}); ${r.seasons_improved} of ${r.n_seasons} seasons improved, and the season-level t-interval for the ΔRMSE % is ${fmtCI(r.season_t_low_pct, r.season_t_high_pct)}.${
        empty.length ? ` Nothing was admitted in the ${listPhrase(empty)} window${empty.length > 1 ? 's' : ''}.` : ''
      }`,
    });
  }
  if (summary.cVsB.tie.length) {
    items.push({
      key: 'tie',
      source: 'comparisons',
      text: `Direct admission and the bridge are statistically tied for ${names(summary.cVsB.tie)} (C vs B).`,
    });
  }
  if (summary.enetVsC.better.length) {
    const parts = summary.enetVsC.better.map((t) => {
      const r = findDirectComparison(dt, t.id, 'KS_enet vs C');
      return r ? `${directShort(t)} ${fmtPct(r.delta_pct)} ${fmtCI(r.ci_low_pct, r.ci_high_pct)}` : directShort(t);
    });
    items.push({
      key: 'enet',
      source: 'comparisons',
      text: `A tuned elastic net on every eligible candidate beat direct admission for ${listPhrase(parts)}. Admission's value is a short, auditable list of metrics, not better accuracy than a well-regularised broad model.`,
    });
  }
  if (summary.r2026.length) {
    const inc = summary.r2026.filter((r) => r.ci_low_pct <= 0 && r.ci_high_pct >= 0).length;
    items.push({
      key: '2026',
      source: 'retrospective_2026',
      text: `2026 ${summary.all2026IncludeZero ? 'does not confirm' : 'only partly confirms'}: ${inc} of ${summary.r2026.length} primary 2026 intervals include zero.`,
    });
  }
  const proc = dt.posthoc.filter((p) => p.comparison === 'C_proc_strict vs A' && p.note === null);
  for (const p of proc) {
    const gap = dt.posthoc.find((x) => x.target === p.target && x.comparison === 'C vs C_proc');
    items.push({
      key: `proc-${p.target}`,
      source: 'posthoc',
      text: `Part of the ${directShort(p.target)} gain is re-expressed ${directShort(p.target)} history (post hoc). A strictly process-only model still beats the baseline (${fmtPct(p.delta_pct)} ${fmtCI(p.ci_low_pct, p.ci_high_pct)})${
        gap ? `; the history-derivative metrics add ${fmtPct(gap.delta_pct)} more` : ''
      }.`,
    });
  }
  const attr = attritionRange(dt);
  if (attr) {
    items.push({
      key: 'attrition',
      source: 'attrition',
      text: `ERA and WHIP accuracy is conditional on pitching again: ${fmtShare(attr.min, 1)}–${fmtShare(attr.max, 1)} of the pitcher pool threw fewer than 20 innings the next season (${attr.first}–${attr.last}), and those pitchers had worse baseline forecasts.`,
    });
  }
  const a2 = dt.targets
    .map((t) => ({ t, r: findDirectComparison(dt, t.id, 'A2 vs A') }))
    .filter((x): x is { t: DtTarget; r: DtComparison } => !!x.r);
  if (a2.length) {
    const worse = a2.filter((x) => x.r.verdict === 'worse (player level)');
    const tie = a2.filter((x) => x.r.verdict === 'no detectable difference');
    items.push({
      key: 'a2',
      source: 'comparisons',
      text: `The stronger baseline matters${worse.length ? ` for ${listPhrase(worse.map((x) => `${directShort(x.t)} (simple two-year baseline ${fmtPct(x.r.delta_pct)} worse)`))}` : ''}${
        tie.length ? `${worse.length ? ', but not' : ' not'} for ${names(tie.map((x) => x.t))}` : ''
      }. A weak baseline would have exaggerated the metric gains.`,
    });
  }
  const clip = dt.posthoc.filter((p) => /clip0 vs A_clip0$/.test(p.comparison) && p.comparison.startsWith('C_'));
  if (clip.length) {
    const notes = [...new Set(clip.map((p) => `${directShort(p.target)}: ${p.note ?? ''}`.trim()))];
    items.push({
      key: 'clip',
      source: 'posthoc',
      text: `Linear count forecasts can be negative (${notes.join('; ')}). Clipping at zero gives direct vs baseline ${listPhrase(
        clip.map((p) => `${directShort(p.target)} ${fmtPct(p.delta_pct)} ${fmtCI(p.ci_low_pct, p.ci_high_pct)}`),
      )}.`,
    });
  }
  const infeasible = dt.eligibility.filter((r) => r.status === 'excluded_infeasible');
  if (infeasible.length) {
    const byMetric = new Map<string, string[]>();
    for (const r of infeasible) byMetric.set(r.metric, [...(byMetric.get(r.metric) ?? []), directShort(r.target)]);
    items.push({
      key: 'infeasible',
      source: 'eligibility',
      text: `Not evaluable (column present but empty in the pool): ${[...byMetric.entries()].map(([m, ts]) => `${m} (${ts.join(', ')})`).join(', ')}.`,
    });
  }

  return (
    <section className="section" aria-labelledby="tq-negative">
      <h2 id="tq-negative">Negative, null and uncertain findings</h2>
      <p className="section-intro">Every item below is computed from the exported tables; the source key is shown for each.</p>
      <div className="card">
        <ol className="tq-findings">
          {items.map((it) => (
            <li key={it.key}>
              {it.text} <span className="muted small">({sourceRefs(dt, [it.source])[0]?.path.split('/').pop() ?? it.source})</span>
            </li>
          ))}
        </ol>
        <ProvenanceLine
          tier={tiers.evaluation}
          sources={sourceRefs(dt, ['comparisons', 'retrospective_2026', 'posthoc', 'attrition', 'eligibility'])}
        />
      </div>
    </section>
  );
}

// ------------------------------------------------------------------------- cohorts and attrition
function CohortSection({ dt, tier, q1Targets }: { dt: DirectTargets; tier: ResolvedTier; q1Targets: Target[] }) {
  const q1Evaluations = q1Targets.reduce((s, t) => s + t.n_candidates, 0);
  const hitters = dt.cohorts.filter((c) => c.player_group === 'hitter' && c.status !== 'training only');
  return (
    <section className="section" aria-labelledby="tq-cohorts">
      <h2 id="tq-cohorts">Cohorts and attrition</h2>
      <p className="section-intro">
        Pools are fixed at forecast time from the previous season. Hitters who do not return count as zero home runs and steals. Pitchers
        need at least 20 IP in the outcome season for ERA and WHIP to be defined, so their accuracy cohort is a selected, healthier group.
      </p>
      <details className="tq-details">
        <summary>Pool and attrition tables by outcome season</summary>
        <div className="tq-details-body">
          <h3 className="h4">Hitter pool (HR and SB)</h3>
          <DataTable
            caption="Hitter pool by outcome season"
            rows={hitters}
            rowKey={(c) => String(c.outcome_season)}
            columns={[
              { key: 's', label: 'Outcome season', render: (c) => `${c.outcome_season}${c.status === 'primary' ? '' : ` (${c.status})`}` },
              { key: 'n', label: 'Pool', num: true, render: (c) => fmtInt(c.pool_rows) },
              { key: 'r', label: 'Returned', num: true, render: (c) => fmtShare(c.returned_share, 1) },
              { key: 'h', label: 'Zero HR', num: true, render: (c) => fmtShare(c.zero_hr_share, 1) },
              { key: 'b', label: 'Zero SB', num: true, render: (c) => fmtShare(c.zero_sb_share, 1) },
              { key: 'mh', label: 'Mean HR', num: true, render: (c) => fmt(c.mean_hr, 1) },
              { key: 'ms', label: 'Mean SB', num: true, render: (c) => fmt(c.mean_sb, 1) },
            ]}
          />
          <h3 className="h4" style={{ marginTop: 18 }}>
            Pitcher pool (ERA and WHIP)
          </h3>
          <DataTable
            caption="Pitcher pool and attrition by outcome season"
            rows={dt.attrition}
            rowKey={(a) => String(a.outcome_season)}
            columns={[
              {
                key: 's',
                label: 'Outcome season',
                render: (a) => `${a.outcome_season}${a.outcome_season === 2026 ? ' (exploratory)' : ''}`,
              },
              { key: 'n', label: 'Pool', num: true, render: (a) => fmtInt(a.pool) },
              { key: 'k', label: 'IP ≥ 20 (scored)', num: true, render: (a) => fmtInt(a.ip_ge_20) },
              { key: 'a', label: 'Attrition', num: true, render: (a) => fmtShare(a.attrition_share, 1) },
              { key: 'z', label: 'No MLB innings', num: true, render: (a) => fmtShare(a.no_mlb_innings_share, 1) },
              {
                key: 'e',
                label: 'Baseline ERA forecast, retained vs attrited',
                num: true,
                render: (a) => `${fmt(a.mean_A_forecast_era_retained, 2)} vs ${fmt(a.mean_A_forecast_era_attrited, 2)}`,
              },
              {
                key: 'st',
                label: 'Starters, retained vs attrited',
                num: true,
                render: (a) => `${fmtShare(a.starter_share_retained)} vs ${fmtShare(a.starter_share_attrited)}`,
              },
            ]}
          />
          <ProvenanceLine tier={tier} sources={sourceRefs(dt, ['cohorts', 'attrition'])} />
        </div>
      </details>
      <p className="muted small" style={{ marginTop: 10 }}>
        <InfoIcon size={14} /> Question 1&apos;s {q1Targets.length} performance targets and their {q1Evaluations} metric × target
        evaluations are unchanged and counted separately; see the <a href={hrefFor(ROUTES.metricDetails)}>Metric Explorer</a> and{' '}
        <a href={hrefFor(ROUTES.models)}>Model Comparison</a>.
      </p>
    </section>
  );
}
