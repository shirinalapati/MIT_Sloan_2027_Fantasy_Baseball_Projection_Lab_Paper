# App test log: five-destination redesign (2026-11-30)

**Where:**
- Worktree: `~/MIT_Sloan_app_redesign`, branch `final/app-redesign`.
- Branched from `final/sloan27-submission` at `82a447d`.
- Commits: `d51bd1c` (redesign) and `d2e1565` (audit follow-ups, PDF fixes, tests, screenshots), plus the docs/final commit on top.

**What was run:** every command below was run on the current code. The earlier reports of "117 unit + 17 e2e" were not reused; the
suites were rewritten for the new architecture and run fresh.

**Environment:**
- Node 24 with npm 11.3.
- Chromium from Playwright 1.49.1.
- macOS (Darwin 23.1).

## Commands and results

**In the worktree** (`app/`; final state):

| Command | Result |
|---|---|
| `npm run validate-data` | **OK, 11 files**. Notes: 7 pinned rows where the fold mean lies outside the pooled-bootstrap interval; 12 primary Q2 comparisons (Holm), 32 secondary, 24 exploratory 2026 rows without p-values, 201 Q2 evaluations (1,206 window rows), 20 declared cases; `q1_pooled.json` 208 pooled estimates (2,000 draws), 1 row with no percent scale (putouts → fielding, ΔRMSE exactly 0) |
| `npm run typecheck` (`tsc --noEmit`) | **pass**, 0 errors |
| `npm test` (Vitest, jsdom) | **23 files, 172 tests, all passed** (per file below) |
| `npm run build` (validate → tsc → vite build) | **pass**. Initial JS chunk 206 kB (66 kB gzip); before the redesign it was 277 kB. Pages are lazy chunks, and zod loads only with two research views |
| `npx playwright test` (production build served by `vite preview` on **port 4180**) | **24 passed, 0 failed** (1.2 min) |

**On a clean clone** of `final/app-redesign` at `d2e1565`, in a scratch directory:

| Command | Result |
|---|---|
| `npm ci` | **pass** (269 packages) |
| `npm run build` | **pass**, validate-data OK (11 files) |
| `npm test` | **23 files, 172 tests passed** |

**Port isolation:** the old app's dev server on 4173 was left running and untouched. `playwright.config.ts` now defaults to port 4180
(`E2E_PORT` overrides it) and starts its own `npm run build && vite preview`, so the end-to-end tests always exercise this branch's
production build.

## Vitest: per file

**Unit tests (11 files, 109 tests):**

| File | Tests | Covers |
|---|---|---|
| `tests/unit/routes.test.ts` | 8 | ≤ 5 destinations, research-view parents, no redirect for current routes, every legacy redirect (keeps the query; old `#/fantasy` → bridge; `#/value-lab` → notice) |
| `tests/unit/simple.test.ts` | 13 | fmtSig, fmtRange, interval side, `inSentence`; native effect = RMSE fields and percent; plain verdicts never call a null "harmful"; all 24 2026 rows have no p-value and the 12 primary ones read "Inconclusive"; all 20 cases' errors recomputed from full precision match the stored errors and the `helped` flag; extremes non-representative; default pair = typical helped + typical hurt from different player groups; Q1 headline wording; near-threshold note (HR C vs A and B vs A, SB C vs A; none for ERA/WHIP); `q1_pooled` matches the published pooled flagships H5, H6, H7 |
| `tests/unit/direct.test.ts` | 19 | kept from the pre-redesign suite |
| `tests/unit/directValidate.test.ts` | 14 | kept from the pre-redesign suite |
| `tests/unit/validate.test.ts` | 11 | kept from the pre-redesign suite |
| `tests/unit/lookup.test.ts` | 10 | kept from the pre-redesign suite |
| `tests/unit/wording.test.ts` | 8 | kept from the pre-redesign suite |
| `tests/unit/fantasyMath.test.ts` | 9 | kept from the pre-redesign suite |
| `tests/unit/points.test.ts` | 6 | kept from the pre-redesign suite |
| `tests/unit/casebook.test.ts` | 5 | kept from the pre-redesign suite |
| `tests/unit/format.test.ts` + `markdown.test.ts` | 3 + 3 | kept from the pre-redesign suite |

**Integration tests (12 files, 63 tests):**

