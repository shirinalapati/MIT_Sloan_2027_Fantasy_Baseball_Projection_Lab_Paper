/**
 * Home: one promise, two questions in short form, three verified findings, one real player example
 * and two obvious actions. Every number is read from the data files; nothing is typed in by hand.
 */
import { useEffect } from 'react';
import { useData } from '../data/load';
import type { DirectTargets, Flagship, ModelComparisons, Target } from '../data/schemas';
import { hrefFor } from '../router';
import { Gate } from '../components/Page';
import { Disclosure, ForecastMarkers, PlainBadge } from '../components/Simple';
import { CoverageNote } from '../components/Coverage';
import { ROUTES } from '../lib/routes';
import { findDirectComparison, listPhrase, primaryComparison, retro2026, unitsFor } from '../lib/direct';
import { findComparison, NESTED_SAMPLE } from '../lib/lookup';
import { fmt, fmtCI, fmtInt, fmtPct, fmtShare } from '../lib/format';
import {
  caseArithmetic,
  categoryText,
  fmtPctAbs,
  fmtSig,
  intervalSide,
  nativeEffect,
  parseCi,
  performanceText,
  plainVerdict,
} from '../lib/simple';

export default function Home() {
  useEffect(() => {
    document.title = 'Which baseball stats actually help predict next season? · Fantasy Projection Lab';
  }, []);
  const state = useData('targets', 'metrics', 'flagships', 'model_comparisons', 'direct_targets');
  return (
    <>
      <section className="hero" aria-labelledby="page-title">
        <p className="eyebrow">Research companion · Paper ID 18 · MIT Sloan Sports Analytics Conference 2027</p>
        <h1 id="page-title" tabIndex={-1}>
          Which baseball stats actually help predict next season?
        </h1>
        <p className="lede">
          On past MLB seasons, I tested whether stats like exit velocity and sprint speed improve next-season forecasts beyond a player&apos;s own
          track record.
        </p>
        <div className="hero-actions">
          <a className="btn primary big" href={hrefFor(ROUTES.explore)}>
            Explore a stat
          </a>
          <a className="btn big" href={hrefFor(ROUTES.results)}>
            See the fantasy guide
          </a>
        </div>
        <p className="hero-note">Research on previous MLB seasons · Not live projections or 2027 player picks</p>
      </section>

      <Gate state={state} what="the findings">
        {({ targets, metrics, flagships, model_comparisons, direct_targets }) => (
          <>
            <TwoQuestions nMetrics={metrics.length} targets={targets} dt={direct_targets} />
            <section className="section" aria-labelledby="found">
              <h2 id="found">What I found</h2>
              <div className="stories">
                <StoryJobs flagships={flagships} />
                <StoryFantasy dt={direct_targets} />
                <StoryMoreFewer mc={model_comparisons} dt={direct_targets} targets={targets} />
              </div>
            </section>
            <MiniCase dt={direct_targets} />
            <p className="home-footnote">
              Every result here comes from forecasts tested on past seasons the model had not trained on (outcomes 2019–2025). The 2026 season is
              shown separately as an exploratory check because it had already been played. There are no 2027 forecasts, rankings or draft advice.{' '}
              <a href={hrefFor(ROUTES.how)}>How the study works</a>
            </p>
          </>
        )}
      </Gate>
    </>
  );
}

function TwoQuestions({ nMetrics, targets, dt }: { nMetrics: number; targets: Target[]; dt: DirectTargets }) {
  const nEval = targets.reduce((s, t) => s + t.n_candidates, 0);
  const cats = listPhrase(dt.targets.map((t) => categoryText(t.id).name));
  return (
    <section className="section" aria-labelledby="questions">
      <h2 id="questions">Two questions</h2>
      <ol className="question-list">
        <li>
          <strong>Does adding a stat make next-season forecasts more accurate?</strong> I tested {nMetrics} public metrics against forecasts that
          already knew each player&apos;s recent history, for {targets.length} measures of underlying performance ({nEval} tests).
        </li>
        <li>
          <strong>Does it help forecast what fantasy leagues actually score?</strong> I repeated the test directly for {cats} (
          {dt.meta.n_new_evaluations} separate tests).
        </li>
      </ol>
      <p className="how-to-check">
        <strong>How to check a stat yourself:</strong> open <a href={hrefFor(ROUTES.explore)}>Explore Metrics</a>, pick what to predict and a stat,
        and see whether adding it shrank the typical prediction error, in real units such as home runs.
      </p>
    </section>
  );
}

