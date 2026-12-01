/**
 * Fantasy Results (Question 2's public landing): four category cards, then one category story in
 * three layers — plain answer and one zero-based chart; one-click detail; full research numbers.
 */
import { useData } from '../data/load';
import type { DirectTargets, DtTarget } from '../data/schemas';
import { hrefFor, setParams, useRoute } from '../router';
import { Callout, Gate, PageHead } from '../components/Page';
import { Disclosure, ErrorBars, Facts, ForecastMarkers, PlainBadge, SourceList } from '../components/Simple';
import { HdMark } from '../components/Direct';
import { ROUTES } from '../lib/routes';
import {
  admittedFor,
  admittedUnion,
  attritionRange,
  findDirectComparison,
  isHistoryDerivative,
  perSeasonFor,
  primaryComparison,
  retro2026,
  sourceRefs,
  unitsFor,
  zeroShareRange,
} from '../lib/direct';
import { fmtCI, fmtInt, fmtP, fmtPct, fmtShare } from '../lib/format';
import {
  baselineInputText,
  caseArithmetic,
  caseSelectionText,
  categoryText,
  fmtPctAbs,
  fmtRange,
  fmtSig,
  intervalSide,
  nativeEffect,
  nearThresholdNote,
  plainVerdict,
  reading2026,
} from '../lib/simple';

const MODEL_PLAIN = {
  A: 'Past performance only',
  B: 'Through the performance forecast',
  C: 'Past performance + selected baseball statistics',
  KS_enet: 'Every available statistic (tuned elastic net)',
} as const;

export default function FantasyResults() {
  const state = useData('direct_targets', 'metrics');
  const route = useRoute();
  return (
    <>
      <PageHead eyebrow="Fantasy results · Question 2" title="Do better stats predict fantasy categories better?">
        <p className="lede">
          I tested four of the ten standard 5×5 rotisserie categories directly: home runs, stolen bases, ERA and WHIP. For each, three ways of
          forecasting next season were compared on exactly the same players.
        </p>
        <p className="small muted">
          Wins, runs, RBI, strikeouts, saves and batting average were not tested directly, and neither were points leagues. All results are from
          past seasons; there are no 2027 forecasts.
        </p>
      </PageHead>
      <Gate state={state} what="fantasy results">
        {({ direct_targets: dt, metrics }) => {
          const ids = dt.targets.map((t) => t.id);
          const requested = route.params.get('category') ?? route.params.get('target') ?? 'hr';
          const sel = ids.includes(requested) ? requested : ids[0];
          const target = dt.targets.find((t) => t.id === sel);
          const metricName = (id: string) => metrics.find((m) => m.id === id)?.description ?? id;
          return (
            <>
              <ThreeWays />
              <section className="section" aria-labelledby="cats-h">
                <h2 id="cats-h">Pick a category</h2>
                <div className="cat-cards" role="group" aria-label="Fantasy category">
                  {dt.targets.map((t) => (
                    <CategoryCard key={t.id} dt={dt} t={t} selected={t.id === sel} />
                  ))}
                </div>
              </section>
              {target ? <CategoryStory dt={dt} t={target} metricName={metricName} /> : <p>Not evaluated yet.</p>}
              <Callout kind="note" title="An earlier, exploratory analysis">
                <p style={{ margin: 0 }}>
                  Before this direct test, an exploratory bridge fed the six performance forecasts (wOBA, FIP, baserunning, fielding and WAR) into ten
                  fantasy categories. It used a different design and population, so it is kept as a separate research page rather than mixed with
                  these results. <a href={hrefFor(ROUTES.bridge)}>Earlier exploratory bridge</a>
                </p>
              </Callout>
            </>
          );
        }}
      </Gate>
    </>
  );
}

