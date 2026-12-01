/**
 * How fantasy baseball works: a beginner's guide to the three scoring formats offered by both Yahoo and ESPN
 * (rotisserie, head-to-head categories, head-to-head points), with three small examples the reader can change.
 *
 * Every number on this page is made up, and the arithmetic is educational: no forecasts, rankings or advice.
 * The facts, sources and arithmetic live in lib/fantasyFormats.ts.
 */
import { useMemo, useState } from 'react';
import { hrefFor } from '../router';
import { Callout, PageHead } from '../components/Page';
import { CoverageNote } from '../components/Coverage';
import { Segmented } from '../components/Segmented';
import { ROUTES } from '../lib/routes';
import { fmt, fmtOrdinal } from '../lib/format';
import {
  CATEGORIES_5X5,
  EXAMPLE_HITTER,
  EXAMPLE_PITCHER,
  FORMAT_SOURCES,
  H2H_EXAMPLE,
  HITTER_POINTS,
  PITCHER_POINTS,
  ROTO_EXAMPLE,
  STRIKEOUT_WEIGHTS,
  fmtInnings,
  h2hOutcome,
  h2hRecord,
  h2hSingleResult,
  impliedRatios,
  pointsBreakdown,
  rotoStandings,
  yahooWeights,
  type CategoryDef,
  type Outcome,
} from '../lib/fantasyFormats';

/** Text box → number. An empty or unreadable box counts as 0. */
function num(s: string | undefined): number {
  if (s === undefined || s.trim() === '') return 0;
  const x = Number(s);
  return Number.isFinite(x) ? x : 0;
}

function toStrings(r: Readonly<Record<string, number>>): Record<string, string> {
  return Object.fromEntries(Object.entries(r).map(([k, v]) => [k, String(v)]));
}

function toNums(r: Readonly<Record<string, string>>): Record<string, number> {
  return Object.fromEntries(Object.entries(r).map(([k, v]) => [k, num(v)]));
}

/** Category value as a league shows it: batting average as ".262", ratios to 2 decimals, counts as whole numbers. */
function fmtCat(x: number, c: CategoryDef): string {
  if (c.id === 'AVG') return fmt(x, 3).replace(/^0(?=\.)/, '');
  return fmt(x, c.decimals);
}

/** Rotisserie points: whole numbers, or one decimal for shared (tied) points. */
function fmtPts(x: number): string {
  return Number.isInteger(x) ? String(x) : fmt(x, 1);
}

const OUTCOME_TEXT: Record<Outcome, string> = { win: 'Win', loss: 'Loss', tie: 'Tie' };

function plural(n: number, one: string, many: string): string {
  return `${n} ${n === 1 ? one : many}`;
}

