"""Assemble 2015–2025 baserunning, defense, and WAR panels."""

from __future__ import annotations

import json

import numpy as np
import pandas as pd

from psl.config import (
    ARTIFACTS,
    COVID_YEAR,
    DATA_PROCESSED,
    DATA_RAW,
    HITTER_PA_PRIMARY,
    PITCHER_IP_RP,
    PITCHER_IP_SP,
    SEASON_END,
    SEASON_START,
)
from psl.data.assemble import add_next_season_targets, filter_hitter_sample, filter_pitcher_sample
from psl.data.bwar import player_season_batting_value, player_season_pitching_value
from psl.data.columns import coerce_numeric
from psl.data.component_targets import (
    first_to_third_opportunities,
    reconstruct_baserunning,
    reconstruct_defense,
)
from psl.data.history import add_history_features
from psl.data.mlb_pbp import load_runners, runner_advancement
from psl.data.pull import UA, _cached, _save
from psl.data.statcast_plays import harvest_statcast_plays, load_plays


def _load_hitters() -> pd.DataFrame:
    return pd.read_parquet(DATA_PROCESSED / "hitter_seasons.parquet")


def _load_pitchers() -> pd.DataFrame:
    return pd.read_parquet(DATA_PROCESSED / "pitcher_seasons.parquet")


def pull_mlb_fielding(force: bool = False) -> pd.DataFrame:
    dest = DATA_RAW / f"mlb_fielding_{SEASON_START}_{SEASON_END}.parquet"
    cached = None if force else _cached(dest)
    if cached is not None:
        return cached
    import time
    import requests

    frames = []
    for season in range(SEASON_START, SEASON_END + 1):
        year_dest = DATA_RAW / f"mlb_fielding_{season}.parquet"
        ycached = None if force else _cached(year_dest)
        if ycached is not None:
            frames.append(ycached)
            continue
        rows = []
        offset = 0
        while True:
            url = (
                "https://statsapi.mlb.com/api/v1/stats"
                f"?stats=season&group=fielding&season={season}&playerPool=all"
                f"&limit=1000&offset={offset}&sportId=1"
            )
            res = requests.get(url, headers=UA, timeout=60)
            res.raise_for_status()
            splits = res.json().get("stats", [{}])[0].get("splits", [])
            if not splits:
                break
            for sp in splits:
                stat = dict(sp.get("stat") or {})
                player = sp.get("player") or {}
                pos = (sp.get("position") or {})
                rows.append({
                    "mlbam_id": player.get("id"),
                    "season": season,
                    "position": pos.get("abbreviation"),
                    "position_code": pos.get("code"),
                    "errors": stat.get("errors"),
                    "assists": stat.get("assists"),
                    "putouts": stat.get("putouts"),
                    "chances": stat.get("chances"),
                    "fielding_pct": stat.get("fielding"),
                    "double_plays": stat.get("doublePlays"),
                    "innings": stat.get("innings"),
                    "games": stat.get("games"),
                    "cs": stat.get("caughtStealing"),
                    "sb": stat.get("stolenBases"),
                    "throwing_errors": stat.get("throwingErrors"),
                })
            if len(splits) < 1000:
                break
            offset += 1000
            time.sleep(0.12)
        year_df = pd.DataFrame(rows)
        _save(year_df, year_dest, f"statsapi fielding {season}")
        frames.append(year_df)
        print(f"MLB fielding {season}: {len(year_df)}")
    out = pd.concat(frames, ignore_index=True)
    return _save(out, dest, "statsapi.mlb.com fielding 2015-2025")


