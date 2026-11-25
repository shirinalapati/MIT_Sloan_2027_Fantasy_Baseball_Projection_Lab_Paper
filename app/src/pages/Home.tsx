import { useData } from '../data/load';
import type { DirectTargets, Flagship, Metric, Target } from '../data/schemas';
import { hrefFor } from '../router';
import { Callout, Gate, PageHead } from '../components/Page';
import { ForestPlot, type ForestRow } from '../components/charts/ForestPlot';
import { parseCiString } from '../data/validate';
import { digitsFor, fmtCI, fmtP, fmtPct, fmtUnits } from '../lib/format';
import { FlaskIcon, InfoIcon } from '../components/Icons';
import { ResultMeta } from '../components/ResultMeta';
import { SOURCE_FILES } from '../data/constants';
import { countPhrase, directShort, findDirectComparison, listPhrase, numberWord, primaryComparison, summarizeDirect } from '../lib/direct';

const TOOLS = [
  {
    path: '/explorer',
    title: 'Metric → Target Explorer',
    text: 'Pick a metric and a target. See the verdict, why it was assigned, the fold-by-fold evidence, and how the same metric fared for other targets.',
  },
  {
    path: '/targets',
    title: 'Direct Fantasy Forecasts (Question 2)',
    text: 'HR, SB, ERA and WHIP forecast directly: direct admission vs category history vs the two-stage bridge, with 2026 shown separately as exploratory.',
  },
  {
    path: '/fantasy',
    title: 'Fantasy Linkage Explorer',
    text: 'Do better forecasts of wOBA, FIP, baserunning, fielding or WAR carry information about R, HR, SB, ERA, WHIP and the rest? Gains, nulls and harms side by side.',
  },
  {
    path: '/casebook',
    title: 'Player Casebook',
    text: 'Curated player-seasons where adding one metric moved a forecast, including the cases where it made the forecast worse.',
  },
  {
    path: '/models',
    title: 'Model Comparison',
    text: 'Selected features vs history baseline, kitchen-sink ridge, elastic net, LightGBM and random forest on identical rows.',
  },
  {
    path: '/value-lab',
    title: 'Fantasy Value Lab (illustrative)',
    text: 'A calculator for 5×5 and points arithmetic with ratio categories built from components. Not a research finding.',
  },
  {
    path: '/methods',
    title: 'Methods, Limits & Sources',
    text: 'The original abstract and what changed, target definitions, verdict rules, caveats, data rights and file checksums.',
  },
];

const DESIGNS: Array<{ col: keyof Flagship; label: string; hollow?: boolean }> = [
  { col: '2019–25 pooled, % [cluster CI]', label: 'Pooled 2019–25 (7 folds)' },
  { col: 'Nested 2021–25, %', label: 'Nested 2021–25' },
  { col: '2026 holdout, %', label: '2026 check', hollow: true },
];

function flagshipRows(flagships: Flagship[]): ForestRow[] {
  const rows: ForestRow[] = [];
  for (const f of flagships) {
    for (const d of DESIGNS) {
      const ci = parseCiString(String(f[d.col]));
      if (!ci) continue;
      const label = d.col === '2026 holdout, %' ? `${d.label} (n = ${f['2026 n']})` : d.label;
      rows.push({
        key: `${f.Hypothesis}-${d.col}`,
        group: `${f.Hypothesis} · ${f.Contrast}`,
        label,
        labelText: `${f.Hypothesis} ${f.Contrast}, ${label}`,
        est: ci.est,
        lo: ci.lo,
        hi: ci.hi,
        hollow: d.hollow,
        valueText: fmtPct(ci.est),
        valueSub: fmtCI(ci.lo, ci.hi),
        // The p-values belong to the pooled contrast; the nested and 2026 rows (2026 is exploratory) carry none.
        tableExtra:
          d.col === '2019–25 pooled, % [cluster CI]'
            ? { holm: fmtP(f['Holm-adjusted p (H1–H6)']), bh: fmtP(f['BH q (all 208)']) }
            : { holm: '—', bh: '—' },
      });
    }
  }
  return rows;
}

