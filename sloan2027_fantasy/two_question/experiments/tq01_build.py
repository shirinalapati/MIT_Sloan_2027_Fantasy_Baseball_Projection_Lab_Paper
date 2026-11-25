"""TQ step 1: cohorts, outcomes (with genuine zeros), Marcel-style baselines, selection-honest upstream forecasts,
candidate eligibility (protocol §2–§6, §9).

Outputs
  local/two_question/{hitter,pitcher}_sample.parquet    forecast-date pools with features and targets (rights-restricted)
  local/two_question/{hitter,pitcher}_seasons.parquet   season panels (<= feature season) for reliability context
  local/two_question/upstream_old.parquet               the older window-T bridge construction (sensitivity only)
  two_question/data/metric_target_eligibility.csv       every catalog metric x new target with status and reason
  two_question/data/target_registry_new.csv             the four registered targets
  two_question/data/cohort_manifest.csv                 pool size, zero / attrition shares per outcome season
  two_question/data/input_hashes.csv                    SHA-256 of every input file read
"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd

import tq_lib as Q

F = Q.F
sys.path.insert(0, str(Q.REPO / "sloan2027_fantasy" / "experiments"))
import fb01_outcomes as FB01  # noqa: E402  (raw_tables(): MLB Stats API totals, IP = outs/3)

from psl.catalog import (BASERUNNING_FEATURES, DEFENSE_FEATURES, HITTER_FEATURES, PITCHER_FEATURES,  # noqa: E402
                         WAR_HITTER_FEATURES, WAR_PITCHER_FEATURES)

INPUTS = [F.DATA / "raw/mlb_hitting_2015_2025.parquet", F.DATA / "raw/mlb_pitching_2015_2025.parquet",
          F.RAW_2026 / "mlb_hitting_2026.parquet", F.RAW_2026 / "mlb_pitching_2026.parquet",
          F.DATA / "processed/hitter_labeled.parquet", F.DATA / "processed/baserunning_labeled.parquet",
          F.DATA / "processed/pitcher_labeled.parquet", F.LOCAL / "out_of_time_upstream_forecasts.parquet"]

HIT_COUNTS = ["PA", "AB", "H", "1B", "2B", "3B", "HR", "SB", "CS", "BB", "HBP"]
PIT_COUNTS = ["OUTS", "IP", "ER", "H", "BB", "HR", "K", "BF", "GS", "G"]


def scaled(tab: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    t = tab.copy()
    t[cols] = t[cols].astype(float)
    t.loc[t.season == 2020, cols] = t.loc[t.season == 2020, cols] * Q.COVID
    return t


def history(pool: pd.DataFrame, tab: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    """Season t, t-1, t-2 totals for every pool row (0 when the player has no MLB season); 2020 counts scaled."""
    out = pool[["mlbam_id", "season"]].copy()
    st = scaled(tab, cols)
    for k in (0, 1, 2):
        h = st[["mlbam_id", "season", *cols]].copy()
        h["season"] = h["season"] + k  # a season-(s) total becomes lag k of feature season s+k
        h = h.rename(columns={c: f"{c}_{k}" for c in cols})
        out = out.merge(h, on=["mlbam_id", "season"], how="left")
    return out.fillna(0.0)


def league(tab: pd.DataFrame, num: str, den: str) -> pd.Series:
    g = tab.groupby("season")[[num, den]].sum()
    return g[num] / g[den]


def wlg(seasons: pd.Series, lg: pd.Series, w: tuple) -> np.ndarray:
    """w-weighted league rate over seasons t, t-1, t-2 that exist in the data."""
    num = np.zeros(len(seasons))
    den = np.zeros(len(seasons))
    for k, wk in enumerate(w):
        v = seasons.sub(k).map(lg)
        ok = v.notna().to_numpy()
        num[ok] += wk * v.to_numpy()[ok]
        den[ok] += wk
    return num / den


def marcel(hist: pd.DataFrame, x: str, d: str, w: tuple, R: float, lg_rate: np.ndarray) -> np.ndarray:
    num = sum(wk * hist[f"{x}_{k}"] for k, wk in enumerate(w)) + R * lg_rate
    den = sum(wk * hist[f"{d}_{k}"] for k, wk in enumerate(w)) + R
    return (num / den).to_numpy()


def build_hitters(H: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    lab = F.load_labeled("hitting_woba")
    br = pd.read_parquet(F.DATA / "processed/baserunning_labeled.parquet")
    br["season"] = pd.to_numeric(br["season"], errors="coerce").astype(int)
    extra = [c for c in br.columns if c not in lab.columns and not c.startswith("y_")]
    lab = lab.merge(br[["mlbam_id", "season", *extra]], on=["mlbam_id", "season"], how="left", validate="one_to_one")
    lab = lab.drop(columns=[c for c in lab.columns if c.startswith("y_") or c == "target_season"])
    seasons_panel = lab.copy()
    pool = lab[F.year_t_eligible("hitting_woba", lab) & lab.season.between(2015, 2025)].reset_index(drop=True)

    H = H.copy()
    H["OPP"] = H["1B"] + H["BB"] + H["HBP"]
    hist = history(pool, H, [*HIT_COUNTS, "OPP"])
    assert (hist[["mlbam_id", "season"]].to_numpy() == pool[["mlbam_id", "season"]].to_numpy()).all()
    w = (5, 4, 3)
    lg_hr = wlg(pool.season, league(H, "HR", "PA"), w)
    lg_sb = wlg(pool.season, league(H, "SB", "OPP"), w)
    lg_opp = wlg(pool.season, league(H, "OPP", "PA"), w)
    pool["age_c2"] = (pool["age"] - 28.0) ** 2
    pool["pa_t"], pool["pa_lag1"], pool["pa_lag2"] = hist["PA_0"], hist["PA_1"], hist["PA_2"]
    pool["pa_marcel"] = 0.5 * hist["PA_0"] + 0.1 * hist["PA_1"] + 200.0
    pool["hr_rate_m3"] = marcel(hist, "HR", "PA", w, 1200.0, lg_hr)
    pool["hr_proj_m3"] = pool["hr_rate_m3"] * pool["pa_marcel"]
    pool["hr_t"] = hist["HR_0"]
    pool["sb_opp_rate_m3"] = marcel(hist, "SB", "OPP", w, 400.0, lg_sb)
    pool["opp_per_pa_m3"] = marcel(hist, "OPP", "PA", w, 1200.0, lg_opp)
    pool["sb_proj_m3"] = pool["sb_opp_rate_m3"] * pool["opp_per_pa_m3"] * pool["pa_marcel"]
    pool["sb_t"] = hist["SB_0"]
    pool["sb_rules_era"] = (pool["season"] + 1 >= 2023).astype(float)
    pool["hr_rate_w2"] = (hist["HR_0"] + hist["HR_1"]) / (hist["PA_0"] + hist["PA_1"])
    pool["sb_rate_w2"] = (hist["SB_0"] + hist["SB_1"]) / (hist["PA_0"] + hist["PA_1"])
    pool["model_weight"] = 1.0  # counting targets are unweighted (protocol §7)

    nxt = H[["mlbam_id", "season", "HR", "SB", "PA"]].copy()
    nxt["season"] -= 1
    pool = pool.merge(nxt.rename(columns={"HR": "HR_T", "SB": "SB_T", "PA": "PA_T"}), on=["mlbam_id", "season"], how="left")
    pool["returned"] = pool["PA_T"].notna() & (pool["PA_T"] > 0)
    for c in ("HR_T", "SB_T", "PA_T"):
        pool[c] = pool[c].fillna(0.0)
    sc = np.where(pool["season"] + 1 == 2020, Q.COVID, 1.0)
    pool["y_hr"] = pool["HR_T"] * sc
    pool["y_sb"] = pool["SB_T"] * sc
    pool["outcome_season"] = pool["season"] + 1
    pool["group"] = "hitter"
    return pool, seasons_panel


def build_pitchers(P: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    lab = F.load_labeled("pitching_fip")
    lab = lab.drop(columns=[c for c in lab.columns if c.startswith("y_") or c == "target_season"])
    elig = F.year_t_eligible("pitching_fip", lab)  # original rule, on the original panel's IP column
    # replace the panel's ".1/.2" IP notation with outs/3 (protocol §2)
    ipm = P[["mlbam_id", "season", "IP"]].rename(columns={"IP": "ip_outs"})
    lab = lab.merge(ipm, on=["mlbam_id", "season"], how="left", validate="one_to_one")
    lab["ip_panel_notation"] = lab["ip"]
    lab["ip"] = lab["ip_outs"].fillna(lab["ip"])
    seasons_panel = lab.copy()
    pool = lab[elig.to_numpy() & lab.season.between(2015, 2025).to_numpy()].reset_index(drop=True)

    P = P.copy()
    P["BBH"] = P["BB"] + P["H"]
    hist = history(pool, P, ["IP", "ER", "BBH", "GS", "G"])
    w = (3, 2, 1)
    lg_er = wlg(pool.season, league(P, "ER", "IP"), w)
    lg_wh = wlg(pool.season, league(P, "BBH", "IP"), w)
    pool["age_c2"] = (pool["age"] - 28.0) ** 2
    pool["ip_t"], pool["ip_lag1"] = hist["IP_0"], hist["IP_1"]
    pool["ip_marcel"] = 0.5 * hist["IP_0"] + 0.1 * hist["IP_1"] + np.where(pool["starter_role"].astype(float) >= 0.5, 60.0, 25.0)
    pool["era_m3"] = 9.0 * marcel(hist, "ER", "IP", w, 120.0, lg_er)
    pool["whip_m3"] = marcel(hist, "BBH", "IP", w, 120.0, lg_wh)
    pool["era_t"] = 9.0 * hist["ER_0"] / hist["IP_0"]
    pool["whip_t"] = hist["BBH_0"] / hist["IP_0"]
    pool["era_w2"] = 9.0 * (hist["ER_0"] + hist["ER_1"]) / (hist["IP_0"] + hist["IP_1"])
    pool["whip_w2"] = (hist["BBH_0"] + hist["BBH_1"]) / (hist["IP_0"] + hist["IP_1"])
    pool["model_weight"] = pool["ip_t"]  # IP in the feature season (forecast-time information)

    nxt = P[["mlbam_id", "season", "IP", "ER", "BBH"]].copy()
    nxt["season"] -= 1
    pool = pool.merge(nxt.rename(columns={"IP": "IP_T", "ER": "ER_T", "BBH": "BBH_T"}), on=["mlbam_id", "season"], how="left")
    for c in ("IP_T", "ER_T", "BBH_T"):
        pool[c] = pool[c].fillna(0.0)
    ok = pool["IP_T"] >= Q.RATIO_FLOOR_IP
    pool["y_era"] = np.where(ok, 9.0 * pool["ER_T"] / pool["IP_T"].where(ok), np.nan)
    pool["y_whip"] = np.where(ok, pool["BBH_T"] / pool["IP_T"].where(ok), np.nan)
    pool["ratio_cohort"] = ok
    pool["returned"] = pool["IP_T"] > 0
    pool["outcome_season"] = pool["season"] + 1
    pool["group"] = "pitcher"
    return pool, seasons_panel


def upstream(pool: pd.DataFrame, group: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Selection-honest upstream forecasts (protocol §9) and the older window-T construction (sensitivity)."""
    up = pd.read_parquet(F.LOCAL / "out_of_time_upstream_forecasts.parquet")
    up = up[up.target.isin(Q.UP_TARGETS[group])]
    # B0 forecasts for a feature season do not depend on the window (same baseline, same training rows): verify
    b0 = up[up.model == "B0"].pivot_table(index=["target", "feature_season", "mlbam_id"], columns="window_T", values="forecast")
    spread = (b0.max(axis=1) - b0.min(axis=1)).max()
    assert spread < 1e-9, f"B0 forecasts differ across windows: {spread}"
    honest_adm = up[(up.model == "ADM") & (up.window_T == up.feature_season + 1)]
    honest_b0 = up[(up.model == "B0") & (up.window_T == 2021) & (up.feature_season + 1 <= 2020)]
    honest = pd.concat([honest_adm, honest_b0])
    assert not honest.duplicated(["target", "feature_season", "mlbam_id"]).any()
    wide = honest.pivot_table(index=["mlbam_id", "feature_season"], columns="target", values="forecast").reset_index()
    wide.columns = ["mlbam_id", "season", *[f"up_{c}" for c in wide.columns[2:]]]
    out = pool.merge(wide, on=["mlbam_id", "season"], how="left", validate="one_to_one")
    old = up[up.model == "ADM"][["target", "window_T", "feature_season", "mlbam_id", "forecast"]].assign(group=group)
    return out, old


