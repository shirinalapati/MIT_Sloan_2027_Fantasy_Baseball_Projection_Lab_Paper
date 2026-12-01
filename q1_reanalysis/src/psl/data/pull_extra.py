"""Supplemental Savant field groups and MLB vs-L/R splits.

The combined Savant custom leaderboard silently returns NaN for some fields when
too many selections are requested together. Extra groups are pulled separately
and cached per year.
"""

from __future__ import annotations

import time

import pandas as pd

from psl.config import DATA_RAW, SEASON_END, SEASON_START
from psl.data.pull import SEASONS, _cached, _save, savant_custom

UA_SLEEP = 0.35

BATTER_EXTRA_GROUPS = {
    "expected_contact": ["xwobacon", "xiso"],
    "speed_discipline": ["hp_to_1b", "meatball_swing_percent", "edge_percent"],
}

PITCHER_EXTRA_GROUPS = {
    "mix": ["n_breaking_formatted", "n_offspeed_formatted", "ff_avg_speed"],
    "arm": ["arm_angle"],
}


def pull_savant_field_groups(
    player_type: str,
    groups: dict[str, list[str]],
    seasons: list[int] | None = None,
    force: bool = False,
    min_pa: int = 1,
) -> pd.DataFrame:
    seasons = seasons or SEASONS
    frames = []
    for year in seasons:
        dest = DATA_RAW / f"savant_{player_type}_extra_{year}.parquet"
        cached = None if force else _cached(dest)
        if cached is not None:
            frames.append(cached)
            continue
        parts = []
        for group_name, fields in groups.items():
            print(f"Savant {player_type} extra {year} {group_name}...")
            df = savant_custom(year, player_type, fields, min_pa=min_pa)
            df["season"] = year
            parts.append(df)
            time.sleep(UA_SLEEP)
        merged = parts[0]
        for extra in parts[1:]:
            keys = [c for c in ["player_id", "year", "season", "last_name, first_name"] if c in merged.columns and c in extra.columns]
            right_cols = [c for c in extra.columns if c not in merged.columns or c in keys]
            merged = merged.merge(extra[right_cols], on=keys, how="outer")
        _save(merged, dest, f"savant {player_type} extra {year}")
        frames.append(merged)
    out = pd.concat(frames, ignore_index=True)
    _save(out, DATA_RAW / f"savant_{player_type}_extra_{SEASON_START}_{SEASON_END}.parquet", f"concat savant {player_type} extra")
    return out


def _mlb_stat_splits(group: str, season: int, sit_code: str) -> pd.DataFrame:
    """vs L/R splits. `stats=season` ignores sitCodes; use `statSplits`."""
    rows = []
    offset = 0
    limit = 1000
    while True:
        url = (
            "https://statsapi.mlb.com/api/v1/stats"
            f"?stats=statSplits&group={group}&season={season}&sitCodes={sit_code}"
            f"&playerPool=all&limit={limit}&offset={offset}&sportId=1"
        )
        import requests
        from psl.data.pull import UA

        res = requests.get(url, headers=UA, timeout=60)
        res.raise_for_status()
        payload = res.json()
        splits = payload.get("stats", [{}])[0].get("splits", [])
        if not splits:
            break
        for sp in splits:
            stat = dict(sp.get("stat") or {})
            player = sp.get("player") or {}
            split = sp.get("split") or {}
            row = {
                "mlbam_id": player.get("id"),
                "full_name": player.get("fullName"),
                "season": int(sp.get("season", season)),
                "sit_code": split.get("code") or sit_code,
                "sit_description": split.get("description"),
                **stat,
            }
            rows.append(row)
        if len(splits) < limit:
            break
        offset += limit
        time.sleep(0.15)
    return pd.DataFrame(rows)


def _reshape_splits(df: pd.DataFrame, group: str) -> pd.DataFrame:
    if df.empty:
        return df
    side_map = {"vl": "l", "vr": "r"}
    df = df.copy()
    df["side"] = df["sit_code"].astype(str).str.lower().map(side_map)
    df = df[df["side"].notna() & df["mlbam_id"].notna()]
    df["mlbam_id"] = pd.to_numeric(df["mlbam_id"], errors="coerce")
    df["season"] = pd.to_numeric(df["season"], errors="coerce")
    if group == "hitting":
        keep = {
            "plateAppearances": "pa",
            "ops": "ops",
            "obp": "obp",
            "slg": "slg",
            "avg": "avg",
            "strikeOuts": "so",
            "baseOnBalls": "bb",
            "homeRuns": "hr",
            "hits": "h",
        }
    else:
        keep = {
            "battersFaced": "bf",
            "inningsPitched": "ip",
            "strikeOuts": "so",
            "baseOnBalls": "bb",
            "ops": "ops",
            "whip": "whip",
            "hits": "h",
            "homeRuns": "hr",
        }
    present = {src: dst for src, dst in keep.items() if src in df.columns}
    use = df[["mlbam_id", "season", "side", *present.keys()]].copy()
    use = use.rename(columns=present)
    use = use.drop_duplicates(["mlbam_id", "season", "side"], keep="first")
    wide = use.set_index(["mlbam_id", "season", "side"]).unstack("side")
    wide.columns = [f"{metric}_vs_{side}hp" if group == "hitting" else f"{metric}_vs_{side}hb" for metric, side in wide.columns]
    return wide.reset_index()


def pull_mlb_splits(
    group: str,
    seasons: list[int] | None = None,
    force: bool = False,
    sit_codes: tuple[str, ...] = ("vl", "vr"),
) -> pd.DataFrame:
    seasons = seasons or SEASONS
    frames = []
    for year in seasons:
        dest = DATA_RAW / f"mlb_{group}_splits_{year}.parquet"
        cached = None if force else _cached(dest)
        if cached is not None:
            frames.append(cached)
            continue
        parts = []
        for code in sit_codes:
            print(f"MLB {group} splits {year} {code}...")
            parts.append(_mlb_stat_splits(group, year, code))
            time.sleep(0.2)
        raw = pd.concat([p for p in parts if p is not None and not p.empty], ignore_index=True)
        wide = _reshape_splits(raw, group)
        _save(wide, dest, f"statsapi.mlb.com {group} statSplits {year}")
        frames.append(wide)
    out = pd.concat(frames, ignore_index=True)
    _save(out, DATA_RAW / f"mlb_{group}_splits_{SEASON_START}_{SEASON_END}.parquet", f"concat mlb {group} splits")
    return out


def pull_extras(force: bool = False) -> None:
    pull_savant_field_groups("batter", BATTER_EXTRA_GROUPS, force=force)
    pull_savant_field_groups("pitcher", PITCHER_EXTRA_GROUPS, force=force)
    pull_mlb_splits("hitting", force=force)
    pull_mlb_splits("pitching", force=force)
    print("pull_extras complete")
