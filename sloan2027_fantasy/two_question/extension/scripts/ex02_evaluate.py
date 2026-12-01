"""Extension evaluation (protocol_extension_v1.md §3-§5): E1, E2 (fixed combinations) and E3 metrics, inference and the decision gate.

Inputs: local/two_question/predictions.parquet (existing forecasts A, B, C, D, KS_enet, KS_lgbm; never refitted),
        local/extension/predictions_e1.parquet (E1a, E1b for HR and SB).
COMB2 = (C + KS_enet)/2 and COMB3 = (C + KS_enet + KS_lgbm)/3 are computed row by row (no estimated weights).
Inference uses the tq04 implementation (tq_lib.paired_bootstrap: paired player-cluster bootstrap, 2,000 draws, seed 42).

Outputs (extension/results/): ex_comparisons.csv, ex_gate.csv, ex_retrospective_2026.csv, ex_calibration.csv, ex_per_season.csv,
ex_ranking_spearman.csv, ex_decision_value.csv, ex_decision_value_summary.csv; local/extension/predictions_all.parquet
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

EXT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(EXT.parent / "experiments"))
import tq_lib as Q  # noqa: E402
import tq04_inference as T4  # noqa: E402  (wide, compare, season_level: the Question 2 inference code)

RES = EXT / "results"
LOCAL_EXT = Q.REPO / "local" / "extension"
BASE_MODELS = ["A", "B", "C", "D", "KS_enet", "KS_lgbm"]
NEW = {"hr": ["E1a", "E1b", "COMB2", "COMB3"], "sb": ["E1a", "E1b", "COMB2", "COMB3"], "era": ["COMB2", "COMB3"], "whip": ["COMB2", "COMB3"]}
CONFIRMATORY = [("hr", "E1b", "C"), ("sb", "E1b", "C"), ("era", "COMB2", "KS_enet"), ("era", "COMB2", "C"),
                ("whip", "COMB2", "KS_enet"), ("whip", "COMB2", "C"), ("hr", "COMB2", "C"), ("sb", "COMB2", "C")]
TOPN = {"hitter": 150, "pitcher": 100}
T4.NAMES.update({"E1a": "PA x rate, rate from category history", "E1b": "PA x rate, rate with admitted metrics",
                 "COMB2": "equal-weight average of C and KS_enet", "COMB3": "equal-weight average of C, KS_enet and KS_lgbm"})


def all_predictions() -> pd.DataFrame:
    P = pd.read_parquet(Q.LOCAL / "predictions.parquet")
    P = P[P.model_id.isin(BASE_MODELS)]
    E = pd.read_parquet(LOCAL_EXT / "predictions_e1.parquet")[P.columns]
    key = ["target", "window_T", "mlbam_id", "season"]
    W = P.pivot_table(index=key, columns="model_id", values="pred").reset_index()
    combs = []
    for mid, parts in (("COMB2", ["C", "KS_enet"]), ("COMB3", ["C", "KS_enet", "KS_lgbm"])):
        c = W[key].copy()
        c["pred"] = W[parts].mean(axis=1)
        c["model_id"] = mid
        combs.append(c)
    meta = P[P.model_id == "A"][[*key, "outcome_season", "y", "w", "ip_T"]]
    C = pd.concat(combs, ignore_index=True).merge(meta, on=key, how="left", validate="many_to_one")[P.columns]
    out = pd.concat([P, E, C], ignore_index=True)
    assert not out.duplicated([*key, "model_id"]).any()
    return out


def calibration(W: pd.DataFrame, m: str) -> dict:
    y, p, w = W.y.to_numpy(float), W[m].to_numpy(float), W.w.to_numpy(float)
    mp, my = np.average(p, weights=w), np.average(y, weights=w)
    slope = np.sum(w * (p - mp) * (y - my)) / np.sum(w * (p - mp) ** 2)
    return {"mean_error_y_minus_pred": float(my - mp), "ols_slope_y_on_pred": float(slope), "ols_intercept": float(my - slope * mp),
            "rmse": Q.wrmse(y, p, w), "mae": float(np.average(np.abs(y - p), weights=w)), "mean_outcome": float(my), "mean_forecast": float(mp)}


def z(x: pd.Series) -> pd.Series:
    return (x - x.mean()) / x.std(ddof=0)


def decision(P: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """tq05's selection exercise, unchanged formulas, extended to the new policies."""
    hs, ps = Q.load_sample("hitter"), Q.load_sample("pitcher")
    pol = {"hitter": [*BASE_MODELS, "E1a", "E1b", "COMB2", "COMB3"], "pitcher": [*BASE_MODELS, "COMB2", "COMB3"]}
    rows = []
    for T in Q.OUTER:
        h = hs[hs.season == T - 1][["mlbam_id", "season", "y_hr", "y_sb"]].copy()
        p = ps[ps.season == T - 1][["mlbam_id", "season", "ip_marcel", "ip_t", "era_t", "whip_t", "IP_T", "ER_T", "BBH_T"]].copy()
        era_ref = 9 * (p.era_t * p.ip_t / 9).sum() / p.ip_t.sum()
        whip_ref = (p.whip_t * p.ip_t).sum() / p.ip_t.sum()
        h["real"] = z(h.y_hr) + z(h.y_sb)
        p["runs_saved"] = era_ref * p.IP_T / 9 - p.ER_T
        p["baserunners_saved"] = whip_ref * p.IP_T - p.BBH_T
        p["real"] = z(p.runs_saved) + z(p.baserunners_saved)
        for grp in ("hitter", "pitcher"):
            for m in pol[grp]:
                g = P[(P.window_T == T) & (P.model_id == m)]
                if grp == "hitter":
                    d = h.merge(g[g.target == "hr"][["mlbam_id", "pred"]].rename(columns={"pred": "hr_hat"}), on="mlbam_id") \
                         .merge(g[g.target == "sb"][["mlbam_id", "pred"]].rename(columns={"pred": "sb_hat"}), on="mlbam_id")
                    d["proj"] = z(d.hr_hat) + z(d.sb_hat)
                    assert len(d) == len(h)
                else:
                    d = p.merge(g[g.target == "era"][["mlbam_id", "pred"]].rename(columns={"pred": "era_hat"}), on="mlbam_id") \
                         .merge(g[g.target == "whip"][["mlbam_id", "pred"]].rename(columns={"pred": "whip_hat"}), on="mlbam_id")
                    d["proj"] = z((era_ref - d.era_hat) * d.ip_marcel / 9) + z((whip_ref - d.whip_hat) * d.ip_marcel)
                    assert len(d) == len(p)
                top = d.nlargest(TOPN[grp], "proj")
                rows.append({"outcome_season": T, "group": grp, "policy": m, "pool": len(d), "top_n": TOPN[grp],
                             "realised_value_selected": float(top.real.sum()),
                             "spearman_proj_vs_realised": float(stats.spearmanr(d.proj, d.real).statistic),
                             **({"realised_hr_selected": float(top.y_hr.sum()), "realised_sb_selected": float(top.y_sb.sum())} if grp == "hitter" else
                                {"realised_runs_saved_selected": float(top.runs_saved.sum()), "realised_ip_selected": float(top.IP_T.sum())})})
    D = pd.DataFrame(rows)
    D["tier"] = "illustrative selection-ranking exercise (no ADP, positions or replacement level); retrospective"
    summ = []
    for grp in ("hitter", "pitcher"):
        for ref in ("A", "C"):
            a = D[(D.group == grp) & (D.policy == ref)].set_index("outcome_season")
            for m in pol[grp]:
                if m == ref:
                    continue
                g = D[(D.group == grp) & (D.policy == m)].set_index("outcome_season")
                diff = g.realised_value_selected - a.realised_value_selected
                k, mu, sd = len(diff), diff.mean(), diff.std(ddof=1)
                half = stats.t.ppf(0.975, k - 1) * sd / np.sqrt(k)
                summ.append({"group": grp, "policy": m, "vs": ref, "mean_diff_realised_value": mu, "t_low": mu - half, "t_high": mu + half,
                             "seasons_better": int((diff > 0).sum()), "seasons_worse": int((diff < 0).sum()),
                             "per_season_diff": "; ".join(f"{s}: {v:+.2f}" for s, v in diff.items()),
                             "mean_spearman_policy": g.spearman_proj_vs_realised.mean(), "mean_spearman_ref": a.spearman_proj_vs_realised.mean(),
                             "interval": "t-interval over 5 season differences (4 df); descriptive", "family": "exploratory"})
    return D, pd.DataFrame(summ)