export default function Home() {
  const state = useData('meta', 'targets', 'metrics', 'flagships');
  return (
    <>
      <PageHead eyebrow="Paper ID 18 · MIT Sloan Sports Analytics Conference 2027 · Baseball track" title="Fantasy Projection Lab">
        <p className="lede">Which public baseball metrics improve next-season forecasts, and does that reach your fantasy categories?</p>
      </PageHead>
      <TwoQuestions />
      <Gate state={state} what="study overview">
        {({ meta, targets, metrics, flagships }) => {
          const nEval = targets.reduce((s, t) => s + t.n_candidates, 0);
          const sprintBr = flagships.find((f) => f.Hypothesis === 'H5');
          const sprintWoba = flagships.find((f) => f.Hypothesis === 'H7');
          const br = sprintBr ? parseCiString(sprintBr['2019–25 pooled, % [cluster CI]']) : null;
          const wo = sprintWoba ? parseCiString(sprintWoba['2019–25 pooled, % [cluster CI]']) : null;
          return (
            <>
              <section className="section" aria-labelledby="asks">
                <h2 id="asks">What the study asks</h2>
                <div className="prose">
                  <p style={{ fontSize: '1.12rem', fontWeight: 600 }}>
                    A metric that describes a player is not automatically one that improves next year&apos;s forecast.
                  </p>
                  <p>
                    The paper, <em>{meta.paper.title}</em>, tested {metrics.length} public metrics one target at a time: does adding the metric
                    to a strong, history-aware baseline make next-season forecasts more accurate on seasons the model has not seen? That is{' '}
                    {nEval} metric × target evaluations across {targets.length} targets ({targets.map((t) => t.short).join(', ')}).
                  </p>
                  {br && wo ? (
                    <p>
                      The answer depends on the job. Historically, adding Statcast sprint speed improved next-season baserunning forecasts beyond a
                      history baseline (pooled 2019–25 ΔRMSE {fmtPct(br.est)}, 95% CI {fmtCI(br.lo, br.hi)}). It was not useful for wOBA (
                      {fmtPct(wo.est)}, {fmtCI(wo.lo, wo.hi)}).
                    </p>
                  ) : null}
                  <p>
                    None of the six targets is a fantasy category, so a separate, exploratory bridge asks whether those forecasts carry information
                    about R, HR, SB, ERA, WHIP and the other categories you actually score.
                  </p>
                </div>
              </section>

              <section className="section" aria-labelledby="tiers">
                <h2 id="tiers">Three kinds of evidence, labelled everywhere</h2>
                <p className="section-intro">Every result card in the lab carries one of these labels.</p>
                <div className="grid-3">
                  <div className="card tier-card">
                    <h3>
                      <InfoIcon /> {meta.evidence_tiers.historical}
                    </h3>
                    <p className="muted small">
                      Out-of-time results from 2015–2025 data: expanding-window folds with outcomes 2019–2025, and nested windows 2021–2025 where
                      feature selection used only earlier seasons. The separate 2026 check is labelled “{meta.evidence_tiers['historical-2026']}”.
                    </p>
                  </div>
                  <div className="card tier-card">
                    <h3>
                      <InfoIcon /> {meta.evidence_tiers.exploratory_fantasy}
                    </h3>
                    <p className="muted small">
                      Whether forecasts of the six targets add information about next-season fantasy outcomes beyond a fantasy-history baseline. The
                      protocol was written before any fantasy model was fit, but the seasons are not new.
                    </p>
                  </div>
                  <div className="card tier-card">
                    <h3>
                      <FlaskIcon /> {meta.evidence_tiers.illustrative}
                    </h3>
                    <p className="muted small">
                      Calculators and what-if backtests that show arithmetic or a hypothetical policy. They are not research findings.
                    </p>
                  </div>
                </div>
              </section>

              <section className="section" aria-labelledby="tools">
                <h2 id="tools">Tools</h2>
                <div className="tool-grid">
                  {TOOLS.map((t) => (
                    <a key={t.path} className="tool-card" href={hrefFor(t.path)}>
                      <h3>{t.title}</h3>
                      <p>{t.text}</p>
                    </a>
                  ))}
                </div>
              </section>

              <section className="section" aria-labelledby="headline">
                <h2 id="headline">Headline contrasts across three evaluation designs</h2>
                <p className="section-intro">
                  Seven pre-specified single-metric contrasts. Each row is the change in next-season forecast error (RMSE, %) from adding the
                  metric to the history baseline, with its 95% player-cluster bootstrap interval. The 2026 check is one season that had already
                  been played when forecasts were frozen.
                </p>
                <div className="card">
                  <ForestPlot
                    title="ΔRMSE % from adding one metric, by design"
                    subtitle={`Source: ${SOURCE_FILES.flagships} · ${meta.evidence_tiers.historical}`}
                    rows={flagshipRows(flagships)}
                    axisLabel="ΔRMSE, % of baseline RMSE"
                    betterLabel="forecast more accurate"
                    worseLabel="less accurate"
                    unit="%"
                    extraColumns={[
                      { key: 'holm', label: 'Holm-adjusted p (H1–H6)', num: true },
                      { key: 'bh', label: 'BH q (all 208)', num: true },
                    ]}
                    tableCaption="Headline contrasts: estimate and 95% CI by design"
                  />
                  <ResultMeta
                    targetDefinition={`Each contrast uses its own target: ${targets.map((t) => t.label).join('; ')}. Definitions are on the Methods page.`}
                    population="Each target's own eligibility rule in both seasons (see Methods); 2026 n is shown per row."
                    seasons="Pooled 2019–25 (7 expanding folds, outcomes 2019–2025); nested outer years 2021–25; 2026 frozen-in-workflow check."
                    method="Ridge regression: history baseline versus baseline + one metric, scored out of time on identical rows."
                    ciType={meta.ci_definition}
                    tier={{ key: 'historical', label: `${meta.evidence_tiers.historical} (2026 rows: ${meta.evidence_tiers['historical-2026']})` }}
                    sources={[SOURCE_FILES.flagships]}
                    sha256={meta.sources_sha256}
                    extra={[['Multiplicity', 'Holm-adjusted p within H1–H6 and BH q across all 208 evaluations are in the data table.']]}
                  />
                </div>
                <Callout kind="note" title="Read this first">
                  <ul style={{ margin: 0, paddingLeft: '1.2rem' }}>
                    <li>No 2027 player forecasts are published here: 2026 feature panels were not built.</li>
                    <li>wOBA, FIP and WAR are not scored in standard 5×5 or points leagues.</li>
                    <li>
                      The 2026 check is retrospective (the season had been played); several 2026 intervals include zero, so those results are
                      directional.
                    </li>
                  </ul>
                  <p style={{ marginTop: 8 }}>
                    <a href={hrefFor('/methods')}>All caveats, verdict rules and sources</a>
                  </p>
                </Callout>
              </section>
            </>
          );
        }}
      </Gate>
    </>
  );
}

