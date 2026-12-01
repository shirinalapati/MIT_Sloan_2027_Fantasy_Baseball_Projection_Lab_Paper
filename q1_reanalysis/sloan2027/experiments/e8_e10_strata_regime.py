"""E8 pre-declared strata + E10 regime view (descriptive), from saved out-of-time predictions.

Strata (protocol §5, fixed in advance): age <=25 / 26-30 / >=31; hitters L/R (bats_left) and PA tier (<400/>=400);
pitchers SP/RP and IP tier (<80/>=80). Comparisons: selected (ADM) vs baseline (B0) and flagship single features,
nested outer years 2021-2025. Regime: per-outcome-year dRMSE of flagship contrasts (canonical folds 2019-2025 from the
published fold tables; nested 2021-2025) - descriptive only, no causal claims.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lib_nested as L  # noqa: E402

W = Path(__file__).resolve().parents[2]
OUT = W / "sloan2027/results/robustness"
rob = pd.read_parquet(OUT / "predictions_robustness.parquet").query("variant == 'primary'")
rows = []
for sid in L.STUDIES:
    spec, sample, _ = L.load(sid)
    attrs = sample[["mlbam_id", "season", *[c for c in ("age", "bats_left", "pa", "starter_role", "ip") if c in sample.columns]]]
    g = rob[rob.study_id == sid].merge(attrs, on=["mlbam_id", "season"], how="left")
    strata = {"age <=25": g.age <= 25, "age 26-30": g.age.between(26, 30), "age >=31": g.age >= 31}
    if spec.player_type == "hitter":
        strata |= {"bats L": g.bats_left == 1, "bats R/S": g.bats_left == 0, "PA <400": g.pa < 400, "PA >=400": g.pa >= 400}
    else:
        strata |= {"SP": g.starter_role == 1, "RP": g.starter_role == 0, "IP <80": g.ip < 80, "IP >=80": g.ip >= 80}
    comps = [("ADM", "B0")] + [(mm, "B0") for mm in g.model_id.unique() if mm.startswith("B0+")]
    for sname, mask in strata.items():
        gg = g[mask.fillna(False)]
        for a, b in comps:
            A, Bm = gg[gg.model_id == a], gg[gg.model_id == b]
            if len(A) < 60:
                continue
            bs = L.paired_cluster_bootstrap(A, Bm, n_boot=1000)
            base = L.wrmse(Bm.y.to_numpy(), Bm.pred.to_numpy(), Bm.w.to_numpy())
            rows.append({"study_id": sid, "stratum": sname, "comparison": f"{a} vs {b}", "n": len(A), "pct": 100 * bs["delta_rmse"] / base,
                         "ci_low_pct": 100 * bs["ci_low"] / base, "ci_high_pct": 100 * bs["ci_high"] / base})
S = pd.DataFrame(rows); S.to_csv(OUT / "strata_comparisons.csv", index=False)
# How often does a stratum reverse the overall direction with an interval excluding zero?
rev = S[(S.ci_low_pct > 0)]
print("strata rows:", len(S), "| strata where the addition is significantly HARMFUL:", len(rev))
print(rev.to_string(index=False, float_format=lambda x: f"{x:+.2f}") if len(rev) else "(none)")

# Regime view: per-year deltas
reg = []
STEMS = {"hitting_woba": "admission_hitting_y_woba", "pitching_fip": "admission_pitching_y_fip", "baserunning_rv": "admission_baserunning_y_br_rv_rate", "overall_war": "admission_overall_y_war_rate"}
FL = [("hitting_woba", "xwoba_w2"), ("hitting_woba", "ev"), ("hitting_woba", "sprint_speed"), ("pitching_fip", "stuff_plus"), ("pitching_fip", "k_pct"), ("baserunning_rv", "sprint_speed"), ("overall_war", "ev")]
for sid, f in FL:
    can = pd.read_parquet(W / f"artifacts/{STEMS[sid]}.parquet").drop_duplicates("feature").set_index("feature")
    for fr in json.loads(can.loc[f, "fold_rmse_deltas"]):
        reg.append({"study_id": sid, "feature": f, "source": "canonical folds (published)", "outcome_year": int(fr["test_year"]), "pct": 100 * fr["rmse_delta"] / fr["base_rmse"]})
    g = rob[rob.study_id == sid]
    for T, gy in g.groupby("outer_year"):
        A, Bm = gy[gy.model_id == f"B0+{f}"], gy[gy.model_id == "B0"]
        rb = L.wrmse(Bm.y.to_numpy(), Bm.pred.to_numpy(), Bm.w.to_numpy())
        reg.append({"study_id": sid, "feature": f, "source": "nested outer year", "outcome_year": int(T), "pct": 100 * (L.wrmse(A.y.to_numpy(), A.pred.to_numpy(), A.w.to_numpy()) - rb) / rb})
RG = pd.DataFrame(reg); RG.to_csv(OUT / "regime_per_year.csv", index=False)
print(RG.pivot_table(index=["study_id", "feature", "source"], columns="outcome_year", values="pct").round(2).to_string())
