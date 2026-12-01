# Web app claims audit: every visible headline mapped to its data

**Scope:** the five public destinations, plus the research-view statements the audit follow-ups changed.

**Branch:** `final/app-redesign`. Commits `d51bd1c` and `d2e1565`.

**Rules the app follows:**
- Every number on a page is read from `app/public/data/*.json` at runtime. Derived numbers (differences, recomputed errors, ranges) are
  computed in code at full precision, from the fields named below, and rounded once at display.
- No number is typed into JSX.
- The values quoted here were printed from the JSON by a script (`scratchpad/claims_values.txt`), not copied from the pages.

**Status key:**
- **Verified (test)**: an automated test recomputes the displayed value from the JSON and asserts it on the rendered page. Tests are
  Vitest unit/integration or Playwright e2e.
- **Verified (data)**: a direct read of one field, cross-checked by the build-time validator (`npm run validate-data`).
- **Independent**: also re-derived from player-level predictions by the coordinator's independent numeric check (all Question 2
  comparison values matched `direct_targets.json` to 1e-15; see `final_review/independent_check/claims_check.csv` in the main worktree).

**Source files and SHA-256 prefixes:** taken from `direct_targets.json → meta.source_files`, `meta.json → sources_sha256` and `q1_pooled.json → source`.

## Home (`#/`)

| Visible claim (current values) | JSON field(s) | Source artifact (sha256 prefix) | Derivation | Status |
|---|---|---|---|---|
| "163 public metrics", "6 measures", "(208 tests)" | `metrics.json` length; `targets.json` length; Σ `targets[].n_candidates` | `sloan2027/tables/table7_reason_codes_208.csv` (via exporter) | count / sum | Verified (test: `home.test.tsx`) |
| "(201 separate tests)" | `direct_targets.meta.n_new_evaluations` | Q2 registry / evaluations (`0ccd0cbe0e6b`) | read | Verified (test) |
| Finding 1: sprint speed → baserunning, "typical forecast error 3.99% smaller in tests on 2019–2025" | `flagships.json` H5 `2019–25 pooled, % [cluster CI]` = −3.99 [−5.11, −2.82] | `sloan2027/tables/table3_flagship_contrasts.csv` | the published 2-decimal string, shown at 2 decimals (no re-rounding) | Verified (data); matches `q1_pooled` to 0.01 (unit test) |
| Finding 1 numbers: nested −4.75 [−6.16, −3.30]; 2026 −3.30 [−6.68, +0.09] "includes no change"; wOBA +0.06 [−0.07, +0.20] | same row's `Nested 2021–25, %` and `2026 holdout, %`; H7 row | same | strings shown as published | Verified (data) |
| Finding 2 tiles: HR **0.15 HR** (7.89 → 7.74), 1.89% less error; SB **0.035 SB** (6.24 → 6.21), 0.56%; ERA **0.060** (1.298 → 1.238), 4.61%; WHIP **0.012** (0.214 → 0.202), 5.41% | `comparisons[target, 'C vs A', primary, main]`: `rmse_b` (before), `rmse_a` (after), `delta_pct` | `nested_target_model_comparisons.csv` (`4e2089f6d648`) | shrink = `rmse_b − rmse_a` (2 significant digits); percent = `|delta_pct|` (2 dp) | Verified (test) + Independent |
| "not extra home runs or steals for anyone"; ERA/WHIP only for pitchers with ≥ 20 IP next season | wording; `targets[].missing_policy` | protocol (`70904ccca9f2`) | text | Verified (test) |
| "In the single, already-played 2026 season, none of the four gains could be confirmed" | `retrospective_2026[target, 'C vs A']` intervals: HR [−3.13, +2.72], SB [−1.34, +1.05], ERA [−5.45, +1.40], WHIP [−3.41, +3.26] | `retrospective_2026.csv` (`f2100d086914`) | shown only if all four intervals include 0 | Verified (test) + Independent |
| Finding 3: screened beat simple every-candidate ridge for wOBA (+2.61 [1.04, 4.07]) and FIP (+5.19 [2.91, 7.57]); that ridge did better for Hitter WAR (−2.04 [−3.30, −0.79]) and Pitcher WAR (−0.68 [−0.97, −0.42]) | `model_comparisons.comparisons['KS vs ADM (kitchen minus selective)', nested]` | `sloan2027/results/nested/comparisons_default.csv` | targets listed by interval side | Verified (data); test asserts the elastic-net list |
| Finding 3: tuned elastic net better for Hitter WAR (−1.72 [−2.59, −0.85]), Pitcher WAR (−0.78 [−1.08, −0.51]), ERA (−1.70 [−2.54, −0.81]), WHIP (−1.42 [−2.25, −0.54]); tied elsewhere | Q1: `'EN-KS vs ADM (tuned elastic net on kitchen)'`; Q2: `comparisons['KS_enet vs C']` | Q1 file above; Q2 `4e2089f6d648` | interval entirely below 0 | Verified (test: "did better than screening for Hitter WAR, Pitcher WAR, ERA and WHIP") |
| Real example: Jonah Heim, HR, data through 2022 → 2023; 12.7 → 11.4, actual 18; "miss grew by 1.3 HR"; 54% helped / 46% hurt across 1,845 hitter-seasons | `cases[hr, median]`: `baseline_forecast` 12.67754, `direct_forecast` 11.39079, `realised` 18; `units[hr,'C vs A'].share_helped` 0.541, `share_hurt` 0.459, `n_rows` | `direct_target_cases.csv` (`33d3c8620982`); `units_interpretation.csv` (`a1517f5855a8`) | errors recomputed: \|12.67754−18\| = 5.3225, \|11.39079−18\| = 6.6092, change +1.2867 | Verified (test) + Independent (cases reproduce exactly) |