// ------------------------------------------------------------------------- two-question entrance
function TwoQuestions() {
  const state = useData('targets', 'metrics', 'direct_targets');
  const ready = state.status === 'ready' ? state.data : null;
  const q1 = ready ? q1Counts(ready.targets, ready.metrics) : null;
  const dt = ready?.direct_targets;
  return (
    <section className="section" style={{ marginTop: 4 }} aria-labelledby="two-questions">
      <h2 id="two-questions">Two questions</h2>
      <div className="two-q">
        <article className="card two-q-card" aria-labelledby="q1-title">
          <p className="two-q-kicker">Question 1 · underlying performance</p>
          <h3 id="q1-title">Which metrics help predict underlying baseball performance?</h3>
          <p>
            {q1
              ? `${q1.metrics} public metrics, tested one target at a time against a history baseline for ${numberWord(q1.targets)} next-season performance targets (${q1.shorts}): ${q1.evaluations} metric × target evaluations.`
              : 'Public metrics tested one target at a time against a history baseline for the next-season performance targets.'}
          </p>
          <div className="two-q-links">
            <a className="btn primary" href={hrefFor('/explorer')}>
              Open the Metric Explorer
            </a>
            <a className="btn" href={hrefFor('/models')}>
              Model Comparison
            </a>
          </div>
        </article>
        <article className="card two-q-card" aria-labelledby="q2-title">
          <p className="two-q-kicker">Question 2 · what fantasy leagues score · new</p>
          <h3 id="q2-title">Which metrics help predict what fantasy leagues actually score?</h3>
          <p>
            {dt
              ? `The same admission procedure applied directly to ${listPhrase(dt.targets.map(directShort))}, against a category-history baseline and a two-stage bridge: ${dt.meta.n_new_evaluations} new evaluations, counted separately. Registered before fitting; retrospective.`
              : 'The same admission procedure applied directly to fantasy categories, against a category-history baseline and a two-stage bridge.'}
          </p>
          <div className="two-q-links">
            <a className="btn primary" href={hrefFor('/targets')}>
              Open Fantasy Targets
            </a>
          </div>
        </article>
      </div>
      {dt && q1 ? <ThirtySeconds dt={dt} q1Targets={q1.targets} /> : null}
    </section>
  );
}

