import notesSource from '../../content/study_notes.md?raw';
import { useData } from '../data/load';
import type { DirectTargets, Flagship, Meta, Target } from '../data/schemas';
import { FlagshipContrasts } from '../components/FlagshipContrasts';
import { Disclosure } from '../components/Simple';
import { Gate, PageHead } from '../components/Page';
import { MarkdownBlocks } from '../components/Markdown';
import { DataTable } from '../components/charts/ChartFigure';
import { parseMarkdown, type Section } from '../lib/markdown';
import { ISSUES_URL, PSL_URL, REPO_URL } from '../lib/links';
import { fmtInt, fmtShare } from '../lib/format';
import { DIRECT_PRIMARY_COMPARISONS } from '../data/constants';
import { attritionRange, directComparisonTitle, directShort, directTitle, listPhrase, numberWord } from '../lib/direct';
import { hrefFor } from '../router';
import { ResearchBanner } from '../components/Page';
import { ROUTES } from '../lib/routes';

const doc = parseMarkdown(notesSource);

/** Section headings in the notes include instructions to the app; show readers a clean title, keep the body verbatim. */
export function displayHeading(h: string): string {
  if (h.startsWith('Caveats the app must keep visible')) return 'Caveats';
  return h.replace(/\s*\(show next to the abstract\)\s*$/, '').trim();
}

const KNOWN = ['Original accepted abstract', 'What changed', 'Verdict roles', 'Four different things', 'Caveats', 'Data rights'];
const find = (prefix: string): Section | undefined => doc.sections.find((s) => s.heading.startsWith(prefix));

function NotesSection({ prefix, id }: { prefix: string; id: string }) {
  const s = find(prefix);
  if (!s) return null;
  return (
    <section className="section" aria-labelledby={id}>
      <h2 id={id}>{displayHeading(s.heading)}</h2>
      <div className="card prose">
        <MarkdownBlocks blocks={s.blocks} />
      </div>
    </section>
  );
}

export default function Methods() {
  const state = useData('meta', 'targets', 'direct_targets', 'flagships');
  return (
    <>
      <PageHead eyebrow="Research view · read before you rely on anything here" title="Technical documentation">
        <p className="lede">
          The study&apos;s original abstract and what changed under stronger validation, how verdicts are assigned, the caveats that apply
          everywhere in this lab, data rights, and checksums for every source file.
        </p>
      </PageHead>
      <ResearchBanner plain={ROUTES.how} plainLabel="How It Works" />
      <Gate state={state} what="study metadata">
        {({ meta, targets, direct_targets, flagships }) => <MethodsBody meta={meta} targets={targets} dt={direct_targets} flagships={flagships} />}
      </Gate>
    </>
  );
}

