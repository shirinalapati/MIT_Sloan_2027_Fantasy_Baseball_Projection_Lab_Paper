# References verified: fantasy-practice audit (two-question paper)

**Access date for every entry: 2026-11-25.** Every URL below was opened in this pass, either with WebFetch or, where noted, with a direct HTTP GET using a generic browser user agent. MLB.com glossary and news pages return HTTP 406 to WebFetch, and FanGraphs comment timestamps appear only in the page HTML.

**Status key**
- **Carried over** means the source was already in `../../fantasy/research_sources.md` (ids S01–S55) and/or `../../paper/references_verified.md` (ids such as B3, D13, H1, I23). Each one was re-opened and re-checked in this pass. Corrections are listed in `audit_notes.md` §3.
- **NEW** means the source is in neither file.

**Summary.** There are 47 entries.
- R01–R41 back the 41 CSV rows, one per row, in the same order as claim_id C01–C41.
- R42–R47 are cited only inside CSV `caveat` fields.
- 31 entries are carried over and re-verified. 16 are new, and 5 of the new entries are dated reader comments.

---

## A. Sources behind CSV rows

**R01 (C01).** *Barrel | Glossary | MLB.com*. MLB.com (MLB Advanced Media). Undated. https://www.mlb.com/glossary/statcast/barrel. Read by direct HTTP GET.
- Supports: the official barrel definition (at least 98 mph, a launch-angle window that widens with velocity, comparable balls with at least a .500 AVG and 1.500 SLG).
- Status: carried over (paper H1).

**R02 (C02).** *Which Statcast Measures Correlate Best with Power Metrics?* Al Melchior, FanGraphs (RotoGraphs). 2018-11-29. https://fantasy.fangraphs.com/which-statcast-measures-correlate-best-with-power-metrics/
- Supports: year-to-year stability of FB/LD exit velocity (0.82) and barrels per batted ball (0.80), and same-season correlations of 0.80 or higher with HR/FB.
- Status: carried over (S17).

**R03 (C03).** *The Importance of 90th Percentile Exit Velocity*. Jeremy Siegel, Pitcher List. 2021-02-09. https://pitcherlist.com/the-importance-of-90th-percentile-exit-velocity/
- Supports: EV90 is the best of average EV, EV90 and hard-hit rate for next-year HR/FB (R-squared 0.398, 0.386 and 0.342).
- Status: **NEW**.

**R04 (C04).** *Introducing Batter xHR/FB Rate, Version 4.0: The Research*. Mike Podhorzer, FanGraphs (RotoGraphs). 2021-02-08. https://fantasy.fangraphs.com/introducing-batter-xhr-fb-rate-version-4-0-the-research/
- Supports: pulled fly balls, barrels and solid contact drive HR/FB, shown with descriptive 2015–2020 rates.
- Status: **NEW**.

**R05 (C05).** Reader comment by "the ghost of tyler chatwoods control", 2026-05-12, 10:36 am. Posted on *Hitter Pull FB% Gainers & Decliners — May 12, 2026* (Mike Podhorzer, RotoGraphs, 2026-05-12). https://fantasy.fangraphs.com/hitter-pull-fb-gainers-decliners-may-12-2026/#comment-992682. Timestamp read from the page HTML.
- Supports: a community view that changes in pulled FB% are "mostly variance fueled".
- Status: **NEW**.

**R06 (C06).** *Expected Weighted On-base Average (xwOBA) | Glossary | MLB.com*. MLB.com. Undated. https://www.mlb.com/glossary/statcast/expected-woba. Read by direct HTTP GET.
- Supports: "xwOBA is more indicative of a player's skill than regular wOBA."
- Status: carried over (S11, paper B3).

**R07 (C07).** *Yes, Hitter xStats Are Useful*. Dan Szymborski, FanGraphs. 2023-08-29. https://blogs.fangraphs.com/yes-hitter-xstats-are-useful/
- Supports: next-season wOBA R-squared of 0.221 for xwOBA vs 0.179 for wOBA, and the blend is best. Also: "xStats by themselves generally aren't much better."
- Status: carried over (S12, paper D13).

