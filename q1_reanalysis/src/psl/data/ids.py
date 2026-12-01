"""Identifier maps: FanGraphs <-> MLBAM via Chadwick, plus local player canonical."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

from psl.config import CHADWICK_URLS, DATA_EXTERNAL, DATA_RAW, EXTERNAL_PLAYERS


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def load_chadwick(force: bool = False) -> pd.DataFrame:
    dest = DATA_RAW / "chadwick_people.parquet"
    meta = DATA_RAW / "chadwick_people.meta.json"
    if dest.exists() and not force:
        return pd.read_parquet(dest)

    last_error = None
    try:
        from pybaseball import chadwick_register

        df = chadwick_register()
        if df is not None and not df.empty:
            _write(df, dest, meta, source="pybaseball.chadwick_register")
            return df
    except Exception as exc:  # noqa: BLE001
        last_error = exc

    for url in CHADWICK_URLS:
        try:
            resp = requests.get(url, timeout=60)
            resp.raise_for_status()
            from io import StringIO

            df = pd.read_csv(StringIO(resp.text), low_memory=False)
            if df is not None and not df.empty:
                _write(df, dest, meta, source=url)
                return df
        except Exception as exc:  # noqa: BLE001
            last_error = exc

    raise RuntimeError(f"Could not download Chadwick register: {last_error}")


def _write(df: pd.DataFrame, dest: Path, meta: Path, source: str) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(dest, index=False)
    meta.write_text(json.dumps({"source": source, "retrieved_at": _utc_now(), "n": int(len(df))}, indent=2))


def fangraphs_to_mlbam() -> pd.DataFrame:
    """Return unique IDfg -> mlbam_id map."""
    people = load_chadwick()
    cols = {c.lower(): c for c in people.columns}
    fg_col = cols.get("key_fangraphs") or cols.get("key_fangraphsid")
    mlbam_col = cols.get("key_mlbam") or cols.get("key_mlbam_id") or cols.get("mlb_id")
    if fg_col is None or mlbam_col is None:
        raise RuntimeError(f"Chadwick missing FG/MLBAM keys. Columns: {list(people.columns)[:40]}")
    out = people[[fg_col, mlbam_col]].copy()
    out.columns = ["id_fg", "mlbam_id"]
    out["id_fg"] = pd.to_numeric(out["id_fg"], errors="coerce")
    out["mlbam_id"] = pd.to_numeric(out["mlbam_id"], errors="coerce")
    out = out.dropna().drop_duplicates(subset=["id_fg"])
    out["id_fg"] = out["id_fg"].astype(int)
    out["mlbam_id"] = out["mlbam_id"].astype(int)
    return out


def load_players_canonical() -> pd.DataFrame:
    src = DATA_EXTERNAL / "players_canonical.parquet"
    if not src.exists():
        src = EXTERNAL_PLAYERS
    df = pd.read_parquet(src)
    keep = [
        c
        for c in [
            "mlbam_id",
            "full_name",
            "birth_date",
            "mlb_debut_date",
            "bat_side",
            "pitch_hand",
            "primary_position",
            "position_type",
            "height",
            "weight",
        ]
        if c in df.columns
    ]
    return df[keep].drop_duplicates("mlbam_id")
