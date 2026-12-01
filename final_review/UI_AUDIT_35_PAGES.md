# UI audit of the 35-page screenshot PDF (pre-redesign app)

**Source:** "Fantasy Projection Lab Web Application.pdf" (Downloads, 14.2 MB, 35 pages: a Google Docs export of full-page screenshots).

**How it was read:** with the Read tool, pages 1–10, 11–20, 21–30 and 31–35. Every page was inspected. The screenshots are downscaled, so the
smallest table text and some chart labels are only partly legible. Where a reading depends on legible small print, the entry says so.

**Comparison images:**
- Pre-redesign screenshots are in `final_review/ui/before/` (from the app at `82a447d`).
- Post-redesign screenshots are in `final_review/ui/`.

**Branch:** `final/app-redesign`. Commits: `d51bd1c` (redesign) and `d2e1565` (audit follow-ups, PDF fixes, tests, screenshots).

**Navigation before the redesign:** 8 equal tabs (Home · Metric Explorer · Fantasy Targets · Fantasy Linkage · Player Casebook · Model
Comparison · Value Lab · Methods & Sources).

**Navigation after the redesign:** 5 primary destinations (Home · Explore Metrics · Fantasy Results · Player Stories · How It Works) and 6
research views. Every old route redirects to its new home (`app/src/lib/routes.ts`).

## Page by page

### Home: PDF pages 1–3

