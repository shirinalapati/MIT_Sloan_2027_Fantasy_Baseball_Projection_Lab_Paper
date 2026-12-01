"""Candidate feature universe: every available field is listed with a status.

Statuses: TEST, DERIVE_AND_TEST, CONTEXT_ONLY_CANDIDATE, IDENTIFIER, LEAKAGE,
STRUCTURAL_DUPLICATE, INSUFFICIENT_COVERAGE, NOT_BASEBALL_RELEVANT, UNAVAILABLE_RELIABLY.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

import pandas as pd

from psl.catalog import (
    BASERUNNING_FEATURES,
    DEFENSE_FEATURES,
    HITTER_FEATURES,
    PITCHER_FEATURES,
    WAR_HITTER_FEATURES,
    WAR_PITCHER_FEATURES,
)
from psl.config import ARTIFACTS, DATA_EXTERNAL, DATA_PROCESSED, DATA_RAW, ROOT
from psl.data.columns import coerce_numeric

STATUSES = (
    "TEST",
    "DERIVE_AND_TEST",
    "CONTEXT_ONLY_CANDIDATE",
    "IDENTIFIER",
    "LEAKAGE",
    "STRUCTURAL_DUPLICATE",
    "INSUFFICIENT_COVERAGE",
    "NOT_BASEBALL_RELEVANT",
    "UNAVAILABLE_RELIABLY",
)


@dataclass
class FieldNote:
    player_type: str
    feature: str
    source: str
    feature_family: str
    raw_or_derived: str
    candidate_status: str
    reason: str
    leakage_risk: str
    notes: str = ""
    panel_column: str | None = None


def _coverage(df: pd.DataFrame, col: str, season_col: str = "season") -> tuple[float, int | None, int | None, str]:
    if col not in df.columns:
        return 0.0, None, None, "{}"
    s = df[col]
    if s.dtype == object:
        nonempty = s.notna() & s.astype(str).str.strip().replace({"None": "", "nan": "", "---": "", ".---": ""}).ne("")
        cov = float(nonempty.mean())
        ok = nonempty
    else:
        cov = float(pd.Series(s).notna().mean())
        ok = s.notna()
    first = last = None
    by = {}
    if season_col in df.columns:
        tmp = pd.DataFrame({"season": pd.to_numeric(df[season_col], errors="coerce"), "ok": ok})
        g = tmp.groupby("season")["ok"].mean()
        pos = g[g > 0]
        if len(pos):
            first = int(pos.index.min())
            last = int(pos.index.max())
        by = {int(k): round(float(v), 3) for k, v in g.items() if pd.notna(k)}
    return cov, first, last, json.dumps(by, sort_keys=True)


def _scan_parquet(path: Path, season_candidates: tuple[str, ...] = ("season", "year")) -> pd.DataFrame | None:
    if not path.exists():
        return None
    df = pd.read_parquet(path)
    for c in season_candidates:
        if c in df.columns:
            if c != "season":
                df["season"] = df[c]
            break
    return df


NOTES: list[FieldNote] = []


def _n(**kwargs) -> None:
    NOTES.append(FieldNote(**kwargs))


def _seed_notes() -> None:
    NOTES.clear()
    # ---- identifiers ----
    for pt in ("hitter", "pitcher"):
        for feat, src in [
            ("mlbam_id", "savant+mlb"),
            ("player_id", "savant"),
            ("full_name", "mlb+people"),
            ("name", "savant"),
            ("team_id", "mlb"),
            ("team_name", "mlb"),
            ("league_id", "mlb"),
            ("num_teams", "mlb"),
        ]:
            _n(player_type=pt, feature=feat, source=src, feature_family="identifier",
               raw_or_derived="raw", candidate_status="IDENTIFIER",
               reason="Join key or label, not a skill input.", leakage_risk="none")
        _n(player_type=pt, feature="last_observed_season", source="people_canonical",
           feature_family="identifier", raw_or_derived="derived", candidate_status="LEAKAGE",
           reason="Uses seasons after the prediction date.", leakage_risk="future_info")
        _n(player_type=pt, feature="birth_country", source="people_canonical",
           feature_family="demographic", raw_or_derived="raw", candidate_status="NOT_BASEBALL_RELEVANT",
           reason="Sensitive demographic; not used. Age/hand/position/role are the baseball context fields.",
           leakage_risk="none")
        _n(player_type=pt, feature="draft_year", source="people_canonical",
           feature_family="demographic", raw_or_derived="raw", candidate_status="CONTEXT_ONLY_CANDIDATE",
           reason="Amateur vs undrafted context; incomplete coverage (47%). Prefer age and seasons since debut.",
           leakage_risk="none")
        _n(player_type=pt, feature="n_people_rows", source="people_canonical",
           feature_family="identifier", raw_or_derived="derived", candidate_status="NOT_BASEBALL_RELEVANT",
           reason="Identity-table artifact.", leakage_risk="none")
        _n(player_type=pt, feature="first_name", source="people_canonical",
           feature_family="identifier", raw_or_derived="raw", candidate_status="IDENTIFIER",
           reason="Name field.", leakage_risk="none")
        _n(player_type=pt, feature="last_name", source="people_canonical",
           feature_family="identifier", raw_or_derived="raw", candidate_status="IDENTIFIER",
           reason="Name field.", leakage_risk="none")
        _n(player_type=pt, feature="first_observed_season", source="people_canonical",
           feature_family="identifier", raw_or_derived="derived", candidate_status="IDENTIFIER",
           reason="Canonical-table bookkeeping; debut date is the baseball field.", leakage_risk="none")
        _n(player_type=pt, feature="park_n", source="park_factors",
           feature_family="environment", raw_or_derived="raw", candidate_status="CONTEXT_ONLY_CANDIDATE",
           reason="Sample size behind the park factor, not a player skill.", leakage_risk="none")
        _n(player_type=pt, feature="sport_id", source="park_factors",
           feature_family="identifier", raw_or_derived="raw", candidate_status="IDENTIFIER",
           reason="Used only to select MLB (sport_id=1) park factors.", leakage_risk="none")

    # ---- hitter savant raw (tested or structurally related) ----
    h_savant_test = {
        "player_age": ("age", "demographic", "TEST", "Season age used as context/baseline."),
        "pa": ("pa", "playing_time", "TEST", "Playing time / sample size."),
        "k_percent": ("k_pct", "contact_ability", "TEST", "Strikeout rate."),
        "bb_percent": ("bb_pct", "plate_discipline", "TEST", "Walk rate."),
        "batting_avg": ("avg", "outcome", "TEST", "Batting average."),
        "slg_percent": ("slg", "outcome", "TEST", "Slugging."),
        "on_base_percent": ("obp", "outcome", "TEST", "On-base percentage."),
        "isolated_power": ("iso", "power", "TEST", "Isolated power."),
        "babip": ("babip", "outcome", "TEST", "BABIP."),
        "woba": ("woba", "outcome", "TEST", "Current-season wOBA."),
        "xwoba": ("xwoba", "expected", "TEST", "Expected wOBA."),
        "xba": ("xba", "expected", "TEST", "Expected BA."),
        "xslg": ("xslg", "expected", "TEST", "Expected SLG."),
        "exit_velocity_avg": ("ev", "contact_quality", "TEST", "Average exit velocity."),
        "launch_angle_avg": ("la", "contact_quality", "TEST", "Average launch angle."),
        "sweet_spot_percent": ("sweet_spot_pct", "contact_quality", "TEST", "Sweet-spot rate."),
        "barrel_batted_rate": ("barrel_pct", "contact_quality", "TEST", "Barrel rate."),
        "hard_hit_percent": ("hard_hit_pct", "contact_quality", "TEST", "Hard-hit rate."),
        "avg_best_speed": ("avg_best_speed", "contact_quality", "TEST", "Best-speed / bat-to-ball quality."),
        "oz_swing_percent": ("o_swing_pct", "plate_discipline", "TEST", "Chase rate."),
        "z_swing_percent": ("z_swing_pct", "plate_discipline", "TEST", "In-zone swing."),
        "oz_contact_percent": ("o_contact_pct", "contact_ability", "TEST", "Chase contact."),
        "iz_contact_percent": ("z_contact_pct", "contact_ability", "TEST", "In-zone contact."),
        "whiff_percent": ("swstr_pct", "contact_ability", "TEST", "Savant whiff rate (per swing)."),
        "swing_percent": ("swing_pct", "plate_discipline", "TEST", "Overall swing rate."),
        "sprint_speed": ("sprint_speed", "speed", "TEST", "Sprint speed."),
        "groundballs_percent": ("gb_pct", "batted_ball", "TEST", "GB%."),
        "flyballs_percent": ("fb_pct", "batted_ball", "TEST", "FB%."),
        "linedrives_percent": ("ld_pct", "batted_ball", "TEST", "LD%."),
        "pull_percent": ("pull_pct", "batted_ball", "TEST", "Pull%."),
        "straightaway_percent": ("cent_pct", "batted_ball", "TEST", "Straightaway%."),
        "opposite_percent": ("oppo_pct", "batted_ball", "TEST", "Oppo%."),
        "xwobacon": ("xwobacon", "expected", "TEST", "Expected wOBA on contact."),
        "xiso": ("xiso", "expected", "TEST", "Expected ISO."),
        "hp_to_1b": ("hp_to_1b", "speed", "TEST", "Home-to-first time."),
        "meatball_swing_percent": ("meatball_swing_pct", "plate_discipline", "TEST", "Meatball swing rate."),
        "edge_percent": ("edge_pct", "plate_discipline", "TEST", "Pitches on the edge."),
    }
    for raw, (canon, fam, status, reason) in h_savant_test.items():
        _n(player_type="hitter", feature=raw, source="savant_batter_custom", feature_family=fam,
           raw_or_derived="raw", candidate_status=status, reason=reason, leakage_risk="none",
           panel_column=canon)
        if raw != canon:
            _n(player_type="hitter", feature=canon, source="savant_batter_custom", feature_family=fam,
               raw_or_derived="raw", candidate_status=status, reason=reason, leakage_risk="none",
               panel_column=canon)

    _n(player_type="hitter", feature="hit", source="savant_batter_custom", feature_family="outcome",
       raw_or_derived="raw", candidate_status="STRUCTURAL_DUPLICATE",
       reason="Counting hits; AVG = H/AB already tested. Playing-time contaminated.",
       leakage_risk="none")
    _n(player_type="hitter", feature="home_run", source="savant_batter_custom", feature_family="power",
       raw_or_derived="raw", candidate_status="STRUCTURAL_DUPLICATE",
       reason="HR counts; ISO and xISO are the rate representations under test.",
       leakage_risk="none")
    _n(player_type="hitter", feature="max_hit_speed", source="savant_batter_custom", feature_family="contact_quality",
       raw_or_derived="raw", candidate_status="UNAVAILABLE_RELIABLY",
       reason="Savant custom returns this column all-NaN even when requested alone. avg_best_speed and EV are the available contact-quality proxies.",
       leakage_risk="none", panel_column="max_ev",
       notes="Recommended future test: Statcast pitch-level max EV if a non-empty endpoint is available.")
    _n(player_type="hitter", feature="zone_percent", source="savant_batter_custom", feature_family="plate_discipline",
       raw_or_derived="raw", candidate_status="UNAVAILABLE_RELIABLY",
       reason="Savant custom returns Zone% all-NaN in this endpoint. Edge% is the available zone-location proxy.",
       leakage_risk="none", panel_column="zone_pct")
    _n(player_type="hitter", feature="stolen_base_percent", source="savant_batter_custom", feature_family="speed",
       raw_or_derived="raw", candidate_status="UNAVAILABLE_RELIABLY",
       reason="Savant custom SB% is empty; MLB Stats API stolenBasePercentage is used instead.",
       leakage_risk="none")
    _n(player_type="hitter", feature="hyper_speed", source="savant_batter_custom", feature_family="speed",
       raw_or_derived="raw", candidate_status="UNAVAILABLE_RELIABLY",
       reason="Savant custom hyper_speed is empty. Sprint speed and home-to-first are tested.",
       leakage_risk="none")

    # hitter MLB extra
    _n(player_type="hitter", feature="ops", source="mlb_hitting", feature_family="outcome",
       raw_or_derived="raw", candidate_status="TEST",
       reason="OPS is tested as an alternative outcome representation; it is OBP+SLG.",
       leakage_risk="none")
    _n(player_type="hitter", feature="stolenBases", source="mlb_hitting", feature_family="speed",
       raw_or_derived="raw", candidate_status="DERIVE_AND_TEST",
       reason="Converted to SB/PA and SB% rather than testing raw counts.",
       leakage_risk="none", panel_column="sb")
    _n(player_type="hitter", feature="caughtStealing", source="mlb_hitting", feature_family="speed",
       raw_or_derived="raw", candidate_status="CONTEXT_ONLY_CANDIDATE",
       reason="Used only to form SB%; CS counts are playing-time contaminated.",
       leakage_risk="none", panel_column="cs")
    _n(player_type="hitter", feature="stolenBasePercentage", source="mlb_hitting", feature_family="speed",
       raw_or_derived="raw", candidate_status="TEST", reason="SB success rate.",
       leakage_risk="none", panel_column="sb_pct")
    for feat, why in [
        ("runs", "Team-dependent counting stat; not a rate talent input."),
        ("rbi", "Lineup-dependent counting stat."),
        ("doubles", "ISO/SLG already capture extra-base power."),
        ("triples", "Rare; speed family uses sprint/home-to-first/SB."),
        ("totalBases", "SLG = TB/AB."),
        ("leftOnBase", "Sequence/luck outcome, not a hitter skill."),
        ("sacBunts", "Bunt decisions; tiny sample."),
        ("sacFlies", "Counting; OBP already treats SF."),
        ("groundOuts", "GB% is the batted-ball representation."),
        ("airOuts", "FB/LD% already tested."),
        ("groundOutsToAirouts", "Duplicate of GB/FB mix."),
        ("groundIntoDoublePlay", "Outcome of GB + speed + luck; GB% and sprint tested instead."),
        ("intentionalWalks", "Subset of BB%; not an independent plate-discipline skill."),
        ("hitByPitch", "Small-sample; OBP already includes HBP."),
        ("numberOfPitches", "Playing-time / approach volume; PA is the sample size used."),
        ("atBats", "PA is the playing-time feature."),
        ("gamesPlayed", "PA is the playing-time feature."),
        ("catchersInterference", "Not a hitter skill."),
        ("atBatsPerHomeRun", "Inverse of a HR rate; ISO/xISO tested instead."),
        ("caughtStealingPercentage", "Complement of SB%."),
        ("position", "Mapped to position_group / is_catcher."),
    ]:
        _n(player_type="hitter", feature=feat, source="mlb_hitting", feature_family="outcome",
           raw_or_derived="raw", candidate_status="STRUCTURAL_DUPLICATE" if feat in {
               "totalBases", "atBatsPerHomeRun", "caughtStealingPercentage", "groundOutsToAirouts", "doubles"
           } else "CONTEXT_ONLY_CANDIDATE",
           reason=why, leakage_risk="none")

    _n(player_type="hitter", feature="contact_pct", source="derived", feature_family="contact_ability",
       raw_or_derived="derived", candidate_status="STRUCTURAL_DUPLICATE",
       reason="Aliased to z_contact_pct in the panel.", leakage_risk="none")

    # pitcher savant
    p_savant_test = {
        "player_age": ("age", "demographic", "TEST", "Season age."),
        "p_formatted_ip": ("ip", "workload", "TEST", "Innings / workload."),
        "p_era": ("era", "outcome", "TEST", "ERA."),
        "k_percent": ("k_pct", "k_bb_skill", "TEST", "K%."),
        "bb_percent": ("bb_pct", "k_bb_skill", "TEST", "BB%."),
        "home_run": ("hr", "outcome", "DERIVE_AND_TEST", "Converted to HR/BF."),
        "babip": ("babip", "outcome", "TEST", "BABIP allowed."),
        "xwoba": ("xwoba_against", "contact_suppression", "TEST", "Expected wOBA allowed."),
        "xba": ("xba", "contact_suppression", "TEST", "Expected BA allowed."),
        "xslg": ("xslg", "contact_suppression", "TEST", "Expected SLG allowed."),
        "exit_velocity_avg": ("ev_against", "batted_ball", "TEST", "EV allowed."),
        "barrel_batted_rate": ("barrel_against", "batted_ball", "TEST", "Barrels allowed."),
        "hard_hit_percent": ("hard_hit_against", "batted_ball", "TEST", "Hard-hit allowed."),
        "whiff_percent": ("whiff_rate", "whiff_chase", "TEST", "Whiff rate."),
        "oz_swing_percent": ("o_swing_pct", "whiff_chase", "TEST", "Chase induced."),
        "z_swing_percent": ("z_swing_pct", "whiff_chase", "CONTEXT_ONLY_CANDIDATE",
                            "In-zone swing induced; K/BB and whiff/chase are the command/miss representations under test."),
        "iz_contact_percent": ("z_contact_pct", "contact_suppression", "TEST", "In-zone contact allowed."),
        "groundballs_percent": ("gb_pct", "batted_ball", "TEST", "GB%."),
        "flyballs_percent": ("fb_pct", "batted_ball", "TEST", "FB%."),
        "n_fastball_formatted": ("fb_usage", "pitch_mix", "TEST", "Fastball usage."),
        "fastball_avg_speed": ("avg_velo", "velocity", "TEST", "Average fastball velocity."),
        "fastball_avg_spin": ("avg_spin", "spin", "TEST", "Fastball spin."),
        "breaking_avg_speed": ("breaking_velo", "velocity", "TEST", "Breaking velocity."),
        "offspeed_avg_speed": ("offspeed_velo", "velocity", "TEST", "Offspeed velocity."),
        "n_breaking_formatted": ("brk_usage", "pitch_mix", "TEST", "Breaking usage."),
        "n_offspeed_formatted": ("off_usage", "pitch_mix", "TEST", "Offspeed usage."),
        "ff_avg_speed": ("ff_velo", "velocity", "TEST", "Four-seam velocity."),
        "arm_angle": ("arm_angle", "release", "TEST", "Arm angle (coverage begins ~2020)."),
    }
    for raw, (canon, fam, status, reason) in p_savant_test.items():
        _n(player_type="pitcher", feature=raw, source="savant_pitcher_custom", feature_family=fam,
           raw_or_derived="raw", candidate_status=status, reason=reason, leakage_risk="none",
           panel_column=canon)

    for feat, why in [
        ("p_fip", "Savant custom FIP is all-NaN. FIP is derived from MLB K/BB/HR/IP instead."),
        ("p_xfip", "Savant custom xFIP is all-NaN. FanGraphs xFIP is Cloudflare-blocked."),
        ("p_siera", "Savant custom SIERA is all-NaN."),
        ("p_whip", "Savant custom WHIP is all-NaN. WHIP is computed from MLB H+BB / IP."),
        ("csw_percent", "Savant custom CSW% is all-NaN. Frozen Stuff+ table supplies CSW for 2023–2025."),
        ("zone_percent", "Savant custom Zone% is all-NaN. Strike% from MLB is the command proxy."),
        ("n_pitches", "Savant custom n_pitches is all-NaN. IP and frozen total_pitches cover workload."),
        ("k_minus_bb_percent", "Savant custom K-BB% is all-NaN. Derived as K% − BB%."),
        ("pitcher_release_extension", "Savant custom extension is all-NaN. Pitch-type scores supply weighted extension for 2015–2025."),
        ("release_extension", "Alternate Savant name also empty."),
    ]:
        _n(player_type="pitcher", feature=feat, source="savant_pitcher_custom", feature_family="outcome",
           raw_or_derived="raw", candidate_status="UNAVAILABLE_RELIABLY", reason=why, leakage_risk="none")

    _n(player_type="pitcher", feature="woba", source="savant_pitcher_custom", feature_family="outcome",
       raw_or_derived="raw", candidate_status="STRUCTURAL_DUPLICATE",
       reason="wOBA allowed is an outcome mix; primary pitching target is FIP. xwOBA against is the expected-contact representation under test.",
       leakage_risk="none")
    _n(player_type="pitcher", feature="pa", source="savant_pitcher_custom", feature_family="workload",
       raw_or_derived="raw", candidate_status="STRUCTURAL_DUPLICATE",
       reason="Renamed to batters faced; IP is the workload feature.", leakage_risk="none", panel_column="bf")
    _n(player_type="pitcher", feature="p_game", source="savant_pitcher_custom", feature_family="workload",
       raw_or_derived="raw", candidate_status="CONTEXT_ONLY_CANDIDATE",
       reason="Appearances; GS-share and IP are the role/workload features.", leakage_risk="none")
    _n(player_type="pitcher", feature="fbv", source="savant_pitcher_custom", feature_family="velocity",
       raw_or_derived="raw", candidate_status="STRUCTURAL_DUPLICATE",
       reason="Same column as avg_velo (fastball_avg_speed).", leakage_risk="none")
    _n(player_type="pitcher", feature="swstr_pct", source="derived", feature_family="whiff_chase",
       raw_or_derived="derived", candidate_status="STRUCTURAL_DUPLICATE",
       reason="Aliased to Savant whiff_rate. Not FanGraphs SwStr% (whiffs per pitch).", leakage_risk="none")
    _n(player_type="pitcher", feature="contact_pct", source="derived", feature_family="contact_suppression",
       raw_or_derived="derived", candidate_status="STRUCTURAL_DUPLICATE",
       reason="Aliased to z_contact_pct.", leakage_risk="none")
    _n(player_type="pitcher", feature="k_bb_pct", source="derived", feature_family="outcome",
       raw_or_derived="derived", candidate_status="TEST",
       reason="K% − BB%. Tested as the target-like current performance feature, not as a third independent source besides K% and BB%.",
       leakage_risk="none")

    # MLB pitching extras
    _n(player_type="pitcher", feature="whip", source="mlb_pitching", feature_family="outcome",
       raw_or_derived="derived", candidate_status="TEST",
       reason="(H+BB)/IP from MLB counting stats.", leakage_risk="none")
    _n(player_type="pitcher", feature="strikePercentage", source="mlb_pitching", feature_family="command",
       raw_or_derived="raw", candidate_status="TEST", reason="Strike rate as a command proxy.",
       leakage_risk="none", panel_column="strike_pct")
    _n(player_type="pitcher", feature="strikeoutsPer9Inn", source="mlb_pitching", feature_family="k_bb_skill",
       raw_or_derived="raw", candidate_status="STRUCTURAL_DUPLICATE",
       reason="K/9 is K% with a different denominator.", leakage_risk="none")
    _n(player_type="pitcher", feature="walksPer9Inn", source="mlb_pitching", feature_family="k_bb_skill",
       raw_or_derived="raw", candidate_status="STRUCTURAL_DUPLICATE",
       reason="BB/9 is BB% with a different denominator.", leakage_risk="none")
    _n(player_type="pitcher", feature="homeRunsPer9", source="mlb_pitching", feature_family="outcome",
       raw_or_derived="raw", candidate_status="STRUCTURAL_DUPLICATE",
       reason="HR/9 duplicate of HR%.", leakage_risk="none")
    _n(player_type="pitcher", feature="inheritedRunnersScored", source="mlb_pitching", feature_family="role",
       raw_or_derived="raw", candidate_status="CONTEXT_ONLY_CANDIDATE",
       reason="Reliever sequence context, not a K-BB% skill. Would belong in a leverage/availability model.",
       leakage_risk="none")
    _n(player_type="pitcher", feature="inheritedRunners", source="mlb_pitching", feature_family="role",
       raw_or_derived="raw", candidate_status="CONTEXT_ONLY_CANDIDATE",
       reason="Usage context for relievers.", leakage_risk="none")
    for feat, why in [
        ("wins", "Team/run-support dependent."),
        ("losses", "Team dependent."),
        ("saves", "Role assignment, not K-BB skill."),
        ("saveOpportunities", "Role assignment."),
        ("holds", "Role assignment."),
        ("blownSaves", "Small-sample outcome."),
        ("completeGames", "Era/role artifact."),
        ("shutouts", "Rare outcome."),
        ("winPercentage", "Team dependent."),
        ("gamesFinished", "Role."),
        ("balks", "Tiny sample."),
        ("wildPitches", "Noisy command cousin; BB% and strike% are tested."),
        ("pickoffs", "Not a K-BB skill."),
        ("pitchesPerInning", "Workload style; IP and mix cover this."),
        ("hitBatsmen", "Subset of free bases; BB% tested."),
        ("strikeoutWalkRatio", "Monotone transform of K/BB; K-BB% is tested."),
        ("hitsPer9Inn", "WHIP/BABIP already cover hits."),
        ("runsScoredPer9", "ERA family."),
        ("outs", "IP duplicate."),
        ("gamesPitched", "IP and GS-share used."),
        ("gamesStarted", "Used to form starter_role / gs_share."),
        ("earnedRuns", "ERA numerator."),
        ("groundIntoDoublePlay", "GB% tested."),
        ("sacBunts", "Not a pitcher skill of interest here."),
        ("sacFlies", "Not a pitcher skill of interest here."),
        ("catchersInterference", "Not a pitcher skill."),
        ("stolenBases", "Catcher/running game, not pitcher K-BB."),
        ("caughtStealing", "Catcher/running game."),
        ("lob_pct", "Never present in Savant custom or MLB season tables used here."),
    ]:
        status = "UNAVAILABLE_RELIABLY" if feat == "lob_pct" else "CONTEXT_ONLY_CANDIDATE"
        if feat in {"strikeoutWalkRatio", "hitsPer9Inn", "earnedRuns", "outs"}:
            status = "STRUCTURAL_DUPLICATE"
        _n(player_type="pitcher", feature=feat, source="mlb_pitching", feature_family="outcome",
           raw_or_derived="raw", candidate_status=status, reason=why, leakage_risk="none")

    # frozen stuff / pitch types
    for feat, fam, status, reason in [
        ("arsenal_stuff", "stuff", "TEST", "Frozen Stuff+; mapped to stuff_plus."),
        ("avg_velo", "velocity", "TEST", "Arsenal-weighted velocity; fills Savant FB velo when merged."),
        ("avg_spin", "spin", "TEST", "Arsenal-weighted spin 2023–2025."),
        ("avg_ivb", "movement", "TEST", "Induced vertical break 2023–2025."),
        ("avg_hb", "movement", "TEST", "Horizontal break 2023–2025."),
        ("csw_rate", "whiff_chase", "TEST", "CSW from frozen arsenal 2023–2025."),
        ("whiff_rate", "whiff_chase", "TEST", "Whiff from frozen arsenal; Savant covers the full window."),
        ("avg_xwoba", "contact_suppression", "STRUCTURAL_DUPLICATE", "Overlaps Savant xwOBA against."),
        ("total_pitches", "workload", "CONTEXT_ONLY_CANDIDATE", "Pitch count; IP is the workload feature."),
        ("role", "role", "CONTEXT_ONLY_CANDIDATE", "SP/RP in the Stuff+ table; starter_role is tested."),
        ("player_name", "identifier", "IDENTIFIER", "Name."),
        ("pitcher", "identifier", "IDENTIFIER", "MLBAM id."),
        ("team", "identifier", "IDENTIFIER", "Team label on pitch-type rows."),
    ]:
        _n(player_type="pitcher", feature=feat, source="frozen_arsenal_scores", feature_family=fam,
           raw_or_derived="derived", candidate_status=status, reason=reason, leakage_risk="none",
           panel_column="stuff_plus" if feat == "arsenal_stuff" else None)

    for feat, fam, reason in [
        ("stuff_plus", "stuff", "Pitch-type Stuff+; family aggregates are tested, not every pitch type."),
        ("avg_ext", "release", "Release extension; aggregated to a pitch-count-weighted seasonal extension."),
        ("n_pitches", "pitch_mix", "Used as weights for family aggregates and arsenal depth."),
        ("pitch_group", "pitch_mix", "Collapsed into FB/breaking/offspeed/cutter families."),
        ("avg_ivb", "movement", "Family IVB available internally; seasonal IVB from frozen arsenal is the TEST column."),
        ("csw_rate", "whiff_chase", "Used inside family aggregates; seasonal CSW is tested."),
    ]:
        _n(player_type="pitcher", feature=f"pitch_type.{feat}", source="pitch_type_scores",
           feature_family=fam, raw_or_derived="derived", candidate_status="DERIVE_AND_TEST",
           reason=reason, leakage_risk="none",
           notes="2023–2025 only (2026 rows dropped). Not exploded to one column per pitch type.")

    # derived history / interactions — TEST
    for feat, fam, reason in [
        ("woba_lag1", "outcome", "Prior-season wOBA."),
        ("woba_w2", "outcome", "PA-weighted 2-year wOBA; strong-baseline candidate."),
        ("woba_w3", "outcome", "PA-weighted 3-year wOBA."),
        ("woba_yoy", "outcome", "Year-over-year wOBA change."),
        ("woba_z", "outcome", "League-year standardized wOBA."),
        ("woba_x_age", "outcome", "wOBA × (age−27)."),
        ("xwoba_w2", "expected", "2-year xwOBA."),
        ("k_pct_w2", "contact_ability", "2-year K%."),
        ("bb_pct_w2", "plate_discipline", "2-year BB%."),
        ("barrel_pct_w2", "contact_quality", "2-year barrel rate."),
        ("ev_w2", "contact_quality", "2-year EV."),
        ("wrc_plus", "outcome", "Park/league-adjusted wOBA index (not official FG wRC+)."),
        ("sb_rate", "speed", "SB / PA."),
        ("platoon_ops_diff", "platoon", "OPS vs LHP minus vs RHP."),
        ("ops_vs_lhp", "platoon", "OPS vs LHP, min 40 PA."),
        ("ops_vs_rhp", "platoon", "OPS vs RHP, min 40 PA."),
        ("is_catcher", "position", "Catcher flag."),
        ("seasons_since_debut", "demographic", "Experience."),
        ("bats_left", "demographic", "Handedness."),
        ("bats_switch", "demographic", "Switch hitter."),
        ("lg_woba", "environment", "League-year offensive environment."),
        ("covid_season", "environment", "2020 flag."),
        ("park_factor", "environment", "Park run environment."),
        ("position_group", "position", "C/IF/OF/DH grouping used for subgroups."),
    ]:
        status = "TEST" if feat not in {"position_group"} else "CONTEXT_ONLY_CANDIDATE"
        _n(player_type="hitter", feature=feat, source="derived_panel", feature_family=fam,
           raw_or_derived="derived", candidate_status=status, reason=reason, leakage_risk="none")

    for feat, fam, reason in [
        ("k_bb_pct_lag1", "outcome", "Prior-season K-BB%."),
        ("k_bb_pct_w2", "outcome", "IP-weighted 2-year K-BB%; strong-baseline candidate."),
        ("k_bb_pct_w3", "outcome", "IP-weighted 3-year K-BB%."),
        ("k_bb_pct_yoy", "outcome", "Year-over-year K-BB% change."),
        ("k_bb_pct_z", "outcome", "League-year standardized K-BB%."),
        ("k_bb_x_age", "outcome", "K-BB% × (age−27)."),
        ("k_bb_x_role", "outcome", "K-BB% × starter flag."),
        ("velo_w2", "velocity", "2-year fastball velocity."),
        ("whiff_rate_w2", "whiff_chase", "2-year whiff."),
        ("hr_pct", "outcome", "HR / BF."),
        ("starter_role", "role", "SP vs RP."),
        ("gs_share", "role", "Start share."),
        ("throws_left", "demographic", "Handedness."),
        ("height_in", "demographic", "Height in inches."),
        ("extension", "release", "Pitch-count-weighted extension from pitch-type scores."),
        ("arsenal_depth", "pitch_mix", "Pitch groups with ≥50 pitches."),
        ("stuff_plus", "stuff", "Frozen arsenal Stuff+."),
        ("stuff_fb", "stuff", "FB-family Stuff+."),
        ("stuff_brk", "stuff", "Breaking Stuff+."),
        ("stuff_off", "stuff", "Offspeed Stuff+."),
        ("whiff_fb", "whiff_chase", "FB-family whiff."),
        ("whiff_brk", "whiff_chase", "Breaking whiff."),
        ("primary_fb_velo", "velocity", "Primary FB (FF vs SI by usage) velocity."),
        ("k_bb_vs_lhb", "platoon", "K-BB% vs LHB, min 40 BF."),
        ("k_bb_vs_rhb", "platoon", "K-BB% vs RHB, min 40 BF."),
        ("platoon_kbb_diff", "platoon", "K-BB% vs LHB minus vs RHB."),
        ("fip", "outcome", "Derived FIP from MLB K/BB/HR/IP."),
        ("lg_k_bb", "environment", "League-year K-BB%."),
        ("covid_season", "environment", "2020 flag."),
        ("park_factor", "environment", "Park run environment."),
        ("weight", "demographic", "Body mass; height is the tested size proxy to avoid redundant anthropometrics."),
    ]:
        status = "TEST" if feat != "weight" else "CONTEXT_ONLY_CANDIDATE"
        _n(player_type="pitcher", feature=feat, source="derived_panel", feature_family=fam,
           raw_or_derived="derived", candidate_status=status, reason=reason, leakage_risk="none")

    # unavailable baseball metrics the original plan might have assumed
    unavailable = [
        ("hitter", "wrc_plus_official", "fangraphs", "outcome",
         "FanGraphs leaders-legacy HTML is Cloudflare 403. Approximate park/league index is tested instead."),
        ("hitter", "war", "fangraphs", "outcome", "FanGraphs WAR not used. Baseball Reference bWAR is the overall-value source."),
        ("pitcher", "war", "fangraphs", "outcome", "FanGraphs pitcher WAR not used. Baseball Reference pitcher bWAR is labeled separately."),
        ("hitter", "arm_strength", "statcast", "defense", "Public historical arm strength is not in the 2015–2025 season tables used here; not invented. Eligible later as Augmented Projection or Insufficient Evidence."),
        ("hitter", "pop_time", "statcast", "catcher", "Pop time is not consistently available for 2015–2025; catcher defense uses Baseball Reference catcher runs plus caught-stealing rate."),
        ("hitter", "exchange_time", "statcast", "catcher", "Exchange time is not consistently available for 2015–2025; not invented."),
        ("hitter", "off_war", "fangraphs", "outcome", "Same Cloudflare block."),
        ("hitter", "ubsbr", "fangraphs", "speed", "Ultimate base running not in Savant/MLB season tables."),
        ("hitter", "wrc_plus_vs_lhp", "fangraphs", "platoon", "No wOBA in MLB splits; OPS vs L/R is the tested platoon pair."),
        ("hitter", "scouting_hit", "internal", "scouting", "Not in local files; not invented. Same five gates if supplied."),
        ("hitter", "scouting_power", "internal", "scouting", "Not invented."),
        ("hitter", "il_days", "injury", "availability", "Public IL history not in this repo; not invented."),
        ("hitter", "milb_woba", "milb", "outcome", "This lab is MLB-only; Prospect_Lab is the translation venue."),
        ("hitter", "level", "milb", "environment", "MiLB level is Context after translation, not tested here."),
        ("pitcher", "siera", "fangraphs", "outcome", "SIERA not returned by Savant custom; FG HTML blocked."),
        ("pitcher", "xfip", "fangraphs", "outcome", "xFIP not returned by Savant custom; FG HTML blocked. FIP is derived."),
        ("pitcher", "pitching_plus", "fangraphs", "stuff", "Not in local files. Frozen Stuff+ is the available stuff metric."),
        ("pitcher", "location_plus", "fangraphs", "command", "Not available. Strike% is the command proxy."),
        ("pitcher", "scouting_fb", "internal", "scouting", "Not invented."),
        ("pitcher", "il_days", "injury", "workload", "Not invented."),
        ("pitcher", "pitch_level_whiff_by_type", "statcast", "whiff_chase",
         "Pitch-type family whiff is tested; not one column per pitch type."),
    ]
    for pt, feat, src, fam, reason in unavailable:
        _n(player_type=pt, feature=feat, source=src, feature_family=fam, raw_or_derived="raw",
           candidate_status="UNAVAILABLE_RELIABLY", reason=reason, leakage_risk="none",
           notes="Would proprietary/FanGraphs data change this? Often yes for FG estimators, scouting, and injury.")

    _n(player_type="hitter", feature="y_woba", source="derived_panel", feature_family="target",
       raw_or_derived="derived", candidate_status="LEAKAGE",
       reason="Next-season target. Never a feature.", leakage_risk="target_leak")
    _n(player_type="pitcher", feature="y_k_bb_pct", source="derived_panel", feature_family="target",
       raw_or_derived="derived", candidate_status="LEAKAGE",
       reason="Next-season value of K-BB% for panel construction and leakage checks. Not a public projection target.", leakage_risk="target_leak")
    _n(player_type="pitcher", feature="y_fip", source="derived_panel", feature_family="target",
       raw_or_derived="derived", candidate_status="LEAKAGE",
       reason="Next-season pitcher target. Never a feature.", leakage_risk="target_leak")
    _n(player_type="hitter", feature="y_br_rv_rate", source="derived_panel", feature_family="target",
       raw_or_derived="derived", candidate_status="LEAKAGE",
       reason="Next-season baserunning target. Never a feature.", leakage_risk="target_leak")
    _n(player_type="hitter", feature="y_def_rv_rate", source="derived_panel", feature_family="target",
       raw_or_derived="derived", candidate_status="LEAKAGE",
       reason="Next-season defensive target. Never a feature.", leakage_risk="target_leak")
    _n(player_type="hitter", feature="y_war_rate", source="derived_panel", feature_family="target",
       raw_or_derived="derived", candidate_status="LEAKAGE",
       reason="Next-season overall-value target. Never a feature.", leakage_risk="target_leak")


def _note_key(n: FieldNote) -> tuple[str, str]:
    return (n.player_type, n.panel_column or n.feature)


def write_universe_audit(
    hitters: pd.DataFrame | None = None,
    pitchers: pd.DataFrame | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    _seed_notes()
    sources = {
        ("hitter", "savant_batter_custom"): _scan_parquet(DATA_RAW / "savant_batter_custom_2015_2025.parquet"),
        ("hitter", "savant_batter_extra"): _scan_parquet(DATA_RAW / "savant_batter_extra_2015_2025.parquet"),
        ("hitter", "mlb_hitting"): _scan_parquet(DATA_RAW / "mlb_hitting_2015_2025.parquet"),
        ("hitter", "mlb_hitting_splits"): _scan_parquet(DATA_RAW / "mlb_hitting_splits_2015_2025.parquet"),
        ("pitcher", "savant_pitcher_custom"): _scan_parquet(DATA_RAW / "savant_pitcher_custom_2015_2025.parquet"),
        ("pitcher", "savant_pitcher_extra"): _scan_parquet(DATA_RAW / "savant_pitcher_extra_2015_2025.parquet"),
        ("pitcher", "mlb_pitching"): _scan_parquet(DATA_RAW / "mlb_pitching_2015_2025.parquet"),
        ("pitcher", "mlb_pitching_splits"): _scan_parquet(DATA_RAW / "mlb_pitching_splits_2015_2025.parquet"),
        ("pitcher", "frozen_arsenal_scores"): _scan_parquet(DATA_EXTERNAL / "frozen_arsenal_scores_2023_2025.parquet"),
        ("pitcher", "pitch_type_scores"): _scan_parquet(DATA_EXTERNAL / "pitch_type_scores.parquet"),
        ("both", "people_canonical"): _scan_parquet(DATA_EXTERNAL / "players_canonical.parquet"),
        ("both", "park_factors"): _scan_parquet(DATA_EXTERNAL / "park_factors.parquet"),
    }
    if hitters is None and (DATA_PROCESSED / "hitter_seasons.parquet").exists():
        hitters = pd.read_parquet(DATA_PROCESSED / "hitter_seasons.parquet")
    if pitchers is None and (DATA_PROCESSED / "pitcher_seasons.parquet").exists():
        pitchers = pd.read_parquet(DATA_PROCESSED / "pitcher_seasons.parquet")

    known = {_note_key(n) for n in NOTES}
    # discover unmapped source columns
    for (pt, src_name), df in sources.items():
        if df is None:
            continue
        pts = ("hitter", "pitcher") if pt == "both" else (pt,)
        for col in df.columns:
            for player_type in pts:
                if (player_type, col) in known:
                    continue
                numeric = pd.api.types.is_numeric_dtype(df[col]) or coerce_numeric(df[col]).notna().mean() > 0.5
                if col.lower() in {"season", "year"}:
                    status, reason, fam = "IDENTIFIER", "Season key.", "identifier"
                elif not numeric:
                    status, reason, fam = "IDENTIFIER", "Non-numeric source column discovered; treated as identifier unless baseball-relevant.", "identifier"
                else:
                    status, reason, fam = "TEST", "Numeric source column was not in the original plan; default TEST so it is not silently dropped. Admission catalog may still omit it if a better representation exists.", "unmapped"
                    # don't auto-TEST everything — too many counting stats. Mark CONTEXT if name looks like counts
                    cl = col.lower()
                    if any(k in cl for k in ("win", "loss", "save", "rank", "name", "id", "team")):
                        status, reason, fam = "IDENTIFIER", "Discovered identifier-like column.", "identifier"
                    elif any(k in cl for k in ("run", "rbi", "hit", "double", "triple", "out", "game")):
                        status, reason, fam = "CONTEXT_ONLY_CANDIDATE", "Discovered counting/context column; a rate representation is preferred.", "unmapped"
                NOTES.append(
                    FieldNote(
                        player_type=player_type,
                        feature=col,
                        source=src_name,
                        feature_family=fam,
                        raw_or_derived="raw",
                        candidate_status=status,
                        reason=reason,
                        leakage_risk="none",
                        notes="Auto-discovered. Not omitted.",
                    )
                )
                known.add((player_type, col))

    rows = []
    for note in NOTES:
        df = None
        panel = hitters if note.player_type == "hitter" else pitchers
        col = note.panel_column or note.feature
        if panel is not None and col in panel.columns:
            cov, first, last, by = _coverage(panel, col)
            src_used = "panel"
        else:
            cov, first, last, by = 0.0, None, None, "{}"
            src_used = note.source
            for (pt, src_name), sdf in sources.items():
                if sdf is None:
                    continue
                if note.feature in sdf.columns and (pt == "both" or pt == note.player_type):
                    cov, first, last, by = _coverage(sdf, note.feature)
                    src_used = src_name
                    break
        rows.append(
            {
                "player_type": note.player_type,
                "feature": note.feature,
                "source": note.source,
                "feature_family": note.feature_family,
                "first_season": first,
                "last_season": last,
                "overall_coverage": round(cov, 4),
                "coverage_by_year": by,
                "raw_or_derived": note.raw_or_derived,
                "candidate_status": note.candidate_status,
                "reason": note.reason,
                "leakage_risk": note.leakage_risk,
                "notes": note.notes,
                "panel_column": note.panel_column or "",
            }
        )
    registry = pd.DataFrame(rows).drop_duplicates(["player_type", "feature", "source"], keep="first")
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    registry.to_csv(ARTIFACTS / "feature_registry.csv", index=False)
    registry.to_parquet(ARTIFACTS / "feature_registry.parquet", index=False)

    tested = (
        {("hitter", s.name) for s in HITTER_FEATURES}
        | {("pitcher", s.name) for s in PITCHER_FEATURES}
        | {("hitter", s.name) for s in BASERUNNING_FEATURES}
        | {("hitter", s.name) for s in DEFENSE_FEATURES}
        | {("hitter", s.name) for s in WAR_HITTER_FEATURES}
        | {("pitcher", s.name) for s in WAR_PITCHER_FEATURES}
    )
    excl_rows = []
    for _, r in registry.iterrows():
        key = (r.player_type, r.panel_column or r.feature)
        key2 = (r.player_type, r.feature)
        if key in tested or key2 in tested:
            continue
        if r.candidate_status in {"IDENTIFIER", "NOT_BASEBALL_RELEVANT", "LEAKAGE"} and r.feature_family in {"identifier", "target"}:
            if r.candidate_status != "LEAKAGE":
                continue
        proprietary = "No"
        rec = r.notes or ""
        if r.candidate_status == "UNAVAILABLE_RELIABLY":
            proprietary = "Possibly — FanGraphs estimators, scouting, injury, or Statcast pitch-level feeds could fill this."
            rec = rec or "Re-test if a complete dated file exists, using the same five gates."
        elif r.candidate_status == "INSUFFICIENT_COVERAGE":
            proprietary = "More seasons or internal tracking could move this to Augmented Projection."
        elif r.candidate_status == "STRUCTURAL_DUPLICATE":
            proprietary = "No — same information as a tested representation."
            rec = rec or "Keep the tested rate/representation; do not add the duplicate."
        elif r.candidate_status == "CONTEXT_ONLY_CANDIDATE":
            proprietary = "Unlikely for a rate-talent model; maybe for an availability/role model."
            rec = rec or "Only test if the target is playing time, role, or sequencing rather than a rate-skill component."
        excl_rows.append(
            {
                "Feature": f"{r.player_type}:{r.feature}",
                "Reason excluded": r.reason,
                "Data source": r.source,
                "Coverage": r.overall_coverage,
                "Would proprietary data change this?": proprietary,
                "Recommended future test": rec or r.reason,
                "candidate_status": r.candidate_status,
                "feature_family": r.feature_family,
            }
        )
    excluded = pd.DataFrame(excl_rows).drop_duplicates("Feature", keep="first")
    excluded.to_csv(ARTIFACTS / "excluded_features.csv", index=False)

    summary = {
        "n_registry_rows": int(len(registry)),
        "n_excluded_rows": int(len(excluded)),
        "status_counts": registry.groupby(["player_type", "candidate_status"]).size().reset_index(name="n").to_dict(orient="records"),
        "tested_catalog": {"hitter": len(HITTER_FEATURES), "pitcher": len(PITCHER_FEATURES)},
    }
    (ARTIFACTS / "universe_audit_summary.json").write_text(json.dumps(summary, indent=2))
    return registry, excluded


if __name__ == "__main__":
    write_universe_audit()
    print("feature_registry.csv and excluded_features.csv written")
