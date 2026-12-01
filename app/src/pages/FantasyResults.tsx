/**
 * Fantasy Results (Question 2's public landing). First the practical guide ("what to look at for each
 * category", built from the exported data by lib/guide.ts), then one category's full result: plain answer,
 * one zero-based chart, the 2026 check, a real case and one-click detail. Exact intervals, p-values, model
 * codes and data sources live only in the research view linked at the bottom ("For researchers").
 */
import { useData } from '../data/load';
import type { DirectTargets, DtTarget } from '../data/schemas';
import { hrefFor, setParams, useRoute } from '../router';
import { Gate, PageHead } from '../components/Page';
import { Disclosure, ErrorBars, Facts, ForecastMarkers, PlainBadge } from '../components/Simple';
import { CoverageNote } from '../components/Coverage';
import { ROUTES } from '../lib/routes';
import { attritionRange, findDirectComparison, listPhrase, perSeasonFor, primaryComparison, retro2026, unitsFor, zeroShareRange } from '../lib/direct';
import { fmtCI, fmtInt, fmtPct, fmtShare } from '../lib/format';
import {
  baselineInputText,
  caseArithmetic,
  caseSelectionText,
  categoryText,
  fmtPctAbs,
  fmtRange,
  fmtSig,
  intervalSide,
  isNearLine,
  nativeEffect,
  plainVerdict,
  reading2026,
} from '../lib/simple';
import { buildGuide, CATEGORY_DEF, EVIDENCE_TEXT, proseName, type CategoryGuide } from '../lib/guide';

const MODEL_PLAIN = {
  A: 'Past performance only',
  B: 'Through the performance forecast',
  C: 'Past performance + selected baseball statistics',
  KS_enet: 'Every available statistic (tuned elastic net)',
} as const;

/** How many "kept in most years" stats a guide card lists before folding the rest into one sentence. */
const GUIDE_LIST_MAX = 5;

export default function FantasyResults() {
  const state = useData('direct_targets');
  const route = useRoute();
  return (
    <>
      <PageHead eyebrow="Fantasy results · Question 2" title="Which stats help forecast fantasy categories?">
        <p className="lede">
          For home runs, stolen bases, ERA and WHIP, I checked which public baseball stats make next-season forecasts more accurate than a
          player&apos;s own past numbers alone, and by how much. Every forecast used only seasons before the one it predicted.
        </p>
        <CoverageNote>
          Runs, RBI, batting average, wins, saves and strikeouts were not tested directly, and neither was points-league scoring. There are no 2027
          projections or player rankings here: I have not built and validated a 2027 forecasting pipeline.
        </CoverageNote>
      </PageHead>
      <Gate state={state} what="fantasy results">
        {({ direct_targets: dt }) => {
          const ids = dt.targets.map((t) => t.id);
          const requested = route.params.get('category') ?? route.params.get('target') ?? 'hr';
          const sel = ids.includes(requested) ? requested : ids[0];
          const target = dt.targets.find((t) => t.id === sel);
          return (
            <>
              <GuideSection dt={dt} sel={sel} />
              {target ? <CategoryStory dt={dt} t={target} ids={ids} /> : <p>Not tested yet.</p>}
            </>
          );
        }}
      </Gate>
    </>
  );
}

function showCategory(id: string, scroll: boolean) {
  setParams({ category: id, target: null });
  if (!scroll) return;
  window.requestAnimationFrame(() => {
    const el = document.getElementById('story-h');
    if (el && typeof el.scrollIntoView === 'function') el.scrollIntoView({ block: 'start' });
  });
}

// ------------------------------------------------------------------ the guide
function GuideSection({ dt, sel }: { dt: DirectTargets; sel: string }) {
  const first = buildGuide(dt, dt.targets[0]?.id ?? 'hr');
  return (
    <section className="section" aria-labelledby="guide-h">
      <h2 id="guide-h">What to look at for each category</h2>
      <p className="muted guide-intro">
        For each category: the stats that kept earning a place in the forecast, popular stats that did not, and how much the forecasts improved.
        The stats were re-chosen every year ({first.windows} times
        {first.firstWindow && first.lastWindow ? `, for ${first.firstWindow}–${first.lastWindow}` : ''}) using only earlier seasons. This is a
        guide to the evidence from past seasons, not a list of players to draft.
      </p>
      <div className="guide-grid">
        {dt.targets.map((t) => (
          <GuideCard key={t.id} dt={dt} t={t} selected={t.id === sel} />
        ))}
      </div>
    </section>
  );
}