**R08 (C08).** *Buying Low on Hitters Using xwOBA*. Alex Chamberlain, FanGraphs (RotoGraphs). 2018-06-04. https://fantasy.fangraphs.com/buying-low-on-hitters-using-xwoba
- Supports: the "two-pronged" buy-low use of the wOBA minus xwOBA gap.
- Status: **NEW**.

**R09 (C09).** Reader comment by Jim Melichar, 2018-06-05, 11:46 am. Posted on R08. https://fantasy.fangraphs.com/buying-low-on-hitters-using-xwoba#comment-947510. Timestamp read from the page HTML.
- Supports: a community view that "xwOBA (and other x stats) aren't predictive."
- Status: **NEW**.

**R10 (C10).** *Sprint Speed (SS) | Glossary | MLB.com*. MLB.com. Undated. https://www.mlb.com/glossary/statcast/sprint-speed. Read by direct HTTP GET.
- Supports: the definition of sprint speed (feet per second in the fastest one-second window) and the 30 ft/sec Bolt threshold.
- Status: carried over (paper B4).

**R11 (C11).** *How Sprint Speed Relates to Stolen Bases*. Alex Chamberlain, FanGraphs (RotoGraphs). 2018-11-27. https://fantasy.fangraphs.com/how-sprint-speed-relates-to-stolen-bases
- Supports: sprint speed correlates r = 0.298 with SB success and r = 0.598 with attempts per opportunity (2016–18).
- Status: carried over (S27).

**R12 (C12).** *Collette Calls: Rethinking Steals*. Jason Collette, RotoWire. 2025-09-16. https://www.rotowire.com/baseball/article/collette-calls-rethinking-steals-96186
- Supports: attempt rates of about 7% of open-base opportunities (2024–25), a team steal-frequency range of 3.5% to 11.6%, and the role of the manager's green light.
- Status: carried over (S28).

**R13 (C13).** *Where Did the Stolen Bases Go?* Nate Schwartz, Pitcher List. 2024-07-16. https://pitcherlist.com/where-did-the-stolen-bases-go/
- Supports: 2024 attempts up about 2%, SB per game from 0.72 to 0.71, and only one sprint-speed bucket with a significant change.
- Status: **NEW**.

**R14 (C14).** Reader comment by FrodoBeck, 2018-11-27, 12:50 pm. Posted on R11. https://fantasy.fangraphs.com/how-sprint-speed-relates-to-stolen-bases#comment-951726. Timestamp read from the page HTML.
- Supports: a community recipe of picking fast players on teams that like to run.
- Status: **NEW** (the comment itself; the host page is S27).

**R15 (C15).** *MLB announces rule changes for 2023 season*. Major League Baseball press release. 2022-09-09. https://www.mlb.com/press-release/press-release-mlb-announces-rule-changes-for-2023-season
- Supports: the pitch timer, the disengagement limit and bases growing from 15 to 18 inches, "encouraging offensive Clubs to attempt to steal bases more frequently".
- Status: **NEW**. The 2026-11-13 pass could not open MLB.com news pages.

**R16 (C16).** *3 things you didn't know about all the SB in 2023*. Mike Petriello, MLB.com. 2023-04-12 (modified 2023-07-07). https://www.mlb.com/news/mlb-stolen-base-increase-in-2023-breakdown. Read by direct HTTP GET.
- Supports: early-2023 attempt rates of 1.7 vs 1.4 per team game, with the gain mostly in success rate and concentrated after disengagements.
- Status: **NEW**.

**R17 (C17).** *Major League Batting Year-by-Year Averages | Baseball-Reference.com*. Sports Reference LLC. Undated, updated through 2026. https://www.baseball-reference.com/leagues/majors/bat.shtml
- Supports: SB per team game of 0.51 (2022), 0.72 (2023), 0.74 (2024), 0.71 (2025) and 0.68 (2026).
- Status: carried over (S26).

