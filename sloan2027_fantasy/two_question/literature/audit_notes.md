# Audit notes: fantasy-practice literature audit (two-question paper)

**Date:** 2026-11-25. **Files:** `practice_audit.csv` (41 rows), `references_verified.md` (47 sources), and this file. Nothing outside this folder was edited, and nothing was committed, pushed or published.

## 1. What was done and how

- **Starting point.** I read `fantasy/practice_audit.csv` (B01–B14), `fantasy/research_sources.md` (S01–S55), `fantasy/projection_systems.md` and `paper/references_verified.md`. Every old source used in the new CSV was re-opened today rather than trusted. Section 3 lists what changed or was wrong.
- **Tools.** I used WebFetch for most pages. For two cases I used a direct HTTP GET with a generic browser user agent. No author, email or repository details went into any request.
  - **MLB.com glossary and news pages.** WebFetch gets HTTP 406, a content-negotiation refusal rather than a crawler block. The 2026-11-13 pass used the same workaround.
  - **FanGraphs and RotoGraphs reader comments.** WebFetch shows only relative times ("8 years ago"). The exact date and time is in the `title` attribute of each comment's date element in the page HTML. Comment rows cite the `#comment-NNN` anchor and give the time as displayed (the site shows no time zone).
- **Support status describes the source, not our view.**
  - `published_evidence` means the source runs a quantitative test, even if it is weak (single-predictor R-squared, same-season correlations). The weakness is written into `caveat`.
  - Descriptive rates offered alongside advice (Collette, Podhorzer) are labeled `expert_opinion`.
- **How `study_comparison` labels were assigned.** Labels come only from the protocol (`../protocol/direct_fantasy_targets_v1.md` §§5, 6 and 9) and `../data/metric_target_eligibility.csv`. No results file was opened, and no row says whether the study agrees with the claim. Where a row has several labels, they are comma-separated with the primary label first. The design facts used were:
  - `siera`, `xfip` and `max_ev` are 100% missing (not evaluable).
  - Only overall `pull_pct` exists (no pulled-FB rate). Swing speed is absent.
  - `sprint_speed` and `attempt_rate` are evaluated for SB. `stuff_plus`, `k_bb_pct`, `fip` and `babip` are evaluated for ERA and WHIP. Barrel, EV, hard-hit, launch angle, sweet-spot, `avg_best_speed`, `xwoba` and `xslg` are evaluated for HR.
  - There are no team or manager variables.
  - All models share the Marcel-style PA and IP inputs.
  - The bridges are HR←wOBA, SB←baserunning, and ERA and WHIP←FIP. B_all adds bWAR.
  - Points formats and external projection systems are not used.
- **Row count.** There are 41 rows, one above the 25–40 target. I kept a fifth community row on purpose so the community minimum holds even if one comment is judged borderline.

## 2. What could not be opened

| URL or target | Tool | Error | What I did |
|---|---|---|---|
| https://www.reddit.com/r/fantasybaseball/search/?q=sprint+speed+stolen+bases | WebFetch | "Claude Code is unable to fetch from www.reddit.com" | No Reddit content used. |
| reddit.com via WebSearch (`allowed_domains: ["reddit.com"]`) | WebSearch | "API Error: 400 The following domains are not accessible to our user agent: ['reddit.com']" | Unrestricted searches for r/fantasybaseball topics returned no reddit.com results. I did not use mirrors, because that would get around the site's block. The 5 community rows are dated FanGraphs/RotoGraphs reader comments. |
| https://www.mlb.com/glossary/statcast/barrel | WebFetch | HTTP 406 Not Acceptable | Read by direct HTTP GET (HTTP 200). |
| https://www.mlb.com/glossary/standard-stats/walks-and-hits-per-inning-pitched | WebFetch | HTTP 406 | Read by direct HTTP GET (HTTP 200). |
| https://www.mlb.com/glossary/standard-stats/earned-run-average | WebFetch | HTTP 406 | Read by direct HTTP GET (HTTP 200). |
| https://www.mlb.com/glossary/statcast/sprint-speed | WebFetch | HTTP 406 | Read by direct HTTP GET (HTTP 200). |
| https://www.mlb.com/news/mlb-stolen-base-increase-in-2023-breakdown | WebFetch | HTTP 406 | Read by direct HTTP GET (HTTP 200). |

Four other MLB.com pages were read only by direct GET (HTTP 200), because the 406 pattern was already clear: expected-woba, rules/pitch-timer, hard-hit-rate and launch-angle. The MLB.com press-release page *did* load in WebFetch. No other URL failed.

## 3. Stale or incorrect information in the old files