def pull_oaa(force: bool = False) -> pd.DataFrame:
    dest = DATA_RAW / f"savant_oaa_{SEASON_START}_{SEASON_END}.parquet"
    cached = None if force else _cached(dest)
    if cached is not None:
        return cached
    import io
    import time
    import requests

    frames = []
    for season in range(SEASON_START, SEASON_END + 1):
        year_dest = DATA_RAW / f"savant_oaa_{season}.parquet"
        ycached = None if force else _cached(year_dest)
        if ycached is not None:
            frames.append(ycached)
            continue
        parts = []
        for pos in (3, 4, 5, 6, 7, 8, 9):
            url = (
                "https://baseballsavant.mlb.com/leaderboard/outs_above_average"
                f"?type=Fielder&year={season}&team=&range=year&min=1&pos={pos}&roles=&viz=show&csv=true"
            )
            res = requests.get(url, headers=UA, timeout=60)
            if res.status_code != 200 or res.text.lstrip().startswith("<"):
                continue
            df = pd.read_csv(io.StringIO(res.content.decode("utf-8-sig")))
            df["season"] = season
            df["oaa_pos"] = pos
            parts.append(df)
            time.sleep(0.25)
        year_df = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()
        _save(year_df, year_dest, f"savant OAA {season}")
        frames.append(year_df)
        print(f"OAA {season}: {len(year_df)}")
    out = pd.concat([f for f in frames if f is not None and not f.empty], ignore_index=True)
    return _save(out, dest, "Baseball Savant OAA 2015-2025")


def _oaa_player_season(oaa: pd.DataFrame) -> pd.DataFrame:
    if oaa is None or oaa.empty:
        return pd.DataFrame(columns=["mlbam_id", "season", "oaa", "oaa_attempts"])
    df = oaa.copy()
    idcol = "player_id" if "player_id" in df.columns else None
    if idcol is None:
        return pd.DataFrame(columns=["mlbam_id", "season", "oaa", "oaa_attempts"])
    df["mlbam_id"] = pd.to_numeric(df[idcol], errors="coerce")
    df["season"] = pd.to_numeric(df.get("season", df.get("year")), errors="coerce")
    df["oaa"] = pd.to_numeric(df.get("outs_above_average"), errors="coerce")
    att = None
    for c in df.columns:
        cl = str(c).lower()
        if "attempt" in cl or cl in {"n_attempts", "opportunities"}:
            att = c
            break
    df["oaa_attempts"] = pd.to_numeric(df[att], errors="coerce") if att else np.nan
    df = df.dropna(subset=["mlbam_id", "season"])
    g = df.groupby(["mlbam_id", "season"], as_index=False).agg(oaa=("oaa", "sum"), oaa_attempts=("oaa_attempts", "sum"))
    g["mlbam_id"] = g["mlbam_id"].astype(int)
    g["season"] = g["season"].astype(int)
    g["oaa_rate"] = g["oaa"] / g["oaa_attempts"].replace(0, np.nan)
    return g


def _fielding_player_season(fld: pd.DataFrame) -> pd.DataFrame:
    df = fld.copy()
    df["mlbam_id"] = pd.to_numeric(df["mlbam_id"], errors="coerce")
    df["season"] = pd.to_numeric(df["season"], errors="coerce")
    df = df.dropna(subset=["mlbam_id", "season"])
    df["mlbam_id"] = df["mlbam_id"].astype(int)
    df["season"] = df["season"].astype(int)
    df = df[df["position"].astype(str) != "P"]
    for c in ("errors", "assists", "putouts", "chances", "double_plays", "innings", "cs", "sb"):
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    # innings may be strings like "123.1"
    if "innings" in df.columns:
        inn = df["innings"].astype(str)
        df["def_inn"] = pd.to_numeric(inn.str.replace(r"[^0-9.]", "", regex=True), errors="coerce")
    g = df.groupby(["mlbam_id", "season"], as_index=False).agg(
        errors=("errors", "sum"),
        assists=("assists", "sum"),
        putouts=("putouts", "sum"),
        chances=("chances", "sum"),
        double_plays=("double_plays", "sum"),
        def_inn=("def_inn", "sum") if "def_inn" in df.columns else ("games", "sum"),
        catcher_cs=("cs", "sum"),
        catcher_sb=("sb", "sum"),
    )
    g["fielding_pct"] = 1.0 - g["errors"] / g["chances"].replace(0, np.nan)
    g["cs_pct_catcher"] = g["catcher_cs"] / (g["catcher_cs"] + g["catcher_sb"]).replace(0, np.nan)
    return g


