"""Section 2 of the two-question manuscript (fantasy practice and prior work).

Derived from sloan2027_fantasy/paper/section3.py (verified practice text and citations) with cross-references updated for the
two-question structure (final 2026-11-30 numbering); the conventional-wisdom audit table is Section 7.3 (built in build_two_question.py).
"""
from __future__ import annotations

from build_manuscript import ev, m, pct  # noqa: F401

PRACTICE_SCOPE = ("Section 7.3 and Appendix I turn the most common beliefs into falsifiable statements and records what this paper's tests found. The beliefs, sources and "
                  "counter-views are documented in the repository's practice audit. Where the audit found that a strong version of a belief is a straw man (for "
                  "example, \"speed alone predicts steals\" or \"WAR is a fantasy shortcut\"), the audit tests the version people actually publish.")


def section_practice(b, D):
    """Main-text prior work (projection systems, popular beliefs, prior research). Formats are in formats_appendix (Appendix I)."""
    c = b.cite
    b.para(
        "Fantasy formats differ in what they reward, and the formats and scoring weights relevant here are summarized in Appendix I. None of the six original study "
        "targets appears in any standard scoring system, while home runs, stolen bases, ERA and WHIP, the four direct targets of Question 2, appear in every "
        f"category format {c('fa:S01', 'fa:S02')}.")
    _projections_beliefs_prior(b, D)


def formats_appendix(b, D):
    """Formats and scoring weights (moved from the main text to Appendix I in the final revision; text unchanged apart from the run-in heading)."""
    c = b.cite
    b.para("**I.1 Formats decide what a forecast is for.**", keep_next=True, space_after=4)
    b.para(
        "Fantasy formats differ in what they reward. Yahoo made head-to-head points the default for newly created leagues in 2026. Its "
        f"rotisserie and category formats score runs, home runs, RBI, stolen bases and batting average for hitters, and wins, saves, strikeouts, ERA and WHIP for pitchers "
        f"{c('fa:S01', 'fa:S02')}. ESPN's standard rotisserie adds holds (\"5×6\") {c('fa:S04')}. The high-stakes NFBC Main Event uses 15-team 5×5 rotisserie leagues with 23 "
        f"active players {c('fa:S06')}. Points systems weight events very differently. Measured against an inning pitched, which earns 3 points on all three "
        f"platforms, a strikeout is worth 3 points on Yahoo, 1 on ESPN and half a point on CBS {c('fa:S01', 'fa:S03', 'fa:S07')}. The same strikeout skill therefore "
        "matters several times more in one league than in another. None of the six original study targets appears in any of these scoring systems; HR, SB, ERA and WHIP, the four direct targets of Question 2, appear in all of the category formats.")
    b.para(
        "This paper therefore declares its formats instead of assuming one:")
    b.bullets([
        "**Primary:** a 12-team 5×5 rotisserie league with Yahoo's default categories.",
        "**Sensitivity (earlier exploratory linkage only, Appendix D):** Yahoo's default points scoring, with weights transcribed from Yahoo's help page before any fantasy model was fit: singles 2.6, doubles 5.2, "
        "triples 7.8, home runs 10.4, runs and RBI 1.9, walks and hit-by-pitches 2.6, steals 4.2; for pitchers, wins and saves 8, strikeouts 3, outs 1, earned runs −3, and "
        "walks, hits and hit batters −1.3.",
    ])
    b.para(
        "Ratio categories (AVG, ERA, WHIP) are aggregated from their components. Fantasy value means different things in different contexts: a raw category total, a z-score or "
        f"standings-gain value against replacement level, or an auction price {c('fa:S09')}. Question 2 (Section 6) and the earlier linkage (Appendix D) use category totals and a transparent z-score value. They do not claim "
        "to estimate auction prices or league outcomes.")