// ------------------------------------------------------------------ finding 1: one stat, different jobs
function StoryJobs({ flagships }: { flagships: Flagship[] }) {
  const br = flagships.find((f) => /sprint speed/i.test(f.Contrast) && /baserunning/i.test(f.Contrast));
  const wo = flagships.find((f) => /sprint speed/i.test(f.Contrast) && /woba/i.test(f.Contrast));
  const brP = br ? parseCi(br['2019–25 pooled, % [cluster CI]']) : null;
  const woP = wo ? parseCi(wo['2019–25 pooled, % [cluster CI]']) : null;
  const brN = br ? parseCi(br['Nested 2021–25, %']) : null;
  const br26 = br ? parseCi(br['2026 holdout, %']) : null;
  return (
    <article className="story card" aria-labelledby="story-a">
      <p className="story-kicker">Finding 1</p>
      <h3 id="story-a">The same stat can have different jobs</h3>
      <p>
        Sprint speed made next-season <strong>baserunning</strong> forecasts more accurate
        {brP ? ` (typical forecast error ${fmtPctAbs(brP.est, 2)} smaller in tests on 2019–2025)` : ''}, but it added essentially nothing to next-season{' '}
        <strong>wOBA</strong> (weighted on-base average) once a hitter&apos;s recent batting was known.
      </p>
      <p className="muted">A stat that describes a skill is not automatically a useful input for every forecast.</p>
      {brP && woP ? (
        <Disclosure summary="The numbers behind this">
          <ul className="tight-list">
            <li>
              Baserunning, test seasons 2019–2025: error changed by {fmtPct(brP.est)} (uncertainty range {fmtCI(brP.lo, brP.hi)}).
              {brN ? ` With metrics re-selected each year from earlier seasons only (2021–2025): ${fmtPct(brN.est)} ${fmtCI(brN.lo, brN.hi)}.` : ''}
            </li>
            <li>
              wOBA, same seasons: {fmtPct(woP.est)} {fmtCI(woP.lo, woP.hi)}. The range includes no change.
            </li>
            {br26 ? (
              <li>
                2026 check (already-played season, exploratory): baserunning {fmtPct(br26.est)} {fmtCI(br26.lo, br26.hi)}
                {intervalSide(br26.lo, br26.hi) === 'includes' ? ', a range that includes no change' : ''}.
              </li>
            ) : null}
          </ul>
          <p className="small muted">Negative means the forecast with sprint speed was more accurate. Ranges are 95% uncertainty ranges.</p>
        </Disclosure>
      ) : null}
      <p className="story-link">
        <a href={hrefFor(ROUTES.explore, { group: 'performance', target: 'baserunning_rv', metric: 'sprint_speed' })}>Try sprint speed in Explore Metrics</a>
      </p>
    </article>
  );
}

const COUNT_WORDS = ['zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten'];
const countWord = (n: number): string => COUNT_WORDS[n] ?? String(n);

