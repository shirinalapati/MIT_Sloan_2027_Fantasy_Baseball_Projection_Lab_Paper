"""Fetch and cache pitch-level Statcast for historical Stuff+ scoring."""

from __future__ import annotations

import shutil
import time
from pathlib import Path

import pandas as pd

from psl.config import DATA_RAW, STUFF_QUALITY_DIR

STATCAST_DIR = DATA_RAW / "statcast"

SEASON_WINDOWS = {
    2015: ("2015-04-05", "2015-10-04"),
    2016: ("2016-04-03", "2016-10-02"),
    2017: ("2017-04-02", "2017-10-01"),
    2018: ("2018-03-29", "2018-10-01"),
    2019: ("2019-03-20", "2019-09-29"),
    2020: ("2020-07-23", "2020-09-27"),
    2021: ("2021-04-01", "2021-10-03"),
    2022: ("2022-04-07", "2022-10-05"),
    2023: ("2023-03-30", "2023-10-01"),
    2024: ("2024-03-20", "2024-09-29"),
    2025: ("2025-03-27", "2025-09-28"),
}

COLS_NEEDED = [
    "game_date",
    "player_name",
    "pitcher",
    "batter",
    "pitch_type",
    "pitch_name",
    "release_speed",
    "release_spin_rate",
    "pfx_x",
    "pfx_z",
    "plate_x",
    "plate_z",
    "release_extension",
    "description",
    "p_throws",
    "zone",
    "estimated_woba_using_speedangle",
    "launch_speed",
]


def season_path(year: int) -> Path:
    return STATCAST_DIR / f"statcast_{year}.parquet"


def month_chunks(start: str, end: str) -> list[tuple[str, str]]:
    s = pd.Timestamp(start)
    e = pd.Timestamp(end)
    out = []
    cur = s
    while cur <= e:
        nxt = (cur + pd.offsets.MonthEnd(0)).normalize()
        if nxt > e:
            nxt = e
        out.append((cur.strftime("%Y-%m-%d"), nxt.strftime("%Y-%m-%d")))
        cur = nxt + pd.Timedelta(days=1)
    return out


def copy_existing_stuff_quality_seasons() -> None:
    STATCAST_DIR.mkdir(parents=True, exist_ok=True)
    for year in (2023, 2024, 2025):
        dest = season_path(year)
        if dest.exists():
            continue
        src = STUFF_QUALITY_DIR / f"statcast_{year}.parquet"
        if src.exists():
            shutil.copy2(src, dest)
            print(f"copied {src} -> {dest}")


def available_statcast_years() -> list[int]:
    years = []
    if not STATCAST_DIR.exists():
        return years
    for p in sorted(STATCAST_DIR.glob("statcast_*.parquet")):
        stem = p.stem.replace("statcast_", "")
        if stem.isdigit():
            years.append(int(stem))
    return years


def fetch_season(year: int, force: bool = False) -> Path:
    dest = season_path(year)
    if dest.exists() and not force:
        return dest
    if year not in SEASON_WINDOWS:
        raise ValueError(f"no window defined for {year}")
    try:
        from pybaseball import statcast
        import pybaseball

        pybaseball.cache.enable()
    except ImportError as exc:
        raise RuntimeError("pybaseball is required to fetch Statcast") from exc

    STATCAST_DIR.mkdir(parents=True, exist_ok=True)
    start, end = SEASON_WINDOWS[year]
    frames = []
    for lo, hi in month_chunks(start, end):
        chunk_path = STATCAST_DIR / f"statcast_{year}_{lo[:7]}.parquet"
        if chunk_path.exists() and not force:
            frames.append(pd.read_parquet(chunk_path))
            print(f"  {year} {lo[:7]}: cache {len(frames[-1]):,}")
            continue
        last_err = None
        for attempt in range(4):
            try:
                print(f"  {year} {lo} → {hi} (attempt {attempt + 1})")
                df = statcast(start_dt=lo, end_dt=hi)
                keep = [c for c in COLS_NEEDED if c in df.columns]
                df = df[keep].copy()
                df["season"] = year
                df.to_parquet(chunk_path, index=False)
                frames.append(df)
                print(f"    saved {len(df):,}")
                last_err = None
                break
            except Exception as exc:  # noqa: BLE001
                last_err = exc
                print(f"    error: {exc}")
                time.sleep(4 * (attempt + 1))
        if last_err is not None:
            print(f"  skipping {lo}–{hi} after retries")
        time.sleep(1.0)
    if not frames:
        raise RuntimeError(f"no Statcast rows fetched for {year}")
    out = pd.concat(frames, ignore_index=True)
    if "season" not in out.columns:
        out["season"] = year
    out.to_parquet(dest, index=False)
    print(f"{year}: {len(out):,} pitches -> {dest}")
    return dest


def fetch_years(years: list[int], force: bool = False) -> list[Path]:
    copy_existing_stuff_quality_seasons()
    written = []
    for year in years:
        written.append(fetch_season(year, force=force))
    return written


def load_statcast_pitches(years: list[int] | None = None) -> pd.DataFrame:
    copy_existing_stuff_quality_seasons()
    have = available_statcast_years()
    if years is None:
        years = have
    frames = []
    for year in years:
        p = season_path(year)
        if not p.exists():
            continue
        df = pd.read_parquet(p)
        if "season" not in df.columns:
            df["season"] = year
        frames.append(df)
        print(f"loaded {year}: {len(df):,}")
    if not frames:
        return pd.DataFrame()
    return pd.concat(frames, ignore_index=True)
