"""Evaluate E5 gate ablations / E6 threshold + alpha sensitivity against the default nested ADM."""
import sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent)); import lib_nested as L
W = Path(__file__).resolve().parents[2]; G = W / "sloan2027/results/gates"
V = pd.concat([pd.read_parquet(G / "predictions_variants.parquet"), pd.read_parquet(G / "predictions_alpha.parquet")], ignore_index=True)
B0 = pd.read_parquet(W / "sloan2027/results/nested/predictions_default.parquet").query("model_id == 'B0|ridge'")
sel = V.groupby(["study_id", "model_id", "outer_year"]).selected.first().reset_index()
sel["S"] = sel.selected.fillna("").map(lambda s: set(x for x in s.split(",") if x))
dflt = sel[sel.model_id == "ADM[default]"].set_index(["study_id", "outer_year"]).S
def jac(a, b): return 1.0 if not a and not b else len(a & b) / len(a | b)
rows = []
for (sid, mid), g in V.groupby(["study_id", "model_id"]):
    s = sel[(sel.study_id == sid) & (sel.model_id == mid)]
    J = np.mean([jac(r.S, dflt[(sid, r.outer_year)]) for r in s.itertuples()])
    d = L.paired_cluster_bootstrap(g, V[(V.study_id == sid) & (V.model_id == "ADM[default]")], n_boot=1000)
    b = L.paired_cluster_bootstrap(g, B0[B0.study_id == sid], n_boot=1000)
    base = L.wrmse(B0[B0.study_id == sid].y.to_numpy(), B0[B0.study_id == sid].pred.to_numpy(), B0[B0.study_id == sid].w.to_numpy())
    rows.append({"study_id": sid, "variant": mid, "mean_selected": s.S.map(len).mean(), "jaccard_vs_default": J,
                 "d_vs_default": d["delta_rmse"], "d_vs_default_lo": d["ci_low"], "d_vs_default_hi": d["ci_high"],
                 "pct_vs_B0": 100 * b["delta_rmse"] / base, "vs_B0_lo_pct": 100 * b["ci_low"] / base, "vs_B0_hi_pct": 100 * b["ci_high"] / base})
R = pd.DataFrame(rows); R.to_csv(G / "gate_variant_summary.csv", index=False)
pd.set_option("display.width", 230)
piv = R.pivot(index="variant", columns="study_id", values="pct_vs_B0").round(2)
print("Lift vs B0 (% of B0 RMSE; negative = better) by variant:"); print(piv.to_string())
pj = R.pivot(index="variant", columns="study_id", values="jaccard_vs_default").round(2)
print("\nMean Jaccard similarity of selected set to default:"); print(pj.to_string())
sig = R[(R.d_vs_default_hi < 0) | (R.d_vs_default_lo > 0)][["study_id", "variant", "d_vs_default", "d_vs_default_lo", "d_vs_default_hi", "mean_selected"]]
print("\nVariants whose RMSE differs from default (cluster CI excludes 0):"); print(sig.to_string(index=False, float_format=lambda x: f"{x:+.5f}"))
