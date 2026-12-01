"""E7: the 208 canonical single-feature tests with row-level predictions, player-cluster bootstrap,
BH-FDR (all 208 and within study) and Holm for the pre-declared flagship hypotheses (protocol §4).
Canonical folds (outer years 2019-2025), canonical complete-case populations, canonical weights."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lib_nested as L  # noqa: E402
from psl.models.baselines import evaluate_features  # noqa: E402

W = Path(__file__).resolve().parents[2]
OUT = W / "sloan2027/results/multiplicity"
OUT.mkdir(parents=True, exist_ok=True)
FLAGSHIP = {("hitting_woba", "xwoba_w2"): "H1", ("hitting_woba", "ev"): "H2", ("overall_war", "ev"): "H3", ("pitching_fip", "stuff_plus"): "H4",
            ("baserunning_rv", "sprint_speed"): "H5", ("pitching_fip", "k_pct"): "H6", ("hitting_woba", "sprint_speed"): "H7 (expected null)"}
STEMS = {"hitting_woba": "admission_hitting_y_woba", "pitching_fip": "admission_pitching_y_fip", "baserunning_rv": "admission_baserunning_y_br_rv_rate",
         "defense_rv": "admission_defense_y_def_rv_rate", "overall_war": "admission_overall_y_war_rate", "pitcher_war": "admission_pitcher_overall_y_war_rate"}


def keyed(ev: dict, sample: pd.DataFrame, sid: str, mid: str) -> pd.DataFrame:
    rows = []
    for p in ev["preds"]:
        idx = p["index"]
        rows.append(pd.DataFrame({"study_id": sid, "mlbam_id": sample.loc[idx, "mlbam_id"].astype(int).to_numpy(), "season": sample.loc[idx, "season"].astype(int).to_numpy(),
                                  "model_id": mid, "y": p["y"], "pred": p["pred"], "w": p["w"]}))
    return pd.concat(rows, ignore_index=True)


def bh(p: np.ndarray) -> np.ndarray:
    n = len(p); order = np.argsort(p); ranked = p[order] * n / (np.arange(n) + 1)
    q = np.minimum.accumulate(ranked[::-1])[::-1]; out = np.empty(n); out[order] = np.minimum(q, 1.0)
    return out


rows = []
for sid in L.STUDIES:
    spec, sample, _ = L.load(sid)
    canon = pd.read_parquet(W / f"artifacts/{STEMS[sid]}.parquet").drop_duplicates("feature").set_index("feature")
    baseline = canon["extra"].map(lambda s: __import__("json").loads(s).get("baseline_used") if isinstance(s, str) else None).dropna().iloc[0]
    for feat in canon.index:
        if feat not in sample.columns:
            continue
        sub = sample[sample[feat].notna()]
        base_cols = [c for c in baseline if c != feat]
        b = evaluate_features(sub, base_cols, spec.target); a = evaluate_features(sub, [*base_cols, feat], spec.target)
        if not (a.get("ok") and b.get("ok")):
            continue
        A, Bm = keyed(a, sample, sid, "aug"), keyed(b, sample, sid, "base")
        bs = L.paired_cluster_bootstrap(A, Bm)
        rows.append({"study_id": sid, "feature": feat, "role": canon.loc[feat, "role"], "verdict_canonical": canon.loc[feat, "verdict"],
                     "family_redundant": canon.loc[feat, "family_redundant"] if "family_redundant" in canon.columns else None,
                     "mean_fold_delta_canonical": canon.loc[feat, "oos_rmse_delta"], "canonical_ci_low": canon.loc[feat, "oos_rmse_ci_low"], "canonical_ci_high": canon.loc[feat, "oos_rmse_ci_high"],
                     **{f"cluster_{k}": v for k, v in bs.items()}, "pct_of_base": 100 * bs["delta_rmse"] / L.wrmse(Bm.y.to_numpy(), Bm.pred.to_numpy(), Bm.w.to_numpy()),
                     "flagship": FLAGSHIP.get((sid, feat), "")})
    print(sid, "tests", sum(r["study_id"] == sid for r in rows), flush=True)
T = pd.DataFrame(rows)
T["p"] = T["cluster_p_improve_one_sided"]
T["q_bh_all"] = bh(T["p"].to_numpy())
T["q_bh_within_study"] = T.groupby("study_id")["p"].transform(lambda s: pd.Series(bh(s.to_numpy()), index=s.index))
T["canonical_point_outside_own_ci"] = (T.mean_fold_delta_canonical < T.canonical_ci_low) | (T.mean_fold_delta_canonical > T.canonical_ci_high)
fl = T[T.flagship.str.startswith("H") & ~T.flagship.str.contains("null")].copy().sort_values("p")
m = len(fl); fl["holm_adjusted_p"] = np.minimum(1, np.maximum.accumulate([(m - i) * p for i, p in enumerate(fl.p)]))
T = T.merge(fl[["study_id", "feature", "holm_adjusted_p"]], on=["study_id", "feature"], how="left")
T.to_csv(OUT / "canonical_208_tests_cluster_bh.csv", index=False)
proj = T.verdict_canonical.isin(["Projection", "Augmented Projection"])
summary = {"tests": len(T), "canonical_Projection_rows": int(proj.sum()),
           "projection_rows_q_bh_all_lt_0.05": int((proj & (T.q_bh_all < 0.05)).sum()), "projection_rows_q_bh_all_lt_0.10": int((proj & (T.q_bh_all < 0.10)).sum()),
           "all_rows_q_bh_all_lt_0.05": int((T.q_bh_all < 0.05).sum()), "canonical_points_outside_own_ci": int(T.canonical_point_outside_own_ci.sum())}
print(summary)
print(T[T.flagship != ""][["study_id", "feature", "flagship", "cluster_delta_rmse", "cluster_ci_low", "cluster_ci_high", "p", "q_bh_all", "holm_adjusted_p"]].to_string(index=False))
pd.Series(summary).to_json(OUT / "summary.json", indent=2)