function keepInMind(t: DtTarget, g: CategoryGuide): string {
  const c = categoryText(t.id);
  if (t.group === 'hitter') {
    const picks = g.sharedPicks
      ? ` In an illustrative ranking of the top ${g.sharedPicks.topN} hitters by home runs plus steals, adding the stats changed only about ${
          g.sharedPicks.topN - g.sharedPicks.shared
        } of the ${g.sharedPicks.topN} names.`
      : '';
    return `Playing time drives much of the difference in ${c.name} between hitters. Every forecast here projected it the same way, from past plate appearances, so none of these stats tells you who will get more at-bats.${picks}`;
  }
  const broader =
    g.broaderModelBetter && g.broaderModelPct !== null
      ? ` A model given every available statistic was more accurate still (${fmtPctAbs(g.broaderModelPct)} less error than the selected stats), so treat this as a short list of useful signals, not the most accurate model possible.`
      : '';
  return `Only pitchers who threw at least 20 innings the next season are scored, so this describes pitchers who kept pitching.${broader}`;
}

function GuideCard({ dt, t, selected }: { dt: DirectTargets; t: DtTarget; selected: boolean }) {
  const c = categoryText(t.id);
  const g = buildGuide(dt, t.id);
  const shown = g.consistent.slice(0, GUIDE_LIST_MAX);
  const more = g.consistent.slice(GUIDE_LIST_MAX);
  const e = g.effect;
  const tiny = !!e && c.kind === 'count' && e.shrink < 0.1;
  const tone = g.evidence === 'clear' || g.evidence === 'near-line' ? 'gain' : g.evidence === 'worse' ? 'harm' : 'null';
  return (
    <article className={`card guide-card${selected ? ' selected' : ''}`} aria-labelledby={`guide-${t.id}`} data-category={t.id}>
      <h3 id={`guide-${t.id}`}>{c.title}</h3>
      <p className="guide-def small muted">What is forecast: {CATEGORY_DEF[t.id] ?? c.unitLong}, one season ahead.</p>

      <h4 className="guide-h">Stats that helped</h4>
      {shown.length ? (
        <ul className="guide-list">
          {shown.map((s) => (
            <li key={s.id}>
              <span className="guide-stat">{s.name}</span>{' '}
              <span className="guide-count">
                kept in {s.kept} of {s.windows} years
              </span>
            </li>
          ))}
        </ul>
      ) : (
        <p>No stat was kept in at least half the years.</p>
      )}
      {more.length ? <p className="small">Also kept in at least half the years: {listPhrase(more.map((s) => proseName(s.name)))}.</p> : null}
      {g.occasional.length ? (
        <p className="small muted">Kept in fewer than half the years: {listPhrase(g.occasional.map((s) => proseName(s.name)))}.</p>
      ) : null}
      {g.historyEcho.length ? (
        <p className="small muted">
          Also kept, but they mostly repeat the player&apos;s own {c.adj} record, so they are not new information:{' '}
          {listPhrase(g.historyEcho.map((s) => proseName(s.name)))}.
        </p>
      ) : null}

      {g.misses.length ? (
        <>
          <h4 className="guide-h">Popular stats that did not add</h4>
          <ul className="guide-list guide-miss">
            {g.misses.map((m) => (
              <li key={m.id}>
                <span className="guide-stat">{m.name}.</span> {m.reason}
              </li>
            ))}
          </ul>
        </>
      ) : null}

      {e ? (
        <>
          <h4 className="guide-h">How much forecasts improved</h4>
          <p className="guide-effect">
            Typical prediction error: {e.before.toFixed(c.digits)} → {e.after.toFixed(c.digits)} {c.unit}, about {fmtSig(e.shrink)} {c.unit} smaller (
            {fmtPctAbs(e.pct)} less error).{tiny ? ' Tiny in practice.' : ''}
          </p>
          <p>
            <PlainBadge tone={tone}>{EVIDENCE_TEXT[g.evidence]}</PlainBadge>
          </p>
        </>
      ) : null}

      <p className="guide-keep small">
        <strong>Keep in mind:</strong> {keepInMind(t, g)}
      </p>
      <p className="guide-action">
        <button type="button" className="btn small" aria-pressed={selected} onClick={() => showCategory(t.id, true)}>
          {selected ? `Full ${c.short} result shown below` : `See the full ${c.short} result`}
        </button>
      </p>
    </article>
  );
}

// ------------------------------------------------------------------ one category, in full
function HowEachForecast({ bridge }: { bridge: string }) {
  return (
    <Disclosure summary="How each forecast was made">
      <ul className="tight-list">
        <li>
          <strong>{MODEL_PLAIN.A}:</strong> the category&apos;s own recent history, expected playing time, age, role and park.
        </li>
        <li>
          <strong>{MODEL_PLAIN.B}:</strong> first forecast the player&apos;s underlying performance (the {bridge}), then use it to predict the
          category.
        </li>
        <li>
          <strong>{MODEL_PLAIN.C}:</strong> add the statistics that passed my prediction tests, re-chosen each year using earlier seasons only.
        </li>
        <li>
          <strong>{MODEL_PLAIN.KS_enet}:</strong> a reality check that hands one well-tuned model every available statistic at once.
        </li>
      </ul>
    </Disclosure>
  );
}