def build_baserunning_panel() -> tuple[pd.DataFrame, pd.DataFrame]:
    hitters = _load_hitters()
    bwar = player_season_batting_value()
    plays = load_plays()
    recon = reconstruct_baserunning(plays) if not plays.empty else pd.DataFrame()
    f3 = first_to_third_opportunities(plays) if not plays.empty else pd.DataFrame()

    br = hitters.copy()
    h = coerce_numeric(br["hit"]) if "hit" in br.columns else pd.Series(np.nan, index=br.index)
    hr = coerce_numeric(br["home_run"]) if "home_run" in br.columns else coerce_numeric(br.get("hr_mlb"))
    hbp = coerce_numeric(br["hitByPitch"]) if "hitByPitch" in br.columns else pd.Series(0.0, index=br.index)
    pa = coerce_numeric(br.get("pa"))
    bb_pct = coerce_numeric(br.get("bb_pct"))
    bb = bb_pct * pa  # bb_pct is stored as a rate (0-1)
    br["tob"] = (h.fillna(0) + bb.fillna(0) + hbp.fillna(0) - hr.fillna(0)).clip(lower=0)
    br["sb"] = coerce_numeric(br.get("sb"))
    br["cs"] = coerce_numeric(br.get("cs"))
    br["sb_attempts"] = br["sb"].fillna(0) + br["cs"].fillna(0)
    br["attempt_rate"] = br["sb_attempts"] / br["tob"].replace(0, np.nan)
    br["sb_rate"] = br["sb"] / coerce_numeric(br.get("pa")).replace(0, np.nan)

    bkeep = bwar.rename(columns={"runs_br": "br_rv_bref", "PA": "bwar_pa", "Inn": "bwar_inn", "WAR": "bwar"})
    use = [c for c in ("mlbam_id", "season", "br_rv_bref", "bwar_pa", "runs_dp") if c in bkeep.columns]
    br = br.merge(bkeep[use], on=["mlbam_id", "season"], how="left")

    if not recon.empty:
        br = br.merge(recon, on=["mlbam_id", "season"], how="left")
    else:
        br["br_rv"] = np.nan
        br["steal_rv"] = np.nan
        br["adv_rv"] = np.nan
        br["br_opp"] = np.nan
    if not f3.empty:
        br = br.merge(f3, on=["mlbam_id", "season"], how="left")
        br["first_to_third_rate"] = br["f3_success"] / br["f3_opp"].replace(0, np.nan)
    else:
        br["first_to_third_rate"] = np.nan

    # Primary target: Baseball Reference baserunning runs (includes SB/CS/advancement).
    # Statcast pitch files do not record stolen-base events, so they cannot be the
    # 2015–2025 steal component. Reconstructed hit-advancement RV remains a feature.
    br["br_rv_recon"] = coerce_numeric(br.get("br_rv"))
    br["br_rv"] = coerce_numeric(br.get("br_rv_bref"))
    br["source_br_rv"] = "bwar_runs_br"
    br["steal_rv_lw"] = 0.17 * coerce_numeric(br.get("sb")).fillna(0) - 0.43 * coerce_numeric(br.get("cs")).fillna(0)
    pa = coerce_numeric(br.get("pa")).replace(0, np.nan)
    tob = coerce_numeric(br.get("tob")).replace(0, np.nan)
    opp = coerce_numeric(br.get("br_opp"))
    br["br_rv_per_600pa"] = 600.0 * br["br_rv"] / pa
    br["br_rv_per_100tob"] = 100.0 * br["br_rv"] / tob
    # Headline rate: per 100 times-on-base when TOB exists; else per 600 PA.
    br["br_rv_rate"] = br["br_rv_per_100tob"].where(tob.notna() & (tob >= 20), br["br_rv_per_600pa"])
    br["steal_rv_rate"] = 100.0 * coerce_numeric(br.get("steal_rv_lw")) / tob
    br["adv_rv_rate"] = 100.0 * coerce_numeric(br.get("br_rv_recon")) / tob
    if "sprint_speed" in br.columns:
        br = add_history_features(br, ["sprint_speed"], weight_col="pa", variants=("yoy",))
        if "sprint_speed_yoy" not in br.columns and "sprint_speed_yoy" in br.columns:
            pass
    br["xbt_rate"] = br.get("first_to_third_rate")
    adv = runner_advancement(load_runners())
    if not adv.empty:
        use = [c for c in ("mlbam_id", "season", "second_to_home_rate", "sth_opp", "sth_success", "outs_on_bases_n") if c in adv.columns]
        br = br.merge(adv[use], on=["mlbam_id", "season"], how="left", suffixes=("", "_pbp"))
        if "outs_on_bases_n_pbp" in br.columns:
            br["outs_on_bases_n"] = coerce_numeric(br["outs_on_bases_n_pbp"]).fillna(coerce_numeric(br.get("outs_on_bases_n")))
            br = br.drop(columns=["outs_on_bases_n_pbp"])
        if "second_to_home_rate_pbp" in br.columns:
            br["second_to_home_rate"] = coerce_numeric(br["second_to_home_rate_pbp"]).fillna(
                coerce_numeric(br.get("second_to_home_rate"))
            )
            br = br.drop(columns=["second_to_home_rate_pbp"])
    if "outs_on_bases_n" not in br.columns:
        br["outs_on_bases_n"] = np.nan
    if "second_to_home_rate" not in br.columns:
        br["second_to_home_rate"] = np.nan
    pbp_seasons = set()
    if not adv.empty:
        pbp_seasons = set(pd.to_numeric(adv["season"], errors="coerce").dropna().astype(int))
    has_tob = coerce_numeric(br.get("tob")).fillna(0) > 0
    in_era = br["season"].isin(pbp_seasons) if pbp_seasons else pd.Series(False, index=br.index)
    br.loc[has_tob & in_era & coerce_numeric(br.get("outs_on_bases_n")).isna(), "outs_on_bases_n"] = 0
    br["second_to_home_rate"] = coerce_numeric(br.get("second_to_home_rate"))
    br["outs_on_bases_rate"] = coerce_numeric(br.get("outs_on_bases_n")) / tob
    br = add_history_features(br, ["br_rv_rate", "br_rv"], weight_col="pa")
    br["player_type"] = "hitter"
    return br, br