export default function FantasyBasics() {
  return (
    <>
      <PageHead eyebrow="How it works · Fantasy basics" title="How fantasy baseball works">
        <p className="lede">
          Fantasy leagues turn real players&apos; statistics into points or wins, but not all in the same way. Here are three formats offered by both
          Yahoo and ESPN, with small examples you can change.
        </p>
        <CoverageNote showLink={false}>
          The examples below use made-up numbers. They explain how leagues keep score; they are not forecasts, rankings or advice.
        </CoverageNote>
      </PageHead>

      <section className="section" aria-labelledby="formats-h">
        <h2 id="formats-h">Three formats at a glance</h2>
        <div className="grid-3 format-cards">
          <div className="card">
            <h3>Rotisserie (&ldquo;roto&rdquo;)</h3>
            <p>
              <strong>The whole season, against every team.</strong> Teams are ranked in each category by their season totals. Better ranks earn more
              points, and the points are added up across categories.
            </p>
          </div>
          <div className="card">
            <h3>Head-to-head categories</h3>
            <p>
              <strong>One opponent each week.</strong> Every category is its own contest that week. Win more categories than you lose: a week can
              end <span className="nowrap">6–3–1</span> (wins–losses–ties).
            </p>
          </div>
          <div className="card">
            <h3>Head-to-head points</h3>
            <p>
              <strong>One opponent each week.</strong> Every stat has a point value set by the league, such as 10.4 points for a home run in
              Yahoo&apos;s default. The team with more points wins the week.
            </p>
          </div>
        </div>
        <p>
          In Yahoo&apos;s default settings, rotisserie and head-to-head category leagues score the same ten <strong>5×5 categories</strong>: runs, home
          runs, RBI, stolen bases and batting average for hitters, and wins, saves, strikeouts, ERA and WHIP for pitchers. ESPN&apos;s standard adds
          holds. Points leagues score the events underneath instead: singles, walks, outs, earned runs and so on.
        </p>
        <p className="small muted">
          <strong>Which format is most common?</strong> I don&apos;t rank them. Yahoo made head-to-head points the default for newly created leagues in
          2026, while ESPN&apos;s help page calls rotisserie and head-to-head each-category the most commonly used formats. Neither publishes how many
          leagues use each format.
        </p>
      </section>

      <section className="section" aria-labelledby="roto-h">
        <h2 id="roto-h">Rotisserie: rank in every category</h2>
        <RotoExample />
      </section>

      <section className="section" aria-labelledby="h2h-h">
        <h2 id="h2h-h">Head-to-head categories: win the week category by category</h2>
        <H2HExample />
      </section>

      <section className="section" aria-labelledby="points-h">
        <h2 id="points-h">Head-to-head points: every stat has a weight</h2>
        <PointsCalculator />
      </section>

      <section className="section" aria-labelledby="fit-h">
        <h2 id="fit-h">Where my study fits</h2>
        <ul className="tight-list readable">
          <li>
            I tested <strong>four of the ten standard 5×5 categories</strong>: home runs, stolen bases, ERA and WHIP. I did not test runs, RBI,
            batting average, wins, saves or strikeouts, or any points-league scoring.
          </li>
          <li>
            Home runs and stolen bases count in all three formats. ERA and WHIP count in rotisserie and head-to-head category leagues; in points
            leagues only the outs, earned runs, hits and walks behind them count.
          </li>
          <li>
            Four categories are not a complete projection or valuation system. That would also need the other six categories, a separate
            playing-time forecast, and a way to turn forecasts into one player value that reflects league size, positions, replacement level and
            draft prices. Head-to-head leagues also depend on week-to-week swings that season totals do not capture.
          </li>
        </ul>
        <p className="story-link">
          <a href={hrefFor(ROUTES.results)}>See what I found for the four categories I tested</a>
        </p>
      </section>

      <section className="section" aria-labelledby="sources-h">
        <h2 id="sources-h">Sources</h2>
        <ul className="tight-list readable source-list">
          {FORMAT_SOURCES.map((s) => (
            <li key={s.url}>
              <a href={s.url} target="_blank" rel="noopener noreferrer">
                {s.label}
              </a>
              . {s.used_for} <span className="muted">Accessed {s.accessed}.</span>
            </li>
          ))}
        </ul>
        <p className="small muted">Platforms change their defaults; check your own league&apos;s settings.</p>
      </section>
    </>
  );
}

// ---------------------------------------------------------------------------------------- rotisserie example

function RotoExample() {
  const { teams, categories, values } = ROTO_EXAMPLE;
  const [mine, setMine] = useState<string[]>(() => values[0].map((v) => String(v)));
  const rows = useMemo(() => rotoStandings(teams, categories, [mine.map((s) => num(s)), ...values.slice(1)]), [mine, teams, categories, values]);
  const you = rows[0];
  return (
    <div className="card example">
      <p>
        <strong>Try it.</strong> This made-up league has four teams and, to keep it small, scores only the four categories I tested. Change your
        team&apos;s season totals:
      </p>
      <div className="stat-grid example-inputs">
        {categories.map((c, ci) => (
          <label key={c.id}>
            <span>
              {c.id}
              <span className="sr-only"> ({c.name}), your team&apos;s season total</span>
            </span>
            <input
              type="number"
              inputMode="decimal"
              min={0}
              step={c.decimals ? 10 ** -c.decimals : 1}
              value={mine[ci]}
              onChange={(e) => {
                const next = e.target.value;
                setMine((m) => m.map((x, i) => (i === ci ? next : x)));
              }}
            />
          </label>
        ))}
      </div>
      <div className="table-scroll" role="region" aria-label="Rotisserie standings" tabIndex={0}>
        <table className="format-table">
          <caption>Season standings: each team&apos;s total, with its rotisserie points in brackets</caption>
          <thead>
            <tr>
              <th scope="col">Team</th>
              {categories.map((c) => (
                <th scope="col" key={c.id}>
                  {c.id}
                </th>
              ))}
              <th scope="col">Points</th>
              <th scope="col">Place</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r, ti) => (
              <tr key={r.team} className={ti === 0 ? 'is-you' : undefined}>
                <th scope="row">{r.team}</th>
                {categories.map((c, ci) => (
                  <td key={c.id}>
                    {fmtCat(r.values[ci], c)} <span className="pts">({fmtPts(r.points[ci])})</span>
                  </td>
                ))}
                <td>
                  <strong>{fmtPts(r.total)}</strong>
                </td>
                <td>
                  {r.tied ? 'tied ' : ''}
                  {fmtOrdinal(r.place)}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p aria-live="polite">
        <strong>
          Your team: {fmtPts(you.total)} points, {you.tied ? 'tied for ' : ''}
          {fmtOrdinal(you.place)} of {teams.length}.
        </strong>
      </p>
      <p className="small muted">
        With four teams, first place in a category earns 4 points and last place 1; in a 10-team league it is 10 and 1. For ERA and WHIP the lowest
        number wins. Tied teams share the points, so two teams tied for second and third get 2.5 each. A team&apos;s ERA and WHIP come from all of
        its pitchers&apos; innings combined, so a pitcher who throws more innings moves them more.
      </p>
    </div>
  );
}