## Explore Metrics (`#/explore`)

| Visible claim | JSON field(s) | Source | Derivation | Status |
|---|---|---|---|---|
| Q1 card, sprint speed → baserunning: "Yes: adding Statcast sprint speed made baserunning forecasts more accurate…" | `evaluations[...].verdict` = Projection, plus the pooled interval side | `table7_reason_codes_208.csv`; `canonical_208_tests_cluster_bh.csv` | headline rule in `q1Headline` | Verified (test) |
| "Typical forecast miss, test seasons 2019–2025 pooled: 1.402 → 1.346 …, −3.99% change in error"; "Uncertainty range −5.11% to −2.82%" | `q1_pooled.rows[...]`: `pooled_base_rmse`, `pooled_delta_rmse`, `pooled_pct`, `pooled_ci_low_pct`, `pooled_ci_high_pct` | `sloan2027/results/multiplicity/canonical_208_tests_cluster_bh.csv` (`650d41efab83`, read-only from the research worktree) | baseline RMSE = ΔRMSE × 100 / pct (from the file's own columns); interval ÷ the same baseline | Verified (test + e2e); validator checks pct consistency and that verdicts and fold means agree with `evaluations.json` |
| "Better in 7 of 7 test seasons"; the by-season chart | `evaluations[...].folds_improved_share × n_folds`; `fold_deltas_pct` | `table7_reason_codes_208.csv` | round(share × n) | Verified (data) |
| Research details: "Seven-fold average (as published) −4.28% … reported without an interval" | `evaluations[...].delta_pct` | same | read | Verified (test: the old fold-mean interval string is absent) |
| Sprint speed → wOBA: "couldn't establish a reliable improvement…"; "includes no change: inconclusive" | pooled +0.06% [−0.07, +0.20] | `canonical_208_tests_cluster_bh.csv` | interval side | Verified (test) |
| Q2 card, sprint speed → SB: "Yes, in the latest window … admitted"; window strip 2021 ✗ −0.14%, 2022 ✗ −0.43%, 2023 ✓ −0.58%, 2024 ✓ −0.71%, 2025 ✓ −0.67%, 2026* ✓ −0.66% | `evaluations[sb, sprint_speed]`: `selected`, `delta_pct_of_baseline` per `window_T` | `direct_feature_evaluations.csv` (`0ccd0cbe0e6b`) | read; 2026 window marked exploratory | Verified (test: one cell per window) |
| "Admitted stats work as a team … cannot be credited to Statcast sprint speed alone" (no model-level gain attributed to one metric) | wording + `comparisons[sb,'C vs A'].delta_pct` | `4e2089f6d648` | text | Verified (test) |
| Not evaluated, fantasy (sprint speed → HR): "Its family of stats was screened out before testing…", plus registered reason "family 'speed' is outside the a priori relevance screen for HR" | `eligibility[hr, sprint_speed].status/reason` | `metric_target_eligibility.csv` (`0385c8fcfe2b`) | status → plain sentence | Verified (test + e2e) |
| Not evaluated, performance (sprint speed → FIP): "…is a hitter stat, and FIP is a pitcher target"; no verdict, no interval | `metrics[].player_types`, `targets[].group`; no `evaluations` row | — | absence = "Not evaluated" | Verified (test + e2e) |

## Fantasy Results (`#/fantasy-results?category=…`)

Values per category: C vs A, then B, C vs B, the tuned elastic net, 2026 and units.

| Category | Headline (visible) | Research numbers (full details) | Status |
|---|---|---|---|
| HR | 7.89 → 7.74 HR, about 0.15 HR smaller (1.89%); "Supported, but close to the line"; 5 of 5 seasons | ΔRMSE −1.89% [−3.28, −0.54], Holm-adjusted p 0.036; B 7.77 (−1.41%, supported but close to the line); C vs B −0.48 [−1.16, +0.18] tie (p 0.498); elastic net 7.73 (−0.03 [−0.72, +0.72] tie); 2026 −0.22 [−3.13, +2.72] (393 hitters, no p-value) | Verified (test + e2e) + Independent |
| SB | 6.24 → 6.21 SB, about 0.035 SB smaller (0.56%); "Supported, but close to the line"; "In practical terms the gain is tiny"; 3 of 5 seasons | −0.56% [−0.97, −0.15], p 0.036; B 6.22 (−0.42%); C vs B −0.14 [−0.46, +0.19] tie (p 0.578); elastic net 6.17 (−0.62 [−1.68, +0.24] tie); 2026 −0.19 [−1.34, +1.05] | Verified + Independent |
| ERA | 1.298 → 1.238, about 0.060 ERA smaller (4.61%); "Reliable improvement"; 5 of 5 | −4.61% [−6.08, −3.10], p 0.012; B 1.245 (−4.13%); C vs B −0.51 [−1.41, +0.48] tie (p 0.578); **elastic net 1.217, better than screening (−1.70 [−2.54, −0.81])**; 2026 −2.16 [−5.45, +1.40] (305 pitchers) | Verified + Independent |
| WHIP | 0.214 → 0.202, about 0.012 WHIP smaller (5.41%); "Reliable improvement"; 5 of 5 | −5.41% [−7.04, −3.76], p 0.012; B 0.208 (−3.05%); **C vs B −2.44 [−3.50, −1.25], reliable: "the clearest case where the direct route won"**; **elastic net 0.200, better than screening (−1.42 [−2.25, −0.54])**; 2026 −0.25 [−3.41, +3.26] | Verified + Independent |

**Field mapping for this page:**
- Headline values come from `comparisons[target, cmp, primary|secondary, main].{rmse_a, rmse_b, delta_pct, ci_low_pct, ci_high_pct, p_adj, seasons_improved, n_seasons, n_rows, verdict}`.
- 2026 values come from `retrospective_2026[...]`, where `p_value` is null for all 24 rows (unit-tested).
- The units line comes from `units[target, 'C vs A'].{abs_shift_median, share_helped, share_hurt, share_unchanged}`.
- Per-season values come from `per_season[...]` (`uncertainty.csv`, `c8ad66925c7f`).
- Admitted stats come from `admitted[...]` (`direct_selected_sets.csv`, `7dfc44ef6a55`), with history-derivative metrics marked †.
- Attrition comes from `attrition[...].attrition_share` over the primary seasons: **24.7%–28.0%** (`attrition.csv`, `d6ce83cf26c4`).
- Zero-count shares come from `cohorts[...]` (`cohort_manifest.csv`, `9a78a7988e25`).
- Plain input names come from protocol §5 (`direct_fantasy_targets_v1.md`). The raw codes are shown in full details.

**Other claims on this page:**

| Claim | Status |
|---|---|
| "Four of the ten standard 5×5 categories"; W/R/RBI/K/SV/AVG and points leagues not tested directly | text; verified (test) |
| ERA/WHIP conditioning: "…only defined if the pitcher threw at least 20 innings the next season; 24.7%–28.0% of the pool did not … describe pitchers who kept pitching" | verified (test + e2e) |
| Near-threshold note (full details): "Close to the line: C vs A (adjusted p 0.036) and B vs A (adjusted p 0.036)" for HR; "C vs A (adjusted p 0.036)" for SB; none for ERA/WHIP. Derived from `p_adj` (rule: supported and 0.02 < p < 0.05); the independent re-run (20,000 draws: 0.034/0.032/0.035; one flip each across 20 seeds for HR and SB C vs A) is cited | verified (unit test) |
| Error chart: zero-based bars (`ErrorBars`, "Bars start at zero"), so the 0.56% SB gain is not visually exaggerated | verified (test) |
| Category story case: the median ("typical") declared case for the category; errors recomputed | verified (test) |

## Player Stories (`#/players`)

| Visible claim | Field(s) | Derivation | Status |
|---|---|---|---|
| Nick Sandlin, WHIP, 2023 → 2024: before 1.226, after 1.273, actual 1.266; "miss before 0.040 · after 0.007 · shrank by 0.033 WHIP"; Forecast improved | `cases[whip, median]` 1.22593 / 1.27277 / 1.2659 | \|b−r\| = 0.0400, \|d−r\| = 0.0069, change −0.0331 | Verified (test + e2e; arithmetic from full precision) |
| Jonah Heim, HR, 2022 → 2023: 12.7 / 11.4 / 18.0; miss 5.3 → 6.6, grew by 1.3 HR; Forecast got worse | `cases[hr, median]` | +1.2867 | Verified |
| Other typical cases: Xander Bogaerts (SB, shrank by 0.2), Tony Watson (ERA, grew by 0.262) | `cases[sb\|era, median]` | −0.1788; +0.2620 | Verified (test: count = typical − 2) |
| "10 of the 20 improved" | Σ `cases[].helped` | count | Verified (unit test checks the `helped` flag against the recomputed sign for all 20) |
| Extremes labelled "Extreme case … Chosen for illustration; not representative" | `cases[].selection` | rule text | Verified (test) |
| Negative forecast note: "Jesse Winker's 2024 SB forecast was −0.6"; the clipped-at-zero post hoc check leaves conclusions unchanged | `cases` with a forecast < 0; post hoc amendment 2 | computed | Verified (data) |

## How It Works (`#/how-it-works`)

| Visible claim | Field(s) | Status |
|---|---|---|
| 163 metrics, 208 tests, 201 tests | as on Home | Verified (data) |
| Ten-row target table ("why chosen") | `targets[].why`; `direct_targets.targets[].why_chosen` | Verified (test: 1 + 6 + 4 rows) |
| FAQ: attrition "24.7%–28.0% of the pitcher pool drops out" | `attritionRange(dt)` | Verified (data) |
| Labels: "Exclude … not a judgement that the stat is useless"; "Diagnostic and Context also depend on human-specified labels" | text | Verified (test) |
| Research-view links (6) | `RESEARCH_VIEWS` | Verified (test) |

## Research-view statements changed by the audit follow-ups

| Statement | Before | Now | Status |
|---|---|---|---|
| Selection exercise (`#/research/fantasy`) | "…saved 122–134 more runs per season on average" | "…their picks saved 122–134 more runs per season than the history-only picks (runs saved are each measured against the pool's reference ERA, so this is a difference between two sets of picks, not runs below that reference). Part of this is volume: those picks also threw about 811–1,174 more innings per season. Illustrative only: no ADP, positions or replacement level." Runs: `decision.summary[pitcher].mean_diff_runs_saved` (B 134.0, C 121.6, D 126.8). Innings: mean over seasons of `decision.per_season.realised_ip_selected` (policy − A); C +811, D +959, B +1,174 (`decision_value*.csv`, `215e7640fe53` / `5411ecd4a280`) | Verified (e2e) + Independent (122 and 811 for the direct model) |
| Q1 estimand (`#/research/metric`) | fold mean −4.28% beside the pooled bootstrap interval [−5.15, −3.02] | pooled −3.99% with its own player-cluster interval [−5.11, −2.82]; seven-fold average −4.28% labelled "as published", no interval; candidate table has separate columns | Verified (test + e2e) |
| 2026 cohorts (`#/research/models`) | "prospective (2025 eligibility, any 2026 label)" | "2025-eligible cohort (any 2026 playing time; still retrospective)" (display mapping only; data unchanged) | Verified (e2e) |
| Rounding | some 1-decimal displays re-rounded 2-decimal strings | plain percentages are two decimals from full-precision fields; flagship strings are shown as published (two decimals) | Verified (test) |

## Not covered or not changed

- **Q1 research views (`#/research/*`) still show other published Q1 numbers exactly as exported** (e.g. subgroup point estimates,
  nested-window verdicts). These were not re-derived here, beyond the cross-file checks the validator runs.
- **The 2021 ERA/WHIP weight scaling** (2020 innings × 162/60) is not shown in the app. The coordinator notes that ERA C vs A would be
  −4.47% instead of −4.61% unscaled, with conclusions unchanged; no app change was requested.
- **Data inconsistencies found:** none in the data files. The estimand pairing in `evaluations.json` (fold mean + pooled-bootstrap
  interval) is a presentation issue. It is fixed in the app; the data are unchanged.

## Parent review follow-up (2026-11-30)
- **Verdict labels now reflect the near-threshold finding.** The plain verdict depends on the row's own adjusted p (`plainVerdict(verdict, p_adj)`, `src/lib/simple.ts`). A supported verdict with 0.02 < adjusted p < 0.05 reads **"Supported, but close to the line"**: HR C vs A, HR B vs A and SB C vs A, each at 0.036. Supported verdicts at 0.012 (ERA, WHIP, SB B vs A) keep **"Reliable improvement"**. Basis: independent check row P-MC (`final_review/independent_check/claims_check.csv`).
- **Wording.** "That is the size of the average forecast error" became "That is a change in the typical size of forecast errors". RMSE is not a literal average error.
- **Re-verification.** The parent session re-ran validate-data, typecheck, Vitest (172/172), build and Playwright (24/24) independently, before and after these edits.

## Category guide on Fantasy Results (2026-11-30): where each statement comes from
The guide ("What to look at for each category") is built by `app/src/lib/guide.ts` from `direct_targets.json` only. No outcome data were added to the app. It states plainly that there are no 2027 projections or rankings, and it makes no draft claims.

| Statement | Source in the data | Rule |
|---|---|---|
| "kept in k of n years" | `admitted` (one row per yearly selection, windows 2021–2026) | count of windows whose `selected` includes the stat |
| "Stats that helped" | same | process stats kept in at least half the windows |
| "Kept in fewer than half the years" | same | kept at least once, in fewer than half |
| "mostly repeat the player's own … record" | `eligibility.history_derivative` | Also OPS splits for HR, which the paper marks † in Table 10 and in negative finding 7. The export does not flag them. |
| "Popular stats that did not add" | the editorial list `POPULAR` (the only hand choice), each stat's `eligibility.status` and its latest-window `evaluations` row | not tested → registered reason; kept 1–2 times → "inconsistent"; history-derivative → repeats history; family-representative rationale → "added nothing once [kept same-family stat] was in the forecast"; latest-window gain above −0.5% of baseline error → "not a meaningful amount" |
| "Typical prediction error: before → after" | primary `C vs A` row: `rmse_b` → `rmse_a` | native units; "Tiny in practice" for counting stats under 0.1 |
| Evidence words | the same row's `verdict` and `p_adj` | near-line band 0.02 < adjusted p < 0.05 (as in `plainVerdict`) |
| "A model given every available statistic was more accurate still" | `KS_enet vs C` | shown only when the whole interval is below zero (ERA, WHIP) |
| "changed only about 9 of the 150 names" (hitters) | `decision.summary`, hitter, policy C vs A, `mean_overlap_with_A` = 141.2 of `top_n` = 150 | labelled illustrative. The pitcher selection exercise is not quoted on the public page; it stays in the research view with its caveats. |

Exact intervals, adjusted p-values, model codes, reason codes, file paths and checksums were removed from the public Fantasy Results and Explore cards. They remain in the research views (`#/research/fantasy`, `#/research/metric`) and in the Technical documentation, linked once per card as "For researchers".

## How fantasy baseball works (`#/how-it-works/fantasy-baseball`), added 2026-12-01
A beginner guide under How It Works, with no navigation item of its own. It shows no study data: its facts are platform rules, its examples are made up, and its arithmetic lives in `app/src/lib/fantasyFormats.ts`. Sources were read on 2026-11-30, except where the access date says 2026-11-13.

| Visible claim | Source (as listed on the page) | Status |
|---|---|---|
| Three formats offered by both Yahoo and ESPN: rotisserie, head-to-head categories, head-to-head points | Yahoo Help "Default league settings in Fantasy Baseball" (lists H2H Points, H2H Categories, Rotisserie); ESPN Fan Support "Scoring Formats" (lists five formats, including these three) | Verified (source) |
| Rotisserie: teams ranked in each category, rank points added up | ESPN "Scoring Formats": "teams are ranked from first to last in each statistical category. Points are then awarded according to the order in each category and totaled" | Verified (source) |
| In a 10-team league, first place earns 10 points and last place 1 | CBS 2026 free-league terms (read 2026-11-13; `sloan2027_fantasy/fantasy/scoring_conventions.md` §5) | Verified (source) |
| Head-to-head categories: each category is a separate win, loss or tie; a week can end 6–3–1 | ESPN "Scoring Formats": "a win, loss, or tie is credited in each category based on the matchup results (i.e., 6-3-1 in a 10-category league)"; Yahoo "Head-to-Head scoring": "Each stat is considered 1 game per Game Week" | Verified (source) |
| "Most categories" / "one win" variants count the week as a single result | ESPN "Scoring Formats" (H2H Most Categories); Yahoo "Head-to-Head scoring" (Head-to-Head One Win) | Verified (source) |
| Head-to-head points: the league sets a point value per stat; more points wins the week | ESPN "Scoring Formats" (H2H Points); Yahoo "Head-to-Head scoring" (commissioner defines points per stat; most points adds a win) | Verified (source) |
| Yahoo default 5×5 categories R, HR, RBI, SB, AVG / W, SV, K, ERA, WHIP; ESPN's standard adds holds | Yahoo Help default settings (re-checked 2026-11-30); ESPN primer 2026 (fa:S04, read 2026-11-13) | Verified (source; `fantasyFormats.test.ts`) |
| Yahoo default weights: 1B 2.6, 2B 5.2, 3B 7.8, HR 10.4, R 1.9, RBI 1.9, BB 2.6, HBP 2.6, SB 4.2; W 8, SV 8, K 3, out 1, ER −3, BB/H/HBP −1.3 | Yahoo Help default settings (re-checked 2026-11-30) | Verified (source; `fantasyFormats.test.ts` asserts every weight) |
| A strikeout is worth 3 (Yahoo), 1 (ESPN), 0.5 (CBS); an inning is worth 3 on all three | Yahoo Help; ESPN "Standard Scoring for Public Baseball leagues" (read 2026-11-13); CBS terms (read 2026-11-13) | Verified (source) |
| Yahoo made head-to-head points the default for newly created leagues in 2026 | Yahoo Sports 2026 101 guide (published 2026-02-10); Yahoo Help also lists H2H Points as the default private-league type. One older Yahoo overview page still calls H2H Categories the baseball default, so the page quotes only the dated 2026 statement. | Verified (source) |
| ESPN calls rotisserie and head-to-head each-category the most commonly used formats; neither source publishes league counts, so I do not rank formats | ESPN "Scoring Formats": "The most commonly used scoring formats in fantasy baseball are Rotisserie and Head-to-Head: Each Category." Neither page gives counts. | Verified (source); a popularity claim is deliberately not made |
| ERA and WHIP do not appear in default points tables; their parts are scored one by one | Yahoo, ESPN and CBS default points tables (points per ER, H, BB, outs or IP; no ERA or WHIP entry) | Verified (source) |
| Example standings (your team 11.5 points, 2nd of 4; tie shares 2.5), the 6–3–1 week, points totals 1,216.1 (hitter) and 685.2 (pitcher), and 180 innings / ERA 3.50 / WHIP 1.17 | Made-up numbers in `fantasyFormats.ts`; arithmetic in the same file | Verified (test: `fantasyFormats.test.ts`, `fantasyBasics.test.tsx`, e2e flow L) |
| "Educational arithmetic, not a projection": not a forecast, ranking, recommendation or research finding | wording | Verified (test: `fantasyBasics.test.tsx`, e2e flow L) |

## Four-of-ten scope note (all fantasy-facing pages), added 2026-12-01
| Page | Visible claim | Source | Status |
|---|---|---|---|
| Home (Finding 2 card), Fantasy Results (header), How It Works (callout) | "I tested four of the ten standard 5×5 fantasy categories (home runs, stolen bases, ERA and WHIP), not every category or league format." One shared constant (`COVERAGE_SENTENCE` in `app/src/components/Coverage.tsx`) links to the guide. | registered Question 2 protocol (four targets); Yahoo default 5×5 categories | Verified (test: `fantasyBasics.test.tsx`, `fantasyResults.test.tsx`) |
| Explore Metrics (fantasy categories) | "four of the ten standard 5×5 categories forecast directly (201 tests, counted separately), not every category or league format" | `direct_targets.meta.n_new_evaluations` = 201 | Verified (test: `fantasyBasics.test.tsx`) |
| How It Works (limitations) | "Only four of the ten standard 5×5 categories were tested directly; points leagues were not", with a link to the guide | protocol | Verified (data) |

## Explore Metrics: errors in baseball units (2026-12-01)
| Visible claim | Data | Status |
|---|---|---|
| Question 1 card: "error from X to Y {unit}, an improvement of Z (p%)" | `q1_pooled.json`: X = `pooled_base_rmse`, Y = X + `pooled_delta_rmse`, Z = Y − X as displayed, p = `pooled_pct` (wOBA scaled ×1000 to points) | Verified (test: `errorUnits.test.ts`, every row; `explore.test.tsx`) |
| Question 2 card and year table: the same, for this statistic alone in the shown window | `direct_targets.json` evaluations: `baseline_rmse`, `oos_rmse_delta` (window means over the same inner folds as `delta_pct_of_baseline`) | Verified (validate-data identity check; `errorUnits.test.ts`, every window; `explore.test.tsx`) |
| "does not mean any player gained or lost …"; "cannot be credited to [this statistic] alone" | wording | Verified (test) |