def build_defense_panel() -> pd.DataFrame:
    hitters = _load_hitters()
    bwar = player_season_batting_value()
    fld = _fielding_player_season(pull_mlb_fielding())
    oaa = _oaa_player_season(pull_oaa())
    plays = load_plays()
    epcaa = reconstruct_defense(plays) if not plays.empty else pd.DataFrame()

    d = hitters.copy()
    bkeep = bwar.rename(columns={
        "runs_field": "runs_field",
        "runs_defense": "runs_defense",
        "runs_catcher": "runs_catcher",
        "Inn": "bwar_inn",
        "WAR": "bwar",
    })
    use = [c for c in ("mlbam_id", "season", "runs_field", "runs_defense", "runs_catcher", "bwar_inn") if c in bkeep.columns]
    d = d.merge(bkeep[use], on=["mlbam_id", "season"], how="left")
    d = d.merge(fld, on=["mlbam_id", "season"], how="left", suffixes=("", "_fld"))
    d = d.merge(oaa, on=["mlbam_id", "season"], how="left")
    if not epcaa.empty:
        d = d.merge(epcaa, on=["mlbam_id", "season"], how="left")
    d["def_inn"] = coerce_numeric(d.get("def_inn")).fillna(coerce_numeric(d.get("bwar_inn")))
    d["epcaa"] = coerce_numeric(d.get("epcaa"))
    d["def_rv_epcaa"] = coerce_numeric(d.get("def_rv_epcaa"))
    d["def_rv_bref"] = coerce_numeric(d.get("runs_field")).fillna(0) + coerce_numeric(d.get("runs_catcher")).fillna(0)
    # Primary 2015–2025 target: BR fielding + catcher runs (not errors; not position scarcity).
    # OAA-like EPCAA is retained as a feature / robustness metric after a weak overlap correlation with official OAA.
    d["def_rv"] = d["def_rv_bref"]
    d["source_def_rv"] = "bwar_runs_field_plus_catcher"
    inn = d["def_inn"].replace(0, np.nan)
    d["def_rv_rate"] = 1000.0 * d["def_rv"] / inn
    d["epcaa_rate"] = coerce_numeric(d.get("epcaa_rate"))
    opp = coerce_numeric(d.get("def_opp")).replace(0, np.nan)
    d["oaa_rate"] = coerce_numeric(d.get("oaa")) / opp
    if "epcaa" in d.columns and "def_opp" in d.columns:
        d["epcaa_w2"] = d["epcaa"]  # history added below
    pos = d.get("position_group", d.get("primary_position", pd.Series(index=d.index, dtype=object))).astype(str)
    prim = d.get("primary_position", d.get("position", pd.Series(index=d.index, dtype=object))).astype(str).str.upper()
    d["pos_group_if"] = pos.eq("IF").astype(int)
    d["pos_group_of"] = pos.eq("OF").astype(int)
    d["pos_group_c"] = pos.eq("C").astype(int)
    d["is_cf"] = prim.eq("CF").astype(int)
    d["is_corner_of"] = prim.isin(["LF", "RF"]).astype(int)
    d = d[d["pos_group_if"] + d["pos_group_of"] + d["pos_group_c"] > 0].copy()
    d = add_history_features(d, ["def_rv_rate", "def_rv", "epcaa"], weight_col="def_inn")
    if "epcaa_w2" not in d.columns and "epcaa_w2" in d.columns:
        pass
    d["player_type"] = "hitter"
    return d