| File | Tests | Covers |
|---|---|---|
| `tests/integration/app.test.tsx` | 15 | exactly 5 nav links with aria-current; research view highlights its parent; theme control; footer keeps the data-rights line, has no Issues link; 7 legacy redirects land on the right page and hash; Value Lab notice; 404 page; technical page keeps the verbatim abstract, verdict rules, Q2 protocol and permissions; every source SHA-256 is present but inside a closed disclosure |
| `tests/integration/home.test.tsx` | 6 | flow A: hero, two actions, honest note; counts from data; 3 findings; tiles = `fmtSig(rmse_b − rmse_a)` per category; "not extra home runs"; 2026 not confirmed; Finding 3 names the targets where the elastic net won; real example arithmetic; no forest plot, abstract or tool grid |
| `tests/integration/explore.test.tsx` | 5 | flows F, G: defaults to fantasy; sprint speed → baserunning shows the **pooled** estimate and its own interval, not the fold mean; → wOBA inconclusive; → SB is a Q2 screening card with no Q1 wording, one window cell per window; "Not evaluated" for fantasy and performance pairs, with no numbers; metric search keeps the URL |
| `tests/integration/fantasyResults.test.tsx` | 8 | flows B–E: four cards and the untested categories; HR native-unit wording and 2026 box (no p-value); SB tiny; ERA tie, elastic net and 20-IP conditioning; WHIP direct-over-bridge; zero-based chart; URL state; full details |
| `tests/integration/players.test.tsx` | 4 | flow H: helped + hurt typical pair with recomputed errors; other typical cases (no repeats); extremes labelled; category deep link; Stuff+ note |
| `tests/integration/howItWorks.test.tsx` | 3 | 4 steps; ten-target table; FAQ (8 questions); every research-view link |
| `explorer` (7), `targets` (6), `fantasy` (4), `casebook` (3), `models` (2) | 22 | research views at their new routes (`#/research/*`); the explorer test asserts the pooled −3.99% with interval [−5.11, −2.82], the labelled seven-fold average −4.28%, and that the fold-mean interval string is absent |

**Removed or replaced:**
- The old Home and app-shell tests were rewritten.
- The Value Lab integration test moved to `app/archive/value-lab/` with its page (not run; outside `tests/`).

## Playwright: 24 tests (all passed)

**`tests/e2e/flows.spec.ts` (16 tests).** Each test watches for console errors and warnings, page errors, failed requests and HTTP ≥ 400.

| Test | Result |
|---|---|
| **A**: at 1440×900 the hero, both buttons, the honest note and Finding 1 are inside the first viewport; two questions, categories and a limitation are visible | ✓ |
| **B**: HR shows "about 0.15 HR smaller", "not extra home runs for any player", a real case, and an inconclusive 2026 box with "no p-value" | ✓ |
| **C**: SB shows "about 0.035 SB smaller", "In practical terms the gain is tiny", and no draft hype | ✓ |
| **D**: ERA shows the tie, the elastic net, and "at least 20 innings the next season" | ✓ |
| **E**: WHIP shows "the clearest case where the direct route won" and the elastic-net check | ✓ |
| **F**: Home → sprint speed → baserunning (yes) → wOBA (inconclusive) → SB (Q2 card, no Q1 wording) | ✓ |
| **G**: "Not evaluated" for FIP and HR pairs, with no interval | ✓ |
| **H**: the two cards' miss before/after/change recomputed from `direct_targets.json` | ✓ |
| **I**: full research details table and sources; the complete research view; model comparison and earlier bridge reachable from How It Works; checksums collapsed | ✓ |
| **J**: reload keeps the view; back/forward; old `#/targets?target=whip` lands on WHIP with a rewritten hash; skip link first on Tab; keyboard nav moves focus to the new H1 | ✓ |
| **K**: no horizontal overflow at 360, 390, 768, 1280 and 1440 on all 5 destinations and 6 research views (55 page loads); the mobile menu opens with the keyboard and works | ✓ |
| **K**: fantasy results at 360 px with every disclosure open, all four categories | ✓ |
| **L**: all 11 routes load with no console errors, failed requests or external images | ✓ |
| **M**: no `github.com` links on the 5 destinations; the technical page says the release is pending | ✓ |
| No 2026 p-values on any category page | ✓ |
| **Audit follow-ups**: pooled estimate and interval on the Q1 card, no −5.15; research view labels the seven-fold average; selection-exercise wording ("than the history-only picks", "more innings", "Illustrative only"); "Close to the line" note; 2026 cohort relabel | ✓ |

**`tests/e2e/a11y.spec.ts` (3 tests):**