def _projections_beliefs_prior(b, D):
    c = b.cite
    b.h2("3.2 What public projection systems already do")
    b.para(
        "Managers rarely build forecasts from scratch. Public systems on FanGraphs disclose varying amounts of method, and their approaches differ:")
    b.bullets([
        f"**Marcel**, the deliberately naive benchmark, weights three seasons 5/4/3, regresses toward the league average and applies a simple age adjustment {c('marcel')}.",
        f"**Steamer** regresses each statistic in proportion to its unreliability but does not publish its full formula {c('fa:S51')}.",
        f"**ZiPS** builds baselines from several seasons and projects from a cohort of comparable players, adding Statcast inputs only after validating them; its basic version "
        f"assumes a full-time role {c('fa:S41')}.",
        f"**ATC** averages other systems with statistic-specific weights {c('fa:S42')}.",
        f"**THE BAT X** blends a results-based model with a Statcast-based one that uses maximum exit velocity, barrels and sprint speed {c('fa:S43')}.",
        f"**OOPSY** starts from Marcel and adds Stuff+, barrel rate and swing speed {c('fa:S44')}.",
        f"**FanGraphs Depth Charts** averages Steamer and ZiPS and assigns playing time by hand {c('fa:S39')}.",
    ])
    b.para(
        "Two lessons follow. First, mainstream projections already admit some Statcast information, mostly after their authors checked it, so the question this paper "
        "formalizes is one projection builders face informally. Second, playing time is treated as a separate and largely judgmental forecast, which is consistent with the "
        "separate role playing time plays in fantasy value (Section 6.5 tests whether better category forecasts change who is selected). Archived preseason projections from these systems are members-only or subject to terms that restrict "
        f"redistribution {c('fa:S40')}, so the study's fantasy baseline is its own transparent model rather than an external system. That limitation is stated in Section 8.")
    b.h2("3.3 Popular metrics, popular beliefs, and what this paper tests")
    b.para(
        "Fantasy analysis leans on a recognizable toolkit:"
        f" expected statistics and Barrel% to find hitters due for breakouts or regression {c('mlb_xwoba', 'fa:S17')};"
        f" FIP, xFIP and SIERA instead of ERA, following the evidence that pitchers have limited control over balls in play {c('mccracken', 'fa:S19')};"
        f" K-BB% as a quick summary of pitching skill {c('fa:S21')};"
        f" Stuff+ and related pitch models {c('fg_stuff', 'driveline')};"
        f" and sprint speed as a steals indicator, especially after the 2023 rule changes {c('fa:S25')}, which were followed by higher league stolen-base totals {c('fa:S26')}."
        " Analysts who tested these ideas disagree about their size:")
    b.bullets([
        f"Baseball Prospectus warned that expected metrics can mislead for pitchers {c('judge_siren', 'fa:S24')};",
        f"FanGraphs analyses found hitter expected statistics useful, although less so in season {c('szym_xstats', 'fa:S14', 'fa:S15')};",
        f"steals analyses stress attempt rate and opportunity more than raw speed {c('fa:S27', 'fa:S28')};",
        f"fantasy writers say WAR is *not* fantasy value, because defense, position and replacement level do not score {c('fa:S30')};",
        f"playing time is widely described as the dominant, underrated driver of value {c('fa:S32', 'fa:S33')}.",
    ])
    b.para(
        f"Reliability (\"stabilization\") studies are often cited as evidence of which numbers to trust, but stable is not the same as predictive of a different target {c('carleton')}. "
        + PRACTICE_SCOPE)
    b.h2("3.4 Prior research and what is new here")
    b.para(
        "The statistical ingredients are not new, and the paper claims no firstness for them:"
        f" shrinkage toward the mean has a long history in baseball forecasting {c('efron_morris', 'brown', 'jensen')};"
        f" Bayesian variable selection and metric reliability have been studied for hitting and pitching statistics {c('piette', 'mcshane', 'franks')};"
        f" the predictive value of Statcast-era expected statistics has been tested directly {c('judge_expected', 'szym_xstats', 'bailey')};"
        f" measuring the *incremental* value of a new predictor beyond an existing model is standard in psychology and medicine {c('hunsley', 'pencina')};"
        f" and selecting variables on the data used to evaluate them is a known source of optimism, which nested validation removes {c('ambroise', 'varma', 'cawley')}."
        f" Time-ordered evaluation is the norm in forecasting {c('tashman', 'bergmeir')}, and the stability of feature selection has its own literature {c('meinshausen', 'nogueira')}."
        f" Fantasy sports have been studied mostly as optimization problems: lineup construction, drafts and contest strategy {c('haugh', 'hunter', 'fry')}."
        f" We did not find a peer-reviewed treatment of rotisserie valuation; practitioner methods (category z-scores, standings-gain points and auction calculators) are "
        f"documented by their providers {c('fa:S09', 'fa:S36')}.")
    b.para(
        "The contribution is a combination applied end to end:"
        " a single, auditable admission rule;"
        " applied across six targets that were chosen to differ;"
        " with nested chronological validation;"
        " with its human choices labelled;"
        " with its failures and harms reported at the player level in baseball units;"
        " followed by a registered, direct test of the same procedure on four categories that fantasy players actually score, compared with a forecast bridge from the original targets.")