function q1Counts(targets: Target[], metrics: Metric[]) {
  return {
    targets: targets.length,
    metrics: metrics.length,
    evaluations: targets.reduce((s, t) => s + t.n_candidates, 0),
    shorts: listPhrase(targets.map((t) => t.short)),
  };
}

function ThirtySeconds({ dt, q1Targets }: { dt: DirectTargets; q1Targets: number }) {
  const s = summarizeDirect(dt);
  const n = dt.targets.length;
  const gains = [...s.cVsA.better]
    .map((t) => ({ t, r: primaryComparison(dt, t.id, 'C vs A') }))
    .filter((x) => !!x.r)
    .sort((a, b) => (a.r?.delta_pct ?? 0) - (b.r?.delta_pct ?? 0))
    .map((x) => `${directShort(x.t)} ${fmtPct(x.r?.delta_pct)}`);
  const inc2026 = s.r2026.filter((r) => r.ci_low_pct <= 0 && r.ci_high_pct >= 0).length;
  const pitchers = dt.decision.summary.filter((r) => r.group === 'pitcher');
  const hitters = dt.decision.summary.filter((r) => r.group === 'hitter');
  const pitchersBetter = pitchers.length > 0 && pitchers.every((r) => r.t_low > 0 && r.seasons_worse === 0);
  const hittersNull = hitters.length > 0 && hitters.every((r) => r.t_low <= 0 && r.t_high >= 0);
  const enet = s.enetVsC.better.map(directShort);
  const smallest = s.cVsA.better
    .map((t) => ({ t, r: findDirectComparison(dt, t.id, 'C vs A') }))
    .sort((a, b) => Math.abs(a.r?.delta_pct ?? 0) - Math.abs(b.r?.delta_pct ?? 0))[0];
  return (
    <div className="card" style={{ marginTop: 16 }} aria-labelledby="thirty-title">
      <h3 id="thirty-title" style={{ margin: 0 }}>
        The 30-second version
      </h3>
      <div className="thirty-sec">
        <div>
          <h3>What was asked</h3>
          <p>
            Does adding a public metric to a strong, history-aware baseline make next-season forecasts more accurate on seasons the model has not
            seen? First for {numberWord(q1Targets)} performance targets, then directly for {numberWord(n)} fantasy categories.
          </p>
        </div>
        <div>
          <h3>What surprised</h3>
          <p>
            Going direct beat each category&apos;s own history for {countPhrase(s.cVsA.better.length, n)}
            {gains.length ? ` (${listPhrase(gains)})` : ''}
            {smallest?.r
              ? `, but the ${directShort(smallest.t)} gain is only ${fmtUnits(Math.abs(smallest.r.delta_rmse), digitsFor([smallest.r.delta_rmse]))} ${smallest.t.unit} of RMSE`
              : ''}
            . It was no better than feeding in the
            original performance forecast for {listPhrase(s.cVsB.tie.map(directShort)) || 'any category'}
            {enet.length ? `, and a tuned elastic net on all candidates beat direct selection for ${listPhrase(enet)}` : ''}.
          </p>
        </div>
        <div>
          <h3>What is and isn&apos;t proven</h3>
          <ul className="tight-list">
            <li>Retrospective evidence only: registered before fitting, but on seasons already studied.</li>
            <li>
              {s.all2026IncludeZero
                ? `2026 did not confirm: all ${s.r2026.length} primary 2026 intervals include zero.`
                : `2026 confirmed only in part: ${inc2026} of ${s.r2026.length} primary 2026 intervals include zero.`}
            </li>
            {pitchersBetter || hittersNull ? (
              <li>
                Illustrative picks: {pitchersBetter ? 'better pitcher forecasts picked pitchers who saved more runs every season' : ''}
                {pitchersBetter && hittersNull ? '; ' : ''}
                {hittersNull ? 'hitter selections did not improve' : ''}.
              </li>
            ) : null}
            <li>No 2027 forecasts are published.</li>
          </ul>
        </div>
      </div>
      <p className="muted small" style={{ marginTop: 12, marginBottom: 0 }}>
        <a href={hrefFor('/targets')}>Question 2 evidence</a> · <a href={hrefFor('/methods')}>Methods, tiers and sources</a>
      </p>
    </div>
  );
}
