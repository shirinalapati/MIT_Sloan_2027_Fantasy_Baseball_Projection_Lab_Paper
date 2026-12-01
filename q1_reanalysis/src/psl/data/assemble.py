"""Assemble leakage-safe player-season panels and t→t+1 targets from Savant + MLB API."""

from __future__ import annotations

import json
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from psl.config import (
    COVID_YEAR,
    DATA_EXTERNAL,
    DATA_PROCESSED,
    DATA_RAW,
    HITTER_PA_PRIMARY,
    PITCHER_IP_RP,
    PITCHER_IP_SP,
    PLATOON_MIN_BF,
    PLATOON_MIN_PA,
    SEASON_END,
    SEASON_START,
    STARTER_GS_SHARE,
)
from psl.catalog import HITTER_HISTORY_COLS, PITCHER_HISTORY_COLS
from psl.data.columns import coerce_numeric, normalize_percent, parse_height_inches, parse_mlb_ip
from psl.data.history import add_history_features
from psl.data.ids import load_players_canonical
from psl.data.pitch_aggregates import aggregate_pitch_types

PCT_COLS = (
    "k_pct", "bb_pct", "k_bb_pct", "barrel_pct", "hard_hit_pct", "sweet_spot_pct",
    "o_swing_pct", "z_swing_pct", "o_contact_pct", "z_contact_pct", "swstr_pct",
    "swing_pct", "zone_pct", "gb_pct", "fb_pct", "ld_pct", "pull_pct", "cent_pct",
    "oppo_pct", "whiff_rate", "csw_rate", "csw_pct", "hr_pct", "lob_pct",
    "contact_pct", "meatball_swing_pct", "edge_pct", "fb_usage", "brk_usage",
    "off_usage", "barrel_against", "hard_hit_against", "strike_pct",
    "whiff_fb", "whiff_brk", "sb_pct",
)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _load(name: str) -> pd.DataFrame:
    p = DATA_RAW / name
    if not p.exists():
        raise FileNotFoundError(p)
    return pd.read_parquet(p)


def _try_load(name: str) -> pd.DataFrame | None:
    p = DATA_RAW / name
    if not p.exists():
        return None
    return pd.read_parquet(p)


def _dedupe_player_season(df: pd.DataFrame, weight: str) -> pd.DataFrame:
    out = df.copy()
    out["_w"] = coerce_numeric(out.get(weight, 0)).fillna(0)
    out["_nteams"] = coerce_numeric(out.get("num_teams", 0)).fillna(0)
    out = out.sort_values(["mlbam_id", "season", "_nteams", "_w"], ascending=[True, True, False, False])
    out = out.drop_duplicates(["mlbam_id", "season"], keep="first")
    return out.drop(columns=["_w", "_nteams"], errors="ignore")


def _attach_people(df: pd.DataFrame) -> pd.DataFrame:
    people = load_players_canonical()
    return df.merge(people, on="mlbam_id", how="left", suffixes=("", "_ppl"))


def _attach_park(df: pd.DataFrame) -> pd.DataFrame:
    park = pd.read_parquet(DATA_EXTERNAL / "park_factors.parquet")
    mlb = park[park["sport_id"] == 1][["season", "team_id", "park_factor"]].copy()
    mlb["season"] = mlb["season"].astype(int)
    mlb["team_id"] = pd.to_numeric(mlb["team_id"], errors="coerce")
    out = df.copy()
    out["team_id"] = pd.to_numeric(out.get("team_id"), errors="coerce")
    out = out.merge(mlb, on=["season", "team_id"], how="left")
    out["park_factor"] = out["park_factor"].fillna(1.0)
    return out


