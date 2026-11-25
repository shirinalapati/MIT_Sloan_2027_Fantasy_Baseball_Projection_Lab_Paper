"""TQ step 5: illustrative selection-ranking exercise (protocol §11). NOT a draft optimiser: no ADP, roster positions or
replacement levels. Policies A (BF), B (bridge), C (direct), D (hybrid) differ only in the category forecasts.

Hitters: projected value = z(HR_hat) + z(SB_hat) within the season pool; top 150 selected.
Pitchers: projected value = z((ERA_ref - ERA_hat) * IP_hat / 9) + z((WHIP_ref - WHIP_hat) * IP_hat), IP_hat = ip_marcel for every
policy, refs = feature-season pool ratios (total ER * 9 / total IP; total (BB+H) / total IP); top 100 selected.
Realised value uses the same formulas with realised totals (HR/SB zeros for non-returners; zero ratio contribution for no IP).

Outputs: results/decision_value.csv (per season x group x policy), results/decision_value_summary.csv
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

import tq_lib as Q

POLICIES = ["A", "B", "C", "D"]
TOPN = {"hitter": 150, "pitcher": 100}


def z(x: pd.Series) -> pd.Series:
    return (x - x.mean()) / x.std(ddof=0)


def main():
    P = pd.read_parquet(Q.LOCAL / "predictions.parquet")
    P = P[P.window_T.isin(Q.OUTER) & P.model_id.isin(POLICIES)]
    hs, ps = Q.load_sample("hitter"), Q.load_sample("pitcher")
    rows = []
    for T in Q.OUTER:
        h = hs[hs.season == T - 1][["mlbam_id", "season", "y_hr", "y_sb"]].copy()
        p = ps[ps.season == T - 1][["mlbam_id", "season", "ip_marcel", "ip_t", "era_t", "whip_t", "IP_T", "ER_T", "BBH_T"]].copy()
        era_ref = 9 * (p.era_t * p.ip_t / 9).sum() / p.ip_t.sum()
        whip_ref = (p.whip_t * p.ip_t).sum() / p.ip_t.sum()
        h["real"] = z(h.y_hr) + z(h.y_sb)
        p["runs_saved"] = era_ref * p.IP_T / 9 - p.ER_T          # earned runs below the reference rate (0 if no IP)
        p["baserunners_saved"] = whip_ref * p.IP_T - p.BBH_T      # walks + hits below the reference rate (0 if no IP)
        p["real"] = z(p.runs_saved) + z(p.baserunners_saved)
        tops = {}
        for pol in POLICIES:
            g = P[(P.window_T == T) & (P.model_id == pol)]
            hh = h.merge(g[g.target == "hr"][["mlbam_id", "pred"]].rename(columns={"pred": "hr_hat"}), on="mlbam_id") \
                  .merge(g[g.target == "sb"][["mlbam_id", "pred"]].rename(columns={"pred": "sb_hat"}), on="mlbam_id")
            hh["proj"] = z(hh.hr_hat) + z(hh.sb_hat)
            pp = p.merge(g[g.target == "era"][["mlbam_id", "pred"]].rename(columns={"pred": "era_hat"}), on="mlbam_id") \
                  .merge(g[g.target == "whip"][["mlbam_id", "pred"]].rename(columns={"pred": "whip_hat"}), on="mlbam_id")
            pp["proj"] = z((era_ref - pp.era_hat) * pp.ip_marcel / 9) + z((whip_ref - pp.whip_hat) * pp.ip_marcel)
            for grp, d in (("hitter", hh), ("pitcher", pp)):
                assert len(d) == (len(h) if grp == "hitter" else len(p))
                top = d.nlargest(TOPN[grp], "proj")
                tops[(grp, pol)] = set(top.mlbam_id)
                rows.append({"outcome_season": T, "group": grp, "policy": pol, "pool": len(d), "top_n": TOPN[grp],
                             "realised_value_selected": float(top.real.sum()), "mean_realised_z_selected": float(top.real.mean()),
                             "spearman_proj_vs_realised": float(stats.spearmanr(d.proj, d.real).statistic),
                             "share_selected_with_zero_outcome": float(((top.y_hr == 0) & (top.y_sb == 0)).mean()) if grp == "hitter" else float((top.IP_T == 0).mean()),
                             **({"realised_hr_selected": float(top.y_hr.sum()), "realised_sb_selected": float(top.y_sb.sum())} if grp == "hitter" else
                                {"realised_runs_saved_selected": float(top.runs_saved.sum()), "realised_baserunners_saved_selected": float(top.baserunners_saved.sum()),
                                 "realised_ip_selected": float(top.IP_T.sum())})})
        for r in rows:
            if r["outcome_season"] == T:
                r["overlap_with_A_top_n"] = len(tops[(r["group"], r["policy"])] & tops[(r["group"], "A")])
    D = pd.DataFrame(rows)
    D["tier"] = "illustrative selection-ranking exercise (no ADP, positions or replacement level)"
    D.to_csv(Q.RESULTS / "decision_value.csv", index=False)
    summ = []
    for (grp, pol), g in D.groupby(["group", "policy"]):
        if pol == "A":
            continue
        a = D[(D.group == grp) & (D.policy == "A")].set_index("outcome_season")
        g = g.set_index("outcome_season")
        diff = g.realised_value_selected - a.realised_value_selected
        m, sd, k = diff.mean(), diff.std(ddof=1), len(diff)
        half = stats.t.ppf(0.975, k - 1) * sd / np.sqrt(k)
        unit_cols = ["realised_hr_selected", "realised_sb_selected"] if grp == "hitter" else ["realised_runs_saved_selected", "realised_baserunners_saved_selected", "realised_ip_selected"]
        unit_diff = {f"mean_diff_{c.replace('realised_', '').replace('_selected', '')}": float((g[c] - a[c]).mean()) for c in unit_cols}
        summ.append({"group": grp, "policy": pol, "vs": "A", "mean_diff_realised_value": m, "t_low": m - half, "t_high": m + half, **unit_diff,
                     "seasons_better": int((diff > 0).sum()), "seasons_worse": int((diff < 0).sum()),
                     "per_season_diff": "; ".join(f"{s}: {v:+.2f}" for s, v in diff.items()),
                     "mean_spearman_policy": g.spearman_proj_vs_realised.mean(), "mean_spearman_A": a.spearman_proj_vs_realised.mean(),
                     "mean_overlap_with_A": g.overlap_with_A_top_n.mean(), "top_n": TOPN[grp],
                     "unit": "sum of realised category z-scores over the selected players (season pool z-scores)",
                     "interval": "t-interval over 5 season differences (4 df); descriptive"})
    S = pd.DataFrame(summ)
    S.to_csv(Q.RESULTS / "decision_value_summary.csv", index=False)
    print(S.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
