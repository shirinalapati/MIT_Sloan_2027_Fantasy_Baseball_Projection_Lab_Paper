# App test log: two-question extension (2026-11-25)

The app is the existing Fantasy Projection Lab in `app/`, extended rather than replaced. Its data come from `app/public/data/direct_targets.json`, which `two_question/experiments/tq10_export_app.py` exports from the audited result tables. No numbers were edited by hand.

## What changed
- **New tab "Fantasy Targets"** (`#/targets`, `?target=hr|sb|era|whip`), built in `src/pages/Targets.tsx` and `src/components/Direct.tsx`:
  - It opens with a plain-English answer and a chart of the 12 primary comparisons, followed by four category cards in native units.
  - The full card for each category shows:
    - the definition, cohort and baseline inputs, labelled as baseline/history inputs;
    - C vs A, B vs A and C vs B with intervals, Holm p-values and seasons improved;
    - the secondary comparisons (on demand);
    - the season-by-season chart with a table view;
    - 2026 in its own section, with no p-value;
    - the metrics admitted in each window, with history-derivative metrics marked †;
    - links to the casebook and explorer;
    - the evidence tier, plus the source file and SHA-256 on each card.
  - If a category is missing from the data, the page shows "Not evaluated yet".
- **Home:** a two-question entrance and a 30-second summary of what is and isn't proven. The 2026 rows in the existing headline table no longer repeat the pooled p-values; they show "—".
- **Metric Explorer** (`src/pages/ExplorerDirect.tsx`):
  - The four fantasy categories are a separate group.
  - Each metric × category pair shows its own direct-target verdicts: the full-history verdict with its rationale, the verdict in each window, ΔRMSE %, folds improved, coverage and reliability.
  - Pairs that were not evaluated show "not evaluated" with the reason from the eligibility table.
  - Deep links work, for example `#/explorer?metric=sprint_speed&target=sb`.
- **Fantasy Linkage:** a banner explains that this analysis is separate from Question 2. The 2026 rows show no p-values anywhere.
- **Player Casebook** (`src/pages/CasebookDirect.tsx`): four featured cases, one per selection rule, plus a filterable table of all 20 declared cases. It also notes that a linear model can forecast negative counts.
- **Model Comparison:** a takeaways panel with Q1 selection vs baseline, selection vs tuned broad models, and Q2 direct vs bridge.
- **Methods & Sources:** new sections cover the two questions, the six-vs-four rationale, evidence tiers, the Q2 protocol, data permissions, source checksums and experiment history. The historical abstract is unchanged.
- **Data layer:**
  - a zod schema for `direct_targets.json`;
  - a lazy loader;
  - validator checks: 12 primary rows with Holm p, no p-values on 2026 rows, CI ordering, unique evaluation keys, and 20 cases whose `helped` flag matches the sign of the error change.
- **Status added after the hand-off:** a reviewer flagged that `eligibility` had no row for metrics from catalogs outside a category's candidate pool. `tq01_build.py` now writes an explicit `excluded_catalog_scope` row for each of them, the app schema and labels accept that status, and one unit test was updated to the new, correct behaviour. A copy of the data with a row removed still exercises the "no record" path.

## Commands and results (run 2026-11-25 on the final data)
| Command | Result |
|---|---|
| `npm run validate-data` | OK, 10 files. Note: direct_targets.json has 12 primary comparisons (Holm), 32 secondary (BH), 24 exploratory 2026 rows without p-values, 201 new evaluations (1,206 window rows) and 20 cases |
| `npm run typecheck` | passed |
| `npm test` (vitest) | **18 files, 117 tests passed**; the 68 original tests are unchanged |
| `npm run build` | built |
| `npx playwright test` | **17 passed** (48.9 s): axe in light and dark (including Fantasy Targets with every disclosure open), keyboard navigation, every tab on desktop and mobile, no horizontal scroll at 360 px on any screen and at 360/390 px on Fantasy Targets, the URL-state picker, no 2026 p-values, the explorer deep link to a fantasy category, and screenshots. Playwright reused the Vite dev server already running on port 4173, not `vite preview` |
| `npm ci` | not run, because it would delete `node_modules` under the running dev server. The lockfile is unchanged |

Screenshots: `app/screenshots/targets-desktop.png`, `targets-desktop-dark.png`, `targets-mobile.png`, `targets-mobile-dark.png`, plus the refreshed screenshots of the existing pages. I inspected them by eye at 1440 px (light) and 390 px (dark). Text, cards and charts fit, and numbers match the result files.

## Deployment readiness (not deployed)
- **Status:** the build passes and `vercel.json` (repository root) is configured for `app/`. No Vercel project is linked from this workspace, and nothing was deployed.
- **Before deploying:**
  1. Approve the deployment.
  2. Decide whether the 20 named Q2 cases and the existing 420-row casebook may be public.
  3. Push the branch.
  4. Import the repository in Vercel, or run `vercel` after logging in.
  5. Check the live revision against the branch HEAD.
- **Original companion site:** future-predictor-green.vercel.app is separate and must not be redeployed from this repository.
