"""2015–2025 baserunning and defensive targets from Statcast plays + BR runs.

Packaged Statcast Baserunning RV / OAA leaderboards do not span 2015.
Targets are reconstructed with one definition across 2015–2025, then validated
against Baseball Reference component runs and overlapping official OAA.
"""

from __future__ import annotations

import json
import re

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

from psl.config import ARTIFACTS, DATA_PROCESSED, DATA_RAW, SEASON_END, SEASON_START
from psl.data.columns import coerce_numeric
from psl.data.history import add_history_features
from psl.data.statcast_plays import load_plays

STEAL_EVENTS = {
    "stolen_base_2b": ("on_1b", 0.20),
    "stolen_base_3b": ("on_2b", 0.20),
    "stolen_base_home": ("on_3b", 0.25),
}
CS_EVENTS = {
    "caught_stealing_2b": ("on_1b", -0.45),
    "caught_stealing_3b": ("on_2b", -0.40),
    "caught_stealing_home": ("on_3b", -0.50),
    "pickoff_caught_stealing_2b": ("on_1b", -0.45),
    "pickoff_caught_stealing_3b": ("on_2b", -0.40),
    "pickoff_caught_stealing_home": ("on_3b", -0.50),
}
PICKOFF_OUT = {
    "pickoff_1b": ("on_1b", -0.25),
    "pickoff_2b": ("on_2b", -0.35),
    "pickoff_3b": ("on_3b", -0.50),
}

OUT_EVENTS = {
    "field_out", "force_out", "grounded_into_double_play", "double_play",
    "triple_play", "sac_fly", "sac_bunt", "fielders_choice_out", "other_out",
}
HIT_EVENTS = {"single", "double", "triple", "field_error", "fielders_choice"}
# HR is excluded: not a reasonable fielding conversion opportunity.
SKIP_DEF = {"home_run", "strikeout", "walk", "hit_by_pitch", "intent_walk", "catcher_interf"}

RUN_PER_OUT = 0.75  # empirical translation of conversion outs into runs

HIT_LOC_TO_FIELDER = {
    2: "fielder_2",
    3: "fielder_3",
    4: "fielder_4",
    5: "fielder_5",
    6: "fielder_6",
    7: "fielder_7",
    8: "fielder_8",
    9: "fielder_9",
}


def _event_key(s) -> str:
    return str(s or "").strip().lower().replace(" ", "_")


def _runner_id(row: pd.Series, col: str) -> float:
    val = row.get(col)
    return pd.to_numeric(pd.Series([val]), errors="coerce").iloc[0]