| Test | Result |
|---|---|
| axe (wcag2a/aa, wcag21a/aa), light: 16 pages, each audited twice (as loaded, then with every `<details>` open). 0 serious or critical violations | ✓ |
| axe, dark: same 32 audits. 0 serious or critical violations | ✓ |
| Keyboard only: type in the combobox, highlight the option, Enter; Space on a target chip; Enter opens a disclosure; focus outline visible; Enter on a category card updates the URL | ✓ |

**`tests/e2e/screenshots.spec.ts` (5 tests):** writes the screenshots listed below. ✓

## Screenshots (`final_review/ui/`)

- **Format:** JPEG, quality 60. The run writes 64 files.
- **Coverage:** every public route and research view at 1440 and 390; the primary destinations also at 768 and 1280 and in dark mode.
- **Files:**
  - `00-home-first-screen-{desktop-1440,mobile-390}`: the newcomer's first screen.
  - `01-home`, `02-explore-fantasy`, `03-explore-sprint-baserunning`, `07-fantasy-results-hr`, `11-player-stories`, `13-how-it-works`. Each is captured at `desktop-1440`, `mobile-390`, `768` and `1280`, plus `desktop-1440-dark` and `mobile-390-dark`.
  - `04-explore-sprint-woba`, `05-explore-sprint-sb`, `06-explore-not-evaluated`, `08…10-fantasy-results-{sb,era,whip}`, `12-player-stories-extremes`: desktop and mobile.
  - `20-research-metric-evidence`, `21-research-fantasy-details`, `22-research-models`, `23-research-all-cases`, `24-research-earlier-bridge`, `25-technical-documentation`: desktop and mobile.
  - `before/`: 13 pre-redesign screenshots from `82a447d`, for comparison.
- **Checked by eye:**
  - Home first screen at 1440 (promise, buttons, note, two questions and Finding 1 all visible).
  - Home full page at 1440.
  - Fantasy Results HR at 1440 in light and dark.
  - Explore sprint speed → baserunning at 1440 (pooled 1.402 → 1.346, −3.99%, range −5.11% to −2.82%).
  - Player Stories at 390.
  - Explore and Fantasy Results SB at 390 (on the dev server, before the final run).
  - Text, cards and charts fit with no clipping. The marker chart's "Actual" bar no longer covers its tick label after a fix.
  - The other screenshots were generated by the suite but not each opened by eye.

## Manual checks

- Light/dark toggle (System/Light/Dark) still works (integration test plus the dark screenshots).
- All disclosure controls are native `<details>`/`<summary>`: mouse, touch and keyboard work without script, and axe passes with them open.
- Colour is never the only signal. Badges carry text and an icon; "No reliable difference" and "Inconclusive" use the neutral style, not red.
- Body text is 16 px or larger on the new pages; the stylesheet's minimum is 14 px (0.875 rem); chart tick text is 13 px.
- Hash routes: reload, deep links and back/forward verified (flow J). Vercel needs no rewrites; `vercel.json` is unchanged.

## Not verified, or out of scope

- **No deployment or remote action** was attempted: nothing was pushed, deployed or published. Production behaviour on Vercel is
  inferred from the `vite preview` production build; the live site was not tested.
- **Other browsers:** only Chromium was run. Safari and Firefox were not tested.
- **Screen readers:** no manual screen-reader pass; only axe and the role/name queries in the tests.
- **Repository links:** the technical documentation page still links to the two GitHub repositories, which name the account. These
  links are flagged as an anonymity decision for the author. The five public destinations have no repository links.
- **New export not yet in the reproduction docs:** `app/public/data/q1_pooled.json` is generated by `npm run export-q1-pooled`, which
  reads the canonical multiplicity CSV from the research worktree (`PSL_ROOT`). It is a new export step. REPRODUCING.md is maintained
  in the main worktree and still needs a line for it.

## Independent re-run by the parent session (2026-11-30, same day)
Run in `~/MIT_Sloan_app_redesign/app` on the final code. Run a second time after the verdict-label and wording follow-up.

| Command | Result |
|---|---|
| `npm run validate-data` | OK, 11 files (notes: 7 pinned fold-mean exceptions in `evaluations.json`; 12 primary + 32 secondary + 24 exploratory 2026 rows; 201 evaluations; 20 cases; 208 pooled Q1 estimates) |
| `npm run typecheck` | clean |
| `npx vitest run` | **23 files, 172 tests passed** (both runs) |
| `npm run build` | built |
| `npx playwright test` (port 4180, production build via `vite preview`) | **24 passed** in 1.2 min (both runs) |

