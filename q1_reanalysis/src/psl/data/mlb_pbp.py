"""Fetch MLB Stats API play-by-play runner events for 2015–2025.

Statcast pitch files do not record stolen bases. This extract supplies steal/CS/pickoff
and runner movement on batting events.
"""

from __future__ import annotations

import time
from pathlib import Path

import pandas as pd
import requests

from psl.config import DATA_RAW, SEASON_END, SEASON_START
from psl.data.pull import UA

PBP_DIR = DATA_RAW / "mlb_pbp"
STEAL_TYPES = {
    "stolen_base_2b", "stolen_base_3b", "stolen_base_home",
    "caught_stealing_2b", "caught_stealing_3b", "caught_stealing_home",
    "pickoff_1b", "pickoff_2b", "pickoff_3b",
    "pickoff_caught_stealing_2b", "pickoff_caught_stealing_3b", "pickoff_caught_stealing_home",
}


def _season_game_pks(season: int) -> list[int]:
    url = f"https://statsapi.mlb.com/api/v1/schedule?sportId=1&season={season}&gameType=R"
    res = requests.get(url, headers=UA, timeout=60)
    res.raise_for_status()
    pks = []
    for d in res.json().get("dates") or []:
        for g in d.get("games") or []:
            if g.get("gamePk"):
                pks.append(int(g["gamePk"]))
    return sorted(set(pks))


def _extract_runner_rows(payload: dict, game_pk: int, season: int) -> list[dict]:
    rows = []
    for pl in payload.get("allPlays") or []:
        result = pl.get("result") or {}
        about = pl.get("about") or {}
        event_type = str(result.get("eventType") or "")
        event = str(result.get("event") or "")
        outs = about.get("outs")
        for rn in pl.get("runners") or []:
            det = rn.get("details") or {}
            mv = rn.get("movement") or {}
            runner = det.get("runner") or {}
            rid = runner.get("id")
            if rid is None:
                continue
            rn_event = str(det.get("eventType") or det.get("event") or "")
            rows.append({
                "season": season,
                "game_pk": game_pk,
                "event_type": event_type,
                "event": event,
                "runner_event": rn_event,
                "mlbam_id": int(rid),
                "origin": mv.get("originBase") or mv.get("start"),
                "end": mv.get("end"),
                "is_out": bool(mv.get("isOut")),
                "is_scoring": bool(det.get("isScoringEvent")),
                "outs_before": outs,
                "inning": about.get("inning"),
                "is_steal_family": (event_type in STEAL_TYPES) or (rn_event in STEAL_TYPES)
                    or ("stolen_base" in rn_event) or ("caught_stealing" in rn_event) or ("pickoff" in rn_event),
            })
    return rows


def fetch_season_pbp(season: int, force: bool = False) -> pd.DataFrame:
    PBP_DIR.mkdir(parents=True, exist_ok=True)
    dest = PBP_DIR / f"runners_{season}.parquet"
    if dest.exists() and not force:
        return pd.read_parquet(dest)
    pks = _season_game_pks(season)
    print(f"{season}: {len(pks)} games")
    frames = []
    for i, pk in enumerate(pks):
        gpath = PBP_DIR / f"game_{pk}.parquet"
        if gpath.exists() and not force:
            frames.append(pd.read_parquet(gpath))
            continue
        url = f"https://statsapi.mlb.com/api/v1/game/{pk}/playByPlay"
        last_err = None
        for attempt in range(3):
            try:
                res = requests.get(url, headers=UA, timeout=45)
                res.raise_for_status()
                rows = _extract_runner_rows(res.json(), pk, season)
                gdf = pd.DataFrame(rows)
                gdf.to_parquet(gpath, index=False)
                frames.append(gdf)
                last_err = None
                break
            except Exception as exc:  # noqa: BLE001
                last_err = exc
                time.sleep(1.5 * (attempt + 1))
        if last_err is not None:
            print(f"  skip game {pk}: {last_err}")
        if i % 200 == 0:
            print(f"  {season} {i}/{len(pks)}")
        time.sleep(0.05)
    out = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
    out.to_parquet(dest, index=False)
    print(f"{season}: {len(out):,} runner rows")
    return out


def fetch_all_pbp(seasons: list[int] | None = None, force: bool = False) -> dict[int, int]:
    seasons = seasons or list(range(SEASON_START, SEASON_END + 1))
    counts = {}
    for season in seasons:
        df = fetch_season_pbp(season, force=force)
        counts[season] = int(len(df))
    return counts


def load_runners() -> pd.DataFrame:
    files = sorted(PBP_DIR.glob("runners_*.parquet"))
    if not files:
        return pd.DataFrame()
    return pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)


def runner_advancement(runners: pd.DataFrame) -> pd.DataFrame:
    """Second-to-home on singles and outs on the bases from MLB runner events."""
    empty = pd.DataFrame(
        columns=["mlbam_id", "season", "second_to_home_rate", "sth_opp", "sth_success", "outs_on_bases_n"]
    )
    if runners is None or runners.empty:
        return empty
    df = runners.copy()
    df["mlbam_id"] = pd.to_numeric(df.get("mlbam_id"), errors="coerce")
    df["season"] = pd.to_numeric(df.get("season"), errors="coerce")
    df = df.dropna(subset=["mlbam_id", "season"])
    if df.empty:
        return empty
    df["mlbam_id"] = df["mlbam_id"].astype(int)
    df["season"] = df["season"].astype(int)
    origin = df.get("origin", pd.Series(index=df.index, dtype=object)).astype(str)
    end = df.get("end", pd.Series(index=df.index, dtype=object)).astype(str)
    scoring = df.get("is_scoring", False)
    if not isinstance(scoring, pd.Series):
        scoring = pd.Series(False, index=df.index)
    scoring = scoring.fillna(False).astype(bool)
    is_out = df.get("is_out", False)
    if not isinstance(is_out, pd.Series):
        is_out = pd.Series(False, index=df.index)
    is_out = is_out.fillna(False).astype(bool)
    event = df.get("event_type", pd.Series(index=df.index, dtype=object)).astype(str)

    sth = df.loc[event.eq("single") & origin.eq("2B")].copy()
    if sth.empty:
        sth_g = pd.DataFrame(columns=["mlbam_id", "season", "sth_opp", "sth_success", "second_to_home_rate"])
    else:
        sth["success"] = scoring.loc[sth.index] | end.loc[sth.index].eq("score")
        sth_g = sth.groupby(["mlbam_id", "season"], as_index=False).agg(
            sth_opp=("success", "size"),
            sth_success=("success", "sum"),
        )
        sth_g["second_to_home_rate"] = sth_g["sth_success"] / sth_g["sth_opp"]

    oob = df.loc[origin.isin(["1B", "2B", "3B"]) & is_out]
    if oob.empty:
        oob_g = pd.DataFrame(columns=["mlbam_id", "season", "outs_on_bases_n"])
    else:
        oob_g = oob.groupby(["mlbam_id", "season"]).size().rename("outs_on_bases_n").reset_index()

    out = sth_g.merge(oob_g, on=["mlbam_id", "season"], how="outer")
    if out.empty:
        return empty
    return out


if __name__ == "__main__":
    print(fetch_all_pbp())