**Page 1: header and first screen**
- **Seen:**
  - The brand line carries a two-line subtitle, the 8-tab nav and the System/Light/Dark toggle.
  - Eyebrow "PAPER ID 18 · MIT SLOAN …", then the H1 "Fantasy Projection Lab" and a lede that repeats the subtitle.
  - "Two questions": two long cards (Q1 with 163/208 text and buttons "Open the Metric Explorer" and "Model Comparison"; Q2 with "Open Fantasy Targets").
  - "The 30-second version", in three dense columns (What was asked / What surprised / What is and isn't proven).
  - "What the study asks", with three paragraphs. These quote the **pooled** sprint-speed numbers: −3.99% [−5.11, −2.82]; wOBA +0.06% [−0.07, +0.20].
- **Decision:**
  - Replace the whole entrance with one promise ("Which baseball stats actually help predict next season?"), a subtitle and two buttons ("Explore a stat", "See fantasy findings").
  - Add the honest note "Research on previous MLB seasons · Not live projections or 2027 player picks".
  - Put the two questions in two sentences.
- **Now:**
  - `#/` hero and "Two questions".
  - The 30-second content is folded into the three findings on Home.
  - The pooled sprint-speed numbers sit under Finding 1's "The numbers behind this".

**Page 2: tiers, tools and the start of the flagship plot**
- **Seen:**
  - "Three kinds of evidence, labelled everywhere": three tier cards.
  - "Tools": seven tool cards, including Value Lab.
  - "Headline contrasts across three evaluation designs": a large forest plot, H1 xwOBA→wOBA to H6 strikeout rate→FIP, each with Pooled 2019–25 / Nested 2021–25 / 2026 rows.
- **Decision:** remove the tier cards, tool grid and forest plot from Home.
  - Tiers are explained once, in context.
  - Tools are reached through the five destinations.
- **Now:**
  - The forest plot and its metadata moved, unchanged, to `#/how-it-works/technical`, under "Seven pre-specified headline contrasts (H1–H7)" (collapsed).
  - Tier definitions are on the same page.

**Page 3: flagship plot H4–H7 and its data table**
- **Seen:**
  - The data table is expanded: **21 rows** (7 contrasts × 3 designs), with Holm p and BH q. The review notes said "15 rows".
  - An "About this result" metadata block.
  - A "Read this first" callout (no 2027 forecasts; wOBA/FIP/WAR are not fantasy categories; 2026 is retrospective).
  - The footer has a "Feedback (GitHub Issues)" link.
- **Decision:**
  - Keep the table only in the technical documentation.
  - Move the "Read this first" points into the Home footnote and How It Works → Limitations.
- **Now:**
  - The `#/how-it-works/technical` table is unchanged.
  - The footer no longer has a GitHub Issues link; the technical page keeps one and says the final revision is not yet published.

### Metric Explorer: PDF pages 4–7

**Page 4: picker and the sprint speed → baserunning card**
- **Seen:**
  - Combobox "Metric (163 in the catalog)", then target chips in two rows (six performance targets; HR/SB/ERA/WHIP) and eight "Headline examples" chips.
  - Card sentence: "RMSE changed by −4.28% on average across 7 out-of-time folds (95% CI [−5.15, −3.02])".
  - Six tiles. The first is "ΔRMSE, mean of 7 folds −4.28%, 95% CI [−5.15, −3.02]".
  - The fold-by-year chart, ending in "Mean of 7 folds, 95% player-cluster bootstrap CI".
  - The "Why this verdict" panel.
- **Problem not in the notes (estimand mixing):**
  - The −4.28% is the seven-fold average, but the interval beside it is a bootstrap of the **pooled** change, which is a different estimand.
  - Home (page 1) quoted −3.99% [−5.11, −2.82] for the same pair, so the two pages disagreed.
- **Decision:**
  - First screen: "What are you trying to predict?" (Fantasy by default, switch to Baseball performance), then a searchable "Which statistic should we test?".
  - Then a plain answer, the typical miss in target units, one chart and an honest uncertainty line, with everything else behind disclosures.
  - The pooled estimate (−3.99%, range −5.11% to −2.82%) is shown with its own interval, from the new `q1_pooled.json`.
  - The seven-fold average (−4.28%) appears only in research details, labelled "as published", with no interval.
- **Now:**
  - `#/explore` (example: `?group=performance&target=baserunning_rv&metric=sprint_speed`).
  - The research view `#/research/metric` uses the same estimand rule: pooled row with interval, plus a separately labelled seven-fold average.

**Page 5: nested windows, subgroups and metadata**
- **Seen:**
  - "Nested window verdicts, 2021–2026": six boxes, all Projection.
  - "ΔRMSE % by subgroup": 11 subgroups, with the data table expanded.
  - "About this result", listing 7 source files with sha256.
- **Decision:** keep all of it, but behind the research view.
- **Now:**
  - The plain card's "How reliable was it?" gives "Passed the rules in 5 of 5 years" and the 2026 label.
  - The full panels are in `#/research/metric`.

**Page 6: same metric across targets, and the Q2 table**
- **Seen:**
  - "Same metric, different targets": a forest of fold means, each with the pooled CI (same mixing).
  - "Same metric, fantasy categories (Question 2)": HR not evaluated (relevance screen); SB Projection −0.66%, 7/8, 4 of 6 windows; ERA/WHIP "No eligibility record. The catalog lists this as a hitter metric…".
- **Decision:**
  - The cross-target list becomes a short "Same stat, other targets" disclosure, with pooled values and Q2 admission status kept separate.
  - Plain "not tested" reasons. A hitter stat for a pitcher category now reads "…is a hitter stat, and ERA is a pitcher category".
- **Now:** `#/explore` disclosure, and `#/research/metric` (whose forest plot now uses pooled estimates with their own intervals).

**Page 7: all 26 baserunning candidates, and the footer**
- **Seen:**
  - The table has columns "ΔRMSE % (mean of folds)" and "95% CI" side by side (same mixing).
- **Decision:**
  - Research view only.
  - Columns become "ΔRMSE %, pooled 2019–25", "95% player-cluster interval" and "Seven-fold average (as published)".
- **Now:** `#/research/metric`.

### Fantasy Targets: PDF pages 8–12

**Page 8: "Direct fantasy forecasts (Question 2)"**
- **Seen:**
  - "The short answer" paragraphs (WHIP −5.41%, ERA −4.61%, HR −1.89%, SB −0.56%; "only 0.0353 SB of RMSE").
  - The "What this is, and what it is not" callout.
  - A 12-row forest of the primary comparisons, with its data table.
- **Decision:**
  - New primary landing page: four category cards first.
  - The chosen category's story: what is predicted; the native-unit change in typical miss (e.g. "0.15 HR smaller", explicitly "not extra home runs for any player"); a plain verdict; a zero-based A/B/C chart with the tuned elastic net as a reality check.
- **Now:**
  - `#/fantasy-results?category=hr|sb|era|whip`.
  - The forest and the full numbers are in `#/research/fantasy`.

**Page 9: category cards and the HR evidence card**
- **Seen:**
  - "Categories at a glance": four dense cards.
  - The HR card: definition, cohort and "Genuine zeros 3.0%–16.6%".
  - Baseline inputs shown as raw code chips (`age_c2`, `pa_marcel`, `hr_rate_m3` …).
  - Three primary comparison cards with RMSE, MAE and Holm p; "In native units: … median absolute shift 1.287 HR …".
- **Problem not in the notes:** baseline inputs appeared only as variable codes.
- **Decision:**
  - The one-click "More detail" layer lists the inputs in plain words, from the registered protocol §5.
  - The codes stay in "Full research details".
- **Now:** `#/fantasy-results` → "More detail: seasons, inputs and who is included" and "Full research details".

**Page 10: season by season, the 2026 check, and direct vs bridge**
- **Seen:**
  - A per-season chart for C vs A with pooled and 2026 rows, and a season-level t-interval.
  - "2026 retrospective check" table of six comparisons, all "Interval includes 0".
  - "Direct or through the performance forecast?" cards, and a head-to-head line (Holm p 0.498).
- **Decision:**
  - 2026 becomes its own dashed box: "Exploratory", one sentence, "Inconclusive…", "no p-value is reported", and no green check.
  - Per-season values move to the detail layer.
  - The C≈B tie, or WHIP's direct win, is stated in words.
- **Now:** `#/fantasy-results`. The full tables are in `#/research/fantasy`.

**Page 11: secondary, descriptive, sensitivity and post hoc tables**
- **Seen:**
  - 9 secondary rows (BH): D vs C worse; KS_ridge vs C worse; A2 vs A worse.
  - 12 descriptive and sensitivity rows.
  - 6 post hoc amendment rows.
- **Decision:** research view only. The plain page cites only the elastic-net reality check, the hybrid and the A2 baseline lesson, each in one sentence.
- **Now:** `#/research/fantasy`.

**Page 12: selection exercise, negative findings, cohorts**
- **Seen:**
  - "Pitchers: … saved 122–134 more runs per season on average." The independent audit found this framing incomplete: it is a difference between two sets of picks, and part of it is volume.
  - A 9-item "Negative, null and uncertain findings" list.
  - "Cohorts and attrition" tables.
- **Decision:**
  - The selection sentence now reads "their picks saved 122–134 more runs per season than the history-only picks (runs saved are each measured against the pool's reference ERA …). Part of this is volume: those picks also threw about 811–1,174 more innings per season. Illustrative only: no ADP, positions or replacement level."
  - The negative findings are kept. Their essentials are on the plain pages: SB tiny, C≈B ties, elastic net wins ERA/WHIP, 2026 inconclusive, attrition.
- **Now:** `#/research/fantasy`. Plain equivalents are on Home, `#/fantasy-results` and How It Works → Limitations.

### Fantasy Linkage: PDF pages 13–17

**Page 13: "Fantasy Linkage Explorer"**
- **Seen:**
  - Callouts "A separate, earlier analysis" and "Evidence tier: Exploratory fantasy linkage".
  - Three control rows (5 comparison kinds, 6 target forecasts, 8 outcomes).
  - The "wOBA forecast → Home runs (HR)" card: −1.02%, Holm p 0.310, by-season chart.
- **Decision:**
  - Removed from the main navigation and renamed "Earlier exploratory bridge".
  - The callout now explains "Why a newer, direct test was needed".
- **Now:**
  - `#/research/bridge`. The old `#/fantasy` redirects there.
  - Fantasy Results and the footer link to it with one sentence of context.

**Page 14: baseline vs augmented, Level 1 correlation, metadata, 48-result matrix**
- **Seen:** "48 results: Adds information × 6, Gain not robust to multiplicity × 11, No detectable gain × 31". A hitter matrix 4 × 8 with tiny glyph cells.
- **Decision:** unchanged, in the research view.
- **Check:** the matrix heading looked like "2021–2026 pooled" at PDF resolution. The source reads "2021–2025 pooled" (`Fantasy.tsx`), so no fix was needed.

**Page 15: rest of the hitter table; pitcher matrix and table**
- **Seen:** the remaining rows of the hitter table, then the pitcher matrix (FIP and pitcher bWAR) with its 16-row table.
- **Decision:** unchanged, in the research view.

**Page 16: "Who is in the fantasy pools"; illustrative draft backtest**
- **Seen:** both tables are **cut off at the right edge** ("Meets AB/IP floor for ratio categori…", "Spearma…"). They scroll sideways, but nothing signals that.
- **Problem not in the notes:** hidden columns.
- **Decision:** add a pure-CSS scroll cue (edge shadows) to every `.table-scroll`.
- **Now:** in `global.css`, applies to all wide tables.

**Page 17: rest of the backtest (2026 exploratory rows) and the footer**
- **Decision:** unchanged, in the research view. The backtest stays labelled illustrative.

### Player Casebook: PDF pages 18–21

**Page 18: Question 2 featured cases**
- **Seen:**
  - "Featured cases: one per category, by selection rule" (4 rules).
  - Four dense cards: Jonah Heim, Xander Bogaerts, Tony Watson, Nick Sandlin. Each has baseline/direct/realised tiles, raw admitted-metric codes, history, mechanism and "what it misses".
  - A "Negative count forecasts can happen" callout.
- **Decision:**
  - Default to two contrasting **typical** cases: Nick Sandlin (WHIP, improved) and Jonah Heim (HR, worsened).
  - Each is shown on a shared native-stat axis (Before / After / Actual), with errors recomputed from the three full-precision values and the reason it was chosen.
  - Extremes are labelled non-representative.
- **Now:**
  - `#/players`, followed by "The other typical cases" (Xander Bogaerts, Tony Watson) and filters (category × rule).
  - The negative-forecast note is a disclosure.

**Page 19: "All 20 declared cases" table**
- **Seen:** filters, and "Listing 20 of 20 …: 10 helped, 10 hurt".
- **Decision:** research view.
- **Now:** `#/research/cases`. Player Stories says "10 of the 20 improved".

**Page 20: Question 1 casebook (Stuff+ → FIP), 60 of 420 cases**
- **Seen:** "Tyler Rogers" appears five times among the largest increases (consecutive seasons).
- **Problem not in the notes:** repeated seasons of the same player look like independent anecdotes.
- **Decision:** a data-driven note above the table: "N players appear in more than one season in this list (up to k seasons for one player). Seasons of the same player are related, not independent examples."
- **Now:**
  - `#/research/cases`.
  - Player Stories says that Stuff+ is the study's own model, not FanGraphs', and that repeated seasons are related.

**Page 21: rest of the random draws, decile effects, unit translation, metadata**
- **Decision:** unchanged, in the research view.

### Model Comparison: PDF pages 22–26

**Page 22: "Takeaways" and the FIP forest**
- **Seen:**
  - Three takeaway cards. One says the tuned elastic net beat the admitted set for Hitter bWAR (−1.72%) and Pitcher bWAR (−0.78%) and that the all-feature ridge was worse for wOBA/FIP but better for both WARs.
  - A large forest with groups ADM vs B0 / KS / FIX.
- **Decision:**
  - Removed from the main navigation.
  - Home Finding 3 carries the one-screen answer: screened stats beat the simple every-candidate ridge for wOBA and FIP, though that ridge did better for Hitter WAR and Pitcher WAR; the tuned elastic net did better for Hitter WAR, Pitcher WAR, ERA and WHIP and tied elsewhere.
  - Each fantasy category's story shows the elastic-net reality check.
- **Now:** `#/research/models`, linked from How It Works, the footer and Finding 3.

**Page 23: simpler screens and estimator checks; data table**
- **Decision:** unchanged, in the research view.

**Page 24: accuracy by outer year; the 2026 check forest**
- **Seen:** groups "2026 · RETROSPECTIVE (CANONICAL RULE)" and "2026 · PROSPECTIVE (2025 ELIGIBILITY, ANY 2026 LABEL)".
- **Problem not in the notes:** the word "prospective" could be read as a prospective test, which this is not.
- **Decision:** relabel the display only. The data values are untouched.
  - "canonical cohort (playing-time rule met in both seasons)".
  - "2025-eligible cohort (any 2026 playing time; still retrospective)".
  - The callout explains that the data file's word "prospective" names a cohort rule.
- **Now:** `#/research/models`.

**Page 25: 2026 data table (20 rows)**
- **Decision:** as page 24; row labels use the same mapping.

**Page 26: "What the models are" and metadata**
- **Decision:** unchanged, in the research view.

### Value Lab: PDF pages 27–28

**Pages 27–28: "Fantasy Value Lab"**
- **Seen:**
  - The "Illustrative / unvalidated scenario: not a research finding" callout.
  - Hitter A–C and Pitcher A–C inputs, the team 5×5 line, "Why ratios come from components", and "What each player contributes".
- **Decision:** retired from the public app (the lower-risk option).
  - The source and test are archived in `app/archive/value-lab/`, outside the build and the test run.
  - `#/value-lab` now opens How It Works with a notice that the calculator was retired because it was arithmetic on made-up lines.
  - Nothing in the research pages refers to it.
- **Now:** `#/how-it-works?retired=value-lab`.

### Methods & Sources: PDF pages 29–35

**Page 29: "Methods, Limits & Sources"**
- **Seen:**
  - "About this study". It links to `github.com/shirinalapati/…` for both repositories, has "Feedback: GitHub Issues", and says "author names are omitted for blind review".
  - "The two questions".
  - The accepted abstract (verbatim) and "What changed after stronger validation".
- **Problem not in the notes (anonymity tension):** the repository links name the account, while the page says authors are omitted.
- **Decision:**
  - Default view: a visual 4-step "How the study works", the two questions with all ten targets, labels, glossary, FAQ and plain limitations.
  - This page becomes "Technical documentation", reached from How It Works and the footer.
  - The repository links stay there only, with a note that the final revision is not yet published. Whether to keep them is an author decision (see the final report).
- **Now:** `#/how-it-works` and `#/how-it-works/technical`. The abstract is verbatim and still tested.

**Page 30: "The six targets" cards**
- **Decision:** kept in the technical documentation. How It Works shows a compact table of all ten targets with "why chosen".

**Page 31: "Why these six, and why these four"; the four fantasy categories**
- **Decision:** kept in the technical documentation. The plain version is in How It Works.

**Page 32: Q2 protocol in brief; verdict roles; "Four different things called 'unstable'"**
- **Seen:** item 4 of the "unstable" list says the fold-mean point estimate and the pooled interval estimate different quantities.
- **Decision:** kept verbatim (it is study-notes text). The app now presents the two summaries apart, as that note implies.

**Page 33: caveats, data rights, permissions, tiers**
- **Decision:** kept in the technical documentation. The plain points are in How It Works → Limitations, the footer and the FAQ.

**Page 34: "Provenance" with about 60 SHA-256 rows**
- **Seen:** a giant checksum table, rendered by default.
- **Decision:** collapse it behind "Show all N source checksums". All hashes stay present; a test checks each one is inside a closed disclosure.
- **Now:** `#/how-it-works/technical`.

**Page 35: Q2 experiment history and 17 checksums; footer**
- **Decision:** as page 34; also collapsed.

## Problems found in the PDF that the review notes did not mention, and what was done

| # | Problem (page) | Fix | Where |
|---|---|---|---|
| 1 | Seven-fold average printed with the pooled-bootstrap interval; Home and Explorer gave different numbers for the same pair (pp. 1, 4, 6, 7) | Pooled estimate with its own interval on plain pages; seven-fold average only in research views, labelled, no interval | `ExploreMetrics.tsx`, `Explorer.tsx`, `q1_pooled.json` |
| 2 | "Saved 122–134 more runs" framing (p. 12) | Difference between two sets of picks, plus the volume caveat and "illustrative only" | `Targets.tsx` |
| 3 | Wide tables silently cut off (p. 16) | CSS scroll cue on every wide table | `global.css` |
| 4 | Same player repeated across seasons in the Q1 casebook (p. 20) | Data-driven repeated-player note | `Casebook.tsx` |
| 5 | "Prospective" 2026 cohort label (pp. 24–25) | Display relabel and callout explanation | `Models.tsx` |
| 6 | Raw baseline variable codes in the main reading path (p. 9) | Plain inputs from protocol §5; codes in research details | `FantasyResults.tsx`, `simple.ts` |
| 7 | Account-naming repository links next to "author names are omitted" (p. 29) | Links kept only on the technical page, with a release note; **left to the author to decide** | `Methods.tsx`, `links.ts` |
| 8 | "Feedback (GitHub Issues)" link on every page footer (all pages) | Removed from the footer | `App.tsx` |

## Review-note discrepancies

- The Home data table had 21 rows, not 15 (p. 3).
- The old Home already showed pooled numbers. The inconsistency was between Home and Explorer, not within Home.

## Not checked from the PDF

- Exact values in the smallest table cells, which are only partly legible after downscaling. Values on the new pages are tested against
  the JSON files instead.
- Interactive states (hover tooltips, focus rings) cannot be seen in static screenshots. They were checked in Playwright; see APP_TEST_LOG.md.

## Beginner-first pass (2026-11-30, branch final/web-beginner)
There are still five primary destinations, and every old link still resolves. These were preserved:
- negative findings;
- the 2021–2025 vs 2026 split;
- the hypothetical vs historical split.

| Page | Change |
|---|---|
| Home | Shorter, concrete lede. "See the fantasy guide" action. One-line "How to check a stat yourself". "How to read the picture" under the example. Interval notes say "95% uncertainty ranges" instead of "player-cluster bootstrap intervals". |
| Fantasy Results | New H1 "Which stats help forecast fantasy categories?". New lede stating there are no 2027 projections or rankings. New data-built guide with four cards. The old "Pick a category" cards and the "Three ways" section were merged: a chip picker sits in the story and "How each forecast was made" is a disclosure. The chart explains typical prediction error before naming RMSE. The "Full research details" table, codes and source list were replaced by one "For researchers" link. The earlier-bridge callout became one sentence in that link. |
| Explore Metrics | Badges say "Not tested" and "I did not test this statistic for this prediction because …". Evaluated cards say "I tested this statistic for this prediction." Study-label codes, reason codes, partner codes, file paths and checksums were removed, and the partner input is named in words. A plain target definition was added. The search list shows no feature codes. "Window" became "yearly test", and the table column "Study label" became "Why". Stuff+ carries an in-house note. "Full research details" became a "For researchers" link. |
| Player Stories | Chart legend reads "Without the added stats / With the added stats / What actually happened". |
| How It Works | Glossary split into "Baseball stats" and "Words the study uses". ERA, WHIP, wOBA, FIP, Stuff+ (in-house), exit velocity and sprint speed are defined plainly. "Typical prediction error (RMSE)" comes first. The taxonomy labels are framed as the labels used in the paper and research views. First-person wording ("I gave it a fixed role"). |