function ThreeWays() {
  return (
    <section className="section" aria-labelledby="three-h">
      <h2 id="three-h">Three ways to forecast a category</h2>
      <ol className="three-ways">
        <li>
          <span className="way-tag">A</span>
          <span>
            <strong>{MODEL_PLAIN.A}.</strong> The category&apos;s own recent history, expected playing time, age, role and park.
          </span>
        </li>
        <li>
          <span className="way-tag">B</span>
          <span>
            <strong>{MODEL_PLAIN.B}.</strong> First forecast underlying performance (wOBA, baserunning value or FIP) from the original study, then
            use that forecast to predict the category.
          </span>
        </li>
        <li>
          <span className="way-tag">C</span>
          <span>
            <strong>{MODEL_PLAIN.C}.</strong> Add the statistics that passed my prediction tests, chosen each year using earlier seasons only.
          </span>
        </li>
      </ol>
    </section>
  );
}

function CategoryCard({ dt, t, selected }: { dt: DirectTargets; t: DtTarget; selected: boolean }) {
  const c = categoryText(t.id);
  const r = primaryComparison(dt, t.id, 'C vs A');
  const y = retro2026(dt, t.id, 'C vs A');
  return (
    <button
      type="button"
      className={`cat-card${selected ? ' selected' : ''}`}
      aria-pressed={selected}
      onClick={() => setParams({ category: t.id, target: null })}
    >
      <span className="cat-card-name">{c.title}</span>
      {r ? (
        <>
          <span className="cat-card-big">{fmtPctAbs(r.delta_pct)} less error</span>
          <span className="cat-card-sub">
            typical miss {r.rmse_b.toFixed(c.digits)} → {r.rmse_a.toFixed(c.digits)} {c.unit}
          </span>
          <span className="cat-card-line">{plainVerdict(r.verdict, r.p_adj).text} (2021–2025)</span>
          {y ? <span className="cat-card-line muted">2026 check: {intervalSide(y.ci_low_pct, y.ci_high_pct) === 'includes' ? 'inconclusive' : 'directional only'}</span> : null}
        </>
      ) : (
        <span className="cat-card-sub">Not evaluated yet</span>
      )}
    </button>
  );
}