**R18 (C18).** *SIERA | Sabermetrics Library*. Piper Slowinski, FanGraphs. 2011-07-27. https://library.fangraphs.com/pitching/siera/
- Supports: SIERA is "only slightly more accurate than xFIP" and "works as well as many projection systems" for future ERA.
- Status: carried over (S19, paper I4).

**R19 (C19).** *The Relative Value of FIP, xFIP, SIERA, and xERA Pt. II*. Dan Richards, Pitcher List. 2020-04-09. https://pitcherlist.com/the-relative-value-of-fip-xfip-siera-and-xera-pt-ii/
- Supports: next-ERA R-squared of 0.079 (ERA), 0.138 (FIP), 0.192 (xFIP), 0.204 (SIERA) and 0.224 (K-BB%).
- Status: carried over (S21).

**R20 (C20).** *Fantasy Baseball Draft Prep: How much can pitching projections tell us?* Aaron Sauceda, CBS Sports. 2019-03-12. https://www.cbssports.com/fantasy/baseball/news/fantasy-baseball-draft-prep-how-much-can-pitching-projections-tell-us
- Supports: next-ERA and next-WHIP R-squared for prior stats, estimators, K-BB% and a 2018 projection average.
- Status: carried over (S22).

**R21 (C21).** *Charting the Future: K-BB% Targets*. TheTinDoor, Razzball. 2021-02-12. https://razzball.com/charting-the-future-k-bb-targets/ (https://razzball.com/?p=3402649 redirects here).
- Supports: K-BB% as the "90% of the way … at 10% of the effort" shortcut.
- Status: **NEW**.

**R22 (C22).** *BABIP | Sabermetrics Library*. Piper Slowinski, FanGraphs. 2010-02-16. https://library.fangraphs.com/pitching/babip/
- Supports: pitchers have "almost no control" over balls in play, and BABIP stabilizes at about 2,000 balls in play for pitchers and about 800 for hitters.
- Status: carried over (S37, previously listed as undated).

**R23 (C23).** *Stuff+, Location+, and Pitching+ Primer*. Owen McGrattan, FanGraphs Library. 2023-03-10. https://library.fangraphs.com/pitching/stuff-location-and-pitching-primer/
- Supports: Stuff+ becomes reliable at about 80 pitches, and Pitching+ "out-predicts any current projection system for relievers."
- Status: carried over (S23, paper B6).

**R24 (C24).** *An Updated Evaluation of Hitting and Pitching (Including Stuff) Metrics*. Jonathan Judge, Baseball Prospectus. 2023-05-03. https://www.baseballprospectus.com/?p=82426
- Supports: Stuff+ correlates with next-ERA at 0.41 for team-stayers and 0.14 for team-switchers, and has reliability of 0.74.
- Status: carried over (S24).

**R25 (C25).** Reader comment by markakis21, 2023-03-10, 10:25 am, with a reply by Eno Sarris (comment-5408579). Posted on *PitchingBot and Stuff+ Pitch Modeling Is Now on FanGraphs!* (David Appelman, FanGraphs, 2023-03-10). https://blogs.fangraphs.com/pitchingbot-and-stuff-pitch-modeling-are-now-on-fangraphs/#comment-5408494
- Supports: a community view that Stuff+ correlates with BABIP allowed.
- Status: **NEW** (the comment; the host page is paper H8).

**R26 (C26).** *Analytics Anonymous: "WAR…What Is It Good For?"* "The Lineup Builder" (byline as shown), Razzball. 2024-04-26. https://razzball.com/analytics-anonymous-warwhat-is-it-good-for/ (https://razzball.com/?p=4192530 redirects here).
- Supports: WAR "clearly does not provide a good indicator of power or speed on its own".
- Status: carried over (S30).