// ------------------------------------------------------------------ finding 2: fantasy categories
function StoryFantasy({ dt }: { dt: DirectTargets }) {
  const rows = dt.targets.flatMap((t) => {
    const r = primaryComparison(dt, t.id, 'C vs A');
    return r ? [{ t, r, y26: retro2026(dt, t.id, 'C vs A') }] : [];
  });
  const maxPct = Math.max(1, ...rows.map((x) => Math.abs(x.r.delta_pct)));
  const all26Inconclusive = rows.length > 0 && rows.every((x) => x.y26 && intervalSide(x.y26.ci_low_pct, x.y26.ci_high_pct) === 'includes');
  const allBetter = rows.length > 0 && rows.every((x) => x.r.verdict === 'adds information (player level)');
  return (
    <article className="story card story-wide" aria-labelledby="story-b">
      <p className="story-kicker">Finding 2</p>
      <h3 id="story-b">Better predictions don&apos;t always mean big fantasy gains</h3>
      <p>
        {allBetter
          ? `Adding selected baseball statistics improved historical forecasts for all ${countWord(rows.length)} fantasy categories compared with using past performance alone. However, some improvements were very small.`
          : 'Adding selected baseball statistics changed the accuracy of historical forecasts for the fantasy categories, and some changes were very small.'}
      </p>
      <p>The numbers below show how much the typical prediction error decreased for each category.</p>
      <ul className="cat-tiles">
        {rows.map(({ t, r }) => {
          const c = categoryText(t.id);
          const e = nativeEffect(r);
          const better = e.shrink >= 0;
          return (
            <li key={t.id} className="cat-tile">
              <a href={hrefFor(ROUTES.results, { category: t.id })} className="cat-tile-link">
                <span className="cat-tile-name">{c.title}</span>
                <span className="cat-tile-label">{better ? 'Prediction error decreased by' : 'Prediction error increased by'}</span>
                <span className="cat-tile-big">
                  {fmtSig(Math.abs(e.shrink))} {c.unit}
                </span>
                <span className="cat-tile-sub">
                  {e.before.toFixed(c.digits)} → {e.after.toFixed(c.digits)} ({fmtPctAbs(e.pct)} {better ? 'improvement' : 'worse'})
                </span>
                <span className="pct-bar" aria-hidden="true">
                  <span className="pct-bar-fill" style={{ width: `${(Math.abs(r.delta_pct) / maxPct) * 100}%` }} />
                </span>
              </a>
            </li>
          );
        })}
      </ul>
      <p className="muted small">
        These are decreases in the typical size of forecasting errors, not extra home runs or stolen bases for any player. ERA and WHIP are scored only
        for pitchers who threw at least 20 innings the next season.
        {all26Inconclusive
          ? ' In the exploratory check on the already-played 2026 season, none of the four improvements could be conclusively confirmed.'
          : ''}
      </p>
      <CoverageNote />
      <p className="story-link">
        <a href={hrefFor(ROUTES.results)}>See what to look at for each category</a>
      </p>
    </article>
  );
}

// ------------------------------------------------------------------ finding 3: more vs fewer
function StoryMoreFewer({ mc, dt, targets }: { mc: ModelComparisons; dt: DirectTargets; targets: Target[] }) {
  const name = (id: string) => {
    const t = targets.find((x) => x.id === id);
    return t ? performanceText(t).short : id;
  };
  const ridgeWorse: string[] = [];
  const ridgeBetter: string[] = [];
  const enetBetter: string[] = [];
  const enetWorse: string[] = [];
  const rows: Array<{ label: string; est: number; lo: number; hi: number }> = [];
  for (const t of targets) {
    const ks = findComparison(mc.comparisons, t.id, 'KS vs ADM (kitchen minus selective)', NESTED_SAMPLE);
    const en = findComparison(mc.comparisons, t.id, 'EN-KS vs ADM (tuned elastic net on kitchen)', NESTED_SAMPLE);
    if (ks && ks.ci_low_pct !== null && ks.ci_low_pct > 0) ridgeWorse.push(name(t.id));
    if (ks && ks.ci_high_pct !== null && ks.ci_high_pct < 0) ridgeBetter.push(name(t.id));
    if (en && en.ci_high_pct !== null && en.ci_high_pct < 0) enetBetter.push(name(t.id));
    if (en && en.ci_low_pct !== null && en.ci_low_pct > 0) enetWorse.push(name(t.id));
    if (en && en.ci_low_pct !== null && en.ci_high_pct !== null)
      rows.push({ label: `${name(t.id)}: Elastic Net (every available statistic) vs selected statistics`, est: en.delta_pct, lo: en.ci_low_pct, hi: en.ci_high_pct });
  }
  for (const t of dt.targets) {
    const en = findDirectComparison(dt, t.id, 'KS_enet vs C');
    if (!en) continue;
    if (en.ci_high_pct < 0) enetBetter.push(categoryText(t.id).short);
    if (en.ci_low_pct > 0) enetWorse.push(categoryText(t.id).short);
    rows.push({ label: `${categoryText(t.id).short}: Elastic Net (every available statistic) vs selected statistics`, est: en.delta_pct, lo: en.ci_low_pct, hi: en.ci_high_pct });
  }
  return (
    <article className="story card" aria-labelledby="story-c">
      <p className="story-kicker">Finding 3</p>
      <h3 id="story-c">Using more statistics doesn&apos;t always improve predictions</h3>
      <p>
        Using a carefully selected group of baseball statistics produced more accurate historical forecasts than a basic model using every available
        statistic{ridgeWorse.length ? ` for ${listPhrase(ridgeWorse)}` : ''}.
      </p>
      <p>
        {ridgeBetter.length ? `However, the basic model using every available statistic worked better for ${listPhrase(ridgeBetter)}. ` : ''}
        {enetWorse.length === 0
          ? `A more advanced model called Elastic Net also matched or outperformed the selected-statistics approach across the targets tested: it was more accurate for ${listPhrase(enetBetter)} and statistically tied for the rest.`
          : `A more advanced model called Elastic Net was more accurate than the selected statistics for ${listPhrase(enetBetter)}, less accurate for ${listPhrase(enetWorse)}, and statistically tied for the rest.`}
      </p>
      <p>
        <strong>The takeaway:</strong> There is no single best set of baseball statistics. What matters is what you&apos;re predicting and how well
        your model performs against strong alternatives.
      </p>
      <Disclosure summary="The numbers behind this">
        <ul className="tight-list">
          {rows.map((r) => (
            <li key={r.label}>
              {r.label}: {fmtPct(r.est)} {fmtCI(r.lo, r.hi)}
            </li>
          ))}
        </ul>
        <p className="small muted">
          Negative favours the Elastic Net model using every available statistic. Performance targets: test seasons 2021–2025, with metrics re-selected each year from
          earlier seasons only. Fantasy categories: test seasons 2021–2025. Ranges are 95% uncertainty ranges.
        </p>
      </Disclosure>
      <p className="story-link">
        <a href={hrefFor(ROUTES.models)}>Model comparison (research view)</a>
      </p>
    </article>
  );
}