// ---------------------------------------------------------------------------------------- head-to-head categories example

function H2HExample() {
  const [mine, setMine] = useState<Record<string, string>>(() => toStrings(H2H_EXAMPLE.mine));
  const outcomes = CATEGORIES_5X5.map((c) => h2hOutcome(num(mine[c.id]), H2H_EXAMPLE.theirs[c.id], c.better, c.decimals));
  const rec = h2hRecord(outcomes);
  const single = h2hSingleResult(rec);
  return (
    <div className="card example">
      <p>
        <strong>Try it.</strong> One made-up week against one opponent, in the ten 5×5 categories. Change your team&apos;s totals and watch
        categories flip.
      </p>
      <div className="table-scroll" role="region" aria-label="Head-to-head week" tabIndex={0}>
        <table className="format-table h2h-table">
          <caption>One week: every category is a separate win, loss or tie</caption>
          <thead>
            <tr>
              <th scope="col">Category</th>
              <th scope="col">Your team</th>
              <th scope="col">Opponent</th>
              <th scope="col">Result for you</th>
            </tr>
          </thead>
          <tbody>
            {CATEGORIES_5X5.map((c, i) => (
              <tr key={c.id}>
                <th scope="row">
                  {c.id}
                  <span className="cat-name">
                    {c.name}
                    {c.better === 'lower' ? ' (lower is better)' : ''}
                  </span>
                </th>
                <td>
                  <input
                    type="number"
                    inputMode="decimal"
                    min={0}
                    step={c.decimals ? 10 ** -c.decimals : 1}
                    aria-label={`Your team: ${c.name} this week`}
                    value={mine[c.id]}
                    onChange={(e) => {
                      const next = e.target.value;
                      setMine((m) => ({ ...m, [c.id]: next }));
                    }}
                  />
                </td>
                <td>{fmtCat(H2H_EXAMPLE.theirs[c.id], c)}</td>
                <td>
                  <span className={`outcome ${outcomes[i]}`}>{OUTCOME_TEXT[outcomes[i]]}</span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p aria-live="polite">
        <strong>
          This week: {rec.wins}–{rec.losses}–{rec.ties}
        </strong>{' '}
        ({plural(rec.wins, 'win', 'wins')}, {plural(rec.losses, 'loss', 'losses')}, {plural(rec.ties, 'tie', 'ties')}). In a &ldquo;most
        categories&rdquo; or &ldquo;one win&rdquo; league, the same week counts as a single {single}.
      </p>
    </div>
  );
}

// ---------------------------------------------------------------------------------------- points calculator

type Who = 'hitter' | 'pitcher';

function PointsCalculator() {
  const [who, setWho] = useState<Who>('hitter');
  const [weights, setWeights] = useState<Record<Who, Record<string, string>>>(() => ({
    hitter: toStrings(yahooWeights(HITTER_POINTS)),
    pitcher: toStrings(yahooWeights(PITCHER_POINTS)),
  }));
  const [counts, setCounts] = useState<Record<Who, Record<string, string>>>(() => ({
    hitter: toStrings(EXAMPLE_HITTER),
    pitcher: toStrings(EXAMPLE_PITCHER),
  }));
  const stats = who === 'hitter' ? HITTER_POINTS : PITCHER_POINTS;
  const res = pointsBreakdown(stats, toNums(counts[who]), toNums(weights[who]));
  const ratios = who === 'pitcher' ? impliedRatios(toNums(counts.pitcher)) : null;
  const setOne = (kind: 'weights' | 'counts', id: string, value: string) => {
    const set = kind === 'weights' ? setWeights : setCounts;
    set((prev) => ({ ...prev, [who]: { ...prev[who], [id]: value } }));
  };
  return (
    <div className="card example">
      <Callout kind="illustrative" title="Educational arithmetic, not a projection">
        <p style={{ margin: 0 }}>
          The season lines below are made up, and you can change every number. The total only shows how a points league adds things up. It is not a
          forecast, a player ranking, a recommendation or one of my research findings.
        </p>
      </Callout>
      <Segmented<Who>
        legend="Player"
        options={[
          { value: 'hitter', label: 'Hypothetical hitter' },
          { value: 'pitcher', label: 'Hypothetical pitcher' },
        ]}
        value={who}
        onChange={setWho}
      />
      <div className="table-scroll" role="region" aria-label="Points calculator" tabIndex={0}>
        <table className="format-table calc-table">
          <caption>{who === 'hitter' ? 'A made-up hitter' : 'A made-up starting pitcher'}: season total × points each</caption>
          <thead>
            <tr>
              <th scope="col">Stat</th>
              <th scope="col">Season total</th>
              <th scope="col">Points each</th>
              <th scope="col">Points</th>
            </tr>
          </thead>
          <tbody>
            {res.rows.map((r) => (
              <tr key={r.id}>
                <th scope="row">{r.label}</th>
                <td>
                  <input
                    type="number"
                    inputMode="numeric"
                    min={0}
                    step={1}
                    aria-label={`${r.label}: season total`}
                    value={counts[who][r.id]}
                    onChange={(e) => setOne('counts', r.id, e.target.value)}
                  />
                </td>
                <td>
                  <input
                    type="number"
                    inputMode="decimal"
                    step={0.1}
                    aria-label={`${r.label}: points each`}
                    value={weights[who][r.id]}
                    onChange={(e) => setOne('weights', r.id, e.target.value)}
                  />
                </td>
                <td className="num">{fmt(r.points, 1)}</td>
              </tr>
            ))}
          </tbody>
          <tfoot>
            <tr>
              <th scope="row" colSpan={3}>
                Total points
              </th>
              <td className="num">
                <strong>{fmt(res.total, 1)}</strong>
              </td>
            </tr>
          </tfoot>
        </table>
      </div>
      <p aria-live="polite" className="sr-only">
        Total: {fmt(res.total, 1)} points.
      </p>
      <div className="calc-actions">
        <button
          type="button"
          className="btn small"
          onClick={() =>
            setWeights((prev) => ({ ...prev, [who]: toStrings(yahooWeights(who === 'hitter' ? HITTER_POINTS : PITCHER_POINTS)) }))
          }
        >
          Reset to Yahoo defaults
        </button>
        <button
          type="button"
          className="btn small"
          onClick={() => setCounts((prev) => ({ ...prev, [who]: toStrings(who === 'hitter' ? EXAMPLE_HITTER : EXAMPLE_PITCHER) }))}
        >
          Reset example numbers
        </button>
      </div>
      {ratios ? (
        <p className="small">
          The same line in a category league: {fmtInnings(ratios.ip)} innings ({fmt(num(counts.pitcher.OUT), 0)} outs), ERA {fmt(ratios.era, 2)} and
          WHIP {fmt(ratios.whip, 2)}. A points league never uses those two ratios; it scores the outs, earned runs, hits and walks behind them.
        </p>
      ) : null}
      <p className="small muted">
        The starting weights are Yahoo&apos;s defaults. Other sites use different ones: a strikeout is worth {STRIKEOUT_WEIGHTS.Yahoo} points on Yahoo,{' '}
        {STRIKEOUT_WEIGHTS.ESPN} on ESPN and {fmt(STRIKEOUT_WEIGHTS.CBS, 1)} on CBS, while an inning is worth 3 on all three. Change the strikeout
        weight to see how much the league&apos;s rules alone move a pitcher&apos;s total.
      </p>
    </div>
  );
}