**R27 (C27).** *Position Player WAR Calculations and Details | Baseball-Reference.com*. Sports Reference LLC. Undated. https://www.baseball-reference.com/about/war_explained_position.shtml
- Supports: the six bWAR components, including fielding, positional and replacement runs.
- Status: carried over (paper I23). S29 is the related overview page.

**R28 (C28).** *2024 Projection Review: Batter Playing Time*. Jeff Zimmerman, FanGraphs (RotoGraphs). 2025-01-17. https://fantasy.fangraphs.com/2024-projection-review-batter-playing-time
- Supports: Marcel had the lowest PA RMSE (142.2), all systems over-project top hitters, and injured-list information did not help.
- Status: carried over (S33).

**R29 (C29).** *Inside the projections process*. Tristan H. Cockcroft, ESPN. 2015-02-20. https://africa.espn.com/flb/story/_/page/mlbdk2k15_projectionstalk/how-fantasy-baseball-projections-calculated-how-best-use-them
- Supports: Todd Zola's view that playing time drives differences of opinion more than skills analysis.
- Status: carried over (S32). The title is corrected: the old entry used a title derived from the URL.

**R30 (C30).** Reader comment by HappyFunBall, 2025-01-17, 2:42 pm. Posted on R28. https://fantasy.fangraphs.com/2024-projection-review-batter-playing-time#comment-988089
- Supports: a community view that playing time is "hugely important and so hard to really predict".
- Status: **NEW** (the comment; the host page is S33).

**R31 (C31).** *Earned Run Average (ERA) | Glossary | MLB.com*. MLB.com. Undated. https://www.mlb.com/glossary/standard-stats/earned-run-average. Read by direct HTTP GET.
- Supports: ERA = 9 × ER / IP.
- Status: **NEW**.

**R32 (C32).** *Walks And Hits Per Inning Pitched (WHIP) | Glossary | MLB.com*. MLB.com. Undated. https://www.mlb.com/glossary/standard-stats/walks-and-hits-per-inning-pitched. Read by direct HTTP GET.
- Supports: WHIP = (BB + H) / IP. The term was coined by Daniel Okrent, inventor of rotisserie baseball.
- Status: **NEW**.

**R33 (C33).** *Fantasy Rankings Prep (2 of 3)*. Jeff Zimmerman, FanGraphs (RotoGraphs). 2014-02-13. https://fantasy.fangraphs.com/fantasy-rankings-prep-2-of-3/
- Supports: ratio categories are valued by adding the player's H and AB (and IP for pitchers) to team totals, so playing time sets the weight.
- Status: **NEW**.

**R34 (C34).** *Default league settings in Fantasy Baseball | Yahoo Help*. Yahoo. Undated (2026-season settings). https://help.yahoo.com/kb/default-league-settings-fantasy-baseball-sln6785.html
- Supports: the Yahoo default is H2H Points, plus its default 5x5 categories and points table.
- Status: carried over (S01).

**R35 (C35).** *Standard Scoring for Public Baseball leagues – ESPN Fan Support*. ESPN. Undated (page updated 2026-11-09). https://support.espn.com/hc/en-us/articles/360057163871-Standard-Scoring-for-Public-Baseball-leagues
- Supports: ESPN's standard points (batter K −1, W 5) and its 5x6 categories with holds.
- Status: carried over (S03).

**R36 (C36).** *The 2004 Marcels*. Tangotiger (Tom Tango), Tango on Baseball archives. 2004-03-10. http://www.tangotiger.net/archives/stud0346.shtml
- Supports: the Marcel method (5/4/3 weights, 1,200 PA of regression, the PA formula, the age adjustment).
- Status: carried over (S46, paper B7/D2).

**R37 (C37).** *Steamer Projections - Glossary*. Steamer Projections (Jared Cross, Dash Davidson, Peter Rosenbloom). Undated (footer © 2019). https://steamerprojections.com/index.php/about/glossary
- Supports: "1 - reliability is the amount of regression towards the mean", and the projections are park-adjusted.
- Status: carried over (S51).