def build_war_hitter_panel() -> pd.DataFrame:
    hitters = _load_hitters()
    bwar = player_season_batting_value()
    br_path = DATA_PROCESSED / "baserunning_seasons.parquet"
    def_path = DATA_PROCESSED / "defense_seasons.parquet"
    w = hitters.copy()
    bkeep = bwar.rename(columns={"WAR": "war", "PA": "bwar_pa"})
    use = [c for c in ("mlbam_id", "season", "war", "bwar_pa") if c in bkeep.columns]
    w = w.merge(bkeep[use], on=["mlbam_id", "season"], how="left")
    if br_path.exists():
        br = pd.read_parquet(br_path, columns=["mlbam_id", "season", "br_rv_rate", "br_rv_rate_w2"])
        w = w.merge(br, on=["mlbam_id", "season"], how="left")
    if def_path.exists():
        de = pd.read_parquet(def_path, columns=["mlbam_id", "season", "def_rv_rate", "def_rv_rate_w2"])
        w = w.merge(de, on=["mlbam_id", "season"], how="left")
    pa = coerce_numeric(w.get("pa")).replace(0, np.nan)
    w["war"] = coerce_numeric(w.get("war"))
    w["war_rate"] = 600.0 * w["war"] / pa
    w = add_history_features(w, ["war_rate", "war"], weight_col="pa")
    w["player_type"] = "hitter"
    w["war_definition"] = "Baseball Reference batting WAR (bWAR)"
    return w


def build_war_pitcher_panel() -> pd.DataFrame:
    pitchers = _load_pitchers()
    bwar = player_season_pitching_value()
    w = pitchers.copy()
    bkeep = bwar.rename(columns={"WAR": "war", "ip": "bwar_ip"})
    use = [c for c in ("mlbam_id", "season", "war", "bwar_ip") if c in bkeep.columns]
    w = w.merge(bkeep[use], on=["mlbam_id", "season"], how="left")
    ip = coerce_numeric(w.get("ip")).replace(0, np.nan)
    w["war"] = coerce_numeric(w.get("war"))
    w["war_rate"] = 200.0 * w["war"] / ip
    w = add_history_features(w, ["war_rate", "war"], weight_col="ip")
    w["player_type"] = "pitcher"
    w["war_definition"] = "Baseball Reference pitching WAR (bWAR)"
    return w


def _write_component(seasons: pd.DataFrame, target_map: dict, stem: str, sample_filter) -> None:
    DATA_PROCESSED.mkdir(parents=True, exist_ok=True)
    labeled = add_next_season_targets(seasons, target_map)
    sample = sample_filter(labeled)
    seasons.to_parquet(DATA_PROCESSED / f"{stem}_seasons.parquet", index=False)
    labeled.to_parquet(DATA_PROCESSED / f"{stem}_labeled.parquet", index=False)
    sample.to_parquet(DATA_PROCESSED / f"{stem}_sample.parquet", index=False)
    print(f"{stem}: seasons={len(seasons)} labeled={len(labeled)} sample={len(sample)}")