function CategoryStory({ dt, t, ids }: { dt: DirectTargets; t: DtTarget; ids: string[] }) {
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
  const attr = attritionRange(dt);
  const zeros = zeroShareRange(dt, t);
  const kase = dt.cases.find((x) => x.target === t.id && /median/i.test(x.selection));
  const picker = (
    <div className="chip-row story-picker" role="group" aria-label="Fantasy category">
      <span className="chip-row-label">Show the full result for</span>
      {ids.map((id) => (
        <button key={id} type="button" className={`chip small${id === t.id ? ' selected' : ''}`} aria-pressed={id === t.id} onClick={() => showCategory(id, false)}>
          {categoryText(id).title}
        </button>
      ))}
    </div>
  );
  if (!ca)
    return (
      <section className="section category-story" aria-labelledby="story-h">
        <h2 id="story-h">{c.title}</h2>
        {picker}
        <p>Not tested yet.</p>
      </section>
    );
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

  return (
    <section className="section category-story" aria-labelledby="story-h">
      <h2 id="story-h">{c.title}</h2>
      {picker}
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
          {ca.verdict === 'adds information (player level)'
            ? isNearLine(ca.p_adj)
              ? ' It passed my significance test after accounting for the 12 main comparisons I tested, but only just: if the analysis were rerun with different random draws, a result this borderline could occasionally fail to pass.'
              : ' It held up after accounting for the 12 main comparisons I tested.'
            : ''}
        </span>
      </p>

      <div className="story-grid">
        <ErrorBars
          title={`Typical prediction error for ${c.name}, 2021–2025`}
          subtitle={`How far forecasts typically missed (statisticians call this RMSE), in ${c.unit}. Same ${fmtInt(ca.n_rows)} ${groupWord}-seasons for every forecast; shorter is better.`}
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
          <HowEachForecast bridge={t.bridge_label} />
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
          <p>No 2026 result was exported for this category.</p>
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
                ? `Pitchers who met the original study's innings rule in the season the forecast was made from. ${c.short} is only defined if the pitcher threw at least 20 innings the next season${
                    attr ? `; ${fmtShare(attr.min)}–${fmtShare(attr.max)} of the pool did not and are left out of the accuracy test each season` : ''
                  }. So these results describe pitchers who kept pitching, not every pitcher on draft day.`
                : `Hitters with at least 150 plate appearances in the season the forecast was made from. Players who did not play the next season count as zero, so they stay in the test${
                    zeros ? ` (${fmtShare(zeros.min)}–${fmtShare(zeros.max)} of the pool recorded zero ${c.short} in an outcome season)` : ''
                  }.`,
            ],
            [
              'How players are weighted',
              t.weights === 'unweighted'
                ? 'Every player-season counts equally.'
                : 'Pitchers count in proportion to the innings they threw in the season the forecast was made from.',
            ],
            ['Season by season', seasons.length ? seasons.map((s) => `${s.season}: ${fmtPct(s.delta_pct)}`).join(' · ') : 'Not exported.'],
            [
              'How much forecasts moved',
              units
                ? `Adding the stats moved the typical player's forecast by ${units.abs_shift_median.toFixed(c.digits)} ${c.unit} (median). The miss shrank for ${fmtShare(units.share_helped)} of player-seasons and grew for ${fmtShare(units.share_hurt)}${
                    units.share_unchanged > 0.01 ? `; ${fmtShare(units.share_unchanged)} were unchanged because no additional statistic was selected in some years` : ''
                  }.`
                : 'Not exported.',
            ],
            ['What past performance included', `${t.baseline_features.map(baselineInputText).join('; ')}.`],
            [
              'Selected together, not one at a time',
              'The gain above belongs to the whole set of selected statistics used together. It cannot be credited to any single statistic.',
            ],
            ...(hy
              ? ([
                  [
                    'Both routes together',
                    `Combining the performance-forecast route with the selected statistics: ${fmtPct(hy.delta_pct)} versus the selected statistics alone (${plainVerdict(hy.verdict, hy.p_adj).text.toLowerCase()}).`,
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

      <p className="research-link small">
        <strong>For researchers:</strong> exact intervals, adjusted p-values, model codes, every sensitivity check and the data sources are in the{' '}
        <a href={hrefFor(ROUTES.fantasyDetails, { target: t.id })}>full research view for {c.short}</a>. An earlier exploratory analysis with a
        different design is kept separately in the <a href={hrefFor(ROUTES.bridge)}>earlier exploratory bridge</a>.
      </p>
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
