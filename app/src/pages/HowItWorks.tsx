/**
 * How It Works: a four-step picture of the method, the two questions and why these targets, a short
 * glossary and FAQ, plain limitations, and the gateway to the technical documentation and research views.
 */
import { useData } from '../data/load';
import { hrefFor, useRoute } from '../router';
import { Callout, Gate, PageHead } from '../components/Page';
import { Disclosure } from '../components/Simple';
import { COVERAGE_SENTENCE } from '../components/Coverage';
import { RESEARCH_VIEWS, ROUTES } from '../lib/routes';
import { attritionRange } from '../lib/direct';
import { fmtShare } from '../lib/format';
import { categoryText, performanceText, ROLE_TEXT } from '../lib/simple';

const STEPS = [
  {
    title: 'Start with public past-season data',
    text: 'MLB Stats API, Baseball Savant (Statcast) and Baseball-Reference player-seasons from 2015 onward.',
  },
  {
    title: 'Build a credible history-based forecast',
    text: "Each outcome gets a forecast from the player's own recent history, playing time, age, role and park. Every added stat must beat this.",
  },
  {
    title: 'Test whether added stats improve next-year forecasts',
    text: 'A stat earns a place only if it makes forecasts more accurate on later seasons the model never trained on, consistently, and without duplicating what the model already knew.',
  },
  {
    title: 'Compare methods and show what did and did not generalize',
    text: 'The selected statistics are compared with history-only models and with models that use every available statistic, on identical players, and every null or negative result is kept.',
  },
];

/** Baseball terms first (for readers new to the stats), then the study's own words. */
const BASEBALL_TERMS: Array<[string, string]> = [
  ['ERA (earned-run average)', 'Earned runs a pitcher allows per nine innings. Lower is better.'],
  ['WHIP', 'Walks plus hits a pitcher allows per inning pitched. Lower is better. Innings are counted from outs (180⅓ innings = 541 outs).'],
  ['wOBA (weighted on-base average)', 'One number for how much a hitter helps at the plate per trip, giving each way of reaching base credit for the runs it is worth (a home run counts far more than a walk).'],
  ['FIP (fielding-independent pitching)', 'An ERA-style number built only from what a pitcher controls (strikeouts, walks, hit batters and home runs), leaving out what the fielders behind them do.'],
  ['Stuff+', "My own in-house pitch-quality score (100 = average), built from velocity, movement, spin, extension and location. It is not FanGraphs' Stuff+."],
  ['Exit velocity and sprint speed', 'Statcast measurements: how hard the ball leaves the bat (miles per hour) and how fast a runner runs (feet per second at top speed).'],
  ['bWAR', 'Baseball-Reference wins above replacement. It differs from FanGraphs fWAR.'],
  ['Run value', 'Runs added or saved compared with an average player, here per 100 times on base (baserunning) or 1,000 innings (fielding).'],
];

const GLOSSARY: Array<[string, string]> = [
  [
    'Typical prediction error (RMSE)',
    "How far forecasts typically miss the real number, in the stat's own units (for example, home runs). Smaller is better. Statisticians call it RMSE (root-mean-square error). It is not a player's predicted total.",
  ],
  [
    'Uncertainty range (95% interval)',
    'The range of results consistent with the data. If it includes no change, the improvement is inconclusive. It is not a probability that a claim is true.',
  ],
  ['Past-performance forecast (baseline)', "The forecast built from the player's own history, playing time, age, role and park, before any added stat."],
  [
    'Selected baseball statistics (feature admission)',
    'Statistics that passed my prediction tests for a given forecast: adding them made forecasts of later, unseen seasons clearly and consistently more accurate, without repeating what the forecast already knew.',
  ],
  ['Tested on later seasons (out-of-time)', 'Every forecast is scored on a season after the ones the model was trained on.'],
  [
    'Through the performance forecast (bridge)',
    'First forecast underlying performance (wOBA, baserunning value or FIP), then use that to forecast the fantasy category.',
  ],
  ['Every available statistic (kitchen sink)', 'A model given every eligible additional statistic at once, as a reality check on the shorter selected list.'],
];

