/**
 * Player Stories: two contrasting real, declared cases by default (one typical case the added stats
 * helped, one they hurt), then a category and selection-rule picker. Every error is recomputed here
 * from the three full-precision values; the complete tables live in the research view.
 */
import { useData } from '../data/load';
import type { DirectTargets, DtCase } from '../data/schemas';
import { hrefFor, setParams, useRoute } from '../router';
import { Callout, Gate, PageHead } from '../components/Page';
import { Disclosure, ForecastMarkers, PlainBadge } from '../components/Simple';
import { Segmented } from '../components/Segmented';
import { ROUTES } from '../lib/routes';
import { negativeForecastCases, unitsFor } from '../lib/direct';
import { fmt, fmtInt, fmtOrdinal, fmtShare } from '../lib/format';
import { caseArithmetic, caseSelectionText, categoryText, defaultCasePair } from '../lib/simple';

type Rule = 'typical' | 'best' | 'worst' | 'random';
const RULES: Array<{ value: Rule; label: string; match: (s: string) => boolean }> = [
  { value: 'typical', label: 'Typical case', match: (s) => /median/i.test(s) },
  { value: 'best', label: 'Biggest improvement (extreme)', match: (s) => /largest error reduction/i.test(s) },
  { value: 'worst', label: 'Biggest worsening (extreme)', match: (s) => /largest error increase/i.test(s) },
  { value: 'random', label: 'Random draws', match: (s) => /random/i.test(s) },
];

export default function PlayerStories() {
  const state = useData('direct_targets', 'metrics');
  const route = useRoute();
  return (
    <>
      <PageHead eyebrow="Player stories" title="What adding stats did to real forecasts">
        <p className="lede">
          Historical player-seasons from the study: the forecast from past performance alone, the forecast after adding the selected baseball statistics, and what
          actually happened. Some got better, some got worse.
        </p>
        <p className="small muted">These are past seasons used to test the method, not 2027 projections or recommendations.</p>
      </PageHead>
      <Gate state={state} what="player stories">
        {({ direct_targets: dt }) => {
          const order = dt.targets.map((t) => t.id);
          const groupOf = (id: string) => dt.targets.find((t) => t.id === id)?.group ?? 'hitter';
          const cat = route.params.get('category');
          const ruleParam = route.params.get('rule') as Rule | null;
          const rule: Rule = RULES.some((r) => r.value === ruleParam) ? (ruleParam as Rule) : 'typical';
          const browsing = !!cat || rule !== 'typical';
          const [helped, hurt] = defaultCasePair(dt.cases, order, groupOf);
          const chosenCat = cat && order.includes(cat) ? cat : null;
          const ruleSpec = RULES.find((r) => r.value === rule) ?? RULES[0];
          const featured = new Set([helped, hurt].filter(Boolean));
          const browse = dt.cases.filter(
            (c) => (!chosenCat || c.target === chosenCat) && ruleSpec.match(c.selection) && (browsing || !featured.has(c)),
          );
          return (
            <>
              {!browsing ? (
                <section className="section" aria-labelledby="pair-h">
                  <h2 id="pair-h">Two typical cases, two different outcomes</h2>
                  <p className="section-intro">
                    Both were chosen by a rule fixed before results were seen: the case whose forecast moved by the median amount for its category.
                  </p>
                  <div className="case-pair">
                    {helped ? <CaseCard dt={dt} c={helped} /> : null}
                    {hurt ? <CaseCard dt={dt} c={hurt} /> : null}
                  </div>
                </section>
              ) : null}

              <section className="section" aria-labelledby="browse-h">
                <h2 id="browse-h">{browsing ? 'Browse the declared cases' : 'The other typical cases'}</h2>
                <div className="browse-controls">
                  <div className="chip-row" role="group" aria-label="Category">
                    <button type="button" className={`chip${!chosenCat ? ' selected' : ''}`} aria-pressed={!chosenCat} onClick={() => setParams({ category: null })}>
                      All four
                    </button>
                    {order.map((id) => (
                      <button
                        key={id}
                        type="button"
                        className={`chip${chosenCat === id ? ' selected' : ''}`}
                        aria-pressed={chosenCat === id}
                        onClick={() => setParams({ category: id })}
                      >
                        {categoryText(id).title}
                      </button>
                    ))}
                  </div>
                  <Segmented<Rule>
                    legend="How the cases were chosen"
                    value={rule}
                    onChange={(r) => setParams({ rule: r === 'typical' ? null : r, category: chosenCat ?? (browsing ? null : order[0]) })}
                    options={RULES.map((r) => ({ value: r.value, label: r.label }))}
                  />
                </div>
                {rule === 'best' || rule === 'worst' ? (
                  <Callout kind="caution" title="Extreme cases are not typical">
                    <p style={{ margin: 0 }}>
                      These are the single largest {rule === 'best' ? 'improvements' : 'worsenings'} in each category, chosen for illustration. They show
                      what the method can do at the edges, not what usually happens.
                    </p>
                  </Callout>
                ) : null}
                {browse.length ? (
                  <div className="case-grid">
                    {browse.map((c) => (
                      <CaseCard key={`${c.target}-${c.player}-${c.outcome_season}`} dt={dt} c={c} />
                    ))}
                  </div>
                ) : (
                  <p>No declared case matches this choice.</p>
                )}
              </section>

              <section className="section" aria-labelledby="notes-h">
                <h2 id="notes-h">How to read these cases</h2>
                <ul className="tight-list readable">
                  <li>
                    Each category has five cases declared before results were seen: the typical (median) shift, the largest improvement, the largest
                    worsening, and two random draws. {fmtInt(dt.cases.filter((c) => caseArithmetic(c).helped).length)} of the {dt.cases.length} improved.
                  </li>
                  <li>One player-season is an anecdote. Whether the method helps is answered by the full test, not by any single case.</li>
                  <li>A lower ERA or WHIP forecast is better news for a fantasy team, but these cards compare forecast accuracy, not fantasy value.</li>
                  <li>Repeated seasons for the same player are related, not independent examples.</li>
                </ul>
                <Disclosure summary="Why a forecast of steals can be below zero">
                  <NegativeNote dt={dt} />
                </Disclosure>
                <p>
                  <a href={hrefFor(ROUTES.cases)}>All cases and the original study&apos;s casebook</a> (20 fantasy-category cases with filters, plus 420
                  Stuff+ → FIP and other performance cases; Stuff+ there is the study&apos;s own pitch-quality model, not FanGraphs&apos; Stuff+).
                </p>
              </section>
            </>
          );
        }}
      </Gate>
    </>
  );
}

