"""Download and cache Baseball Savant custom leaderboards and MLB Stats API tables."""

from __future__ import annotations

import json
import shutil
import time
from datetime import datetime, timezone
from io import StringIO
from pathlib import Path

import pandas as pd
import requests

from psl.config import (
    DATA_EXTERNAL,
    DATA_RAW,
    EXTERNAL_PARK,
    EXTERNAL_PITCH_TYPES,
    EXTERNAL_PLAYERS,
    EXTERNAL_STUFF,
    SEASON_END,
    SEASON_START,
)

SEASONS = list(range(SEASON_START, SEASON_END + 1))
UA = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) ProjectionSignalLab/1.0",
    "Accept": "text/csv,application/json,*/*",
}

BATTER_FIELDS = [
    "player_age", "pa", "hit", "home_run",
    "k_percent", "bb_percent", "batting_avg", "slg_percent", "on_base_percent",
    "isolated_power", "babip", "woba", "xwoba", "xba", "xslg",
    "exit_velocity_avg", "launch_angle_avg", "sweet_spot_percent",
    "barrel_batted_rate", "hard_hit_percent", "avg_best_speed", "max_hit_speed",
    "oz_swing_percent", "z_swing_percent", "oz_contact_percent", "iz_contact_percent",
    "whiff_percent", "swing_percent", "sprint_speed", "zone_percent",
    "groundballs_percent", "flyballs_percent", "linedrives_percent",
    "pull_percent", "straightaway_percent", "opposite_percent",
]

PITCHER_FIELDS = [
    "player_age", "pa", "p_formatted_ip", "p_game", "p_era", "p_fip", "p_xfip",
    "p_siera", "p_whip", "k_percent", "bb_percent", "k_minus_bb_percent",
    "home_run", "babip", "woba", "xwoba", "xba", "xslg",
    "exit_velocity_avg", "barrel_batted_rate", "hard_hit_percent",
    "whiff_percent", "csw_percent", "oz_swing_percent", "z_swing_percent",
    "iz_contact_percent", "zone_percent",
    "groundballs_percent", "flyballs_percent",
    "n_fastball_formatted", "fastball_avg_speed", "fastball_avg_spin",
    "breaking_avg_speed", "offspeed_avg_speed", "n_pitches",
]


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _stamp(path: Path, source: str, extra: dict | None = None) -> None:
    meta = path.with_name(path.stem + ".meta.json")
    payload = {"source": source, "retrieved_at": _now(), "path": str(path)}
    if extra:
        payload.update(extra)
    meta.write_text(json.dumps(payload, indent=2))


def _save(df: pd.DataFrame, dest: Path, source: str) -> pd.DataFrame:
    dest.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(dest, index=False)
    _stamp(dest, source, {"n": int(len(df)), "columns": list(map(str, df.columns[:100]))})
    return df


def _cached(dest: Path) -> pd.DataFrame | None:
    if dest.exists():
        return pd.read_parquet(dest)
    return None


def link_external() -> None:
    DATA_EXTERNAL.mkdir(parents=True, exist_ok=True)
    mapping = {
        "frozen_arsenal_scores_2023_2025.parquet": EXTERNAL_STUFF,
        "pitch_type_scores.parquet": EXTERNAL_PITCH_TYPES,
        "players_canonical.parquet": EXTERNAL_PLAYERS,
        "park_factors.parquet": EXTERNAL_PARK,
    }
    for name, src in mapping.items():
        dest = DATA_EXTERNAL / name
        if dest.exists() or not src.exists():
            if not src.exists():
                print(f"WARN missing external {src}")
            continue
        shutil.copy2(src, dest)
        _stamp(dest, str(src), {"copied": True})


def savant_custom(year: int, player_type: str, fields: list[str], min_pa: int = 1) -> pd.DataFrame:
    selections = ",".join(fields)
    url = (
        "https://baseballsavant.mlb.com/leaderboard/custom"
        f"?year={year}&min={min_pa}&type={player_type}&selections={selections}&csv=true"
    )
    last_err = None
    for attempt in range(4):
        try:
            res = requests.get(url, headers=UA, timeout=90)
            res.raise_for_status()
            text = res.content.decode("utf-8-sig")
            if text.lstrip().startswith("<"):
                raise RuntimeError("Savant returned HTML instead of CSV")
            df = pd.read_csv(StringIO(text))
            df.columns = [c.replace("\ufeff", "").strip() for c in df.columns]
            return df
        except Exception as exc:  # noqa: BLE001
            last_err = exc
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"Savant custom {player_type} {year} failed: {last_err}")


def pull_savant_batters(seasons: list[int] | None = None, force: bool = False) -> pd.DataFrame:
    seasons = seasons or SEASONS
    frames = []
    for year in seasons:
        dest = DATA_RAW / f"savant_batter_custom_{year}.parquet"
        cached = None if force else _cached(dest)
        if cached is not None:
            frames.append(cached)
            continue
        print(f"Savant batter custom {year}...")
        df = savant_custom(year, "batter", BATTER_FIELDS, min_pa=1)
        df["season"] = year
        _save(df, dest, f"savant custom batter {year}")
        frames.append(df)
        time.sleep(0.4)
    out = pd.concat(frames, ignore_index=True)
    _save(out, DATA_RAW / "savant_batter_custom_2015_2025.parquet", "concat savant batter custom")
    return out