**R38 (C38).** *The 2027 ZiPS Projections Are Almost Here*. Dan Szymborski, FanGraphs. 2026-11-10. https://blogs.fangraphs.com/the-2027-zips-projections-are-almost-here/
- Supports: the ZiPS method (weighted multiyear stats, z-stats, Mahalanobis comparables, Statcast inputs, full-time-role basis).
- Status: carried over (S41).

**R39 (C39).** *The ATC Projection System*. Ariel Cohen, FanGraphs (RotoGraphs). 2017-03-01. https://fantasy.fangraphs.com/the-atc-projection-system/
- Supports: ATC is a weighted average of systems with per-statistic weights based on past accuracy, plus manual playing-time edits.
- Status: carried over (S42).

**R40 (C40).** *THE BAT X Projections! THE BAT... plus Statcast!* Derek Carty, RotoGrinders. Undated (last updated 2020-07-23). https://rotogrinders.com/pages/the-bat-x-projections-the-bat-plus-statcast-3361569
- Supports: THE BAT X's Statcast inputs (launch angle, EV, barrels, spray angle, sprint speed) and the author's backtest claim.
- Status: carried over (S43).

**R41 (C41).** *Yet Another Projection System: A Brief Introduction to OOPSY*. Jordan Rosenblum, FanGraphs. 2025-01-15. https://blogs.fangraphs.com/yet-another-projection-system-a-brief-introduction-to-oopsy
- Supports: OOPSY starts from Marcel and adds Stuff+, barrel rate and swing speed, with playing time from Depth Charts.
- Status: carried over (S44).

## B. Sources cited only inside CSV caveats

**R42 (caveat of C06).** *Statcast Expected wOBA, xBA, xSLG | baseballsavant.com*. Baseball Savant (MLB Advanced Media). Undated. https://baseballsavant.mlb.com/leaderboard/expected_statistics
- Supports: expected stats "help to remove defense and ballpark from the equation" (covers xBA and xSLG).
- Status: carried over (S11, paper H4).

**R43 (caveat of C15).** *Pitch Timer (2023 rule change) | Glossary | MLB.com*. MLB.com. Undated. https://www.mlb.com/glossary/rules/pitch-timer. Read by direct HTTP GET.
- Supports: the runners-on timer was cut to 18 seconds from 2024, and a third unsuccessful pickoff lets the runner advance.
- Status: **NEW**.

**R44 (caveat of C18).** *xFIP | Sabermetrics Library*. Piper Slowinski, FanGraphs. 2010-02-15. https://library.fangraphs.com/pitching/xfip/
- Supports: xFIP "has one of the highest correlations with future ERA" yet "is not better than a legitimate effort to forecast".
- Status: carried over (S19, paper I3; S19 had listed this entry as undated).

**R45 (caveat of C39).** *All the 2026 Projections Are In!* David Appelman, FanGraphs. 2026-01-28. https://blogs.fangraphs.com/all-the-2026-projections-are-in
- Supports: FanGraphs' current descriptions of ATC (a weighted composite) and Depth Charts (a 50/50 Steamer and ZiPS blend with RosterResource playing time).
- Status: carried over (S39).

**R46 (caveat of C40).** *Introducing THE BAT X*. Derek Carty, FanGraphs (RotoGraphs). 2020-06-11. https://fantasy.fangraphs.com/introducing-the-bat-x/
- Supports: 150+ Statcast variables were evaluated, the final set is not listed, and the author's backtests are claimed.
- Status: carried over (S43).

**R47 (caveat of C40).** *An Intro to THE BAT*. Derek Carty, FanGraphs (RotoGraphs). 2019-01-23. https://fantasy.fangraphs.com/an-intro-to-the-bat/
- Supports: THE BAT's base model (regression to the mean, weighted seasons, aging curves, minor-league equivalencies).
- Status: carried over (S43).