Follow-up changes made by the parent session, all tested:
- Near-threshold verdict label "Supported, but close to the line" (HR C vs A, HR B vs A, SB C vs A). The unit test was extended.
- "change in the typical size of forecast errors" wording on Home and Fantasy Results.
- The `export-q1-pooled.mjs` default `PSL_ROOT` is now relative to the repository instead of a home-directory path.

Screenshots in `final_review/ui/` were regenerated by the suite on the second run. They show the new labels; the parent session checked the label crop by eye.

## Beginner-first pass (web fork, 2026-11-30)
Branch `final/web-beginner`, run in `~/MIT_Sloan_app_redesign/app` on the final code. The end-to-end suite used port 4180; the dev server on 4173 was not touched.

| Command | Result |
|---|---|
| `npm run validate-data` | OK, 11 files (same notes as above) |
| `npm run typecheck` | clean |
| `npx vitest run` | **24 files, 183 tests passed** (was 23 / 172: new `tests/unit/guide.test.ts` with 6 tests, plus 5 new integration tests) |
| `npm run build` | built |
| `npx playwright test` (port 4180, production build) | **24 passed** (1.2 min) |

Test changes:
- **New unit tests (`guide.test.ts`):** every number in the category guide is checked against `direct_targets.json`: yearly selection counts, the "kept in most years" threshold, history-echo stats, the reasons popular stats did not add, evidence words and the shared-picks figure.
- **Fantasy Results integration tests:** they now check the guide cards (built from the data), the guide buttons, and the absence of codes, paths and checksums on the page ('C vs A', 'KS_enet', '.csv', 'sha256', 'xwoba_w2', 'ΔRMSE', 'Adjusted p', 'Study label'). They also check the single "For researchers" link.
- **Explore integration tests:**
  - "Not evaluated" became "Not tested", with the plain "I did not test this statistic for this prediction because …" sentence.
  - Evaluated cards say "I tested this statistic for this prediction."
  - The partner input is named in words, the search list has no feature codes, the target definition is shown, and Stuff+ carries an in-house label.
- **End-to-end flows:**
  - The Fantasy Results heading changed.
  - The Home action "See fantasy findings" became "See the fantasy guide".
  - Flow I now reaches the exact numbers and source files through the research link, because the public page no longer shows them.
  - The near-threshold note is checked in the research view, and in plain words on the public guide.

Screenshots in `final_review/ui/` were regenerated by the suite. These were checked by eye:
- `00-home-first-screen-desktop-1440.jpg` and `00-home-first-screen-mobile-390.jpg`;
- `07-fantasy-results-hr-desktop-1440.jpg` and `07-fantasy-results-hr-mobile-390.jpg`;
- `02-explore-fantasy-desktop-1440.jpg`, `05-explore-sprint-sb-desktop-1440.jpg` and `06-explore-not-evaluated-desktop-1440.jpg`;
- `11-player-stories-desktop-1440.jpg` and `13-how-it-works-desktop-1440.jpg`.

One layout bug found by eye was fixed: the yearly-test strip on the Explore fantasy card was stacked into one narrow column, because of a CSS class shared with a research view.

Not verified: Safari and Firefox; a manual screen-reader pass; any real-user timing of the "30 seconds to understand" goal.

## Parent re-run after merging the beginner pass (2026-11-30, night)
Run on `final/sloan27-submission` in the main worktree, after the web, docs and experiment branches were merged and the FAQ/guide-wording follow-up (`d26e75c`) was added.

| Command | Result |
|---|---|
| `npm run validate-data` | OK, 11 files |
| `npm run typecheck` | 0 errors |
| `npx vitest run` | **24 files, 183 tests passed** |
| `npm run build` | built |
| `npx playwright test` (port 4180) | **24 passed** (axe light/dark, keyboard, 360–1440 px, flows A–M) |

Screenshots in `final_review/ui/` were regenerated by this run. The Home first screen and the Fantasy Results guide were inspected by eye.

## Update 2026-12-01: "How fantasy baseball works" guide and the four-of-ten scope note
**Where:** branch `final/sloan27-submission`, main checkout (`app/`). Node 24 and npm 11.3; Chromium from Playwright 1.49.1.