def eligibility(hit_cols: set, pit_cols: set, hit_pool: pd.DataFrame, pit_pool: pd.DataFrame) -> pd.DataFrame:
    alias = {"hr": {"home_run", "hr_mlb", "hr_vs_lhp", "hr_vs_rhp"}, "sb": {"sb", "sb_rate"}, "era": {"era", "era_mlb"}, "whip": {"whip", "whip_mlb"}}
    hist_deriv = {"hr": {"iso", "slg", "ops", "woba", "woba_lag1", "woba_w2", "woba_w3", "woba_yoy", "woba_z", "woba_x_age", "wrc_plus"},
                  "sb": {"sb_attempts", "attempt_rate", "sb_pct", "cs", "steal_rv_rate"}, "era": set(), "whip": set()}
    fam_ok = {"hr": {"outcome", "expected", "plate_discipline", "contact_ability", "contact_quality", "power", "batted_ball", "platoon"},
              "sb": {"speed", "stealing", "advancement", "history", "plate_discipline", "contact_ability", "expected"},
              "era": None, "whip": None}
    sb_outcome_ok = {"avg", "obp", "babip"}
    rows = []
    for t in Q.TARGETS:
        if Q.GROUP[t] == "hitter":
            specs = list(BASERUNNING_FEATURES) + list(HITTER_FEATURES) if t == "sb" else list(HITTER_FEATURES)
            pool, cols = hit_pool, hit_cols
        else:
            specs, pool, cols = list(PITCHER_FEATURES), pit_pool, pit_cols
        seen = set()
        for s in specs:
            if s.name in seen:
                continue
            seen.add(s.name)
            status, reason = "evaluated", ""
            cov = float(pool[s.name].notna().mean()) if s.name in pool.columns else 0.0
            if s.name.startswith("y_") or s.name == "target_season":
                status, reason = "excluded_leakage", "outcome-year column"
            elif s.name in Q.BF[t]:
                status, reason = "excluded_baseline_member", "already in the category-history baseline"
            elif s.name in alias[t]:
                status, reason = "excluded_target_alias", "the target's own history in another form (baseline information)"
            elif s.role in ("demographic", "environment"):
                status, reason = "excluded_context_role", f"{s.role} role: the original engine labels it Context regardless of evidence"
            elif fam_ok[t] is not None and s.family not in fam_ok[t]:
                status, reason = "excluded_family_screen", f"family '{s.family}' is outside the a priori relevance screen for {t.upper()}"
            elif t == "sb" and s.family == "outcome" and s.name not in sb_outcome_ok:
                status, reason = "excluded_family_screen", "SB screen keeps only on-base outcome forms (avg, obp, babip)"
            elif s.name not in cols or cov == 0.0:
                status, reason = "excluded_infeasible", "column absent or 100% missing in the pool"
            rows.append({"target": t, "metric": s.name, "family": s.family, "role": s.role, "process": bool(s.process),
                         "status": status, "reason": reason, "history_derivative": s.name in hist_deriv[t],
                         "pool_coverage": round(cov, 3), "description": s.description})
        # every other catalog metric of the same player type gets an explicit status (complete metric x target matrix)
        scope = ([("wOBA (hitting)", HITTER_FEATURES), ("baserunning", BASERUNNING_FEATURES), ("fielding", DEFENSE_FEATURES), ("hitter WAR", WAR_HITTER_FEATURES)]
                 if Q.GROUP[t] == "hitter" else [("FIP (pitching)", PITCHER_FEATURES), ("pitcher WAR", WAR_PITCHER_FEATURES)])
        pool_desc = {"hr": "wOBA (hitting) catalog", "sb": "baserunning and wOBA (hitting) catalogs", "era": "FIP (pitching) catalog", "whip": "FIP (pitching) catalog"}[t]
        for cat, fs in scope:
            for sp in fs:
                if sp.name in seen:
                    continue
                seen.add(sp.name)
                cov = float(pool[sp.name].notna().mean()) if sp.name in pool.columns else 0.0
                rows.append({"target": t, "metric": sp.name, "family": sp.family, "role": sp.role, "process": bool(sp.process), "status": "excluded_catalog_scope",
                             "reason": f"belongs to the original {cat} catalog; the {t.upper()} candidate pool uses the {pool_desc} (protocol §6)",
                             "history_derivative": False, "pool_coverage": round(cov, 3), "description": sp.description})
        for extra, fam in ((("max_ev", "contact_quality"),) if t == "hr" else (("xfip", "outcome"), ("siera", "outcome")) if Q.GROUP[t] == "pitcher" else ()):
            cov = float(pool[extra].notna().mean()) if extra in pool.columns else 0.0
            rows.append({"target": t, "metric": extra, "family": fam, "role": "skill", "process": False, "status": "excluded_infeasible",
                         "reason": f"domain addition considered; column {'absent' if extra not in pool.columns else 'present but 100% missing'} in the pool",
                         "history_derivative": False, "pool_coverage": round(cov, 3), "description": "domain addition (not in original catalog)"})
    return pd.DataFrame(rows)


