"""E1/E4/E5/E7: summaries and paired player-cluster bootstrap comparisons on identical outer rows."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lib_nested as L  # noqa: E402

W = Path(__file__).resolve().parents[2]
tag = sys.argv[1] if len(sys.argv) > 1 else "default"
out = W / "sloan2027/results/nested"
P = pd.read_parquet(out / f"predictions_{tag}.parquet")

# per-year + summary
py = L.per_year_table(P)
py.to_csv(out / f"per_year_{tag}.csv", index=False)
summ = []
for (sid, mid), g in P.groupby(["study_id", "model_id"]):
    yy = py[(py.study_id == sid) & (py.model_id == mid)]
    summ.append({"study_id": sid, "model_id": mid, "n_rows": len(g), "years": yy.outer_year.nunique(),
                 "mean_year_wrmse": yy.wrmse.mean(), "pooled_wrmse": L.wrmse(g.y.to_numpy(), g.pred.to_numpy(), g.w.to_numpy()),
                 "pooled_rmse_unweighted": float(np.sqrt(((g.y - g.pred) ** 2).mean())), "pooled_mae_unweighted": float((g.y - g.pred).abs().mean()),
                 "mean_n_features": g.groupby("outer_year").n_features.first().mean()})
S = pd.DataFrame(summ)
S.to_csv(out / f"summary_models_{tag}.csv", index=False)

# paired comparisons: (label, model_a, model_b) -> delta = RMSE(a) - RMSE(b); negative favors a
PAIRS = [
    ("ADM vs B0 (selection policy lift)", "ADM|ridge", "B0|ridge"),
    ("KS vs ADM (kitchen minus selective)", "KS|ridge", "ADM|ridge"),
    ("KS vs B0", "KS|ridge", "B0|ridge"),
    ("FIX vs ADM (look-ahead set minus nested set)", "FIX|ridge", "ADM|ridge"),
    ("FIX vs B0", "FIX|ridge", "B0|ridge"),
    ("UNI vs ADM (lift-only screen)", "UNI|ridge", "ADM|ridge"),
    ("FAM vs ADM (best-per-family)", "FAM|ridge", "ADM|ridge"),
    ("CORR vs ADM (corr-filtered kitchen)", "CORR|ridge", "ADM|ridge"),
    ("EN-KS vs ADM (tuned elastic net on kitchen)", "KS|enet", "ADM|ridge"),
    ("ridge_tuned ADM vs ridge ADM", "ADM|ridge_tuned", "ADM|ridge"),
    ("LGBM ADM vs ridge ADM", "ADM|lgbm", "ADM|ridge"),
    ("RF ADM vs ridge ADM", "ADM|rf", "ADM|ridge"),
]
for est in ("ridge_tuned", "enet", "lgbm", "rf"):
    PAIRS += [(f"[{est}] ADM vs B0", f"ADM|{est}", f"B0|{est}"), (f"[{est}] KS vs ADM", f"KS|{est}", f"ADM|{est}")]
rows = []
for sid, g in P.groupby("study_id"):
    for label, a, b in PAIRS:
        A, Bm = g[g.model_id == a], g[g.model_id == b]
        if A.empty or Bm.empty:
            continue
        bs = L.paired_cluster_bootstrap(A, Bm)
        ya = py[(py.study_id == sid) & (py.model_id == a)].set_index("outer_year").wrmse
        yb = py[(py.study_id == sid) & (py.model_id == b)].set_index("outer_year").wrmse
        dy = (ya - yb).dropna()
        base_rmse = S[(S.study_id == sid) & (S.model_id == b)].pooled_wrmse.iloc[0]
        rows.append({"study_id": sid, "comparison": label, "model_a": a, "model_b": b, **bs,
                     "pct_of_b": 100 * bs["delta_rmse"] / base_rmse, "years_a_better": int((dy < 0).sum()), "n_years": int(len(dy)),
                     "mean_year_delta": float(dy.mean()), "per_year": ";".join(f"{int(k)}:{v:+.5f}" for k, v in dy.items()),
                     "loyo_min": float(min(dy.drop(k).mean() for k in dy.index)) if len(dy) > 1 else np.nan,
                     "loyo_max": float(max(dy.drop(k).mean() for k in dy.index)) if len(dy) > 1 else np.nan})
C = pd.DataFrame(rows)
C.to_csv(out / f"comparisons_{tag}.csv", index=False)
pd.set_option("display.width", 250)
show = C[C.comparison.isin([p[0] for p in PAIRS[:9]])][["study_id", "comparison", "delta_rmse", "ci_low", "ci_high", "pct_of_b", "years_a_better", "n_years"]]
print(show.to_string(index=False, float_format=lambda x: f"{x:+.5f}"))