**What changed:**
- A new page at `#/how-it-works/fantasy-baseball`, linked from How It Works, Fantasy Results, Home and Explore Metrics, with no navigation item of its own. It has:
  - rotisserie mini-standings (ties share points; ERA and WHIP lowest-is-best);
  - a head-to-head category week (6–3–1);
  - a points calculator with editable Yahoo default weights, labelled "Educational arithmetic, not a projection".
- One shared scope sentence (`COVERAGE_SENTENCE`) on Home, Fantasy Results and How It Works, plus a matching note on Explore Metrics.
- The retired Value Lab notice now points to the guide.
- The new code is `src/lib/fantasyFormats.ts`, `src/pages/FantasyBasics.tsx` and `src/components/Coverage.tsx`. No data file changed.

| Command | Result |
|---|---|
| `npm run validate-data` | **OK, 11 files** (unchanged data) |
| `npx tsc --noEmit -p tsconfig.json` | **pass**, exit code 0 |
| `npx vitest run` | **26 files, 209 tests, all passed** (183 before, plus 26 new). New: `tests/unit/fantasyFormats.test.ts` (16) and `tests/integration/fantasyBasics.test.tsx` (10); `fantasyResults.test.tsx` was updated for the new wording |
| `npm run build` | **pass**; the new page is a lazy chunk of 17.65 kB (6.09 kB gzip) |
| `npx playwright test` (port 4180) | **25 passed, 0 failed** (1.2 min). The guide was added to the axe scan (light and dark, every disclosure open), the no-sideways-scroll check (360–1440 px) and the screenshots. A new keyboard flow (L) covers the guide |

**One failure on the first run, fixed:** the scope note first sat under "Two questions" on Home. It pushed the first finding card below the 1440×900 first screen, which flow A guards. The note moved into the Finding 2 card, and the first screen is unchanged.

**Screenshots:** `final_review/ui/14-how-fantasy-baseball-works-{desktop-1440,mobile-390,768,1280}.jpg`, plus dark samples. They were checked by eye on desktop, mobile and dark. At 390 px the four-team standings table scrolls inside its own region, and the page itself does not scroll sideways.

## Update 2026-12-01: Explore Metrics shows prediction error in baseball units
- **Change:** each metric × target result card now shows the error before → after in the target's units (home runs, stolen bases, ERA, WHIP, wOBA points, FIP units, baserunning runs per 100 times on base, fielding runs per 1,000 innings, WAR per 600 PA, WAR per 200 IP), the difference, and the percentage underneath. The selected-statistics features, search, filters and navigation are unchanged.
- **Source of every number:**
  - Question 1 uses the pooled 2019–2025 matched pair in `q1_pooled.json` (`pooled_base_rmse`, `pooled_delta_rmse`).
  - Question 2 uses each window's matched pair (`baseline_rmse`, `oos_rmse_delta`), which was added to `direct_targets.json` evaluations straight from `two_question/results/direct_feature_evaluations.csv`. The rest of that file is byte-identical.
  - In both cases the published percentage is exactly 100 × ΔRMSE / baseline RMSE. validate-data now enforces this for all 1,206 Question 2 windows; it already did for Question 1.
- **Tests:** validate-data OK (11 files); typecheck clean; Vitest 27 files, 215 tests, all passed (new `tests/unit/errorUnits.test.ts` checks every displayed before, after and difference against the matched pair for all Question 1 and Question 2 results); build OK; Playwright 25 passed.

## Update 2026-12-01: "How I predict this" and clearer statuses on Explore Metrics
- **Explanation per target:** each of the ten targets now has a short "How I predict …" explanation under the target definition. The baselines were verified against the model code: Question 1 against `q1_reanalysis/src/psl/catalog.py` and `components.py`, Question 2 against registered protocol §5 and `direct_targets.json targets[].baseline_features`. The text distinguishes past, projected (Marcel-style, from past seasons only) and future playing time, and never implies the model saw future outcomes.
- **Statuses:** a statistic × target pair is now one of: Already used in the starting model, Tested and selected or not selected (the existing result cards), Not evaluated, or Not applicable.
  - The eligibility table tags PA (HR, SB) and IP (ERA, WHIP) as "context", but the baselines contain past and projected playing time, so those pairs now read "Already used in the starting model".
  - Park factor for SB stays "Not evaluated", because the SB baseline has no park term.
  - Family screens and hitter/pitcher mismatches read "Not applicable".
- **Tests:** Vitest 27 files, 218 tests passed (new tests: switching targets, PA → HR, IP → ERA, park → SB); validate-data OK; build OK; Playwright 25 passed. One stale e2e assertion for the deleted "no p-value" phrase was updated.