def main():
    P = all_predictions()
    P.to_parquet(LOCAL_EXT / "predictions_all.parquet", index=False)
    comps, r26, cal, per, rank = [], [], [], [], []
    for t in Q.TARGETS:
        W = T4.wide(P, t, Q.OUTER)
        W26 = T4.wide(P, t, [2026])
        models = [*BASE_MODELS, *NEW[t]]
        for a, b in [(x[1], x[2]) for x in CONFIRMATORY if x[0] == t]:
            comps.append({**T4.compare(W, t, a, b, "confirmatory"), "protocol": "pre-specified (retrospective)"})
            r = Q.paired_bootstrap(W26, a, b)
            r26.append({"target": t, "comparison": f"{a} vs {b}", "family": "confirmatory (2026 descriptive)",
                        **{k: r[k] for k in ("rmse_a", "rmse_b", "delta_rmse", "delta_pct", "ci_low_pct", "ci_high_pct", "n_rows", "n_players")},
                        "p_value": "not reported (2026 already played; descriptive)"})
        conf_pairs = {(x[1], x[2]) for x in CONFIRMATORY if x[0] == t}
        for a in NEW[t]:
            for b in ("A", "C", "KS_enet"):
                if (a, b) not in conf_pairs:
                    comps.append({**T4.compare(W, t, a, b, "exploratory"), "protocol": "exploratory (retrospective)"})
        for m in models:
            cal.append({"target": t, "model_id": m, "years": "2021-2025", "n_rows": len(W), **calibration(W, m)})
            for T, g in W.groupby("outcome_season"):
                per.append({"target": t, "model_id": m, "outcome_season": int(T), "n": len(g), "rmse": Q.wrmse(g.y, g[m], g.w),
                            "mae": float(np.average((g.y - g[m]).abs(), weights=g.w))})
                rank.append({"target": t, "model_id": m, "outcome_season": int(T), "n": len(g),
                             "spearman_forecast_vs_outcome": float(stats.spearmanr(g[m], g.y).statistic)})
    C = pd.DataFrame(comps)
    C["p_adj"] = np.nan
    C["adjustment"] = ""
    conf = C.family.eq("confirmatory")
    C.loc[conf, "p_adj"] = Q.holm(C.loc[conf, "p_two_sided"]).to_numpy()
    C.loc[conf, "adjustment"] = "Holm over 8 confirmatory comparisons"
    for t in Q.TARGETS:
        ex = C.family.eq("exploratory") & C.target.eq(t)
        C.loc[ex, "p_adj"] = Q.bh(C.loc[ex, "p_two_sided"]).to_numpy()
        C.loc[ex, "adjustment"] = "Benjamini-Hochberg within target (exploratory)"
    C["tier"] = "extension v1: retrospective (seasons previously examined); not prospective confirmation"
    C.to_csv(RES / "ex_comparisons.csv", index=False)
    R26 = pd.DataFrame(r26)
    R26.to_csv(RES / "ex_retrospective_2026.csv", index=False)

    g = C[conf].merge(R26[["target", "comparison", "delta_pct"]].rename(columns={"delta_pct": "delta_pct_2026"}), on=["target", "comparison"])
    g["c1_holm_p_lt_0.05"] = g.p_adj < 0.05
    g["c2_delta_le_-1pct"] = g.delta_pct <= -1.0
    g["c3_ge_4_of_5_seasons"] = g.seasons_improved >= 4
    g["c4_2026_point_le_+1pct"] = g.delta_pct_2026 <= 1.0
    g["passes_gate"] = g[["c1_holm_p_lt_0.05", "c2_delta_le_-1pct", "c3_ge_4_of_5_seasons", "c4_2026_point_le_+1pct"]].all(axis=1)
    keep = ["target", "comparison", "rmse_b", "rmse_a", "delta_rmse", "delta_pct", "ci_low_pct", "ci_high_pct", "p_two_sided", "p_adj", "seasons_improved",
            "per_season", "delta_pct_2026", "c1_holm_p_lt_0.05", "c2_delta_le_-1pct", "c3_ge_4_of_5_seasons", "c4_2026_point_le_+1pct", "passes_gate"]
    g[keep].to_csv(RES / "ex_gate.csv", index=False)
    pd.DataFrame(cal).to_csv(RES / "ex_calibration.csv", index=False)
    pd.DataFrame(per).to_csv(RES / "ex_per_season.csv", index=False)
    pd.DataFrame(rank).to_csv(RES / "ex_ranking_spearman.csv", index=False)
    D, S = decision(P)
    D.to_csv(RES / "ex_decision_value.csv", index=False)
    S.to_csv(RES / "ex_decision_value_summary.csv", index=False)

    pd.set_option("display.width", 220)
    print("GATE\n", g[keep].round(4).to_string(index=False))
    print("\n2026\n", R26[["target", "comparison", "delta_pct", "ci_low_pct", "ci_high_pct", "n_rows"]].round(3).to_string(index=False))
    print("\nEXPLORATORY\n", C[C.family.eq("exploratory")][["target", "comparison", "delta_pct", "ci_low_pct", "ci_high_pct", "p_adj", "seasons_improved"]].round(3).to_string(index=False))


if __name__ == "__main__":
    main()