def _rates_to_unit(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    for c in PCT_COLS:
        if c in out.columns:
            out[c] = normalize_percent(out[c])
    return out


def _rename_savant_hitters(df: pd.DataFrame) -> pd.DataFrame:
    mapping = {
        "player_id": "mlbam_id",
        "year": "season",
        "player_age": "age",
        "k_percent": "k_pct",
        "bb_percent": "bb_pct",
        "batting_avg": "avg",
        "slg_percent": "slg",
        "on_base_percent": "obp",
        "isolated_power": "iso",
        "exit_velocity_avg": "ev",
        "launch_angle_avg": "la",
        "sweet_spot_percent": "sweet_spot_pct",
        "barrel_batted_rate": "barrel_pct",
        "hard_hit_percent": "hard_hit_pct",
        "oz_swing_percent": "o_swing_pct",
        "z_swing_percent": "z_swing_pct",
        "oz_contact_percent": "o_contact_pct",
        "iz_contact_percent": "z_contact_pct",
        "whiff_percent": "swstr_pct",
        "swing_percent": "swing_pct",
        "zone_percent": "zone_pct",
        "groundballs_percent": "gb_pct",
        "flyballs_percent": "fb_pct",
        "linedrives_percent": "ld_pct",
        "pull_percent": "pull_pct",
        "straightaway_percent": "cent_pct",
        "opposite_percent": "oppo_pct",
        "max_hit_speed": "max_ev",
        "sprint_speed": "sprint_speed",
        "avg_best_speed": "avg_best_speed",
        "last_name, first_name": "name",
    }
    out = df.rename(columns={k: v for k, v in mapping.items() if k in df.columns})
    out = out.loc[:, ~out.columns.duplicated()]
    if "season" not in out.columns and "year" in out.columns:
        out["season"] = out["year"]
    skip = {
        "name", "position_group", "player_type", "bat_side", "full_name",
        "primary_position", "position", "mlb_debut_date", "birth_date",
        "pitch_hand", "height", "team_name",
    }
    for c in list(out.columns):
        if c in skip:
            continue
        out[c] = coerce_numeric(out[c]) if c != "name" else out[c]
    out["mlbam_id"] = pd.to_numeric(out["mlbam_id"], errors="coerce")
    out["season"] = pd.to_numeric(out["season"], errors="coerce").astype("Int64")
    return out


def _rename_savant_pitchers(df: pd.DataFrame) -> pd.DataFrame:
    mapping = {
        "player_id": "mlbam_id",
        "year": "season",
        "player_age": "age",
        "pa": "bf",
        "p_formatted_ip": "ip",
        "p_game": "g",
        "p_era": "era",
        "p_fip": "fip",
        "p_xfip": "xfip",
        "p_siera": "siera",
        "p_whip": "whip",
        "k_percent": "k_pct",
        "bb_percent": "bb_pct",
        "k_minus_bb_percent": "k_bb_pct",
        "home_run": "hr",
        "oz_swing_percent": "o_swing_pct",
        "z_swing_percent": "z_swing_pct",
        "iz_contact_percent": "z_contact_pct",
        "whiff_percent": "whiff_rate",
        "csw_percent": "csw_rate",
        "zone_percent": "zone_pct",
        "groundballs_percent": "gb_pct",
        "flyballs_percent": "fb_pct",
        "fastball_avg_speed": "fbv",
        "fastball_avg_spin": "avg_spin",
        "last_name, first_name": "name",
        "xwoba": "xwoba_against",
        "exit_velocity_avg": "ev_against",
        "barrel_batted_rate": "barrel_against",
        "hard_hit_percent": "hard_hit_against",
        "n_fastball_formatted": "fb_usage",
        "breaking_avg_speed": "breaking_velo",
        "offspeed_avg_speed": "offspeed_velo",
    }
    out = df.rename(columns={k: v for k, v in mapping.items() if k in df.columns})
    out = out.loc[:, ~out.columns.duplicated()]
    skip = {"name", "player_type", "pitch_hand", "full_name", "role", "mlb_debut_date", "birth_date", "height", "team_name"}
    for c in list(out.columns):
        if c in skip:
            continue
        try:
            out[c] = coerce_numeric(out[c])
        except Exception:
            pass
    out["mlbam_id"] = pd.to_numeric(out["mlbam_id"], errors="coerce")
    out["season"] = pd.to_numeric(out.get("season"), errors="coerce").astype("Int64")
    if "k_bb_pct" not in out.columns or out["k_bb_pct"].isna().all():
        out["k_bb_pct"] = coerce_numeric(out.get("k_pct")) - coerce_numeric(out.get("bb_pct"))
    out["avg_velo"] = out.get("fbv")
    out["swstr_pct"] = out.get("whiff_rate")
    return out


def _approx_wrc_plus(df: pd.DataFrame) -> pd.Series:
    woba = coerce_numeric(df["woba"])
    lg = coerce_numeric(df["lg_woba"])
    park = coerce_numeric(df["park_factor"]).replace(0, np.nan).fillna(1.0)
    scale = 1.2
    lg_r_pa = 0.117
    wrc_pa = (woba - lg) / scale + lg_r_pa
    return 100.0 * (wrc_pa / lg_r_pa) / park


def _merge_on_id_season(base: pd.DataFrame, extra: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    extra = extra.copy()
    extra = extra.loc[:, ~extra.columns.duplicated()]
    keep = ["mlbam_id", "season", *[c for c in cols if c in extra.columns]]
    extra = extra[keep].drop_duplicates(["mlbam_id", "season"], keep="first")
    extra["mlbam_id"] = pd.to_numeric(extra["mlbam_id"], errors="coerce")
    extra["season"] = pd.to_numeric(extra["season"], errors="coerce")
    extra = extra.dropna(subset=["mlbam_id", "season"])
    extra["mlbam_id"] = extra["mlbam_id"].astype(int)
    extra["season"] = extra["season"].astype(int)
    return base.merge(extra, on=["mlbam_id", "season"], how="left", suffixes=("", "_xtr"))


def _attach_hitter_extras(fg: pd.DataFrame) -> pd.DataFrame:
    extra = _try_load("savant_batter_extra_2015_2025.parquet")
    if extra is None:
        return fg
    extra = extra.rename(
        columns={
            "player_id": "mlbam_id",
            "meatball_swing_percent": "meatball_swing_pct",
            "edge_percent": "edge_pct",
        }
    )
    if "season" not in extra.columns and "year" in extra.columns:
        extra["season"] = extra["year"]
    return _merge_on_id_season(fg, extra, ["xwobacon", "xiso", "hp_to_1b", "meatball_swing_pct", "edge_pct"])


def _attach_pitcher_extras(fg: pd.DataFrame) -> pd.DataFrame:
    extra = _try_load("savant_pitcher_extra_2015_2025.parquet")
    if extra is None:
        return fg
    extra = extra.rename(
        columns={
            "player_id": "mlbam_id",
            "n_breaking_formatted": "brk_usage",
            "n_offspeed_formatted": "off_usage",
            "ff_avg_speed": "ff_velo",
        }
    )
    if "season" not in extra.columns and "year" in extra.columns:
        extra["season"] = extra["year"]
    return _merge_on_id_season(fg, extra, ["brk_usage", "off_usage", "ff_velo", "arm_angle"])


def _attach_hitter_splits(fg: pd.DataFrame) -> pd.DataFrame:
    sp = _try_load("mlb_hitting_splits_2015_2025.parquet")
    if sp is None or sp.empty:
        return fg
    out = _merge_on_id_season(
        fg,
        sp,
        [c for c in sp.columns if c.endswith("_vs_lhp") or c.endswith("_vs_rhp")],
    )
    for side in ("lhp", "rhp"):
        ops_c = f"ops_vs_{side}"
        pa_c = f"pa_vs_{side}"
        if ops_c in out.columns:
            out[ops_c] = coerce_numeric(out[ops_c])
        if pa_c in out.columns:
            out[pa_c] = coerce_numeric(out[pa_c])
            if ops_c in out.columns:
                out[ops_c] = out[ops_c].where(out[pa_c] >= PLATOON_MIN_PA)
    if "ops_vs_lhp" in out.columns and "ops_vs_rhp" in out.columns:
        out["platoon_ops_diff"] = coerce_numeric(out["ops_vs_lhp"]) - coerce_numeric(out["ops_vs_rhp"])
    return out


def _attach_pitcher_splits(fg: pd.DataFrame) -> pd.DataFrame:
    sp = _try_load("mlb_pitching_splits_2015_2025.parquet")
    if sp is None or sp.empty:
        return fg
    cols = [c for c in sp.columns if c.endswith("_vs_lhb") or c.endswith("_vs_rhb")]
    out = _merge_on_id_season(fg, sp, cols)
    for side in ("lhb", "rhb"):
        bf = coerce_numeric(out.get(f"bf_vs_{side}"))
        so = coerce_numeric(out.get(f"so_vs_{side}"))
        bb = coerce_numeric(out.get(f"bb_vs_{side}"))
        k_bb = (so / bf.replace(0, np.nan)) - (bb / bf.replace(0, np.nan))
        out[f"k_bb_vs_{side}"] = k_bb.where(bf >= PLATOON_MIN_BF)
    if "k_bb_vs_lhb" in out.columns and "k_bb_vs_rhb" in out.columns:
        out["platoon_kbb_diff"] = coerce_numeric(out["k_bb_vs_lhb"]) - coerce_numeric(out["k_bb_vs_rhb"])
    return out


def _attach_people_derived(fg: pd.DataFrame) -> pd.DataFrame:
    out = fg.copy()
    if "height" in out.columns:
        out["height_in"] = parse_height_inches(out["height"])
    if "mlb_debut_date" in out.columns:
        debut = pd.to_datetime(out["mlb_debut_date"], errors="coerce")
        out["seasons_since_debut"] = (out["season"] - debut.dt.year).clip(lower=0)
    return out


def _attach_pitch_aggregates(fg: pd.DataFrame) -> pd.DataFrame:
    pt = aggregate_pitch_types()
    if pt is None or pt.empty:
        return fg
    keep = [
        c
        for c in pt.columns
        if c in {
            "mlbam_id", "season", "starter_role", "arsenal_depth", "extension",
            "stuff_fb", "stuff_brk", "stuff_off", "whiff_fb", "whiff_brk",
            "primary_fb_velo", "fb_usage_pt", "brk_usage_pt", "off_usage_pt",
        }
    ]
    role_match = pt[keep].drop_duplicates(["mlbam_id", "season", "starter_role"], keep="last")
    out = fg.merge(role_match, on=["mlbam_id", "season", "starter_role"], how="left", suffixes=("", "_pt"))
    leftover = pt.drop(columns=["starter_role"], errors="ignore").drop_duplicates(["mlbam_id", "season"], keep="last")
    leftover = leftover[[c for c in leftover.columns if c in keep or c in {"mlbam_id", "season"}]]
    leftover = leftover.rename(columns={c: f"{c}_any" for c in leftover.columns if c not in {"mlbam_id", "season"}})
    out = out.merge(leftover, on=["mlbam_id", "season"], how="left")
    for c in ["arsenal_depth", "extension", "stuff_fb", "stuff_brk", "stuff_off", "whiff_fb", "whiff_brk", "primary_fb_velo"]:
        anyc = f"{c}_any"
        if c not in out.columns:
            out[c] = np.nan
        if anyc in out.columns:
            out[c] = out[c].where(out[c].notna(), out[anyc])
            out = out.drop(columns=[anyc], errors="ignore")
    if "fb_usage" in out.columns and "fb_usage_pt" in out.columns:
        out["fb_usage"] = out["fb_usage"].where(out["fb_usage"].notna(), out["fb_usage_pt"])
    if "brk_usage" in out.columns and "brk_usage_pt" in out.columns:
        out["brk_usage"] = out["brk_usage"].where(out["brk_usage"].notna(), out["brk_usage_pt"])
    if "off_usage" in out.columns and "off_usage_pt" in out.columns:
        out["off_usage"] = out["off_usage"].where(out["off_usage"].notna(), out["off_usage_pt"])
    return out.drop(columns=[c for c in out.columns if c.endswith("_pt") or c.endswith("_any")], errors="ignore")


def assemble_hitters() -> pd.DataFrame:
    sav = _rename_savant_hitters(_load("savant_batter_custom_2015_2025.parquet"))
    sav = sav.dropna(subset=["mlbam_id", "season"])
    sav["mlbam_id"] = sav["mlbam_id"].astype(int)
    sav["season"] = sav["season"].astype(int)
    sav = sav.drop_duplicates(["mlbam_id", "season"], keep="first")

    mlb = _load("mlb_hitting_2015_2025.parquet")
    mlb["mlbam_id"] = pd.to_numeric(mlb["mlbam_id"], errors="coerce")
    mlb["season"] = pd.to_numeric(mlb["season"], errors="coerce")
    mlb = mlb.dropna(subset=["mlbam_id", "season"])
    mlb["mlbam_id"] = mlb["mlbam_id"].astype(int)
    mlb["season"] = mlb["season"].astype(int)
    keep = [
        c
        for c in [
            "mlbam_id", "season", "team_id", "team_name", "position", "num_teams",
            "gamesPlayed", "plateAppearances", "atBats", "avg", "obp", "slg", "ops",
            "babip", "stolenBases", "caughtStealing", "stolenBasePercentage",
            "hitByPitch", "intentionalWalks", "groundIntoDoublePlay", "homeRuns",
        ]
        if c in mlb.columns
    ]
    mlb = _dedupe_player_season(mlb[keep], "plateAppearances" if "plateAppearances" in mlb.columns else "mlbam_id")
    mlb = mlb.rename(
        columns={
            "gamesPlayed": "g",
            "plateAppearances": "mlb_pa",
            "atBats": "ab",
            "stolenBases": "sb",
            "caughtStealing": "cs",
            "stolenBasePercentage": "sb_pct",
            "homeRuns": "hr_mlb",
        }
    )
    fg = sav.merge(mlb, on=["mlbam_id", "season"], how="left", suffixes=("", "_mlb"))
    if "pa" not in fg.columns or fg["pa"].isna().all():
        fg["pa"] = fg.get("mlb_pa")
    fg["pa"] = coerce_numeric(fg["pa"]).fillna(coerce_numeric(fg.get("mlb_pa")))
    fg["ops"] = coerce_numeric(fg.get("ops"))
    fg["sb"] = coerce_numeric(fg.get("sb"))
    fg["cs"] = coerce_numeric(fg.get("cs"))
    fg["sb_pct"] = coerce_numeric(fg.get("sb_pct"))
    fg["sb_rate"] = fg["sb"] / fg["pa"].replace(0, np.nan)

    fg = _attach_hitter_extras(fg)
    fg = _attach_hitter_splits(fg)
    fg = _attach_people(fg)
    fg = _attach_people_derived(fg)
    fg = _attach_park(fg)
    fg = _rates_to_unit(fg)
    if "z_contact_pct" in fg.columns:
        fg["contact_pct"] = fg["z_contact_pct"]

    bats = fg.get("bat_side", pd.Series(index=fg.index, dtype=object)).astype(str).str.upper()
    fg["bats_left"] = (bats == "L").astype(int)
    fg["bats_switch"] = (bats == "S").astype(int)
    fg["covid_season"] = (fg["season"] == COVID_YEAR).astype(int)

    def _lg(d):
        w = d["pa"].clip(lower=1)
        return np.average(d["woba"].fillna(d["woba"].mean()), weights=w)

    lg = fg.groupby("season").apply(_lg, include_groups=False)
    fg["lg_woba"] = fg["season"].map(lg)
    fg["wrc_plus"] = _approx_wrc_plus(fg)

    pos = fg.get("primary_position", fg.get("position", pd.Series(index=fg.index, dtype=object))).astype(str)
    fg["position_group"] = np.select(
        [
            pos.str.upper().eq("C"),
            pos.str.upper().isin(["1B", "2B", "3B", "SS", "IF"]),
            pos.str.upper().isin(["LF", "CF", "RF", "OF"]),
            pos.str.upper().eq("DH"),
        ],
        ["C", "IF", "OF", "DH"],
        default="Other",
    )
    fg["is_catcher"] = (fg["position_group"] == "C").astype(int)
    fg = add_history_features(fg, list(HITTER_HISTORY_COLS), weight_col="pa")
    fg["woba_x_age"] = coerce_numeric(fg.get("woba")) * (coerce_numeric(fg.get("age")) - 27.0)
    fg["player_type"] = "hitter"
    return fg


def assemble_pitchers() -> pd.DataFrame:
    sav = _rename_savant_pitchers(_load("savant_pitcher_custom_2015_2025.parquet"))
    sav = sav.dropna(subset=["mlbam_id", "season"])
    sav["mlbam_id"] = sav["mlbam_id"].astype(int)
    sav["season"] = sav["season"].astype(int)
    sav = sav.drop_duplicates(["mlbam_id", "season"], keep="first")

    mlb = _load("mlb_pitching_2015_2025.parquet")
    mlb["mlbam_id"] = pd.to_numeric(mlb["mlbam_id"], errors="coerce")
    mlb["season"] = pd.to_numeric(mlb["season"], errors="coerce")
    mlb = mlb.dropna(subset=["mlbam_id", "season"])
    mlb["mlbam_id"] = mlb["mlbam_id"].astype(int)
    mlb["season"] = mlb["season"].astype(int)
    keep = [
        c
        for c in [
            "mlbam_id", "season", "team_id", "team_name", "num_teams", "gamesPitched",
            "gamesStarted", "inningsPitched", "battersFaced", "era", "homeRuns",
            "strikeOuts", "baseOnBalls", "hits", "earnedRuns", "whip",
            "strikePercentage", "inheritedRunners", "inheritedRunnersScored",
            "hitByPitch", "strikeoutsPer9Inn", "walksPer9Inn", "homeRunsPer9",
        ]
        if c in mlb.columns
    ]
    mlb = _dedupe_player_season(mlb[keep], "inningsPitched" if "inningsPitched" in mlb.columns else "mlbam_id")
    mlb = mlb.rename(
        columns={
            "gamesPitched": "g_mlb",
            "gamesStarted": "gs",
            "inningsPitched": "ip_mlb",
            "battersFaced": "bf_mlb",
            "whip": "whip_mlb",
            "strikePercentage": "strike_pct",
        }
    )
    fg = sav.merge(mlb, on=["mlbam_id", "season"], how="left", suffixes=("", "_mlb"))
    fg["ip"] = coerce_numeric(fg.get("ip"))
    if "ip_mlb" in fg.columns:
        fg["ip"] = fg["ip"].fillna(parse_mlb_ip(fg["ip_mlb"]))
    fg["g"] = coerce_numeric(fg.get("g")).fillna(coerce_numeric(fg.get("g_mlb")))
    fg["bf"] = coerce_numeric(fg.get("bf")).fillna(coerce_numeric(fg.get("bf_mlb")))
    fg["gs"] = coerce_numeric(fg.get("gs")).fillna(0)
    hits = coerce_numeric(fg.get("hits"))
    bb = coerce_numeric(fg.get("baseOnBalls"))
    ip = coerce_numeric(fg["ip"]).replace(0, np.nan)
    whip_calc = (hits + bb) / ip
    fg["whip"] = coerce_numeric(fg.get("whip")).where(coerce_numeric(fg.get("whip")).notna(), whip_calc)
    if "whip_mlb" in fg.columns:
        fg["whip"] = fg["whip"].where(fg["whip"].notna(), coerce_numeric(fg["whip_mlb"]))
    fg["strike_pct"] = coerce_numeric(fg.get("strike_pct"))
    # FIP from MLB counting stats (13*HR + 3*(BB+HBP) − 2*K) / IP + season constant
    hr = coerce_numeric(fg.get("homeRuns")).fillna(coerce_numeric(fg.get("hr")))
    bb = coerce_numeric(fg.get("baseOnBalls"))
    hbp = coerce_numeric(fg.get("hitByPitch")).fillna(0.0)
    k = coerce_numeric(fg.get("strikeOuts"))
    ip = coerce_numeric(fg["ip"]).replace(0, np.nan)
    fip_raw = (13 * hr + 3 * (bb + hbp) - 2 * k) / ip
    era = coerce_numeric(fg.get("era"))
    const = {}
    tmp = pd.DataFrame({"season": fg["season"], "era": era, "fip_raw": fip_raw})
    for season, g in tmp.groupby("season"):
        if g["fip_raw"].notna().sum() >= 20 and g["era"].notna().sum() >= 20:
            const[int(season)] = float(g["era"].mean() - g["fip_raw"].mean())
        else:
            const[int(season)] = 3.2
    computed = fip_raw + fg["season"].map(const)
    fg["fip"] = coerce_numeric(fg.get("fip")).where(coerce_numeric(fg.get("fip")).notna(), computed)
    g = fg["g"].replace(0, np.nan)
    fg["gs_share"] = fg["gs"] / g
    fg["starter_role"] = (fg["gs_share"].fillna(0) >= STARTER_GS_SHARE).astype(int)

    fg = _attach_pitcher_extras(fg)
    fg = _attach_pitcher_splits(fg)
    fg = _attach_people(fg)
    fg = _attach_people_derived(fg)
    fg = _attach_park(fg)
    fg = _rates_to_unit(fg)

    throws = fg.get("pitch_hand", pd.Series(index=fg.index, dtype=object)).astype(str).str.upper()
    fg["throws_left"] = throws.str.startswith("L").astype(int)
    fg["covid_season"] = (fg["season"] == COVID_YEAR).astype(int)

    expanding = DATA_EXTERNAL / "stuff_plus_expanding.parquet"
    frozen = DATA_EXTERNAL / "frozen_arsenal_scores_2023_2025.parquet"
    stuff_path = expanding if expanding.exists() else frozen
    if stuff_path.exists():
        stuff = pd.read_parquet(stuff_path).rename(columns={"pitcher": "mlbam_id", "arsenal_stuff": "stuff_plus"})
        keep_st = [
            c
            for c in [
                "mlbam_id", "season", "role", "total_pitches", "avg_velo", "avg_spin",
                "avg_ivb", "avg_hb", "avg_xwoba", "stuff_plus", "csw_rate", "whiff_rate",
            ]
            if c in stuff.columns
        ]
        stuff = stuff[keep_st].copy()
        stuff["starter_role"] = (stuff.get("role", "").astype(str).str.upper() == "SP").astype(int)
        if "total_pitches" in stuff.columns:
            stuff = stuff.sort_values("total_pitches")
        role_match = stuff.drop(columns=["role"], errors="ignore").drop_duplicates(["mlbam_id", "season", "starter_role"], keep="last")
        fg = fg.merge(role_match, on=["mlbam_id", "season", "starter_role"], how="left", suffixes=("", "_st"))
        leftover = stuff.drop(columns=["starter_role", "role"], errors="ignore").drop_duplicates(["mlbam_id", "season"], keep="last")
        fg = fg.merge(leftover, on=["mlbam_id", "season"], how="left", suffixes=("", "_any"))
        for c in ["avg_velo", "avg_spin", "avg_ivb", "avg_hb", "stuff_plus", "csw_rate", "whiff_rate", "total_pitches"]:
            anyc = f"{c}_any"
            stc = f"{c}_st"
            if c not in fg.columns:
                fg[c] = np.nan
            for alt in (stc, anyc):
                if alt in fg.columns:
                    fg[c] = fg[c].where(fg[c].notna(), fg[alt])
                    fg = fg.drop(columns=[alt], errors="ignore")
        if "fbv" in fg.columns:
            fg["avg_velo"] = fg["avg_velo"].where(fg["avg_velo"].notna(), fg["fbv"])

    fg = _attach_pitch_aggregates(fg)

    lg = fg.groupby("season").apply(
        lambda d: np.average(d["k_bb_pct"].fillna(d["k_bb_pct"].mean()), weights=d["ip"].clip(lower=1)),
        include_groups=False,
    )
    fg["lg_k_bb"] = fg["season"].map(lg)
    lg_fip = fg.groupby("season").apply(
        lambda d: np.average(d["fip"].fillna(d["fip"].mean()), weights=d["ip"].clip(lower=1)),
        include_groups=False,
    )
    fg["lg_fip"] = fg["season"].map(lg_fip)
    park = coerce_numeric(fg.get("park_factor")).replace(0, np.nan).fillna(1.0)
    lgf = coerce_numeric(fg["lg_fip"]).replace(0, np.nan)
    fg["fip_minus"] = 100.0 * coerce_numeric(fg["fip"]) / (lgf * park)
    if "hr" in fg.columns and "bf" in fg.columns:
        fg["hr_pct"] = coerce_numeric(fg["hr"]) / coerce_numeric(fg["bf"]).replace(0, np.nan)
    fg["contact_pct"] = fg.get("z_contact_pct")
    fg["swstr_pct"] = fg.get("whiff_rate")
    fg = add_history_features(fg, list(PITCHER_HISTORY_COLS), weight_col="ip")
    if "avg_velo_w2" in fg.columns:
        fg["velo_w2"] = fg["avg_velo_w2"]
    fg["k_bb_x_age"] = coerce_numeric(fg.get("k_bb_pct")) * (coerce_numeric(fg.get("age")) - 27.0)
    fg["k_bb_x_role"] = coerce_numeric(fg.get("k_bb_pct")) * coerce_numeric(fg.get("starter_role"))
    fg["player_type"] = "pitcher"
    return fg


def add_next_season_targets(df: pd.DataFrame, target_map: dict[str, str], id_col: str = "mlbam_id") -> pd.DataFrame:
    out = df.copy()
    out = out.sort_values([id_col, "season"])
    nxt = out[[id_col, "season", *target_map.keys()]].copy()
    nxt["season"] = nxt["season"] - 1
    nxt = nxt.rename(columns=target_map)
    merged = out.merge(nxt, on=[id_col, "season"], how="left")
    merged["target_season"] = merged["season"] + 1
    return merged


def filter_hitter_sample(df: pd.DataFrame, min_pa: int = HITTER_PA_PRIMARY) -> pd.DataFrame:
    out = df[(df["season"].between(SEASON_START, SEASON_END - 1)) & (df["pa"] >= min_pa)].copy()
    if "y_pa" in out.columns:
        out = out[out["y_pa"] >= min_pa]
    out = out[out["y_woba"].notna()]
    return out


def _ip_threshold(season: pd.Series | int, starter: pd.Series | int, sp_ip: float, rp_ip: float) -> pd.Series:
    season = pd.Series(season)
    starter = pd.Series(starter)
    sp = np.where(season == COVID_YEAR, min(sp_ip, 25.0), sp_ip)
    rp = np.where(season == COVID_YEAR, min(rp_ip, 10.0), rp_ip)
    return np.where(starter == 1, sp, rp)


def filter_pitcher_sample(df: pd.DataFrame, sp_ip: float = PITCHER_IP_SP, rp_ip: float = PITCHER_IP_RP) -> pd.DataFrame:
    out = df[df["season"].between(SEASON_START, SEASON_END - 1)].copy()
    thr = _ip_threshold(out["season"], out["starter_role"], sp_ip, rp_ip)
    out = out[out["ip"] >= thr]
    if "y_ip" in out.columns:
        role_next = out["y_starter_role"] if "y_starter_role" in out.columns else out["starter_role"]
        thr_next = _ip_threshold(out["season"] + 1, role_next, sp_ip, rp_ip)
        out = out[out["y_ip"] >= thr_next]
    out = out[out["y_k_bb_pct"].notna()]
    return out


def coverage_audit(hitters: pd.DataFrame, pitchers: pd.DataFrame, h_sample: pd.DataFrame, p_sample: pd.DataFrame) -> dict:
    def cov(df: pd.DataFrame, cols: list[str]) -> dict:
        out = {}
        for c in cols:
            if c not in df.columns:
                out[c] = {"present": False, "coverage": 0.0}
                continue
            by_year = df.groupby("season")[c].apply(lambda s: float(s.notna().mean())).to_dict()
            out[c] = {
                "present": True,
                "coverage": float(df[c].notna().mean()),
                "coverage_by_season": {int(k): v for k, v in by_year.items()},
            }
        return out

    return {
        "built_at": _now(),
        "hitter_labeled_n": int(len(hitters)),
        "pitcher_labeled_n": int(len(pitchers)),
        "hitter_sample_n": int(len(h_sample)),
        "pitcher_sample_n": int(len(p_sample)),
        "hitter_seasons": sorted(int(x) for x in hitters["season"].dropna().unique()),
        "pitcher_seasons": sorted(int(x) for x in pitchers["season"].dropna().unique()),
        "hitter_id_match_rate": float(hitters["mlbam_id"].notna().mean()),
        "pitcher_id_match_rate": float(pitchers["mlbam_id"].notna().mean()),
        "duplicate_hitter_seasons": int(hitters.duplicated(["mlbam_id", "season"]).sum()),
        "duplicate_pitcher_seasons": int(pitchers.duplicated(["mlbam_id", "season"]).sum()),
        "hitter_coverage": cov(hitters, [
            "woba", "woba_w2", "wrc_plus", "xwoba", "xwobacon", "barrel_pct", "ev",
            "o_swing_pct", "sprint_speed", "hp_to_1b", "park_factor", "mlbam_id",
            "age", "bb_pct", "k_pct", "hard_hit_pct", "ops_vs_lhp", "sb_rate",
        ]),
        "pitcher_coverage": cov(pitchers, [
            "k_bb_pct", "k_bb_pct_w2", "fip", "fip_w2", "fip_minus", "era", "whip", "avg_velo", "ff_velo",
            "avg_spin", "stuff_plus", "stuff_fb", "whiff_rate", "extension", "arm_angle",
            "fb_usage", "park_factor", "mlbam_id", "starter_role", "csw_rate",
            "xwoba_against", "k_bb_vs_lhb", "strike_pct",
        ]),
        "hitter_sample_pa_min": float(h_sample["pa"].min()) if len(h_sample) else None,
        "pitcher_sample_ip_min": float(p_sample["ip"].min()) if len(p_sample) else None,
        "notes": {
            "sources": "Baseball Savant custom leaderboards + MLB Stats API + Prospect_Lab park/people + frozen Stuff+",
            "fangraphs": "FanGraphs leaders-legacy HTML is Cloudflare-blocked (403); not fabricated.",
            "wrc_plus": "Park/league-adjusted wOBA index, not official FanGraphs wRC+.",
            "hitter_primary_filter": "PA>=150 in t and t+1",
            "pitcher_primary_filter": "SP IP>=80 or RP IP>=30 in t and t+1; 2020 short-season: SP>=25 / RP>=10",
            "stuff_plus_source": "stuff_plus_expanding" if (DATA_EXTERNAL / "stuff_plus_expanding.parquet").exists() else "frozen_arsenal_scores_2023_2025",
        },
    }


def build_panels() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    DATA_PROCESSED.mkdir(parents=True, exist_ok=True)
    hitters = assemble_hitters()
    pitchers = assemble_pitchers()
    hitter_targets = {"woba": "y_woba", "wrc_plus": "y_wrc_plus", "k_pct": "y_k_pct", "bb_pct": "y_bb_pct", "iso": "y_iso", "pa": "y_pa"}
    pitcher_targets = {
        "k_bb_pct": "y_k_bb_pct",
        "fip": "y_fip",
        "fip_minus": "y_fip_minus",
        "era": "y_era",
        "xfip": "y_xfip",
        "ip": "y_ip",
        "starter_role": "y_starter_role",
        "k_pct": "y_k_pct",
        "bb_pct": "y_bb_pct",
        "whip": "y_whip",
    }
    hitters_t = add_next_season_targets(hitters, hitter_targets)
    pitchers_t = add_next_season_targets(pitchers, pitcher_targets)
    h_sample = filter_hitter_sample(hitters_t)
    p_sample = filter_pitcher_sample(pitchers_t)
    hitters.to_parquet(DATA_PROCESSED / "hitter_seasons.parquet", index=False)
    pitchers.to_parquet(DATA_PROCESSED / "pitcher_seasons.parquet", index=False)
    hitters_t.to_parquet(DATA_PROCESSED / "hitter_labeled.parquet", index=False)
    pitchers_t.to_parquet(DATA_PROCESSED / "pitcher_labeled.parquet", index=False)
    h_sample.to_parquet(DATA_PROCESSED / "hitter_sample_pa150.parquet", index=False)
    p_sample.to_parquet(DATA_PROCESSED / "pitcher_sample_role_ip.parquet", index=False)
    audit = coverage_audit(hitters_t, pitchers_t, h_sample, p_sample)
    (DATA_PROCESSED / "panel_audit.json").write_text(json.dumps(audit, indent=2, default=str))
    from psl.data.registry import write_universe_audit

    write_universe_audit(hitters, pitchers)
    print(json.dumps({k: audit[k] for k in ["hitter_labeled_n", "pitcher_labeled_n", "hitter_sample_n", "pitcher_sample_n"]}, indent=2))
    return hitters_t, pitchers_t, h_sample, p_sample


if __name__ == "__main__":
    build_panels()
