"""E11/E12: player-level interpretation of flagship single-feature contrasts (protocol §7).

Out-of-time predictions only: nested outer years 2021-2025 (ridge, training rows <= T-2) and the frozen
2026 holdout. Cohorts were fixed in the protocol before results were examined:
  stuff_plus top decile (FIP); xwoba_w2 - woba_w2 top/bottom decile (wOBA); sprint_speed top decile (BR and wOBA);
  plus the 10 largest forecast increases and decreases per contrast (improved and worsened shown).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lib_nested as L  # noqa: E402

W = Path(__file__).resolve().parents[2]
OUT = W / "sloan2027/results/players"
OUT.mkdir(parents=True, exist_ok=True)
CONTRASTS = [("pitching_fip", "stuff_plus"), ("pitching_fip", "k_pct"), ("hitting_woba", "xwoba_w2"), ("hitting_woba", "ev"),
             ("hitting_woba", "sprint_speed"), ("baserunning_rv", "sprint_speed"), ("overall_war", "ev")]
UNITS = {"pitching_fip": ("FIP (runs/9 IP)", 200 / 9, "runs per 200 IP scale"), "hitting_woba": ("wOBA", 600 / 1.2, "approx. runs per 600 PA (wOBA scale 1.2)"),
         "baserunning_rv": ("BR runs per 100 times on base", 1.0, "same units"), "overall_war": ("bWAR per 600 PA", 1.0, "wins per 600 PA")}

P = pd.read_parquet(W / "sloan2027/results/robustness/predictions_robustness.parquet").query("variant == 'primary'")
rows_cohort, rows_cases, rows_units, dist = [], [], [], []
for sid, feat in CONTRASTS:
    spec, sample, _ = L.load(sid)
    info_cols = ["mlbam_id", "season", feat, "name" if "name" in sample.columns else "full_name"]
    extra = ["woba_w2"] if feat == "xwoba_w2" else []
    s = sample[list(dict.fromkeys(info_cols + extra))].rename(columns={"name": "player", "full_name": "player"})
    base = P[(P.study_id == sid) & (P.model_id == "B0")]
    aug = P[(P.study_id == sid) & (P.model_id == f"B0+{feat}")]
    m = base.merge(aug[["mlbam_id", "season", "pred"]], on=["mlbam_id", "season"], suffixes=("_base", "_aug"), validate="one_to_one").merge(s, on=["mlbam_id", "season"], how="left")
    m["change"] = m.pred_aug - m.pred_base
    m["abs_err_base"], m["abs_err_aug"] = (m.y - m.pred_base).abs(), (m.y - m.pred_aug).abs()
    m["abs_err_change"] = m.abs_err_aug - m.abs_err_base
    m["contrast"] = f"{sid}:{feat}"
    unit, scale, ulabel = UNITS[sid]
    bs = L.paired_cluster_bootstrap(aug, base)
    rb = L.wrmse(base.y.to_numpy(), base.pred.to_numpy(), base.w.to_numpy())
    rows_units.append({"contrast": f"{sid}:{feat}", "target_unit": unit, "n": len(m), "rmse_base": rb, "rmse_aug": rb + bs["delta_rmse"],
                       "delta_rmse": bs["delta_rmse"], "ci_low": bs["ci_low"], "ci_high": bs["ci_high"], "pct": 100 * bs["delta_rmse"] / rb,
                       "translated_delta": bs["delta_rmse"] * scale, "translation": ulabel,
                       "median_abs_forecast_change": m.change.abs().median(), "p90_abs_forecast_change": m.change.abs().quantile(0.9),
                       "share_improved_abs_error": (m.abs_err_change < 0).mean()})
    # pre-declared cohorts (deciles within outer year)
    m["dec"] = m.groupby("outer_year")[feat].transform(lambda x: pd.qcut(x.rank(method="first"), 10, labels=False))
    cohorts = {"top decile": m.dec == 9, "bottom decile": m.dec == 0, "middle 80%": m.dec.between(1, 8)}
    if feat == "xwoba_w2":
        gap = m.xwoba_w2 - m.woba_w2
        g10 = m.assign(gap=gap).groupby("outer_year").gap.transform(lambda x: pd.qcut(x.rank(method="first"), 10, labels=False))
        cohorts = {"xwOBA-wOBA gap top decile (under-performers)": g10 == 9, "xwOBA-wOBA gap bottom decile (over-performers)": g10 == 0, "gap middle 80%": g10.between(1, 8)}
    for cname, mask in cohorts.items():
        g = m[mask]
        if len(g) < 20:
            continue
        a = aug.merge(g[["mlbam_id", "season"]], on=["mlbam_id", "season"]); b = base.merge(g[["mlbam_id", "season"]], on=["mlbam_id", "season"])
        cb = L.paired_cluster_bootstrap(a, b, n_boot=1000)
        rows_cohort.append({"contrast": f"{sid}:{feat}", "cohort": cname, "n": len(g), "mean_feature": g[feat].mean(), "mean_forecast_change": g.change.mean(),
                            "mean_actual_minus_base": (g.y - g.pred_base).mean(), "delta_rmse": cb["delta_rmse"], "ci_low": cb["ci_low"], "ci_high": cb["ci_high"],
                            "share_improved": (g.abs_err_change < 0).mean()})
    for direction, part in (("largest increase", m.nlargest(10, "change")), ("largest decrease", m.nsmallest(10, "change"))):
        for r in part.itertuples():
            rows_cases.append({"contrast": f"{sid}:{feat}", "direction": direction, "player": r.player, "feature_season": r.season, "outcome_year": r.season + 1,
                               "feature_value": getattr(r, feat), "base_pred": r.pred_base, "aug_pred": r.pred_aug, "actual": r.y,
                               "abs_err_change": r.abs_err_change, "improved": r.abs_err_change < 0, "weight": r.w})
    dist.append(m[["contrast", "outer_year", "mlbam_id", "season", "player", feat, "pred_base", "pred_aug", "y", "change", "abs_err_change"]].rename(columns={feat: "feature_value"}))
pd.DataFrame(rows_units).to_csv(OUT / "unit_translation.csv", index=False)
pd.DataFrame(rows_cohort).to_csv(OUT / "cohort_effects.csv", index=False)
pd.DataFrame(rows_cases).to_csv(OUT / "illustrative_cases.csv", index=False)
pd.concat(dist, ignore_index=True).to_parquet(OUT / "forecast_changes.parquet", index=False)
pd.set_option("display.width", 230)
print(pd.DataFrame(rows_units).to_string(index=False, float_format=lambda x: f"{x:+.5f}"))
print(pd.DataFrame(rows_cohort).to_string(index=False, float_format=lambda x: f"{x:+.4f}"))