def main():
    H, P = FB01.raw_tables()
    hit, hit_seasons = build_hitters(H)
    pit, pit_seasons = build_pitchers(P)
    hit, old_h = upstream(hit, "hitter")
    pit, old_p = upstream(pit, "pitcher")

    # ---- leakage guards (protocol §3)
    for d in (hit, pit):
        feats_bf = sorted({c for t in Q.TARGETS for c in Q.BF[t] + Q.BF2[t] if c in d.columns})
        assert not [c for c in feats_bf if c.startswith("y_")]
        assert d[feats_bf].notna().all().all(), d[feats_bf].isna().sum()[lambda s: s > 0]
    assert hit.loc[hit.outcome_season == 2020, "y_hr"].ge(0).all()
    assert (pit.loc[pit.ratio_cohort, "IP_T"] >= Q.RATIO_FLOOR_IP).all() and pit.loc[~pit.ratio_cohort, "y_era"].isna().all()
    assert not hit.duplicated(["mlbam_id", "season"]).any() and not pit.duplicated(["mlbam_id", "season"]).any()

    hit.to_parquet(Q.sample_path("hitter"), index=False)
    pit.to_parquet(Q.sample_path("pitcher"), index=False)
    hit_seasons.to_parquet(Q.seasons_path("hitter"), index=False)
    pit_seasons.to_parquet(Q.seasons_path("pitcher"), index=False)
    pd.concat([old_h, old_p]).to_parquet(Q.LOCAL / "upstream_old.parquet", index=False)

    elig = eligibility(set(hit.columns), set(pit.columns), hit, pit)
    elig.to_csv(Q.DATA_OUT / "metric_target_eligibility.csv", index=False)

    reg = [{"target": t, "label": Q.LABEL[t], "unit": Q.UNITS[t], "player_group": Q.GROUP[t],
            "definition": {"hr": "home runs, season total", "sb": "stolen bases, season total", "era": "9 x ER / IP (IP = outs/3)",
                           "whip": "(BB + H) / IP; BB includes intentional walks; HBP excluded"}[t],
            "cohort": "hitters with PA >= 150 in feature season" if Q.GROUP[t] == "hitter" else "pitchers meeting the original FIP year-t IP rule",
            "missing_policy": "0 if no MLB appearance in outcome season" if Q.GROUP[t] == "hitter" else "undefined if IP < 20 in outcome season (excluded from accuracy cohort; attrition analysed)",
            "weights": "unweighted" if Q.GROUP[t] == "hitter" else "IP in feature season",
            "baseline_BF": ",".join(Q.BF[t]), "baseline_A2": ",".join(Q.BF2[t]), "primary_bridge": Q.PRIMARY_UP[t],
            "n_candidates_evaluated": int(((elig.target == t) & (elig.status == "evaluated")).sum())} for t in Q.TARGETS]
    pd.DataFrame(reg).to_csv(Q.DATA_OUT / "target_registry_new.csv", index=False)

    man = []
    for grp, d in (("hitter", hit), ("pitcher", pit)):
        for T, g in d.groupby("outcome_season"):
            r = {"player_group": grp, "outcome_season": int(T), "pool_rows": len(g), "returned_share": round(float(g.returned.mean()), 3),
                 "status": "primary" if 2021 <= T <= 2025 else ("retrospective exploratory" if T == 2026 else "training only")}
            if grp == "hitter":
                r.update(zero_hr_share=round(float((g.y_hr == 0).mean()), 3), zero_sb_share=round(float((g.y_sb == 0).mean()), 3),
                         mean_hr=round(float(g.y_hr.mean()), 2), mean_sb=round(float(g.y_sb.mean()), 2))
            else:
                r.update(ratio_cohort_rows=int(g.ratio_cohort.sum()), attrition_share_ip_lt_20=round(float((~g.ratio_cohort).mean()), 3),
                         ip_weighted_era=round(float(np.average(g.y_era.dropna(), weights=g.loc[g.ratio_cohort, "IP_T"])), 3) if g.ratio_cohort.any() else None)
            for u in Q.UP_ALL[grp]:
                r[f"cov_{u}"] = round(float(g[u].notna().mean()), 3)
            man.append(r)
    pd.DataFrame(man).to_csv(Q.DATA_OUT / "cohort_manifest.csv", index=False)
    pd.DataFrame([{"file": str(p.relative_to(F.PSL_ROOT) if str(p).startswith(str(F.PSL_ROOT)) else p.relative_to(Q.REPO)), "sha256": Q.sha256(p), "bytes": p.stat().st_size} for p in INPUTS]).to_csv(Q.DATA_OUT / "input_hashes.csv", index=False)
    print(elig.groupby(["target", "status"]).size().unstack(fill_value=0).to_string())
    print(pd.DataFrame(man).to_string(index=False))


if __name__ == "__main__":
    main()