function MethodsBody({ meta, targets, dt, flagships }: { meta: Meta; targets: Target[]; dt: DirectTargets; flagships: Flagship[] }) {
  const abstract = find('Original accepted abstract');
  const changed = find('What changed');
  const others = doc.sections.filter((s) => !KNOWN.some((k) => s.heading.startsWith(k)));
  const shaRows = Object.entries(meta.sources_sha256).map(([file, hash]) => ({ file, hash }));
  return (
    <>
      <section className="section" aria-labelledby="about" style={{ marginTop: 8 }}>
        <h2 id="about">About this study</h2>
        <div className="card">
          <dl className="meta">
            <dt>Paper</dt>
            <dd>
              <em>{meta.paper.title}</em>
            </dd>
            <dt>Venue</dt>
            <dd>{meta.paper.venue}</dd>
            <dt>Code and data builders</dt>
            <dd>
              <a href={REPO_URL} target="_blank" rel="noopener noreferrer">
                MIT_Sloan_2027_Fantasy_Baseball_Projection_Lab_Paper
              </a>{' '}
              (this paper, the fantasy bridge and this app) ·{' '}
              <a href={PSL_URL} target="_blank" rel="noopener noreferrer">
                Projection-Signal-Lab
              </a>{' '}
              (the original study, left unchanged)
              <span className="small muted">
                {' '}
                The final revision of this work has not been published yet; until it is, the first link shows the previous public version.
              </span>
            </dd>
            <dt>Feedback</dt>
            <dd>
              Please open an issue on{' '}
              <a href={ISSUES_URL} target="_blank" rel="noopener noreferrer">
                GitHub Issues
              </a>
              .
            </dd>
            <dt>Identification</dt>
            <dd>Referred to as Paper ID 18; author names are omitted for blind review.</dd>
          </dl>
        </div>
      </section>

      <TwoQuestionsSection targets={targets} dt={dt} />

      {abstract || changed ? (
        <section className="section" aria-labelledby="abstract">
          <h2 id="abstract" className="sr-only">
            Original abstract and what changed
          </h2>
          <div className="abstract-grid">
            {abstract ? (
              <div className="card prose">
                <h3>{displayHeading(abstract.heading)}</h3>
                <MarkdownBlocks blocks={abstract.blocks} />
              </div>
            ) : null}
            {changed ? (
              <div className="card prose" style={{ borderLeft: '4px solid var(--text-2)' }}>
                <h3>{displayHeading(changed.heading)}</h3>
                <MarkdownBlocks blocks={changed.blocks} />
              </div>
            ) : null}
          </div>
        </section>
      ) : null}

      <section className="section" aria-labelledby="targets">
        <h2 id="targets">The six targets</h2>
        <p className="section-intro">Every target is a next-season rate. Definitions come from the study&apos;s target registry.</p>
        <div className="grid-2">
          {targets.map((t) => (
            <article key={t.id} className="card" aria-labelledby={`t-${t.id}`}>
              <h3 id={`t-${t.id}`}>{t.label}</h3>
              <p>{t.definition}</p>
              <dl className="meta">
                <dt>Unit</dt>
                <dd>{t.unit}</dd>
                <dt>Denominator</dt>
                <dd>{t.denominator}</dd>
                <dt>Eligibility</dt>
                <dd>{t.eligibility}</dd>
                <dt>Weight</dt>
                <dd>{t.weight}</dd>
                <dt>History baseline</dt>
                <dd>{t.baseline}</dd>
                <dt>Why chosen</dt>
                <dd>{t.why}</dd>
                <dt>Fantasy link</dt>
                <dd>{t.fantasy_link}</dd>
                <dt>Not established</dt>
                <dd>{t.not_established}</dd>
                <dt>Evaluations</dt>
                <dd>
                  {t.n_candidates} candidate metrics; {fmtInt(t.n_player_seasons)} player-seasons
                </dd>
              </dl>
            </article>
          ))}
        </div>
      </section>

      <section className="section" aria-labelledby="flagships">
        <h2 id="flagships">Seven pre-specified headline contrasts (H1–H7)</h2>
        <p className="section-intro">
          Single-metric contrasts across three evaluation designs: pooled 2019–25, nested 2021–25 and the exploratory 2026 check.
        </p>
        <Disclosure summary="Show the headline contrasts chart and table">
          <FlagshipContrasts flagships={flagships} meta={meta} targets={targets} />
        </Disclosure>
      </section>

      <WhySection targets={targets} dt={dt} />
      <DirectTargetsSection dt={dt} />
      <DirectProtocolSection targets={targets} dt={dt} />

      <NotesSection prefix="Verdict roles" id="verdicts" />
      <NotesSection prefix="Four different things" id="unstable" />
      <NotesSection prefix="Caveats" id="caveats" />
      <NotesSection prefix="Data rights" id="rights" />
      <PermissionsSection />
      {others.map((s, i) => (
        <section className="section" key={s.heading} aria-labelledby={`extra-${i}`}>
          <h2 id={`extra-${i}`}>{displayHeading(s.heading)}</h2>
          <div className="card prose">
            <MarkdownBlocks blocks={s.blocks} />
          </div>
        </section>
      ))}

      <section className="section" aria-labelledby="tiers">
        <h2 id="tiers">Evidence tiers and intervals</h2>
        <div className="card">
          <dl className="meta">
            {Object.entries(meta.evidence_tiers).map(([k, v]) => (
              <Def key={k} k={k} v={v} />
            ))}
            <dt>Interval definition</dt>
            <dd>{meta.ci_definition}</dd>
          </dl>
        </div>
      </section>

      <DirectTiersSection dt={dt} />

      <section className="section" aria-labelledby="provenance">
        <h2 id="provenance">Provenance</h2>
        <div className="card">
          <dl className="meta" style={{ marginBottom: 14 }}>
            <dt>Research root</dt>
            <dd>{meta.provenance.psl_research_root}</dd>
            <dt>Fantasy protocol commit</dt>
            <dd>
              <code>{meta.provenance.fantasy_protocol_commit}</code>
            </dd>
            <dt>App data generated</dt>
            <dd>
              {meta.generated_at} (schema {meta.schema_version})
            </dd>
          </dl>
          <details className="data-table">
            <summary>Show all {shaRows.length} source checksums</summary>
            <DataTable
              caption="SHA-256 of every source artifact behind the app data"
              rows={shaRows}
              rowKey={(r) => r.file}
              columns={[
                { key: 'file', label: 'Source file', render: (r) => <code style={{ overflowWrap: 'anywhere' }}>{r.file}</code> },
                { key: 'hash', label: 'SHA-256', render: (r) => <span className="hash">{r.hash}</span> },
              ]}
            />
          </details>
        </div>
      </section>

      <DirectHistorySection dt={dt} />
    </>
  );
}

