"""Harvest play-level Statcast (BIP + runner events) from the pybaseball cache.

The pitch-quality cache stored in data/raw/statcast/ dropped runner/fielder columns.
The pybaseball day-level cache retains the full Statcast CSV, including 2015.
"""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path

import pandas as pd

from psl.config import DATA_RAW, SEASON_END, SEASON_START

CACHE_DIR = Path.home() / ".pybaseball" / "cache"
PLAYS_DIR = DATA_RAW / "statcast_plays"

PLAY_COLS = [
    "game_date", "game_pk", "game_year", "game_type",
    "batter", "pitcher",
    "events", "description", "des", "type", "bb_type",
    "hit_location", "hc_x", "hc_y", "hit_distance_sc",
    "launch_speed", "launch_angle", "launch_speed_angle",
    "outs_when_up", "inning", "inning_topbot",
    "on_1b", "on_2b", "on_3b",
    "fielder_2", "fielder_3", "fielder_4", "fielder_5",
    "fielder_6", "fielder_7", "fielder_8", "fielder_9",
    "delta_run_exp", "woba_value", "estimated_woba_using_speedangle",
    "home_score", "away_score", "bat_score", "post_bat_score",
    "post_home_score", "post_away_score",
    "stand", "home_team", "away_team",
    "at_bat_number", "pitch_number",
]

RUNNER_EVENTS = (
    "stolen_base_2b", "stolen_base_3b", "stolen_base_home",
    "caught_stealing_2b", "caught_stealing_3b", "caught_stealing_home",
    "pickoff_1b", "pickoff_2b", "pickoff_3b",
    "pickoff_caught_stealing_2b", "pickoff_caught_stealing_3b", "pickoff_caught_stealing_home",
    "wild_pitch", "passed_ball", "balk", "other_advance",
)


def _cache_files() -> list[Path]:
    if not CACHE_DIR.exists():
        return []
    return list(CACHE_DIR.glob("get_statcast_data_from_csv_url*.parquet"))


def harvest_statcast_plays(force: bool = False) -> dict[int, int]:
    PLAYS_DIR.mkdir(parents=True, exist_ok=True)
    counts: dict[int, int] = {}
    if not force:
        have = True
        for year in range(SEASON_START, SEASON_END + 1):
            if not (PLAYS_DIR / f"plays_{year}.parquet").exists():
                have = False
                break
        if have:
            for year in range(SEASON_START, SEASON_END + 1):
                counts[year] = len(pd.read_parquet(PLAYS_DIR / f"plays_{year}.parquet", columns=["events"]))
            return counts

    buckets: dict[int, list[pd.DataFrame]] = defaultdict(list)
    files = _cache_files()
    print(f"scanning {len(files)} pybaseball Statcast cache files")
    for i, path in enumerate(files):
        try:
            raw = pd.read_parquet(path)
        except Exception as exc:  # noqa: BLE001
            print(f"  skip {path.name}: {exc}")
            continue
        if "events" not in raw.columns:
            continue
        keep = [c for c in PLAY_COLS if c in raw.columns]
        df = raw.loc[raw["events"].notna(), keep].copy()
        if df.empty:
            continue
        if "game_year" in df.columns:
            years = pd.to_numeric(df["game_year"], errors="coerce")
        elif "game_date" in df.columns:
            years = pd.to_datetime(df["game_date"], errors="coerce").dt.year
        else:
            continue
        df["season"] = years
        df = df[df["season"].between(SEASON_START, SEASON_END)]
        for year, part in df.groupby("season"):
            buckets[int(year)].append(part)
        if i % 200 == 0:
            print(f"  scanned {i}/{len(files)}")

    for year in range(SEASON_START, SEASON_END + 1):
        parts = buckets.get(year, [])
        if not parts:
            print(f"{year}: no plays harvested")
            counts[year] = 0
            continue
        out = pd.concat(parts, ignore_index=True)
        keys = [c for c in ("game_pk", "at_bat_number", "pitch_number") if c in out.columns]
        if len(keys) == 3:
            out = out.drop_duplicates(keys, keep="last")
        else:
            out = out.drop_duplicates(keep="last")
        dest = PLAYS_DIR / f"plays_{year}.parquet"
        out.to_parquet(dest, index=False)
        counts[year] = int(len(out))
        print(f"{year}: {len(out):,} event rows -> {dest}")
    return counts


def load_plays(years: list[int] | None = None) -> pd.DataFrame:
    years = years or list(range(SEASON_START, SEASON_END + 1))
    frames = []
    for year in years:
        path = PLAYS_DIR / f"plays_{year}.parquet"
        if path.exists():
            frames.append(pd.read_parquet(path))
    if not frames:
        return pd.DataFrame()
    return pd.concat(frames, ignore_index=True)


if __name__ == "__main__":
    harvest_statcast_plays()
