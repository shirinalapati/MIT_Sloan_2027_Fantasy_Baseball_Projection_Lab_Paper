"""E8 eligibility/population, E9 target constructs, E11 flagship single-feature outer predictions.

All on nested outer years (2021-2025 unless stated), ridge alpha=1, train-only median imputation,
canonical weights, paired player-cluster bootstrap. Feature sets: B0 (strong baseline), FIX (canonical
August set), KS (kitchen-sink), and B0+flagship single features.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from joblib import Parallel, delayed

sys.path.insert(0, str(Path(__file__).resolve().parent))
W = Path(__file__).resolve().parents[2]
OUT = W / "sloan2027/results/robustness"
FLAG = {"hitting_woba": ["xwoba_w2", "ev", "sprint_speed"], "pitching_fip": ["stuff_plus", "k_pct"], "baserunning_rv": ["sprint_speed"],
        "overall_war": ["ev"], "defense_rv": [], "pitcher_war": []}
LABELED = {"hitting_woba": "hitter_labeled", "pitching_fip": "pitcher_labeled", "baserunning_rv": "baserunning_labeled",
           "defense_rv": "defense_labeled", "overall_war": "war_hitter_labeled", "pitcher_war": "war_pitcher_labeled"}


def sets_for(sid, sample, T):
    import lib_nested as L
    spec = L.studies()[sid]
    meta = json.loads((W / f"sloan2027/results/nested/admission/{sid}_T{T}_default_meta.json").read_text())
    base = meta["baseline"]
    tr = sample[sample.season <= T - 2]
    skill = [f.name for f in spec.features if f.role == "skill"]
    ks = [c for c in dict.fromkeys([*base, *skill]) if c in tr.columns and pd.api.types.is_numeric_dtype(tr[c]) and tr[c].notna().mean() >= 0.05]
    stem = "hitter" if sid == "hitting_woba" else sid
    fix = json.loads((W / f"artifacts/kitchen_sink_comparison_{stem}.json").read_text())["admitted_audit_features"]
    out = {"B0": base, "FIX": fix, "KS": ks, "ADM": [*base, *meta["selected"]]}
    for f in FLAG[sid]:
        out[f"B0+{f}"] = [*base, f]
    return out


def run_population(sid: str, variant: str, sample: pd.DataFrame, target: str, years) -> pd.DataFrame:
    import lib_nested as L
    frames = []
    for T in years:
        train = sample[sample.season <= T - 2].reset_index(drop=True)
        test = sample[sample.season == T - 1].reset_index(drop=True)
        if len(test) < 15 or len(train) < 40:
            continue
        for name, feats in sets_for(sid, sample, T).items():
            fit = L.fit_outer("ridge", train, test, feats, target, T)
            pf = L.predictions_frame(sid, T, name, test, target, fit)
            pf["variant"] = variant
            frames.append(pf)
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def population_variants(sid: str):
    """Yield (variant, sample, target, years)."""
    import lib_nested as L
    from psl.data.assemble import _ip_threshold
    spec, sample, _ = L.load(sid)
    yrs = L.OUTER_YEARS
    yield "primary", sample, spec.target, yrs
    lab = pd.read_parquet(W / f"data/processed/{LABELED[sid]}.parquet")
    lab = lab[lab.season.between(2015, 2024)].copy()
    if spec.weight_col:
        lab["model_weight"] = pd.to_numeric(lab[spec.weight_col], errors="coerce")
    lab["season"] = lab["season"].astype(int)
    if sid in ("hitting_woba", "baserunning_rv", "overall_war"):
        for floor in (100, 200):
            s = lab[(lab.pa >= floor) & (lab.y_pa >= floor) & lab[spec.target].notna()].reset_index(drop=True)
            yield f"pa_floor_{floor}", s, spec.target, yrs
        s = lab[(lab.pa >= 150) & lab[spec.target].notna()].reset_index(drop=True)
        yield "prospective_t_only", s, spec.target, yrs
    if sid in ("pitching_fip", "pitcher_war"):
        for sp, rp in ((60, 20), (100, 40)):
            thr = _ip_threshold(lab.season, lab.starter_role, sp, rp)
            role_next = lab["y_starter_role"] if "y_starter_role" in lab.columns else lab["starter_role"]
            thr_n = _ip_threshold(lab.season + 1, role_next, sp, rp)
            s = lab[(lab.ip >= thr) & (lab.y_ip >= thr_n) & lab[spec.target].notna()].reset_index(drop=True)
            yield f"ip_floor_{sp}_{rp}", s, spec.target, yrs
        thr = _ip_threshold(lab.season, lab.starter_role, 80, 30)
        s = lab[(lab.ip >= thr) & lab[spec.target].notna()].reset_index(drop=True)
        yield "prospective_t_only", s, spec.target, yrs
    if sid == "pitcher_war":
        s = sample.copy()
        lo, hi = s[spec.target].quantile([0.01, 0.99])  # sensitivity only; cutoffs from full sample are reported, see notes
        yield "drop_2020_touching", sample[~sample.season.isin([2019, 2020])].reset_index(drop=True), spec.target, [2022, 2023, 2024, 2025]
    else:
        yield "drop_2020_touching", sample[~sample.season.isin([2019, 2020])].reset_index(drop=True), spec.target, [2022, 2023, 2024, 2025]
    alt = {"hitting_woba": ["y_wrc_plus", "y_iso"], "pitching_fip": ["y_era"], "baserunning_rv": ["y_br_rv", "y_br_rv_per_600pa"],
           "defense_rv": ["y_def_rv", "y_oaa_rate"], "overall_war": ["y_war"], "pitcher_war": ["y_war"]}[sid]
    for t in alt:
        if t in sample.columns and sample[t].notna().mean() > 0.3:
            yield f"target_{t}", sample[sample[t].notna()].reset_index(drop=True), t, yrs


def task(sid):
    out = []
    for variant, s, target, years in population_variants(sid):
        out.append(run_population(sid, variant, s, target, years))
    return pd.concat(out, ignore_index=True)


def winsor_task():
    """Pitcher WAR/200 IP: train-only winsorization of the target (sensitivity), plus IP-weight check."""
    import lib_nested as L
    spec, sample, _ = L.load("pitcher_war")
    frames = []
    for T in L.OUTER_YEARS:
        train = sample[sample.season <= T - 2].reset_index(drop=True).copy()
        test = sample[sample.season == T - 1].reset_index(drop=True)
        lo, hi = train[spec.target].quantile([0.01, 0.99])
        train[spec.target] = train[spec.target].clip(lo, hi)
        for name, feats in sets_for("pitcher_war", sample, T).items():
            fit = L.fit_outer("ridge", train, test, feats, spec.target, T)
            pf = L.predictions_frame("pitcher_war", T, name, test, spec.target, fit)
            pf["variant"] = "winsorized_train_target_1_99"
            frames.append(pf)
    return pd.concat(frames, ignore_index=True)


if __name__ == "__main__":
    import lib_nested as L
    OUT.mkdir(parents=True, exist_ok=True)
    res = Parallel(n_jobs=7, backend="loky")([delayed(task)(s) for s in L.STUDIES] + [delayed(winsor_task)()])
    P = pd.concat(res, ignore_index=True)
    P.to_parquet(OUT / "predictions_robustness.parquet", index=False)
    rows = []
    for (sid, var), g in P.groupby(["study_id", "variant"]):
        for a, b in [("FIX", "B0"), ("ADM", "B0"), ("KS", "FIX"), ("KS", "ADM"), *[(m, "B0") for m in g.model_id.unique() if m.startswith("B0+")]]:
            A, Bm = g[g.model_id == a], g[g.model_id == b]
            if A.empty or Bm.empty:
                continue
            bs = L.paired_cluster_bootstrap(A, Bm, n_boot=1000)
            rows.append({"study_id": sid, "variant": var, "comparison": f"{a} vs {b}", **bs,
                         "pct_of_b": 100 * bs["delta_rmse"] / L.wrmse(Bm.y.to_numpy(), Bm.pred.to_numpy(), Bm.w.to_numpy())})
    C = pd.DataFrame(rows)
    C.to_csv(OUT / "robustness_comparisons.csv", index=False)
    pd.set_option("display.width", 220)
    print(C[["study_id", "variant", "comparison", "delta_rmse", "ci_low", "ci_high", "pct_of_b", "n_rows"]].to_string(index=False, float_format=lambda x: f"{x:+.4f}"))