function CategoryStory({ dt, t, metricName }: { dt: DirectTargets; t: DtTarget; metricName: (id: string) => string }) {
  const c = categoryText(t.id);
  const ca = primaryComparison(dt, t.id, 'C vs A');
  const ba = primaryComparison(dt, t.id, 'B vs A');
  const cb = primaryComparison(dt, t.id, 'C vs B');
  const en = findDirectComparison(dt, t.id, 'KS_enet vs C');
  const hy = findDirectComparison(dt, t.id, 'D vs C');
  const a2 = findDirectComparison(dt, t.id, 'A2 vs A');
  const y26 = retro2026(dt, t.id, 'C vs A');
  const units = unitsFor(dt, t.id, 'C vs A');
  const seasons = perSeasonFor(dt, t.id, 'C vs A').filter((p) => !p.exploratory);
  const admitted = admittedFor(dt, t.id);
  const union = admittedUnion(admitted);
  const attr = attritionRange(dt);
  const zeros = zeroShareRange(dt, t);
  const kase = dt.cases.find((x) => x.target === t.id && /median/i.test(x.selection));
  if (!ca) return <p>Not evaluated yet.</p>;
  const e = nativeEffect(ca);
  const v = plainVerdict(ca.verdict, ca.p_adj);
  const groupWord = t.group === 'pitcher' ? 'pitcher' : 'hitter';

  const cbText = cb
    ? cb.verdict === 'adds information (player level)'
      ? `Going direct beat going through the ${t.bridge_label}: ${fmtPctAbs(cb.delta_pct)} less error, better in ${cb.seasons_improved} of ${cb.n_seasons} seasons. This is the clearest case where the direct route won.`
      : cb.verdict === 'worse (player level)'
        ? `Going through the ${t.bridge_label} was more accurate than going direct.`
        : `Going direct and going through the ${t.bridge_label} were statistically tied (difference ${fmtPct(cb.delta_pct)}, range ${fmtCI(cb.ci_low_pct, cb.ci_high_pct)}).`
    : null;
  const enText = en
    ? intervalSide(en.ci_low_pct, en.ci_high_pct) === 'below'
      ? `Reality check: a well-tuned model using every available statistic was more accurate than the selected statistics (${fmtPctAbs(en.delta_pct)} less error). Selecting statistics buys a short, auditable list of inputs here, not extra accuracy.`
      : intervalSide(en.ci_low_pct, en.ci_high_pct) === 'above'
        ? `Reality check: a well-tuned model using every available statistic was less accurate than the selected statistics.`
        : `Reality check: a well-tuned model using every available statistic was statistically tied with the selected statistics (${fmtPct(en.delta_pct)}, range ${fmtCI(en.ci_low_pct, en.ci_high_pct)}).`
    : null;

  const bars = [
    { key: 'A', label: MODEL_PLAIN.A, value: ca.rmse_b, valueText: `${ca.rmse_b.toFixed(c.digits)} ${c.unit}` },
    ...(ba ? [{ key: 'B', label: MODEL_PLAIN.B, sub: `via the ${t.bridge_label}`, value: ba.rmse_a, valueText: `${ba.rmse_a.toFixed(c.digits)} ${c.unit}` }] : []),
    { key: 'C', label: MODEL_PLAIN.C, value: ca.rmse_a, valueText: `${ca.rmse_a.toFixed(c.digits)} ${c.unit}`, emphasis: true },
    ...(en ? [{ key: 'E', label: MODEL_PLAIN.KS_enet, sub: 'reality check', value: en.rmse_a, valueText: `${en.rmse_a.toFixed(c.digits)} ${c.unit}` }] : []),
  ];

  const primaryRows = [ca, ba, cb].filter((x): x is NonNullable<typeof x> => !!x);
  const sources = sourceRefs(dt, ['comparisons', 'units', 'retrospective_2026', 'per_season', 'admitted', 'cases']);

  return (
    <section className="section category-story" aria-labelledby="story-h">
      <h2 id="story-h">{c.title}</h2>
      <p className="answer">
        {v.tone === 'gain'
          ? `Adding the selected baseball statistics made ${c.adj} forecasts more accurate: the typical miss shrank from ${e.before.toFixed(c.digits)} to ${e.after.toFixed(c.digits)} ${c.unit}, about ${fmtSig(e.shrink)} ${c.unit} smaller (${fmtPctAbs(e.pct)} less error).`
          : `I couldn't establish a reliable improvement for ${c.name}: the typical miss went from ${e.before.toFixed(c.digits)} to ${e.after.toFixed(c.digits)} ${c.unit}.`}
      </p>
      <p className="muted">
        That is a change in the typical size of forecast errors across {fmtInt(ca.n_rows)} {groupWord}-seasons, not extra {c.name} for any player
        {c.kind === 'count' && e.shrink < 0.1 ? '. In practical terms the gain is tiny' : ''}.
      </p>
      <p>
        <PlainBadge tone={v.tone === 'harm' ? 'harm' : v.tone}>{v.text}</PlainBadge>{' '}
        <span className="uncertainty">
          Uncertainty range {fmtRange(ca.ci_low_pct, ca.ci_high_pct)}; better in {ca.seasons_improved} of {ca.n_seasons} test seasons (2021–2025).
          {ca.verdict === 'adds information (player level)' ? ' It held up after accounting for the 12 main comparisons I tested.' : ''}
        </span>
      </p>

      <div className="story-grid">
        <ErrorBars
          title={`Typical forecast miss for ${c.name}, 2021–2025`}
          subtitle={`Same ${fmtInt(ca.n_rows)} ${groupWord}-seasons for every forecast (RMSE, ${c.unit})`}
          bars={bars}
          unit={c.unit}
        />
        <div className="story-reading">
          <h3>What the comparison shows</h3>
          <ul className="reading-list">
            {ba ? (
              <li>
                The performance-forecast route also beat past performance alone ({fmtPctAbs(ba.delta_pct)} less error;{' '}
                {plainVerdict(ba.verdict, ba.p_adj).text.toLowerCase()}).
              </li>
            ) : null}
            {cbText ? <li>{cbText}</li> : null}
            {enText ? <li>{enText}</li> : null}
          </ul>
        </div>
      </div>

      <div className="card season-2026" aria-labelledby="y26-h">
        <h3 id="y26-h">2026 check (exploratory)</h3>
        {y26 ? (
          <p>
            In 2026, a season that had already been played and partly inspected, the change was {fmtPct(y26.delta_pct)} (range{' '}
            {fmtCI(y26.ci_low_pct, y26.ci_high_pct)}, {fmtInt(y26.n_rows)} {groupWord}s). {reading2026(y26)} One season cannot confirm or overturn
            the 2021–2025 result, and no p-value is reported for it.
          </p>
        ) : (
          <p>No 2026 row was exported for this category.</p>
        )}
      </div>

      {kase ? <StoryCase t={t} kase={kase} /> : null}

      <Disclosure summary="More detail: seasons, inputs and who is included">
        <Facts
          items={[
            ['What was predicted', `${t.definition}. Unit: ${c.unitLong}.`],
            [
              'Who is included',
              t.group === 'pitcher'
                ? `Pitchers who met the original study's innings rule in the forecast season. ${c.short} is only defined if the pitcher threw at least 20 innings the next season${
                    attr ? `; ${fmtShare(attr.min)}–${fmtShare(attr.max)} of the pool did not and are left out of the accuracy test each season` : ''
                  }. So these results describe pitchers who kept pitching, not every pitcher on draft day.`
                : `Hitters with at least 150 plate appearances in the forecast season. Players who did not play the next season count as zero, so they stay in the test${
                    zeros ? ` (${fmtShare(zeros.min)}–${fmtShare(zeros.max)} of the pool recorded zero ${c.short} in an outcome season)` : ''
                  }.`,
            ],
            ['Error weighting', t.weights === 'unweighted' ? 'Every player-season counts equally.' : `Weighted by ${t.weights}.`],
            [
              'Season by season',
              seasons.length ? seasons.map((s) => `${s.season}: ${fmtPct(s.delta_pct)}`).join(' · ') : 'Not exported.',
            ],
            [
              'How much forecasts moved',
              units
                ? `Adding the stats moved the typical player's forecast by ${units.abs_shift_median.toFixed(c.digits)} ${c.unit} (median). The miss shrank for ${fmtShare(units.share_helped)} of player-seasons and grew for ${fmtShare(units.share_hurt)}${
                    units.share_unchanged > 0.01 ? `; ${fmtShare(units.share_unchanged)} were unchanged because no additional statistic was selected in some windows` : ''
                  }.`
                : 'Not exported.',
            ],
            ['What past performance included', `${t.baseline_features.map(baselineInputText).join('; ')}.`],
            [
              'Statistics selected (any window)',
              union.length ? (
                <span>
                  {union.map((m, i) => (
                    <span key={m}>
                      {i ? ', ' : ''}
                      {metricName(m)}
                      {isHistoryDerivative(dt, t.id, m) ? <HdMark /> : null}
                    </span>
                  ))}
                  {union.some((m) => isHistoryDerivative(dt, t.id, m)) ? (
                    <span className="small muted"> († re-expresses the category&apos;s own history, so it is not counted as a new discovery.)</span>
                  ) : null}
                </span>
              ) : (
                'None'
              ),
            ],
            [
              'Selected together, not one at a time',
              'The gain above belongs to the whole set of selected statistics used together. It cannot be credited to any single statistic.',
            ],
            ...(hy
              ? ([
                  [
                    'Bridge + selected statistics together',
                    `Combining routes B and C: ${fmtPct(hy.delta_pct)} versus C alone (${plainVerdict(hy.verdict, hy.p_adj).text.toLowerCase()}).`,
                  ],
                ] as Array<[string, string]>)
              : []),
            ...(a2
              ? ([
                  [
                    'Why the baseline matters',
                    `A simpler two-year history baseline was ${fmtPctAbs(a2.delta_pct)} ${a2.delta_pct > 0 ? 'less' : 'more'} accurate than the one used here (${plainVerdict(a2.verdict, a2.p_adj).text.toLowerCase()}). A weak baseline would have made the added stats look better than they are.`,
                  ],
                ] as Array<[string, string]>)
              : []),
            ['What the model misses', t.what_it_misses],
            ['Why this category', t.why_chosen],
          ]}
        />
      </Disclosure>

      <Disclosure summary="Full research details">
        <div className="table-scroll" role="region" aria-label={`Registered comparisons for ${c.short}`} tabIndex={0}>
          <table>
            <caption className="sr-only">Registered primary comparisons for {c.short}, pooled 2021–2025</caption>
            <thead>
              <tr>
                <th scope="col">Comparison</th>
                <th scope="col" className="num">
                  ΔRMSE %
                </th>
                <th scope="col" className="num">
                  95% CI
                </th>
                <th scope="col" className="num">
                  RMSE (second → first)
                </th>
                <th scope="col" className="num">
                  Adjusted p
                </th>
                <th scope="col" className="num">
                  Seasons better
                </th>
                <th scope="col" className="num">
                  Rows / players
                </th>
              </tr>
            </thead>
            <tbody>
              {[...primaryRows, ...(en ? [en] : [])].map((r) => (
                <tr key={r.comparison}>
                  <th scope="row">
                    {r.comparison} ({r.family})
                  </th>
                  <td className="num">{fmtPct(r.delta_pct)}</td>
                  <td className="num">{fmtCI(r.ci_low_pct, r.ci_high_pct)}</td>
                  <td className="num">
                    {r.rmse_b.toFixed(c.digits + 1)} → {r.rmse_a.toFixed(c.digits + 1)}
                  </td>
                  <td className="num">
                    {fmtP(r.p_adj)} {r.adjustment ? <span className="muted small">({r.adjustment})</span> : null}
                  </td>
                  <td className="num">
                    {r.seasons_improved} of {r.n_seasons}
                  </td>
                  <td className="num">
                    {fmtInt(r.n_rows)} / {fmtInt(r.n_players)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {nearThresholdNote(primaryRows) ? <p className="small">{nearThresholdNote(primaryRows)}</p> : null}
        <p className="small muted">
          ΔRMSE is a percentage of the second-named model&apos;s error; negative favours the first-named model. A = past performance only, B = through
          the {t.bridge_label}, C = selected statistics, KS_enet = every available statistic with a tuned elastic net. {dt.meta.multiplicity} {dt.meta.interval}
        </p>
        <p className="small muted">
          Past-performance input codes: <code>{t.baseline_features.join(', ')}</code>. Simple two-year baseline (sensitivity check):{' '}
          <code>{t.simple_baseline_features.join(', ')}</code>.
        </p>
        <SourceList sources={sources} />
        <p>
          <a href={hrefFor(ROUTES.fantasyDetails, { target: t.id })}>Open the complete research view for {c.short}</a> (all secondary, sensitivity and
          post hoc comparisons, cohorts, attrition and the selection exercise).
        </p>
      </Disclosure>
    </section>
  );
}

function StoryCase({ t, kase }: { t: DtTarget; kase: DirectTargets['cases'][number] }) {
  const c = categoryText(t.id);
  const a = caseArithmetic(kase);
  const sel = caseSelectionText(kase.selection);
  const digits = c.kind === 'count' ? 1 : c.digits;
  return (
    <div className="card story-case" aria-labelledby="case-h">
      <h3 id="case-h">A real example: {kase.player}</h3>
      <p className="muted small">
        {sel.label}. {sel.note} Forecast made with data through {kase.feature_season}, for {kase.outcome_season}.
      </p>
      <ForecastMarkers
        spec={{ before: kase.baseline_forecast, after: kase.direct_forecast, actual: kase.realised, digits, unit: c.unit }}
        label={`${kase.player}, ${kase.outcome_season} ${c.name}`}
      />
      <p>
        The miss {a.helped ? 'shrank' : 'grew'} from {a.errorBefore.toFixed(digits)} to {a.errorAfter.toFixed(digits)} {c.unit} (
        {a.helped ? 'improved' : 'worsened'}).
        {c.lowerIsBetter ? ` For ${c.name}, lower is better for a fantasy team, but this compares forecast accuracy, not fantasy value.` : ''}
      </p>
      <p className="small">
        <a href={hrefFor(ROUTES.players, { category: t.id })}>More {c.name} cases in Player Stories</a>
      </p>
    </div>
  );
}

