"""TQ step 4: inference (protocol §10, §13).

Outputs (aggregate; committed)
  results/nested_target_model_comparisons.csv   every comparison: pooled 2021-2025 paired player-cluster bootstrap, Holm/BH
  results/direct_vs_bridge_vs_hybrid.csv        primary comparisons + hybrid, with season-level descriptors and verdicts
  results/per_year.csv                          RMSE/MAE per target x model x outcome season (2021-2026)
  results/uncertainty.csv                       season-level: per-season delta %, seasons improved, LOSO, t-interval
  results/units_interpretation.csv              baseball-unit translation: errors, forecast shifts, helped/hurt shares
  results/attrition.csv                         ERA/WHIP participation attrition and selection diagnostics
  results/retrospective_2026.csv                2026 descriptive comparisons (no p-values)
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

import tq_lib as Q

PRIMARY = [("C", "A"), ("B", "A"), ("C", "B")]
SECONDARY = [("D", "C"), ("D", "B"), ("B_all", "A"), ("KS_ridge", "C"), ("KS_ridge_tuned", "C"), ("KS_enet", "C"), ("KS_lgbm", "C"), ("A2", "A")]
DESCRIPTIVE = [("D", "A"), ("KS_enet", "A"), ("KS_lgbm", "A")]
SENSITIVITY = [("C|alpha1", "A|alpha1"), ("B|alpha1", "A|alpha1"), ("C|alpha1", "B|alpha1"), ("D|alpha1", "C|alpha1"), ("B_old", "A"),
               ("C|train2015", "A|train2015"), ("C|no2020", "A|no2020"), ("B|no2020", "A|no2020"), ("C|no2020", "B|no2020")]
NAMES = {"A": "category-history baseline (BF)", "A2": "simple two-year baseline", "B": "two-stage bridge (BF + original-target forecast)",
         "B_all": "full bridge (BF + all same-group original-target forecasts)", "C": "direct admission (BF + admitted metrics)",
         "D": "hybrid (BF + forecast + admitted metrics)", "KS_ridge": "all candidates, ridge alpha=1", "KS_ridge_tuned": "all candidates, tuned ridge",
         "KS_enet": "all candidates, tuned elastic net", "KS_lgbm": "all candidates, tuned LightGBM", "B_old": "bridge, older window-T construction"}


def wide(P: pd.DataFrame, target: str, years: list[int]) -> pd.DataFrame:
    d = P[(P.target == target) & P.window_T.isin(years)]
    W = d.pivot_table(index=["window_T", "mlbam_id", "season"], columns="model_id", values="pred").reset_index()
    base = d[d.model_id == "A"][["window_T", "mlbam_id", "season", "y", "w", "ip_T", "outcome_season"]]
    W = W.merge(base, on=["window_T", "mlbam_id", "season"], how="left", validate="one_to_one")
    return W[W.y.notna()].reset_index(drop=True)


def season_level(W: pd.DataFrame, a: str, b: str, wcol: str = "w") -> dict:
    per = []
    for T, g in W.groupby("outcome_season"):
        ra, rb = Q.wrmse(g.y, g[a], g[wcol]), Q.wrmse(g.y, g[b], g[wcol])
        per.append({"season": int(T), "n": len(g), "rmse_a": ra, "rmse_b": rb, "delta": ra - rb, "delta_pct": 100 * (ra - rb) / rb})
    per = pd.DataFrame(per)
    loso = []
    for T in per.season:
        g = W[W.outcome_season != T]
        rb = Q.wrmse(g.y, g[b], g[wcol])
        loso.append(100 * (Q.wrmse(g.y, g[a], g[wcol]) - rb) / rb)
    k = len(per)
    m, sd = per.delta_pct.mean(), per.delta_pct.std(ddof=1)
    half = stats.t.ppf(0.975, k - 1) * sd / np.sqrt(k) if k > 1 else np.nan
    return {"per_season": per, "seasons_improved": int((per.delta < 0).sum()), "n_seasons": k,
            "season_mean_delta_pct": m, "season_t_low_pct": m - half, "season_t_high_pct": m + half,
            "loso_min_pct": float(np.min(loso)), "loso_max_pct": float(np.max(loso)),
            "per_season_str": "; ".join(f"{int(r.season)}: {r.delta_pct:+.2f}%" for r in per.itertuples())}


def units(W: pd.DataFrame, a: str, b: str) -> dict:
    shift = (W[a] - W[b])
    ea, eb = (W.y - W[a]).abs(), (W.y - W[b]).abs()
    helped, hurt = (ea < eb - 1e-12), (ea > eb + 1e-12)
    return {"abs_shift_median": float(shift.abs().median()), "abs_shift_q25": float(shift.abs().quantile(0.25)),
            "abs_shift_q75": float(shift.abs().quantile(0.75)), "abs_shift_p90": float(shift.abs().quantile(0.9)),
            "abs_shift_max": float(shift.abs().max()), "mean_signed_shift": float(shift.mean()),
            "share_helped": float(helped.mean()), "share_hurt": float(hurt.mean()), "share_unchanged": float(1 - helped.mean() - hurt.mean()),
            "mean_abs_error_change_when_helped": float((ea - eb)[helped].mean()) if helped.any() else np.nan,
            "mean_abs_error_change_when_hurt": float((ea - eb)[hurt].mean()) if hurt.any() else np.nan}


def compare(W: pd.DataFrame, target: str, a: str, b: str, family: str, wcol: str = "w", tag: str = "") -> dict:
    r = Q.paired_bootstrap(W.rename(columns={wcol: "_w"}), a, b, w="_w")
    sl = season_level(W, a, b, wcol)
    return {"target": target, "comparison": f"{a} vs {b}", "model_a": a, "model_b": b, "model_a_name": NAMES.get(a.split("|")[0], a),
            "model_b_name": NAMES.get(b.split("|")[0], b), "family": family, "variant": tag or "main", "unit": Q.UNITS[target],
            "years": "2021-2025", **r, "seasons_improved": sl["seasons_improved"], "n_seasons": sl["n_seasons"],
            "season_mean_delta_pct": sl["season_mean_delta_pct"], "season_t_low_pct": sl["season_t_low_pct"], "season_t_high_pct": sl["season_t_high_pct"],
            "loso_min_pct": sl["loso_min_pct"], "loso_max_pct": sl["loso_max_pct"], "per_season": sl["per_season_str"],
            "ci_type": "95% paired player-cluster bootstrap (2,000 draws), pooled 2021-2025 rows",
            "weights": {"w": "unweighted" if Q.GROUP[target] == "hitter" else "IP in feature season", "ip_T": "realised IP in outcome season"}[wcol]}


def verdict(row) -> str:
    if row["p_adj"] < 0.05:
        return "adds information (player level)" if row["delta_rmse"] < 0 else "worse (player level)"
    return "no detectable difference"


def main():
    P = pd.read_parquet(Q.LOCAL / "predictions.parquet")
    rows, units_rows, per_year, unc = [], [], [], []
    for t in Q.TARGETS:
        W = wide(P, t, Q.OUTER)
        for fam, pairs in (("primary", PRIMARY), ("secondary", SECONDARY), ("descriptive", DESCRIPTIVE), ("sensitivity", SENSITIVITY)):
            for a, b in pairs:
                rows.append(compare(W, t, a, b, fam))
                if fam == "primary" or (a, b) in (("D", "A"), ("D", "C")):
                    units_rows.append({"target": t, "comparison": f"{a} vs {b}", "unit": Q.UNITS[t], "n_rows": len(W),
                                       "rmse_b": Q.wrmse(W.y, W[b], W.w), "rmse_a": Q.wrmse(W.y, W[a], W.w),
                                       "mae_b": float(np.average((W.y - W[b]).abs(), weights=W.w)), "mae_a": float(np.average((W.y - W[a]).abs(), weights=W.w)),
                                       "outcome_mean": float(np.average(W.y, weights=W.w)), "outcome_sd": float(np.sqrt(np.cov(W.y, aweights=W.w))),
                                       **units(W, a, b)})
                if fam == "primary":
                    sl = season_level(W, a, b)
                    for r in sl["per_season"].itertuples():
                        unc.append({"target": t, "comparison": f"{a} vs {b}", "season": r.season, "n": r.n, "delta": r.delta, "delta_pct": r.delta_pct})
        if Q.GROUP[t] == "pitcher":  # realised-IP weights and IP >= 50 (protocol §10.6, §13)
            for a, b in PRIMARY:
                rows.append(compare(W, t, a, b, "sensitivity", wcol="ip_T", tag="realised-IP weights"))
                rows.append(compare(W[W.ip_T >= 50].reset_index(drop=True), t, a, b, "sensitivity", tag="IP >= 50 cohort"))
        W6 = wide(P, t, Q.WINDOWS)
        for mid in sorted(P[P.target == t].model_id.unique()):
            for T, g in W6.groupby("outcome_season"):
                per_year.append({"target": t, "model_id": mid, "outcome_season": int(T), "n": len(g), "wrmse": Q.wrmse(g.y, g[mid], g.w),
                                 "mae": float(np.average((g.y - g[mid]).abs(), weights=g.w)),
                                 "tier": "retrospective 2026 (exploratory)" if T == 2026 else "nested historical"})
    C = pd.DataFrame(rows)
    C["p_adj"] = np.nan
    C["adjustment"] = ""
    prim = C.family.eq("primary") & C.variant.eq("main")
    C.loc[prim, "p_adj"] = Q.holm(C.loc[prim, "p_two_sided"]).to_numpy()
    C.loc[prim, "adjustment"] = "Holm over 12 primary comparisons"
    for t in Q.TARGETS:
        sec = C.family.eq("secondary") & C.target.eq(t)
        C.loc[sec, "p_adj"] = Q.bh(C.loc[sec, "p_two_sided"]).to_numpy()
        C.loc[sec, "adjustment"] = "Benjamini-Hochberg within target (8 secondary)"
    other = ~(prim | C.family.eq("secondary"))
    C.loc[other, "adjustment"] = "none (descriptive or sensitivity; not a confirmatory test)"
    C["verdict"] = [verdict(r) if r.family in ("primary", "secondary") else "" for _, r in C.iterrows()]
    C["tier"] = "new retrospective direct fantasy-target evaluation (2021-2025)"
    C.to_csv(Q.RESULTS / "nested_target_model_comparisons.csv", index=False)

    keep = ["target", "comparison", "model_a_name", "model_b_name", "unit", "n_rows", "n_players", "rmse_b", "rmse_a", "delta_rmse", "delta_pct",
            "ci_low_pct", "ci_high_pct", "delta_mae", "mae_ci_low", "mae_ci_high", "p_two_sided", "p_adj", "adjustment", "verdict",
            "seasons_improved", "season_t_low_pct", "season_t_high_pct", "loso_min_pct", "loso_max_pct", "per_season"]
    D = C[(C.variant == "main") & (C.family.isin(["primary"]) | C.comparison.isin(["D vs C", "D vs B", "D vs A"]))][keep]
    D.to_csv(Q.RESULTS / "direct_vs_bridge_vs_hybrid.csv", index=False)
    pd.DataFrame(per_year).to_csv(Q.RESULTS / "per_year.csv", index=False)
    pd.DataFrame(unc).to_csv(Q.RESULTS / "uncertainty.csv", index=False)
    pd.DataFrame(units_rows).to_csv(Q.RESULTS / "units_interpretation.csv", index=False)

    # ---- attrition (ERA/WHIP)
    s = Q.load_sample("pitcher")
    a_pred = P[(P.target == "era") & (P.model_id == "A")][["mlbam_id", "season", "pred"]].rename(columns={"pred": "era_A"})
    w_pred = P[(P.target == "whip") & (P.model_id == "A")][["mlbam_id", "season", "pred"]].rename(columns={"pred": "whip_A"})
    s = s.merge(a_pred, on=["mlbam_id", "season"], how="inner").merge(w_pred, on=["mlbam_id", "season"], how="inner")
    att = []
    for T, g in s.groupby("outcome_season"):
        ret, gone = g[g.ratio_cohort], g[~g.ratio_cohort]
        att.append({"outcome_season": int(T), "pool": len(g), "ip_ge_20": len(ret), "attrition_share": len(gone) / len(g),
                    "no_mlb_innings_share": float((g.IP_T == 0).mean()),
                    "mean_A_forecast_era_retained": ret.era_A.mean(), "mean_A_forecast_era_attrited": gone.era_A.mean(),
                    "mean_A_forecast_whip_retained": ret.whip_A.mean(), "mean_A_forecast_whip_attrited": gone.whip_A.mean(),
                    "starter_share_retained": ret.starter_role.astype(float).mean(), "starter_share_attrited": gone.starter_role.astype(float).mean(),
                    "mean_age_retained": ret.age.mean(), "mean_age_attrited": gone.age.mean()})
    pd.DataFrame(att).to_csv(Q.RESULTS / "attrition.csv", index=False)

    # ---- 2026 retrospective, descriptive only
    r26 = []
    for t in Q.TARGETS:
        W = wide(P, t, [2026])
        for a, b in PRIMARY + [("D", "A"), ("KS_enet", "C"), ("KS_lgbm", "C")]:
            r = Q.paired_bootstrap(W, a, b)
            r26.append({"target": t, "comparison": f"{a} vs {b}", "unit": Q.UNITS[t], "outcome_season": 2026,
                        **{k: r[k] for k in ("rmse_a", "rmse_b", "delta_rmse", "delta_pct", "ci_low_pct", "ci_high_pct", "delta_mae", "n_rows", "n_players")},
                        "ci_type": "95% paired player-cluster bootstrap, 2026 rows only", "p_value": "not reported (exploratory; season already played)",
                        "tier": "retrospective 2026 (exploratory)"})
    pd.DataFrame(r26).to_csv(Q.RESULTS / "retrospective_2026.csv", index=False)

    show = C[C.family.eq("primary") & C.variant.eq("main")][["target", "comparison", "rmse_b", "delta_rmse", "delta_pct", "ci_low_pct", "ci_high_pct", "p_two_sided", "p_adj", "seasons_improved", "verdict"]]
    print(show.round(4).to_string(index=False))
    print(C[C.family.eq("secondary")][["target", "comparison", "delta_pct", "ci_low_pct", "ci_high_pct", "p_adj", "verdict"]].round(3).to_string(index=False))
    print(pd.DataFrame(r26)[["target", "comparison", "delta_pct", "ci_low_pct", "ci_high_pct", "n_rows"]].round(3).to_string(index=False))


if __name__ == "__main__":
    main()
