"""Leakage-safe historical Stuff+ from pitch-level Statcast.

For each season t, logistic whiff models are fit on swings from seasons ≤ t
and used only to score season t. Coefficients never use future seasons.
Z-scoring is within season t × role × pitch group, so 100 is that year's average.
"""

from __future__ import annotations

import json

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from psl.config import DATA_EXTERNAL
from psl.data.statcast_history import load_statcast_pitches

PITCH_TYPE_MAP = {
    "FF": "Four-Seam FB",
    "FA": "Four-Seam FB",
    "SI": "Sinker",
    "FT": "Sinker",
    "FC": "Cutter",
    "SL": "Slider",
    "ST": "Sweeper",
    "CU": "Curveball",
    "KC": "Knuckle-Curve",
    "CH": "Changeup",
    "FS": "Splitter",
    "SV": "Slurve",
}

STUFF_FEATURES = [
    "perceived_velo",
    "pfx_z_in",
    "break_arm",
    "release_spin_rate",
    "extension",
    "plate_x",
    "plate_z",
]

WHIFF_DESCS = {"swinging_strike", "swinging_strike_blocked", "foul_tip"}
SWING_DESCS = WHIFF_DESCS | {"hit_into_play", "foul", "foul_bunt", "missed_bunt"}
MIN_SWINGS = 800


def _engineer(raw: pd.DataFrame) -> pd.DataFrame:
    df = raw.copy()
    df["pfx_x_in"] = pd.to_numeric(df["pfx_x"], errors="coerce") * 12
    df["pfx_z_in"] = pd.to_numeric(df["pfx_z"], errors="coerce") * 12
    throws = df.get("p_throws", pd.Series("", index=df.index)).astype(str)
    df["break_arm"] = np.where(throws.eq("L"), -df["pfx_x_in"], df["pfx_x_in"])
    df["extension"] = pd.to_numeric(df["release_extension"], errors="coerce").fillna(6.0)
    speed = pd.to_numeric(df["release_speed"], errors="coerce")
    df["perceived_velo"] = speed + (df["extension"] - 6.0) * 0.5
    desc = df.get("description", pd.Series("", index=df.index)).astype(str)
    df["is_swing"] = desc.isin(SWING_DESCS).astype(int)
    df["is_whiff"] = desc.isin(WHIFF_DESCS).astype(int)
    df["is_csw"] = desc.isin(WHIFF_DESCS | {"called_strike"}).astype(int)
    df["xwoba"] = pd.to_numeric(df.get("estimated_woba_using_speedangle"), errors="coerce")
    df["pitch_group"] = df["pitch_type"].map(PITCH_TYPE_MAP)
    df = df[df["pitch_group"].notna()].copy()
    for c in STUFF_FEATURES:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df = df.dropna(subset=["release_speed", "pfx_x_in", "pfx_z_in", "release_spin_rate", "plate_x", "plate_z"])
    df = df[
        df["release_speed"].between(50, 110)
        & df["release_spin_rate"].between(500, 4000)
        & df["pfx_z_in"].between(-30, 30)
        & df["pfx_x_in"].between(-30, 30)
    ]
    return df


def _add_roles(df: pd.DataFrame) -> pd.DataFrame:
    per_game = df.groupby(["pitcher", "game_date", "season"]).size().reset_index(name="pitches_in_game")
    avg = per_game.groupby(["pitcher", "season"])["pitches_in_game"].mean().reset_index(name="avg_pitches_per_game")
    avg["role"] = np.where(avg["avg_pitches_per_game"] >= 50, "SP", "RP")
    out = df.merge(avg[["pitcher", "season", "role"]], on=["pitcher", "season"], how="left")
    out["role"] = out["role"].fillna("RP")
    return out


def _fit_models(swing_df: pd.DataFrame) -> dict:
    models = {}
    for role in ("SP", "RP"):
        role_swing = swing_df[swing_df["role"] == role]
        counts = role_swing["pitch_group"].value_counts()
        for pg, n in counts.items():
            if n < MIN_SWINGS:
                continue
            subset = role_swing[role_swing["pitch_group"] == pg].dropna(subset=STUFF_FEATURES)
            if len(subset) < MIN_SWINGS:
                continue
            pipe = Pipeline(
                [
                    ("scaler", StandardScaler()),
                    ("lr", LogisticRegression(C=1.0, max_iter=1000, random_state=42)),
                ]
            )
            pipe.fit(subset[STUFF_FEATURES].values, subset["is_whiff"].values)
            models[(role, pg)] = pipe
    return models


def _score_season(season_df: pd.DataFrame, models: dict) -> pd.DataFrame:
    scored = season_df.dropna(subset=STUFF_FEATURES).copy()
    scored["stuff_prob"] = np.nan
    for (role, pg), pipe in models.items():
        mask = (scored["role"] == role) & (scored["pitch_group"] == pg)
        if not mask.any():
            continue
        scored.loc[mask, "stuff_prob"] = pipe.predict_proba(scored.loc[mask, STUFF_FEATURES].values)[:, 1]
    scored = scored[scored["stuff_prob"].notna()].copy()
    def _z(s):
        mu, sd = s.mean(), s.std()
        return 100 + 10 * (s - mu) / (sd if sd and sd > 0 else 1)

    scored["stuff_plus"] = scored.groupby(["role", "pitch_group"])["stuff_prob"].transform(_z)
    return scored