function CaseCard({ dt, c }: { dt: DirectTargets; c: DtCase }) {
  const cat = categoryText(c.target);
  const a = caseArithmetic(c);
  const sel = caseSelectionText(c.selection);
  const digits = cat.kind === 'count' ? 1 : cat.digits;
  const u = unitsFor(dt, c.target, 'C vs A');
  const group = dt.targets.find((t) => t.id === c.target)?.group === 'pitcher' ? 'pitcher' : 'hitter';
  return (
    <article className="card case-card" aria-label={`${c.player}, ${cat.name} ${c.outcome_season}`}>
      <div className="case-head">
        <h3>{c.player}</h3>
        <PlainBadge tone={a.helped ? 'gain' : 'harm'}>{a.helped ? 'Forecast improved' : 'Forecast got worse'}</PlainBadge>
      </div>
      <p className="case-meta">
        {cat.title} · data through {c.feature_season} → forecast for {c.outcome_season}
      </p>
      <ForecastMarkers
        spec={{ before: c.baseline_forecast, after: c.direct_forecast, actual: c.realised, digits, unit: cat.unit }}
        label={`${c.player}, ${c.outcome_season} ${cat.name}`}
      />
      <p className="case-error">
        Miss before: <strong>{a.errorBefore.toFixed(digits)}</strong> · after: <strong>{a.errorAfter.toFixed(digits)}</strong> ·{' '}
        {a.helped ? 'shrank' : 'grew'} by <strong>{Math.abs(a.change).toFixed(digits)} {cat.unit}</strong>
      </p>
      <p className="small">
        <strong>{sel.label}.</strong> {sel.note}
      </p>
      <Disclosure summary="Why the forecast moved">
        <ul className="tight-list">
          <li>
            Lead stat: {c.lead_metric} {c.lead_metric_value} ({fmtOrdinal(c.lead_metric_pool_percentile)} percentile of the pool).
          </li>
          <li>Past performance: {c.history_context}.</li>
          <li>{c.mechanism}</li>
          <li>What it can&apos;t see: {c.what_it_misses}</li>
          {c.repeated_player_note ? <li>{c.repeated_player_note}</li> : null}
          {u ? (
            <li>
              Across all {fmtInt(u.n_rows)} {group}-seasons, the {cat.name} miss shrank for {fmtShare(u.share_helped)} and grew for{' '}
              {fmtShare(u.share_hurt)}.
            </li>
          ) : null}
        </ul>
      </Disclosure>
    </article>
  );
}

function NegativeNote({ dt }: { dt: DirectTargets }) {
  const neg = negativeForecastCases(dt.cases);
  return (
    <p style={{ margin: 0 }}>
      The forecasts are linear models, so a forecast of a count can fall below zero for a player with little history of that skill
      {neg.length
        ? `: ${neg
            .map((c) => `${c.player}'s ${c.outcome_season} ${categoryText(c.target).short} forecast was ${fmt(Math.min(c.baseline_forecast, c.direct_forecast), 1)}`)
            .join('; ')}`
        : ''}
      . A post hoc check that clips home-run and stolen-base forecasts at zero leaves every main conclusion unchanged.
    </p>
  );
}