function Def({ k, v }: { k: string; v: string }) {
  return (
    <>
      <dt>
        <code>{k}</code>
      </dt>
      <dd>{v}</dd>
    </>
  );
}

// ------------------------------------------------------------------------- Question 2 sections
function TwoQuestionsSection({ targets, dt }: { targets: Target[]; dt: DirectTargets }) {
  const q1Evaluations = targets.reduce((n, t) => n + t.n_candidates, 0);
  return (
    <section className="section" aria-labelledby="two-questions">
      <h2 id="two-questions">The two questions</h2>
      <div className="grid-2">
        <div className="card">
          <h3>Question 1: underlying performance</h3>
          <p>
            Which public metrics add next-season, out-of-time information for {numberWord(targets.length)} performance targets (
            {listPhrase(targets.map((t) => t.short))})? {q1Evaluations} metric × target evaluations, each against a history-aware baseline. This is
            the original study; its accepted abstract is preserved below.
          </p>
          <p className="small">
            <a href={hrefFor(ROUTES.explore)}>Explore Metrics</a> · <a href={hrefFor(ROUTES.models)}>Model comparison</a> ·{' '}
            <a href={hrefFor(ROUTES.bridge)}>the earlier exploratory fantasy bridge</a>
          </p>
        </div>
        <div className="card">
          <h3>Question 2: what fantasy leagues score</h3>
          <p>
            Applied directly to {listPhrase(dt.targets.map(directShort))}, does the same admission procedure find useful metrics, and do directly
            admitted metrics beat a category-history baseline and a two-stage bridge through the Question 1 forecasts? Registered before fitting;{' '}
            {dt.meta.n_new_evaluations} new evaluations, counted separately from the {q1Evaluations}.
          </p>
          <p className="small">
            <a href={hrefFor(ROUTES.results)}>Fantasy Results</a> · <a href={hrefFor(ROUTES.players)}>declared player cases</a>
          </p>
        </div>
      </div>
    </section>
  );
}

function WhySection({ targets, dt }: { targets: Target[]; dt: DirectTargets }) {
  return (
    <section className="section" aria-labelledby="why-targets">
      <h2 id="why-targets">
        Why these {numberWord(targets.length)}, and why these {numberWord(dt.targets.length)}
      </h2>
      <div className="grid-2">
        <div className="card">
          <h3>The performance targets (Question 1)</h3>
          <dl className="meta">
            {targets.map((t) => (
              <Pair key={t.id} k={t.short}>
                {t.why} <span className="muted">Not established: {t.not_established}</span>
              </Pair>
            ))}
          </dl>
        </div>
        <div className="card">
          <h3>The fantasy categories (Question 2)</h3>
          <dl className="meta">
            {dt.targets.map((t) => (
              <Pair key={t.id} k={directShort(t)}>
                {t.why_chosen} <span className="muted">What it misses: {t.what_it_misses}</span>
              </Pair>
            ))}
          </dl>
        </div>
      </div>
    </section>
  );
}