def _aggregates(scored: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    pitch_base = (
        scored.groupby(["pitcher", "season", "role", "pitch_group"], dropna=False)
        .agg(
            n_pitches=("stuff_plus", "size"),
            stuff_plus=("stuff_plus", "mean"),
            csw_rate=("is_csw", "mean"),
            avg_velo=("release_speed", "mean"),
            avg_spin=("release_spin_rate", "mean"),
            avg_ivb=("pfx_z_in", "mean"),
            avg_hb=("pfx_x_in", "mean"),
            avg_xwoba=("xwoba", "mean"),
            avg_ext=("extension", "mean"),
        )
        .reset_index()
    )
    name = scored.groupby(["pitcher", "season"])["player_name"].agg(
        lambda s: s.dropna().iloc[0] if s.dropna().shape[0] else None
    )
    pitch_base = pitch_base.merge(name.reset_index(), on=["pitcher", "season"], how="left")
    swings = scored[scored["is_swing"] == 1]
    if len(swings):
        whiff = (
            swings.groupby(["pitcher", "season", "role", "pitch_group"])["is_whiff"]
            .mean()
            .reset_index()
            .rename(columns={"is_whiff": "whiff_rate"})
        )
        pitch_base = pitch_base.merge(whiff, on=["pitcher", "season", "role", "pitch_group"], how="left")
    pitch_base["weighted"] = pitch_base["n_pitches"] * pitch_base["stuff_plus"]
    arsenal = (
        pitch_base.groupby(["pitcher", "player_name", "season", "role"], dropna=False)
        .agg(
            weighted_sum=("weighted", "sum"),
            total_pitches=("n_pitches", "sum"),
            avg_velo=("avg_velo", "mean"),
            avg_spin=("avg_spin", "mean"),
            avg_ivb=("avg_ivb", "mean"),
            avg_hb=("avg_hb", "mean"),
            avg_xwoba=("avg_xwoba", "mean"),
        )
        .reset_index()
    )
    arsenal["arsenal_stuff"] = arsenal["weighted_sum"] / arsenal["total_pitches"].replace(0, np.nan)
    arsenal = arsenal.drop(columns=["weighted_sum"])
    season_csw = scored.groupby(["pitcher", "season", "role"])["is_csw"].mean().reset_index(name="csw_rate")
    if len(swings):
        season_whiff = swings.groupby(["pitcher", "season", "role"])["is_whiff"].mean().reset_index(name="whiff_rate")
        arsenal = arsenal.merge(season_whiff, on=["pitcher", "season", "role"], how="left")
    arsenal = arsenal.merge(season_csw, on=["pitcher", "season", "role"], how="left")
    return arsenal, pitch_base.drop(columns=["weighted"], errors="ignore")


def score_expanding_stuff_plus(raw: pd.DataFrame | None = None) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    if raw is None:
        raw = load_statcast_pitches()
    if raw.empty:
        raise FileNotFoundError("No Statcast pitch files found under data/raw/statcast/")
    df = _add_roles(_engineer(raw))
    years = sorted(int(y) for y in df["season"].dropna().unique())
    scored_parts = []
    meta = {"years": years, "models_by_season": {}, "method": "expanding_window_seasons_le_t"}
    for t in years:
        train = df[df["season"] <= t]
        swings = train[train["is_swing"] == 1]
        models = _fit_models(swings)
        meta["models_by_season"][str(t)] = [f"{role}|{pg}" for role, pg in models]
        print(f"season {t}: {len(models)} role×pitch models, scoring {int((df.season == t).sum()):,} pitches")
        season_df = df[df["season"] == t]
        scored_parts.append(_score_season(season_df, models))
    scored = pd.concat(scored_parts, ignore_index=True)
    arsenal, pitch_types = _aggregates(scored)
    return arsenal, pitch_types, meta


def write_stuff_plus_artifacts() -> dict:
    arsenal, pitch_types, meta = score_expanding_stuff_plus()
    DATA_EXTERNAL.mkdir(parents=True, exist_ok=True)
    arsenal_path = DATA_EXTERNAL / "stuff_plus_expanding.parquet"
    pt_path = DATA_EXTERNAL / "pitch_type_scores_expanding.parquet"
    arsenal.to_parquet(arsenal_path, index=False)
    pitch_types.to_parquet(pt_path, index=False)
    meta.update(
        {
            "arsenal_path": str(arsenal_path),
            "pitch_type_path": str(pt_path),
            "arsenal_n": int(len(arsenal)),
            "pitch_type_n": int(len(pitch_types)),
            "seasons": sorted(int(x) for x in arsenal["season"].dropna().unique()),
        }
    )
    (DATA_EXTERNAL / "stuff_plus_expanding.meta.json").write_text(json.dumps(meta, indent=2))
    print(f"wrote {arsenal_path} n={len(arsenal)} seasons={meta['seasons']}")
    return meta