def reconstruct_baserunning(plays: pd.DataFrame) -> pd.DataFrame:
    """Steal/pickoff RV from delta_run_exp; advancement RV from play descriptions."""
    if plays.empty:
        return pd.DataFrame()
    df = plays.copy()
    df["event_key"] = df["events"].map(_event_key)
    df["delta_run_exp"] = coerce_numeric(df.get("delta_run_exp"))
    df["season"] = pd.to_numeric(df["season"], errors="coerce")
    if "des" not in df.columns:
        df["des"] = df["description"] if "description" in df.columns else ""
    df["des"] = df["des"].astype(str)
    parts = []
    steal_keys = {**STEAL_EVENTS, **CS_EVENTS, **PICKOFF_OUT}
    for event, (col, fallback) in steal_keys.items():
        if col not in df.columns:
            continue
        sub = df[df["event_key"].eq(event)].copy()
        if sub.empty:
            continue
        sub["mlbam_id"] = pd.to_numeric(sub[col], errors="coerce")
        sub = sub.dropna(subset=["mlbam_id", "season"])
        if sub.empty:
            continue
        sub["rv"] = sub["delta_run_exp"].fillna(fallback)
        kind = "steal" if event in STEAL_EVENTS else ("cs" if "caught" in event else "pickoff")
        parts.append(sub[["mlbam_id", "season", "rv"]].assign(kind=kind, event=event))

    singles = df[df["event_key"].eq("single")].copy()
    if not singles.empty:
        des = singles["des"]
        r1 = pd.to_numeric(singles.get("on_1b"), errors="coerce")
        r2 = pd.to_numeric(singles.get("on_2b"), errors="coerce")
        f3 = singles.loc[r1.notna() & des.str.contains(r"to 3rd|to third", case=False, regex=True)].copy()
        if not f3.empty:
            f3["mlbam_id"] = pd.to_numeric(f3["on_1b"], errors="coerce")
            parts.append(f3.dropna(subset=["mlbam_id"])[["mlbam_id", "season"]].assign(rv=0.18, kind="xbt", event="first_to_third"))
        sth = singles.loc[r2.notna() & des.str.contains(r"scores", case=False, regex=True)].copy()
        if not sth.empty:
            sth["mlbam_id"] = pd.to_numeric(sth["on_2b"], errors="coerce")
            parts.append(sth.dropna(subset=["mlbam_id"])[["mlbam_id", "season"]].assign(rv=0.22, kind="xbt", event="second_to_home"))
        oob = singles.loc[r1.notna() & des.str.contains(r"out at third|out at 3rd", case=False, regex=True)].copy()
        if not oob.empty:
            oob["mlbam_id"] = pd.to_numeric(oob["on_1b"], errors="coerce")
            parts.append(oob.dropna(subset=["mlbam_id"])[["mlbam_id", "season"]].assign(rv=-0.35, kind="oob", event="out_at_third"))

    doubles = df[df["event_key"].eq("double")].copy()
    if not doubles.empty:
        des = doubles["des"]
        r1 = pd.to_numeric(doubles.get("on_1b"), errors="coerce")
        sc = doubles.loc[r1.notna() & des.str.contains(r"scores", case=False, regex=True)].copy()
        if not sc.empty:
            sc["mlbam_id"] = pd.to_numeric(sc["on_1b"], errors="coerce")
            parts.append(sc.dropna(subset=["mlbam_id"])[["mlbam_id", "season"]].assign(rv=0.20, kind="xbt", event="first_scores_double"))
        oh = doubles.loc[r1.notna() & des.str.contains(r"out at home", case=False, regex=True)].copy()
        if not oh.empty:
            oh["mlbam_id"] = pd.to_numeric(oh["on_1b"], errors="coerce")
            parts.append(oh.dropna(subset=["mlbam_id"])[["mlbam_id", "season"]].assign(rv=-0.45, kind="oob", event="out_at_home"))

    if not parts:
        return pd.DataFrame(columns=["mlbam_id", "season", "br_rv", "steal_rv", "adv_rv", "br_opp"])
    ev = pd.concat(parts, ignore_index=True)
    ev["mlbam_id"] = ev["mlbam_id"].astype(int)
    ev["season"] = ev["season"].astype(int)
    out = ev.groupby(["mlbam_id", "season"], as_index=False).agg(br_rv=("rv", "sum"), n_events=("rv", "size"))
    steal = ev[ev.kind.isin(["steal", "cs", "pickoff"])].groupby(["mlbam_id", "season"])["rv"].sum().rename("steal_rv")
    adv = ev[ev.kind.isin(["xbt", "oob"])].groupby(["mlbam_id", "season"])["rv"].sum().rename("adv_rv")
    xbt_n = ev[ev.event.eq("first_to_third")].groupby(["mlbam_id", "season"]).size().rename("first_to_third_n")
    sth_n = ev[ev.event.eq("second_to_home")].groupby(["mlbam_id", "season"]).size().rename("second_to_home_n")
    oob_n = ev[ev.kind.eq("oob")].groupby(["mlbam_id", "season"]).size().rename("outs_on_bases_n")
    out = out.merge(steal.reset_index(), on=["mlbam_id", "season"], how="left")
    out = out.merge(adv.reset_index(), on=["mlbam_id", "season"], how="left")
    out = out.merge(xbt_n.reset_index(), on=["mlbam_id", "season"], how="left")
    out = out.merge(sth_n.reset_index(), on=["mlbam_id", "season"], how="left")
    out = out.merge(oob_n.reset_index(), on=["mlbam_id", "season"], how="left")
    out["steal_rv"] = out["steal_rv"].fillna(0.0)
    out["adv_rv"] = out["adv_rv"].fillna(0.0)
    out["br_opp"] = out["n_events"].clip(lower=1)
    return out


def _spray_angle(hc_x, hc_y) -> pd.Series:
    x = coerce_numeric(hc_x) - 125.42
    y = 198.27 - coerce_numeric(hc_y)
    return np.degrees(np.arctan2(x, y))