1. **S32, wrong title.** The old entry used a title guessed from the URL ("How fantasy baseball projections are calculated…"). The page title is **"Inside the projections process"** (Tristan H. Cockcroft, ESPN, 2015-02-20).
2. **S06 (NFBC), stale conflict note.** On 2026-11-13 the old file quoted a 2027 Main Event clause, "There are no free agent pickups in Main Event Leagues." Today the rules page (https://nfc.shgn.com/rules/2813) has no such phrase. It describes a $1,000 FAAB budget with weekly blind bidding. Either the page was revised or the earlier extraction was wrong. Re-check before citing.
3. **Missing dates.**
   - S19 lists the xFIP Library entry as "undated", but the page shows 2010-02-15 (paper I3 already had this date).
   - S37 (BABIP Library) is listed as undated, but the page shows 2010-02-16 by Piper Slowinski.
   - S35 (Zola) is dated 2016-08-18, but the page shows only "Updated on August 18, 2016" and no original publication date.
4. **S43 and `projection_systems.md`, THE BAT X inputs.**
   - The old text names "max exit velocity, the average of the top 5% of exit velocities, share of balls over 100 mph, barrel rate and sprint speed" as inputs.
   - The FanGraphs introduction (2020-06-11) says 150+ variables were evaluated and raises max EV and sprint speed as candidates, but does not list the final set.
   - The RotoGrinders page lists launch angles, exit velocities, barrels, spray angles and sprint speed.
   - I did not re-find "top 5%" or "over 100 mph". Treat those two as unverified.
5. **B11, ratios must be volume-weighted.** The claim is cited to S34 and S35, but:
   - S35 (Zola) argues that ratios are "just as important, if not more so" and that AVG and WHIP are the most tightly bunched categories. It does **not** say that a player's effect on ratios depends on his AB or IP. Its normalized model assumes identical team AB and IP.
   - S34 (Spratt) discusses batting average only, not ERA or WHIP.
   - The volume claim is now supported by R33 (Zimmerman 2014) and by arithmetic from the MLB definitions (R31, R32).
6. **S22 (CBS).** The projection R-squared figures (0.223 for ERA, 0.238 for WHIP) come from a **2018-only** average of Steamer, Depth Charts, THE BAT and ZiPS for starters projected for 75+ IP. The metric R-squared figures pool 2007–18 starters with 150+ IP, so the comparison mixes samples. The old file noted one season but not the system list. Prior-season ERA R-squared is 0.108 (the old file rounded it to .11).
7. **S12 (Szymborski).** The RMSE table was corrected after publication because its columns had been flipped. The old values (0.0385 for xwOBA vs 0.0403 for wOBA) match the corrected table. The old B01 summary leaves out the author's own caveat: "xStats by themselves generally aren't much better than the actual stats at predicting the next year's actual stats."
8. **S25, title.** The ESPN page title is "2023 MLB rule changes: Pitch clock, end of shift and more". The old title was derived from the URL. This source is not used in the new CSV.
9. **S30, author.** The old file names Derek Favret as "The Lineup Builder". The page byline shows only "The Lineup Builder", so the real-name attribution was not re-verified.
10. **S24, extra detail.** The test confirmed: 2021 Stuff+ predicting 2022 ERA, 342 team-stayers and 231 switchers, and IP-weighted Spearman correlations reported as absolute values.
11. **The "MLB.com returns 406" limitation is only partly true.** The 2026-11-13 pass dropped MLB.com rule and stolen-base articles because of HTTP 406. They can be read by a plain HTTP GET, and the official press release (R15) loads in WebFetch.
12. **Re-verified with no change:** S01 (Yahoo default is still H2H Points), S03 (ESPN W = 5, page updated 2026-11-09), S14, S17, S18, S20, S21, S23, S26 (all SB per game values identical), S27, S28, S33, S41, S42, S44 (barrel rate is confirmed as an OOPSY hitter input), S46 and S51. The ESPN W = 5 vs W = 2 conflict with ESPN's 2026 primer (S04) was not re-checked.

## 4. Commonly made claims with no quantitative published test found

This was a bounded search of about 75 minutes. "Not found" means not found in this pass.

- **Pulled fly-ball rate.** I found no test that it, or its change, adds next-season HR information beyond a history-based HR forecast. I found only same-season descriptive rates and expected-HR/FB fits (R04), plus reader skepticism (R05).
- **Barrel rate, EV or hard-hit rate.** I found no test that these add next-season HR **count** information beyond Marcel-style HR rate × PA. I found only stability (R02) and single-metric next-year HR/FB R-squared (R03).
- **Team or manager green light.** I found no test that it predicts an individual's next-season SB beyond his own attempt history. There are only descriptive team rates and anecdotes (R12, R14).
- **SB forecasting since the 2023 rules.** I found no player-level out-of-time test of sprint speed or attempt rate under the new rules. The closest is a year-over-year speed-bucket comparison (R13). I also found nothing that separates the 2024 timer change (18 seconds) from the 2023 package.
- **Expected-stat gaps.** I found no test that xwOBA or xSLG gaps improve forecasts of fantasy **category totals** (HR, R, RBI, AVG) or points. The published tests target wOBA.
- **Stuff+ and WHIP.** I found no test of Stuff+ improving next-season **WHIP**. The tests cover ERA, rest-of-season results or relievers.
- **K-BB% as the best single shortcut.** I found no test of this once innings volume is counted. The tests are per-rate R-squared for ERA and WHIP.
- **Playing time as the dominant driver.** PA forecast error is measured (R28), but I found no published decomposition of fantasy-value forecast error into playing-time and rate parts.
- **WAR and fantasy categories.** I found no test that WAR or its components add information for fantasy categories beyond category history. There is only an informal same-season snapshot (R26).
- **Two-stage vs direct forecasting.** I found no public head-to-head test of a two-stage approach (forecast skill targets, then map them to categories) against direct category forecasting.
- **Volume-weighted ratios.** I found no test that volume-weighted ratio contributions explain roto standings better than unweighted rate z-scores. The practice is documented (R33), but not tested.

## 5. Verified today but not used in the CSV

These are available if the authors want more rows. Each was opened on 2026-11-25.

- Chamberlain, *The In-Season Predictiveness of xwOBA*, RotoGraphs, 2018-09-05 (S14). First-half xwOBA predicts second-half wOBA at r = .406, vs .328 for first-half wOBA (499 hitters).
- Swartz, *New SIERA, Part Four (of Five): Testing*, FanGraphs, 2011-07-21 (S20). IP-weighted next-ERA RMSE is 1.075 for SIERA, 1.089 for xFIP, 1.141 for FIP and 1.308 for ERA (2003–10, N = 2,096).
- Clemens, *Further Research In Pursuit of Finding Hitter Breakouts*, FanGraphs, 2023-01-26 (S18). An EV-gap screen gained +1.4 wRC+ vs +5.9 for controls, and EV plus a contact gain gained +16 vs +7. The author warns about multiple testing.
- Andrews, *The Doomed Search for a Perfect Way To Interpret Exit Velocity Data*, FanGraphs, 2023-12-08, https://blogs.fangraphs.com/the-doomed-search-for-a-perfect-way-to-interpret-exit-velocity-data. No exit-velocity summary dominates once its threshold is tuned, and the author prefers "best speed". This is relevant because `avg_best_speed` is in the HR pool.
- Baumann, *We Can't Let Baseball's Fun-Hating Dorks Kill the Stolen Base Again*, FanGraphs, 2026-08-20, https://blogs.fangraphs.com/we-cant-let-baseballs-fun-hating-dorks-kill-the-stolen-base-again/. The attempt rate "is dropping. Perceptibly" and has "fallen below where it was as recently as 2012". The yearly numbers are only in charts.
- McCracken, *Pitching and Defense: How Much Control Do Hurlers Have?*, Baseball Prospectus, 2001-01-23 (paper D7). This is the original DIPS claim.
- ESPN, *MLB Rule Changes: Takeaways on pitch clock, bigger bases, more*, 2023-09-29, https://africa.espn.com/mlb/story/_/id/38513200/mlb-2023-rule-changes-takeaways-impact-pitch-clock-bigger-bases. It reports 1.8 attempts per game in 2023 vs 1.4 in 2022, and 80.2% success.
- MLB glossary pages for Hard-hit Rate (95+ mph), Sweet Spot (8–32°) and Launch Angle.
- Zola (S35, ratios bunching in NFBC standings), Spratt (S34), Razzball PlayerRater FAQ (S36), FanGraphs Library Sample Size (S38), NFBC Main Event rules (S06), FantasyPros points primer (S08) and the FantasyPros 2025 accuracy study (S47; the Zeile consensus ranked first).
- Mueller, *A Quick and Easy Way to Rank Starting Pitchers for Fantasy Baseball*, FanGraphs Community, 2015-01-01, https://community.fangraphs.com/a-quick-and-easy-way-to-rank-starting-pitchers-for-fantasy-baseball. Raw K-BB correlates .80/.78/.77 with same-season SP z-score totals.
- Further dated comments:
  - Joe Joe, 2023-08-29 1:55 pm, on R07's page: an informal split-half check, xwOBA→wOBA R-squared .14 vs .07.
  - RonnieDobbs, 2023-08-29 10:58 pm, on R07's page: "xStats are absolutely not crucial".
  - RonnieDobbs, 2023-01-26 12:45 pm, on S18's page: doubts that EV identifies breakouts.
  - Dave Cameron (FanGraphs staff), 2011-07-21 2:37 pm, on S20's page: SIERA vs xFIP is "basically a matter of preference".

## 6. Caveats for the paper's discussion of fantasy practice

1. Most practitioner "evidence" is single-predictor R-squared or same-season correlation with no history-aware baseline. Do not describe these as tests of incremental value.
2. Public projection systems already build in the Statcast and pitch-quality signals (THE BAT X, OOPSY, ZiPS), and the study uses no external projections. So any "useful metric" finding is relative to a Marcel-style baseline, not to what fantasy players actually use.
3. The stolen-base environment has two breaks (2023, and the 2024 timer change) and has eased since 2024. One post-2023 indicator is a simplification. Team and manager intent, which practitioners stress, is not in the data.
4. SIERA, xFIP, max EV and pulled-FB rate cannot be evaluated, so several of the most-cited practitioner claims are untestable here.
5. Every Q2 model shares the same playing-time inputs, so the study cannot speak to the most repeated fantasy claim, that playing time dominates value. Points formats and 6 of the 10 standard 5x5 categories are also out of scope.