def build_all_component_panels() -> None:
    harvest_statcast_plays()
    player_season_batting_value()
    player_season_pitching_value()
    pull_mlb_fielding()
    pull_oaa()

    br, _ = build_baserunning_panel()
    defn = build_defense_panel()
    br.to_parquet(DATA_PROCESSED / "baserunning_seasons.parquet", index=False)
    defn.to_parquet(DATA_PROCESSED / "defense_seasons.parquet", index=False)

    def br_filter(df):
        out = df[(df["season"].between(SEASON_START, SEASON_END - 1)) & (df["pa"] >= HITTER_PA_PRIMARY)].copy()
        if "y_pa" in out.columns:
            out = out[out["y_pa"] >= HITTER_PA_PRIMARY]
        return out[out["y_br_rv_rate"].notna()]

    def def_filter(df):
        out = df[(df["season"].between(SEASON_START, SEASON_END - 1))].copy()
        inn = coerce_numeric(out.get("def_inn"))
        out = out[inn.fillna(0) >= 200]
        if "y_def_inn" in out.columns:
            out = out[coerce_numeric(out["y_def_inn"]).fillna(0) >= 200]
        return out[out["y_def_rv_rate"].notna()]

    _write_component(
        br,
        {
            "br_rv_rate": "y_br_rv_rate",
            "br_rv": "y_br_rv",
            "br_rv_per_600pa": "y_br_rv_per_600pa",
            "pa": "y_pa",
        },
        "baserunning",
        br_filter,
    )
    _write_component(
        defn,
        {
            "def_rv_rate": "y_def_rv_rate",
            "def_rv": "y_def_rv",
            "epcaa_rate": "y_epcaa_rate",
            "oaa_rate": "y_oaa_rate",
            "def_inn": "y_def_inn",
        },
        "defense",
        def_filter,
    )

    wh = build_war_hitter_panel()
    wp = build_war_pitcher_panel()

    def war_h_filter(df):
        out = filter_hitter_sample(df) if "y_woba" in df.columns else df[(df.season.between(SEASON_START, SEASON_END - 1)) & (df.pa >= HITTER_PA_PRIMARY)]
        if "y_war_rate" in out.columns:
            out = out[out["y_war_rate"].notna()]
        return out

    def war_p_filter(df):
        out = filter_pitcher_sample(df) if "y_k_bb_pct" in df.columns else df[df.season.between(SEASON_START, SEASON_END - 1)]
        if "y_war_rate" in out.columns:
            out = out[out["y_war_rate"].notna()]
        return out

    # WAR hitter sample should not require y_woba; copy PA filter only
    def war_h_filter2(df):
        out = df[(df["season"].between(SEASON_START, SEASON_END - 1)) & (df["pa"] >= HITTER_PA_PRIMARY)].copy()
        if "y_pa" in out.columns:
            out = out[out["y_pa"] >= HITTER_PA_PRIMARY]
        return out[out["y_war_rate"].notna()]

    _write_component(
        wh,
        {"war_rate": "y_war_rate", "war": "y_war", "pa": "y_pa"},
        "war_hitter",
        war_h_filter2,
    )
    _write_component(
        wp,
        {"war_rate": "y_war_rate", "war": "y_war", "ip": "y_ip", "starter_role": "y_starter_role"},
        "war_pitcher",
        lambda df: df[(df.season.between(SEASON_START, SEASON_END - 1)) & df["y_war_rate"].notna()],
    )

    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    notes = {
        "war_definition": "Baseball Reference WAR (bWAR) from war_daily_bat / war_daily_pitch. Not FanGraphs fWAR.",
        "baserunning_primary": "br_rv_rate = reconstructed RV per 100 times on base (TOB=H+BB+HBP-HR); fallback per 600 PA.",
        "defense_primary": "def_rv_rate = reconstructed EPCAA runs per 1,000 innings; fallback Baseball Reference runs_field / 1,000 innings.",
        "oaa_coverage": "Official Statcast OAA leaderboard has no 2015 rows; used as a 2016–2025 feature/robustness target.",
        "window": f"{SEASON_START}-{SEASON_END}",
    }
    (DATA_PROCESSED / "component_panel_notes.json").write_text(json.dumps(notes, indent=2))


if __name__ == "__main__":
    build_all_component_panels()
