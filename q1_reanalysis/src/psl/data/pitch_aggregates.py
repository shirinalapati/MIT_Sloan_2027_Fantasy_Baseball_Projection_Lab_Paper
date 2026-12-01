"""Pitch-family aggregates from frozen pitch-type scores (2023–2025).

Does not explode to one column per pitch type. Builds a small set of
arsenal representations: family velo/whiff/stuff, usage, depth, extension.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from psl.config import ARSENAL_MIN_PITCHES, DATA_EXTERNAL, SEASON_END
from psl.data.columns import coerce_numeric

FB_GROUPS = {"Four-Seam FB", "Sinker"}
BRK_GROUPS = {"Slider", "Sweeper", "Curveball", "Knuckle-Curve", "Slurve"}
OFF_GROUPS = {"Changeup", "Splitter"}
CUT_GROUPS = {"Cutter"}

FAMILY = {}
for g in FB_GROUPS:
    FAMILY[g] = "fb"
for g in BRK_GROUPS:
    FAMILY[g] = "brk"
for g in OFF_GROUPS:
    FAMILY[g] = "off"
for g in CUT_GROUPS:
    FAMILY[g] = "cut"


def _weighted_mean(df: pd.DataFrame, value: str, weight: str = "n_pitches") -> float:
    v = coerce_numeric(df[value])
    w = coerce_numeric(df[weight]).clip(lower=0)
    mask = v.notna() & w.notna() & (w > 0)
    if not mask.any():
        return np.nan
    return float(np.average(v[mask], weights=w[mask]))


def load_pitch_type_scores() -> pd.DataFrame:
    expanding = DATA_EXTERNAL / "pitch_type_scores_expanding.parquet"
    path = expanding if expanding.exists() else DATA_EXTERNAL / "pitch_type_scores.parquet"
    if not path.exists():
        return pd.DataFrame()
    df = pd.read_parquet(path)
    df = df.rename(columns={"pitcher": "mlbam_id"})
    df["mlbam_id"] = pd.to_numeric(df["mlbam_id"], errors="coerce")
    df["season"] = pd.to_numeric(df["season"], errors="coerce")
    df = df[df["season"].notna() & (df["season"] <= SEASON_END)]
    df["family"] = df["pitch_group"].map(FAMILY)
    return df


def aggregate_pitch_types(role_col: str | None = None) -> pd.DataFrame:
    """One row per pitcher-season-role with family aggregates."""
    df = load_pitch_type_scores()
    if df.empty:
        return df
    df["starter_role"] = (df.get("role", "").astype(str).str.upper() == "SP").astype(int)
    rows = []
    for keys, g in df.groupby(["mlbam_id", "season", "starter_role"], dropna=False):
        mlbam_id, season, starter_role = keys
        total = float(coerce_numeric(g["n_pitches"]).sum())
        if total <= 0:
            continue
        rec = {
            "mlbam_id": int(mlbam_id),
            "season": int(season),
            "starter_role": int(starter_role) if pd.notna(starter_role) else 0,
            "pt_total_pitches": total,
            "arsenal_depth": int((coerce_numeric(g["n_pitches"]) >= ARSENAL_MIN_PITCHES).sum()),
            "extension": _weighted_mean(g, "avg_ext"),
            "stuff_plus_pt": _weighted_mean(g, "stuff_plus"),
        }
        for fam, prefix in [("fb", "fb"), ("brk", "brk"), ("off", "off"), ("cut", "cut")]:
            sub = g[g["family"] == fam]
            n = float(coerce_numeric(sub["n_pitches"]).sum()) if len(sub) else 0.0
            rec[f"{prefix}_usage_pt"] = n / total if total else np.nan
            rec[f"stuff_{prefix}"] = _weighted_mean(sub, "stuff_plus") if n else np.nan
            rec[f"whiff_{prefix}"] = _weighted_mean(sub, "whiff_rate") if n else np.nan
            rec[f"velo_{prefix}_pt"] = _weighted_mean(sub, "avg_velo") if n else np.nan
            rec[f"ivb_{prefix}"] = _weighted_mean(sub, "avg_ivb") if n else np.nan
        # primary fastball: the FB-family pitch with the most pitches (FF vs SI)
        fb = g[g["pitch_group"].isin(FB_GROUPS)]
        if len(fb):
            top = fb.sort_values("n_pitches", ascending=False).iloc[0]
            rec["primary_fb_velo"] = float(coerce_numeric(pd.Series([top["avg_velo"]])).iloc[0])
            rec["primary_fb_group"] = str(top["pitch_group"])
        else:
            rec["primary_fb_velo"] = np.nan
            rec["primary_fb_group"] = None
        rows.append(rec)
    return pd.DataFrame(rows)