def pull_savant_pitchers(seasons: list[int] | None = None, force: bool = False) -> pd.DataFrame:
    seasons = seasons or SEASONS
    frames = []
    for year in seasons:
        dest = DATA_RAW / f"savant_pitcher_custom_{year}.parquet"
        cached = None if force else _cached(dest)
        if cached is not None:
            frames.append(cached)
            continue
        print(f"Savant pitcher custom {year}...")
        df = savant_custom(year, "pitcher", PITCHER_FIELDS, min_pa=1)
        df["season"] = year
        _save(df, dest, f"savant custom pitcher {year}")
        frames.append(df)
        time.sleep(0.4)
    out = pd.concat(frames, ignore_index=True)
    _save(out, DATA_RAW / "savant_pitcher_custom_2015_2025.parquet", "concat savant pitcher custom")
    return out


def pull_savant_arsenal(seasons: list[int] | None = None, force: bool = False) -> pd.DataFrame:
    import pybaseball as pyb

    seasons = seasons or SEASONS
    frames = []
    for year in seasons:
        dest = DATA_RAW / f"savant_pitcher_arsenal_{year}.parquet"
        cached = None if force else _cached(dest)
        if cached is not None:
            frames.append(cached)
            continue
        print(f"Savant pitch arsenal {year}...")
        try:
            speed = pyb.statcast_pitcher_pitch_arsenal(year, minP=100, arsenal_type="avg_speed")
            spin = pyb.statcast_pitcher_pitch_arsenal(year, minP=100, arsenal_type="avg_spin")
            mix = pyb.statcast_pitcher_pitch_arsenal(year, minP=100, arsenal_type="n_")
            speed["season"] = year
            if spin is not None and not spin.empty:
                speed = speed.merge(spin, on=[c for c in ["player_id", "last_name, first_name"] if c in speed.columns and c in spin.columns], how="left", suffixes=("", "_spin"))
            if mix is not None and not mix.empty:
                speed = speed.merge(mix, on=[c for c in ["player_id"] if c in speed.columns and c in mix.columns], how="left", suffixes=("", "_mix"))
            _save(speed, dest, "statcast_pitcher_pitch_arsenal")
            frames.append(speed)
        except Exception as exc:  # noqa: BLE001
            print(f"  skip arsenal {year}: {exc}")
        time.sleep(0.3)
    if not frames:
        return pd.DataFrame()
    out = pd.concat(frames, ignore_index=True)
    _save(out, DATA_RAW / "savant_pitcher_arsenal_2015_2025.parquet", "concat arsenal")
    return out


def mlb_season_stats(group: str, season: int) -> pd.DataFrame:
    rows = []
    offset = 0
    limit = 1000
    while True:
        url = (
            "https://statsapi.mlb.com/api/v1/stats"
            f"?stats=season&group={group}&season={season}&playerPool=all&limit={limit}&offset={offset}&sportId=1"
        )
        res = requests.get(url, headers=UA, timeout=60)
        res.raise_for_status()
        payload = res.json()
        splits = payload.get("stats", [{}])[0].get("splits", [])
        if not splits:
            break
        for sp in splits:
            stat = dict(sp.get("stat") or {})
            player = sp.get("player") or {}
            team = sp.get("team") or {}
            pos = sp.get("position") or {}
            row = {
                "mlbam_id": player.get("id"),
                "full_name": player.get("fullName"),
                "season": int(sp.get("season", season)),
                "team_id": team.get("id"),
                "team_name": team.get("name"),
                "league_id": (sp.get("league") or {}).get("id"),
                "position": pos.get("abbreviation"),
                "num_teams": sp.get("numTeams"),
                **stat,
            }
            rows.append(row)
        if len(splits) < limit:
            break
        offset += limit
        time.sleep(0.15)
    return pd.DataFrame(rows)


def pull_mlb_group(group: str, seasons: list[int] | None = None, force: bool = False) -> pd.DataFrame:
    seasons = seasons or SEASONS
    frames = []
    for year in seasons:
        dest = DATA_RAW / f"mlb_{group}_{year}.parquet"
        cached = None if force else _cached(dest)
        if cached is not None:
            frames.append(cached)
            continue
        print(f"MLB API {group} {year}...")
        df = mlb_season_stats(group, year)
        _save(df, dest, f"statsapi.mlb.com {group} {year}")
        frames.append(df)
        time.sleep(0.2)
    out = pd.concat(frames, ignore_index=True)
    _save(out, DATA_RAW / f"mlb_{group}_2015_2025.parquet", f"concat mlb {group}")
    return out


def pull_all(force: bool = False) -> None:
    DATA_RAW.mkdir(parents=True, exist_ok=True)
    link_external()
    from psl.data.ids import load_chadwick

    try:
        print("Chadwick register...")
        load_chadwick(force=force)
    except Exception as exc:  # noqa: BLE001
        print(f"Chadwick unavailable ({exc}); Savant/MLB IDs are MLBAM so the study can proceed.")
    pull_savant_batters(force=force)
    pull_savant_pitchers(force=force)
    pull_savant_arsenal(force=force)
    pull_mlb_group("hitting", force=force)
    pull_mlb_group("pitching", force=force)
    from psl.data.pull_extra import pull_extras

    pull_extras(force=force)
    print("pull_all complete")


if __name__ == "__main__":
    pull_all()