export default function HowItWorks() {
  const state = useData('targets', 'direct_targets', 'metrics');
  const route = useRoute();
  const retired = route.params.get('retired') === 'value-lab';
  return (
    <>
      <PageHead eyebrow="How it works" title="How the study works">
        <p className="lede">The method in four steps, the two questions, the words I use, and where to find every technical detail.</p>
      </PageHead>
      {retired ? (
        <Callout kind="note" title="The Value Lab calculator has been retired">
          <p style={{ margin: 0 }}>
            It added up hypothetical, made-up player lines for 5×5 and points scoring. That arithmetic was never a research finding, so it was removed
            from the public site. Its source and tests are archived in the repository (app/archive/value-lab). A small, clearly labelled points example
            now lives in <a href={hrefFor(ROUTES.fantasyBasics)}>How fantasy baseball works</a>.
          </p>
        </Callout>
      ) : null}

      <Callout kind="info" title="New to fantasy baseball?">
        <p style={{ margin: 0 }}>
          <a href={hrefFor(ROUTES.fantasyBasics)}>How fantasy baseball works</a> explains rotisserie, head-to-head category and head-to-head points
          leagues, with small examples you can change. {COVERAGE_SENTENCE}
        </p>
      </Callout>

      <section className="section" aria-labelledby="steps-h">
        <h2 id="steps-h">Four steps</h2>
        <ol className="steps">
          {STEPS.map((s, i) => (
            <li key={s.title} className="step-card">
              <span className="step-num" aria-hidden="true">
                {i + 1}
              </span>
              <h3>{s.title}</h3>
              <p>{s.text}</p>
            </li>
          ))}
        </ol>
      </section>

      <section className="section" aria-labelledby="tests-h">
        <h2 id="tests-h">What it takes for a statistic to be selected</h2>
        <p>
          I tested whether adding a baseball statistic improved predictions of a player&apos;s next season beyond what past performance alone could
          already predict.
        </p>
        <p>
          I checked whether the improvement was large enough to matter, appeared consistently across historical seasons, provided new information
          rather than repeating existing statistics, remained reasonably stable, and was available for enough players. A statistic also had to avoid
          making forecasts worse for most large groups of players.
        </p>
        <p className="small muted">
          The exact thresholds (for example, at least 0.5% less forecast error, and improvement in at least 60% of test seasons unless the uncertainty
          range was entirely below zero) are listed in the <a href={hrefFor(ROUTES.technical)}>technical documentation</a>.
        </p>
      </section>

      <Gate state={state} what="targets">
        {({ targets, direct_targets: dt, metrics }) => {
          const attr = attritionRange(dt);
          return (
            <>
              <section className="section" aria-labelledby="questions-h">
                <h2 id="questions-h">Two questions, kept separate</h2>
                <div className="grid-2">
                  <div className="card">
                    <h3>1. Underlying performance (the original study)</h3>
                    <p>
                      When does a public stat genuinely improve a next-season forecast of underlying performance? {metrics.length} metrics were
                      tested for six targets, one target at a time: {targets.reduce((s, t) => s + t.n_candidates, 0)} metric × target tests. Not every
                      metric was tested for every target.
                    </p>
                  </div>
                  <div className="card">
                    <h3>2. Fantasy categories (the extension)</h3>
                    <p>
                      Does the same procedure help forecast what fantasy leagues score? Four of the ten standard 5×5 categories were forecast directly
                      under a protocol written before any model was fit: {dt.meta.n_new_evaluations} new tests, counted separately. The seasons had
                      already been studied, so the evidence is retrospective.
                    </p>
                  </div>
                </div>
                <div className="table-scroll" role="region" aria-label="The ten targets" tabIndex={0}>
                  <table className="targets-table">
                    <caption>The six performance targets and the four fantasy categories</caption>
                    <thead>
                      <tr>
                        <th scope="col">What is predicted (next season)</th>
                        <th scope="col">Part of the game</th>
                        <th scope="col">Why it was chosen</th>
                      </tr>
                    </thead>
                    <tbody>
                      {targets.map((t) => (
                        <tr key={t.id}>
                          <th scope="row">{performanceText(t).name}</th>
                          <td>{PART[t.id] ?? t.group}</td>
                          <td>{t.why}</td>
                        </tr>
                      ))}
                      {dt.targets.map((t) => (
                        <tr key={t.id}>
                          <th scope="row">{categoryText(t.id).title} (fantasy)</th>
                          <td>{t.group === 'hitter' ? 'Hitting (5×5 count)' : 'Pitching (5×5 ratio)'}</td>
                          <td>{t.why_chosen}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                <p className="small muted">
                  Exact definitions, denominators and eligibility rules are in the <a href={hrefFor(ROUTES.technical)}>technical documentation</a>.
                </p>
              </section>

              <section className="section" aria-labelledby="roles-h">
                <h2 id="roles-h">Labels used in the paper and the research views</h2>
                <p className="section-intro">
                  The main pages use plain words (&ldquo;earned a place&rdquo;, &ldquo;did not earn a place&rdquo;, &ldquo;not tested&rdquo;). The paper
                  and the research views use these exact labels:
                </p>
                <dl className="roles">
                  {(['Projection', 'Diagnostic', 'Exclude', 'Context', 'Not evaluated'] as const).map((k) => (
                    <div key={k} className="role">
                      <dt>{k}</dt>
                      <dd>{ROLE_TEXT[k]}</dd>
                    </div>
                  ))}
                </dl>
                <p className="small muted">
                  Projection is a statistical result. Diagnostic and Context also depend on human-specified labels (which stats count as process
                  metrics, which are context), so they are descriptions, not proven statistical findings.
                </p>
              </section>

              <section className="section" aria-labelledby="glossary-h">
                <h2 id="glossary-h">Glossary</h2>
                <h3 className="small-heading">Baseball stats</h3>
                <dl className="glossary">
                  {BASEBALL_TERMS.map(([k, v]) => (
                    <div key={k} className="gloss">
                      <dt>{k}</dt>
                      <dd>{v}</dd>
                    </div>
                  ))}
                </dl>
                <h3 className="small-heading">Words the study uses</h3>
                <dl className="glossary">
                  {GLOSSARY.map(([k, v]) => (
                    <div key={k} className="gloss">
                      <dt>{k}</dt>
                      <dd>{v}</dd>
                    </div>
                  ))}
                </dl>
              </section>

              <section className="section" aria-labelledby="faq-h">
                <h2 id="faq-h">Questions people ask</h2>
                <div className="faq">
                  <Disclosure summary="Why next season?">
                    <p>
                      Projection is about the future. A stat that explains this season can still add nothing to next season&apos;s forecast once the
                      player&apos;s history is known, which is exactly what the study tests.
                    </p>
                  </Disclosure>
                  <Disclosure summary="Why not 2027 player predictions?">
                    <p>
                      The study tests a method on past seasons. 2027 forecasts would need 2026 feature panels that were not built, and publishing them
                      would turn a research explainer into an advice product.
                    </p>
                  </Disclosure>
                  <Disclosure summary="What is a baseline?">
                    <p>
                      The forecast every added stat must beat: the player&apos;s own recent history, playing time, age, role and park. A weak baseline
                      makes any added stat look good, so ours uses each player's weighted recent history (for the fantasy categories, a Marcel-style three-season weighting with projected playing time).
                    </p>
                  </Disclosure>
                  <Disclosure summary="What does “not evaluated” mean?">
                    <p>
                      That pair was never tested (for example a pitching stat for a hitting target, or a stat that is already part of the baseline). It
                      is not a negative result, and the site never shows a verdict or an interval for it.
                    </p>
                  </Disclosure>
                  <Disclosure summary="What is a confidence interval?">
                    <p>
                      The uncertainty range around a result, here from resampling players. If it includes no change, the improvement is inconclusive under
                      that interval. It is not the probability that a hypothesis is true.
                    </p>
                  </Disclosure>
                  <Disclosure summary="Did you try other ways to forecast?">
                    <p>
                      Yes. After the main analysis I registered a short follow-up before fitting anything new. Forecasting playing time and production per
                      plate appearance separately made home-run and steal forecasts slightly worse, and averaging two models for ERA and WHIP was no more
                      accurate than the strongest single model that uses every available statistic. Neither result changes the findings on this site.
                    </p>
                  </Disclosure>
                  <Disclosure summary="Why are there disappointing results?">
                    <p>
                      Because they are real. Sprint speed adds nothing to wOBA; the stolen-base gain is tiny; a tuned model using every available statistic beats the selected statistics
                      for ERA and WHIP; 2026 did not confirm the fantasy gains; better hitter forecasts did not pick better hitters. Hiding these would make
                      the positive results less trustworthy.
                    </p>
                  </Disclosure>
                  <Disclosure summary="Why no real draft recommendations?">
                    <p>
                      Forecast accuracy is not fantasy value. A real draft needs average draft position, positions, replacement level and league rules,
                      none of which the study models. The illustrative selection exercise in the research details is labelled as such.
                    </p>
                  </Disclosure>
                  <Disclosure summary="What are the cohort and playing-time restrictions?">
                    <p>
                      Hitters need 150 plate appearances in the forecast season; for home runs and steals, players who do not play the next season count
                      as zero. ERA and WHIP are only defined for pitchers who throw at least 20 innings the next season
                      {attr ? `, so ${fmtShare(attr.min)}–${fmtShare(attr.max)} of the pitcher pool drops out of those tests each season` : ''}. Playing
                      time itself is not forecast separately.
                    </p>
                  </Disclosure>
                </div>
              </section>
            </>
          );
        }}
      </Gate>

      <section className="section" aria-labelledby="limits-h">
        <h2 id="limits-h">Limitations, plainly</h2>
        <ul className="tight-list readable">
          <li>Every result is retrospective. The 2026 check used a season that had already been played and partly inspected.</li>
          <li>
            Only four of the ten standard 5×5 categories were tested directly; points leagues were not (
            <a href={hrefFor(ROUTES.fantasyBasics)}>how the formats differ</a>).
          </li>
          <li>ERA and WHIP results apply to pitchers who kept pitching (at least 20 innings the next season).</li>
          <li>No average draft position, roster positions or replacement level: forecast accuracy is not draft value.</li>
          <li>Some labels (process metric, context) are human-specified. Stuff+ is the study&apos;s own model.</li>
          <li>Raw MLB Advanced Media and Sports Reference data cannot be redistributed; the site shows aggregate results and a few player examples.</li>
        </ul>
      </section>

      <section className="section" aria-labelledby="tech-h">
        <h2 id="tech-h">Technical research and full evidence</h2>
        <p className="section-intro">For researchers and reviewers. Nothing has been removed from the study; it lives here.</p>
        <ul className="research-links">
          {RESEARCH_VIEWS.map((v) => (
            <li key={v.path}>
              <a href={hrefFor(v.path)}>{v.label}</a>
              <span>{v.summary}</span>
            </li>
          ))}
        </ul>
      </section>
    </>
  );
}

const PART: Record<string, string> = {
  hitting_woba: 'Hitting',
  pitching_fip: 'Pitching',
  baserunning_rv: 'Running',
  defense_rv: 'Defense (boundary case)',
  overall_war: 'Overall hitter value',
  pitcher_war: 'Overall pitcher value',
};