function DirectTargetsSection({ dt }: { dt: DirectTargets }) {
  return (
    <section className="section" aria-labelledby="direct-targets">
      <h2 id="direct-targets">The {numberWord(dt.targets.length)} fantasy categories (Question 2)</h2>
      <p className="section-intro">Next-season totals and ratios, from the Question 2 target registry.</p>
      <div className="grid-2">
        {dt.targets.map((t) => (
          <article key={t.id} className="card" aria-labelledby={`dt-${t.id}`}>
            <h3 id={`dt-${t.id}`}>{directTitle(t)}</h3>
            <dl className="meta">
              <dt>Definition</dt>
              <dd>Next-season {t.definition}</dd>
              <dt>Unit</dt>
              <dd>{t.unit}</dd>
              <dt>Cohort</dt>
              <dd>{t.cohort}</dd>
              <dt>Missing / zero policy</dt>
              <dd>{t.missing_policy}</dd>
              <dt>Error weights</dt>
              <dd>{t.weights}</dd>
              <dt>Baseline (A)</dt>
              <dd>
                {t.baseline_features.map((f, i) => (
                  <span key={f}>
                    {i ? ', ' : ''}
                    <code>{f}</code>
                  </span>
                ))}
              </dd>
              <dt>Simple baseline (A2)</dt>
              <dd>
                {t.simple_baseline_features.map((f, i) => (
                  <span key={f}>
                    {i ? ', ' : ''}
                    <code>{f}</code>
                  </span>
                ))}
              </dd>
              <dt>Bridge (B)</dt>
              <dd>
                {t.bridge_label} (<code>{t.primary_bridge}</code>)
              </dd>
              <dt>Candidates</dt>
              <dd>{t.n_candidates_evaluated} metrics evaluated</dd>
            </dl>
          </article>
        ))}
      </div>
    </section>
  );
}

function DirectProtocolSection({ targets, dt }: { targets: Target[]; dt: DirectTargets }) {
  const m = dt.meta;
  const q1Evaluations = targets.reduce((n, t) => n + t.n_candidates, 0);
  const primary = dt.comparisons.filter((c) => c.family === 'primary' && c.variant === 'main').length;
  const secondary = [...new Set(dt.comparisons.filter((c) => c.family === 'secondary').map((c) => c.comparison))];
  const attr = attritionRange(dt);
  const broad = Object.entries(m.model_names).filter(([k]) => k.startsWith('KS_'));
  return (
    <section className="section" aria-labelledby="direct-protocol">
      <h2 id="direct-protocol">Question 2 protocol, in brief</h2>
      <div className="card">
        <dl className="meta">
          <dt>Registered</dt>
          <dd>
            <code>{m.protocol.file}</code>, commit <code>{m.protocol.registered_commit}</code>, before any direct-target model was fit.
          </dd>
          <dt>Models</dt>
          <dd>
            <ul className="tight-list">
              {Object.entries(m.model_names).map(([k, v]) => (
                <li key={k}>
                  <code>{k}</code>: {v}
                </li>
              ))}
            </ul>
          </dd>
          <dt>Baseline (A)</dt>
          <dd>
            Only the category&apos;s own history, opportunity, age, role and environment (Marcel-style three-year rates and projected playing time).
            Its inputs are listed per category above and are never candidates for admission.
          </dd>
          <dt>Bridge (B), selection-honest</dt>
          <dd>
            The baseline plus the out-of-time forecast of the matching performance target (
            {listPhrase(dt.targets.map((t) => `${directShort(t)} ← ${t.bridge_label}`))}). For every row, that upstream forecast&apos;s metric set was
            chosen only with outcomes from before the row&apos;s season, so no row helps select its own inputs.
          </dd>
          <dt>Direct (C) and hybrid (D)</dt>
          <dd>
            C adds the metrics the unchanged admission engine admits for the category inside each training window; D adds both the bridge forecast and
            those metrics.
          </dd>
          <dt>Broad competitors</dt>
          <dd>{broad.length ? `Every eligible candidate, no admission step: ${listPhrase(broad.map(([, v]) => v.replace(/^All candidates, /, '')))}.` : 'None.'}</dd>
          <dt>Primary comparisons</dt>
          <dd>
            {listPhrase(DIRECT_PRIMARY_COMPARISONS.map((c) => `${directComparisonTitle(c)} (${c})`))} for every category: {primary} comparisons,
            Holm-adjusted as one family.
          </dd>
          <dt>Secondary comparisons</dt>
          <dd>{listPhrase(secondary.map((c) => `${directComparisonTitle(c)} (${c})`))}; Benjamini–Hochberg within each category.</dd>
          <dt>Multiplicity</dt>
          <dd>{m.multiplicity}</dd>
          <dt>Interval</dt>
          <dd>{m.interval}</dd>
          <dt>Seasons</dt>
          <dd>
            {m.primary_years}. {m.exploratory_years}: intervals only, no p-values.
          </dd>
          <dt>Cohorts</dt>
          <dd>
            Counting categories keep players who never returned (genuine zeros). Ratio categories are scored only for pitchers with at least 20 IP the
            next season{attr ? `; ${fmtShare(attr.min, 1)}–${fmtShare(attr.max, 1)} of the pool fell short each season (${attr.first}–${attr.last})` : ''}.
          </dd>
          <dt>Evaluations</dt>
          <dd>
            {m.n_new_evaluations} new metric × target evaluations, reported separately from Question 1&apos;s {q1Evaluations} and never added to them.
          </dd>
        </dl>
      </div>
    </section>
  );
}

