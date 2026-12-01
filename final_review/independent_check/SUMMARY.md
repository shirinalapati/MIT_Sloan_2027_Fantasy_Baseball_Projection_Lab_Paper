# Independent numeric check: summary (2026-11-30)

Written for: the author and any reviewer who wants to know which numbers were re-derived independently, and how.

`independent_check.py` is read-only and deterministic (two runs give identical output hashes). It re-derives the numbers from player-level files with its own code, not the pipeline's.

**Results: 194 MATCH, 1 MISMATCH, 8 NOTE, 2 NOT_REPRODUCIBLE** (`claims_check.csv`). Paper checked: `paper/FINAL_SUBMISSION_BLIND.docx` (the 18:17 build). The archived 2026-11-25 manuscript gives the same findings.

Run it with a Python that has pandas, numpy, scipy and pyarrow: `PSL_ROOT=<original study worktree> python3 -B final_review/independent_check/independent_check.py` (it reads the git-ignored `local/` player-level files, so it runs only where the panels have been rebuilt).

## What matched (re-derived, not copied)

- **Universe.**
  - Q1: 208 evaluations of 163 metrics across 6 targets.
  - Q2: 201 evaluations (HR 49, SB 36, ERA 58, WHIP 58).
  - The two target sets are disjoint. All 117 distinct Q2 metrics are among Q1's 163 (same catalog).
- **Q2 primary comparisons (all 12), from `local/two_question/predictions.parquet`.** These reproduce exactly (differences ≤ 1e-15):
  - RMSEs and ΔRMSE%;
  - 2,000-draw player-cluster bootstrap CIs (seed 42), raw p and Holm p;
  - seasons won, and row and player counts.
- **Other Q2 rows** reproduce exactly as well:
  - all 32 secondary comparisons with their BH adjustments. This includes tuned elastic net vs C, and hybrid vs C (SB: −0.108% [−0.187, −0.026]);
  - the 12 sensitivity rows and all 24 rows for 2026.
- **2026.** All four C-vs-A intervals include 0. All 12 primary 2026 intervals include 0. No 2026 row has a p-value in the CSV or in the app JSON.
- **Cohorts.**
  - HR/SB keep non-returners with outcome 0: 3, 32, 37, 34 and 31 per season in 2021–25.
  - ERA/WHIP: every scored row has outcome-season IP ≥ 20, and no ratio is fabricated as 0. There is one genuine ERA of 0.
  - IP is always outs/3. All 3,077 values written in .1/.2 notation convert exactly.
  - Pitcher attrition is 24.7–28.0% per season (25.9% pooled).
- **Player cases.** All 20 match the predictions. Re-running the declared selection rule picks the same 20 rows. Heim, Bogaerts, Watson and Sandlin are each the unique median-shift row for their category.
- **Units.**
  - HR 7.885 → 7.737; SB 6.243 → 6.208 (0.035); ERA 1.298 → 1.238; WHIP 0.214 → 0.202.
  - ERA/WHIP are weighted by feature-season IP. Unweighted ERA would be 1.359 → 1.304.
- **Decision exercise (rebuilt from scratch).**
  - Pitchers: +28.96 [+18.84, +39.07], better in 5 of 5 seasons, 121.6 runs.
  - Hitters: −2.39 [−7.62, +2.83], better in 2 of 5.
  - Both intervals are t-intervals over the 5 season differences (t₄ = 2.776).
- **Q1.** Re-derived from the player-level nested, robustness and frozen-2026 predictions: ADM vs B0 for all 6 targets, ridge and elastic net vs ADM, the nested and 2026 flagships, and the pooled values, Holm and BH from the 208-test file. All match the tables and the paper. The app JSON and the new figure data also match.

## Mismatch (1), fixed in the final build

- The 18:17 build said *"the direct-model picks allowed about 122 fewer earned runs than the reference rate per season."*
  - What 121.6 actually measures: the direct picks minus the baseline's picks, in runs saved relative to the pool reference ERA. Against the reference rate itself, the direct picks saved 422 runs and the baseline's picks 301. Part of the gap is volume (+811 IP).
  - **Fix:** Section 6.5 now says the direct picks saved about 122 more earned runs per season than the baseline's picks, each measured against the pool's reference ERA.

## Rounding notes (one digit off from double rounding), fixed

- These came from re-rounding 2-decimal table strings to 1 decimal:
  - Abstract: sprint speed −4.8% should be −4.7 (−4.748).
  - Baserunning CI bound: −4.0 should be −4.1.
  - Pitcher WAR CI bound: −2.4 should be −2.3.
- **Fix:** the final build prints these Q1 values at the stored 2 decimals, so nothing is rounded twice.

## Could not be reproduced

- **Q1 pooled 2019–25 bootstrap.** The canonical row-level predictions were never saved, so it was checked against the 208-test summary file instead.
- **Q1 canonical fold-mean interval.** The engine's 400-draw row bootstrap was not saved.

## Scientific red flags and how the paper handles them

1. **Bootstrap noise near 0.05.** At 2,000 draws, the Holm p for HR C vs A, HR B vs A and SB C vs A is 0.036.
   - Over seeds 1–20 the maximum Holm p is 0.052, 0.050 and 0.064. In 1 of 20 seeds the HR C-vs-A verdict flips, and in 1 of 20 the SB C-vs-A verdict.
   - With 20,000 draws the Holm p is 0.034, 0.032 and 0.035.
   - **Paper:** Section 6.1 says so in one sentence, and Appendix F gives the details (post hoc).
2. **Mixed estimands.** "Fold mean −4.28% [−5.15, −3.02]" pairs a fold-mean point with a non-clustered, 400-draw row bootstrap of the pooled ΔRMSE. For K% → FIP the fold mean lies outside "its" interval.
   - **Paper:** the paper does not pair them. Section 3.3 and the Table 3 caption explain the two estimands.
   - **App:** told not to show a fold mean next to that interval.
3. **Draw counts.** The Q1 nested flagship intervals use 1,000 draws (`robustness_comparisons.csv`, `n_boot` = 1000); everything else uses 2,000.
   - **Paper:** the Table 3 caption now states this.
4. **SB ties.** Nothing was admitted in 2021–22, so C = A in those seasons. Two of the "3 of 5" are exact ties, and the season-level t-interval includes 0.
   - **Paper:** stated in Section 6.1.
5. **Selected ERA/WHIP cohort.** ERA/WHIP accuracy covers a selected group (IP ≥ 20 the next season). The 2021 weights use 2020 IP scaled by 162/60; without the scaling, ERA C vs A is −4.47% instead of −4.61%.
   - **Paper:** both points are disclosed (Section 5.2 and Appendix F). Neither changes the conclusions.
6. **No leakage found.** Training rows end at feature season T−2 in all 24 cells, test rows are T−1, and the bridge's upstream forecasts are out of time (checked in the code).
7. **Placeholder text.** The 18:15 manuscript build printed the placeholder "(Section {S_['primary']})". The 18:17 build fixed it, and the script scans for it.
