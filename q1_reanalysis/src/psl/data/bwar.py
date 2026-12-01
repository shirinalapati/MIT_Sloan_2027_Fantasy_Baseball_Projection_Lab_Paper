"""Baseball Reference WAR daily files (bWAR) and component run values.

Source: https://www.baseball-reference.com/data/war_daily_bat.txt
        https://www.baseball-reference.com/data/war_daily_pitch.txt

This is explicitly Baseball Reference WAR (bWAR), not FanGraphs fWAR.
"""

from __future__ import annotations

import io

import pandas as pd
import requests

from psl.config import DATA_RAW, SEASON_END, SEASON_START
from psl.data.pull import UA, _cached, _save

BAT_URL = "https://www.baseball-reference.com/data/war_daily_bat.txt"
PITCH_URL = "https://www.baseball-reference.com/data/war_daily_pitch.txt"


def fetch_bwar_bat(force: bool = False) -> pd.DataFrame:
    dest = DATA_RAW / "bwar_bat_daily.parquet"
    cached = None if force else _cached(dest)
    if cached is not None:
        return cached
    print("Baseball Reference war_daily_bat...")
    res = requests.get(BAT_URL, headers=UA, timeout=120)
    res.raise_for_status()
    df = pd.read_csv(io.StringIO(res.content.decode("utf-8")))
    df["year_ID"] = pd.to_numeric(df["year_ID"], errors="coerce")
    df["mlb_ID"] = pd.to_numeric(df["mlb_ID"], errors="coerce")
    df = df[df["year_ID"].between(SEASON_START, SEASON_END)].copy()
    df["season"] = df["year_ID"].astype(int)
    df["mlbam_id"] = df["mlb_ID"]
    return _save(df, dest, BAT_URL)


def fetch_bwar_pitch(force: bool = False) -> pd.DataFrame:
    dest = DATA_RAW / "bwar_pitch_daily.parquet"
    cached = None if force else _cached(dest)
    if cached is not None:
        return cached
    print("Baseball Reference war_daily_pitch...")
    res = requests.get(PITCH_URL, headers=UA, timeout=120)
    res.raise_for_status()
    df = pd.read_csv(io.StringIO(res.content.decode("utf-8")))
    df["year_ID"] = pd.to_numeric(df["year_ID"], errors="coerce")
    df["mlb_ID"] = pd.to_numeric(df["mlb_ID"], errors="coerce")
    df = df[df["year_ID"].between(SEASON_START, SEASON_END)].copy()
    df["season"] = df["year_ID"].astype(int)
    df["mlbam_id"] = df["mlb_ID"]
    return _save(df, dest, PITCH_URL)


def player_season_batting_value(force: bool = False) -> pd.DataFrame:
    """Collapse stints to one player-season of bWAR / component runs."""
    dest = DATA_RAW / "bwar_bat_player_season.parquet"
    cached = None if force else _cached(dest)
    if cached is not None:
        return cached
    raw = fetch_bwar_bat(force=force)
    raw = raw.dropna(subset=["mlbam_id", "season"])
    raw["mlbam_id"] = raw["mlbam_id"].astype(int)
    raw["season"] = raw["season"].astype(int)
    num_cols = [
        "PA", "G", "Inn",
        "runs_bat", "runs_br", "runs_dp", "runs_field", "runs_infield",
        "runs_outfield", "runs_catcher", "runs_good_plays", "runs_defense",
        "runs_position", "WAR", "WAR_def", "WAR_off", "WAA",
    ]
    present = [c for c in num_cols if c in raw.columns]
    for c in present:
        raw[c] = pd.to_numeric(raw[c], errors="coerce")
    g = raw.groupby(["mlbam_id", "season"], as_index=False)
    out = g[present].sum(min_count=1)
    # primary team = stint with most PA
    if "PA" in raw.columns:
        team = raw.sort_values("PA").groupby(["mlbam_id", "season"], as_index=False).tail(1)
        keep_team = [c for c in ("mlbam_id", "season", "team_ID", "lg_ID", "age", "name_common") if c in team.columns]
        out = out.merge(team[keep_team], on=["mlbam_id", "season"], how="left")
    return _save(out, dest, "aggregated war_daily_bat")


def player_season_pitching_value(force: bool = False) -> pd.DataFrame:
    dest = DATA_RAW / "bwar_pitch_player_season.parquet"
    cached = None if force else _cached(dest)
    if cached is not None:
        return cached
    raw = fetch_bwar_pitch(force=force)
    raw = raw.dropna(subset=["mlbam_id", "season"])
    raw["mlbam_id"] = raw["mlbam_id"].astype(int)
    raw["season"] = raw["season"].astype(int)
    raw["ip"] = pd.to_numeric(raw.get("IPouts"), errors="coerce") / 3.0
    num_cols = ["G", "GS", "IPouts", "ip", "WAR", "WAA", "runs_above_avg", "ERA_plus"]
    present = [c for c in num_cols if c in raw.columns]
    for c in present:
        raw[c] = pd.to_numeric(raw[c], errors="coerce")
    g = raw.groupby(["mlbam_id", "season"], as_index=False)
    out = g[present].sum(min_count=1)
    if "IPouts" in raw.columns:
        team = raw.sort_values("IPouts").groupby(["mlbam_id", "season"], as_index=False).tail(1)
        keep_team = [c for c in ("mlbam_id", "season", "team_ID", "lg_ID", "age", "name_common") if c in team.columns]
        out = out.merge(team[keep_team], on=["mlbam_id", "season"], how="left")
    return _save(out, dest, "aggregated war_daily_pitch")