function PermissionsSection() {
  return (
    <section className="section" aria-labelledby="permissions">
      <h2 id="permissions">Data-provider permissions (both questions)</h2>
      <div className="card prose">
        <p>
          MLB Advanced Media (MLB Stats API, Baseball Savant) and Sports Reference (Baseball-Reference) restrict redistribution of their data. The
          repository therefore ships code, file checksums and aggregate results, not raw player panels; the panels are rebuilt locally from the
          original sources. The Question 2 player cases show the study&apos;s own forecasts next to public season totals.
        </p>
      </div>
    </section>
  );
}

function DirectTiersSection({ dt }: { dt: DirectTargets }) {
  return (
    <section className="section" aria-labelledby="direct-tiers">
      <h2 id="direct-tiers">Evidence tiers across both questions</h2>
      <div className="card">
        <ol className="tight-list" style={{ paddingLeft: '1.4rem' }}>
          {dt.meta.tiers.map((t) => {
            const m = /^(\d+)\s+(.*)$/.exec(t);
            return <li key={t}>{m ? m[2] : t}</li>;
          })}
        </ol>
        <p className="muted small" style={{ marginTop: 10, marginBottom: 0 }}>
          Every Question 2 result card in the lab names its tier from this list. A frozen commit does not make an already-played season prospective.
        </p>
      </div>
    </section>
  );
}

function DirectHistorySection({ dt }: { dt: DirectTargets }) {
  const m = dt.meta;
  return (
    <section className="section" aria-labelledby="direct-history">
      <h2 id="direct-history">Question 2: experiment history and source checksums</h2>
      <div className="card">
        <ol className="tight-list" style={{ paddingLeft: '1.4rem', marginBottom: 14 }}>
          <li>
            Protocol registered at commit <code>{m.protocol.registered_commit}</code> (<code>{m.protocol.file}</code>).
          </li>
          {m.protocol.amendments.map((a) => (
            <li key={a}>Amendment {a}.</li>
          ))}
          <li>
            App data exported {m.built_utc} at repository commit <code>{m.repo_head_at_export}</code>.
          </li>
        </ol>
        <details className="data-table">
          <summary>Show all {m.source_files.length} source checksums</summary>
          <DataTable
            caption="SHA-256 of every source artifact behind direct_targets.json"
            rows={m.source_files}
            rowKey={(r) => r.key}
            columns={[
              { key: 'key', label: 'Table', render: (r) => r.key.replace(/_/g, ' ') },
              { key: 'file', label: 'Source file', render: (r) => <code style={{ overflowWrap: 'anywhere' }}>{r.path}</code> },
              { key: 'hash', label: 'SHA-256', render: (r) => <span className="hash">{r.sha256}</span> },
            ]}
          />
        </details>
      </div>
    </section>
  );
}

function Pair({ k, children }: { k: string; children: React.ReactNode }) {
  return (
    <>
      <dt>{k}</dt>
      <dd>{children}</dd>
    </>
  );
}