def reconstruct_defense(plays: pd.DataFrame) -> pd.DataFrame:
    """Season-specific OAA-like expected play conversion above average."""
    if plays.empty:
        return pd.DataFrame()
    df = plays.copy()
    df["event_key"] = df["events"].map(_event_key)
    df = df[~df["event_key"].isin(SKIP_DEF)].copy()
    df = df[df["event_key"].isin(OUT_EVENTS | HIT_EVENTS)].copy()
    df["launch_speed"] = coerce_numeric(df.get("launch_speed"))
    df["launch_angle"] = coerce_numeric(df.get("launch_angle"))
    df["hc_x"] = coerce_numeric(df.get("hc_x"))
    df["hc_y"] = coerce_numeric(df.get("hc_y"))
    df["hit_distance_sc"] = coerce_numeric(df.get("hit_distance_sc"))
    df["hit_location"] = pd.to_numeric(df.get("hit_location"), errors="coerce")
    df["spray"] = _spray_angle(df["hc_x"], df["hc_y"])
    df["is_out"] = df["event_key"].isin(OUT_EVENTS).astype(int)
    df["is_gb"] = df.get("bb_type").astype(str).str.contains("ground", case=False, na=False).astype(int)
    df["is_fb"] = df.get("bb_type").astype(str).str.contains("fly|popup", case=False, na=False).astype(int)
    df["is_ld"] = df.get("bb_type").astype(str).str.contains("line", case=False, na=False).astype(int)

    model_cols = ["launch_speed", "launch_angle", "spray", "hit_distance_sc", "is_gb", "is_fb", "is_ld"]
    df["p_out"] = np.nan
    for season, part in df.groupby("season"):
        sub = part.dropna(subset=["launch_speed", "launch_angle", "spray"])
        if len(sub) < 400:
            continue
        x = sub[model_cols].fillna(sub[model_cols].median())
        y = sub["is_out"].to_numpy()
        if y.min() == y.max():
            continue
        clf = LogisticRegression(max_iter=400, solver="lbfgs")
        clf.fit(x, y)
        df.loc[sub.index, "p_out"] = clf.predict_proba(x)[:, 1]

    df["epcaa_play"] = df["is_out"] - df["p_out"]
    df["fielder_id"] = np.nan
    for loc, col in HIT_LOC_TO_FIELDER.items():
        if col not in df.columns:
            continue
        mask = df["hit_location"].eq(loc)
        df.loc[mask, "fielder_id"] = pd.to_numeric(df.loc[mask, col], errors="coerce")

    use = df.dropna(subset=["fielder_id", "epcaa_play", "season"]).copy()
    use["mlbam_id"] = use["fielder_id"].astype(int)
    use["season"] = use["season"].astype(int)
    g = use.groupby(["mlbam_id", "season"], as_index=False)
    out = g.agg(
        epcaa=("epcaa_play", "sum"),
        def_opp=("epcaa_play", "size"),
        p_out_mean=("p_out", "mean"),
        conv_rate=("is_out", "mean"),
    )
    out["epcaa_rate"] = 100.0 * out["epcaa"] / out["def_opp"].replace(0, np.nan)
    out["def_rv_epcaa"] = out["epcaa"] * RUN_PER_OUT
    return out


def first_to_third_opportunities(plays: pd.DataFrame) -> pd.DataFrame:
    df = plays.copy()
    df["event_key"] = df["events"].map(_event_key)
    singles = df[df["event_key"].eq("single") & df["on_1b"].notna()].copy()
    if singles.empty:
        return pd.DataFrame(columns=["mlbam_id", "season", "f3_opp", "f3_success"])
    singles["mlbam_id"] = pd.to_numeric(singles["on_1b"], errors="coerce")
    singles = singles.dropna(subset=["mlbam_id"])
    singles["mlbam_id"] = singles["mlbam_id"].astype(int)
    des = singles["des"].astype(str) if "des" in singles.columns else singles.get("description", pd.Series("", index=singles.index)).astype(str)
    singles["success"] = des.str.contains(r"to 3rd|to third|scores", case=False, regex=True).astype(int)
    g = singles.groupby(["mlbam_id", "season"], as_index=False).agg(f3_opp=("success", "size"), f3_success=("success", "sum"))
    return g