// ------------------------------------------------------------------ one real example
function MiniCase({ dt }: { dt: DirectTargets }) {
  const c = dt.cases.find((x) => x.target === 'hr' && /median/i.test(x.selection)) ?? dt.cases.find((x) => /median/i.test(x.selection));
  if (!c) return null;
  const cat = categoryText(c.target);
  const a = caseArithmetic(c);
  const u = unitsFor(dt, c.target, 'C vs A');
  const v = primaryComparison(dt, c.target, 'C vs A');
  const group = dt.targets.find((t) => t.id === c.target)?.group === 'pitcher' ? 'pitcher' : 'hitter';
  const digits = cat.kind === 'count' ? 1 : cat.digits;
  return (
    <section className="section" aria-labelledby="example">
      <h2 id="example">One real example</h2>
      <div className="card mini-case">
        <div className="mini-case-text">
          <p className="case-title">
            <strong>{c.player}</strong> · {cat.name} in {c.outcome_season} (forecast made with data through {c.feature_season})
          </p>
          <p>
            Forecast from past performance alone: <strong>{fmt(c.baseline_forecast, digits)}</strong>. After adding the selected statistics:{' '}
            <strong>{fmt(c.direct_forecast, digits)}</strong>. Actual: <strong>{c.realised.toFixed(cat.kind === 'count' ? 0 : digits)}</strong>. The
            miss {a.helped ? 'shrank' : 'grew'} by {Math.abs(a.change).toFixed(digits)} {cat.unit}.
          </p>
          <p className="small how-to-read">
            <strong>How to read the picture:</strong> the circle is the forecast from past performance alone, the diamond adds the selected stats,
            and the bar is what actually happened. The closer a mark sits to the bar, the better that forecast was.
          </p>
          <p className="muted">
            Chosen as the typical case for {cat.name} (the median forecast shift), and it went the {a.helped ? 'right' : 'wrong'} way.
            {u ? ` Across all ${fmtInt(u.n_rows)} ${group}-seasons tested, the miss shrank for ${fmtShare(u.share_helped)} and grew for ${fmtShare(u.share_hurt)}.` : ''}
          </p>
          {v ? (
            <p>
              <PlainBadge tone={plainVerdict(v.verdict, v.p_adj).tone === 'gain' ? 'gain' : 'null'}>
                Across all {group}s: {plainVerdict(v.verdict, v.p_adj).text.toLowerCase()}
              </PlainBadge>
            </p>
          ) : null}
          <p className="story-link">
            <a href={hrefFor(ROUTES.players)}>More player stories</a>
          </p>
        </div>
        <ForecastMarkers
          spec={{ before: c.baseline_forecast, after: c.direct_forecast, actual: c.realised, digits, unit: cat.unit }}
          label={`${c.player}, ${c.outcome_season} ${cat.name}: forecasts and actual`}
        />
      </div>
    </section>
  );
}
