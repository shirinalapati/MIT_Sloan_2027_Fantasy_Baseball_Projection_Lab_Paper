"""E2 step 3: score the committed frozen predictions against 2026 labels (protocol §6)."""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lib_nested as L  # noqa: E402
from psl.data.assemble import _ip_threshold  # noqa: E402

W = Path(__file__).resolve().parents[2]
H = W / "sloan2027/results/holdout2026"
pp = H / "frozen_predictions_2026.parquet"
expected = (H / "frozen_predictions_2026.sha256").read_text().split()[0]
assert hashlib.sha256(pp.read_bytes()).hexdigest() == expected == "af61b2b8c506a53bef7085fc2b3f4d684d37ed3e159775993828e0dd886de855", "frozen predictions changed"
P = pd.read_parquet(pp)
lab = pd.read_parquet(W / "sloan2027/holdout2026/iso_2026/labels_2026.parquet")
YCOL = {"hitting_woba": "woba", "pitching_fip": "fip", "baserunning_rv": "br_rv_rate", "defense_rv": "def_rv_rate", "overall_war": "war_rate", "pitcher_war": "war_rate"}


def labels_for(sid: str) -> pd.DataFrame:
    l = lab[lab.study_id == sid].drop_duplicates("mlbam_id").copy()
    l["y"] = l[YCOL[sid]]
    if sid in ("hitting_woba", "baserunning_rv", "overall_war"):
        l["retro_ok"] = pd.to_numeric(l["pa"], errors="coerce") >= 150
    elif sid == "pitching_fip":
        thr = _ip_threshold(pd.Series(2026, index=l.index), l["starter_role"], 80.0, 30.0)
        l["retro_ok"] = (pd.to_numeric(l["ip"], errors="coerce") >= thr) & l["k_bb_pct"].notna()
    elif sid == "defense_rv":
        l["retro_ok"] = pd.to_numeric(l["def_inn"], errors="coerce").fillna(0) >= 200
    else:
        l["retro_ok"] = True
    return l[["mlbam_id", "y", "retro_ok"]]


PAIRS = [("ADM vs B0", "ADM|ridge", "B0|ridge"), ("FIX vs B0", "FIX|ridge", "B0|ridge"), ("KS vs ADM (kitchen minus selective)", "KS|ridge", "ADM|ridge"),
         ("KS vs FIX", "KS|ridge", "FIX|ridge"), ("EN-KS vs ADM", "KS|enet", "ADM|ridge"), ("FIX vs ADM", "FIX|ridge", "ADM|ridge"),
         ("LGBM ADM vs ridge ADM", "ADM|lgbm", "ADM|ridge"), ("KS vs B0", "KS|ridge", "B0|ridge")]
score_rows, comp_rows, cohort_rows = [], [], []
for sid, g in P.groupby("study_id"):
    l = labels_for(sid)
    m = g.merge(l, on="mlbam_id", how="left")
    n_elig25 = m[m.model_id == "B0|ridge"].shape[0]
    have = m[m.model_id == "B0|ridge"]["y"].notna().sum()
    retro = m[m.model_id == "B0|ridge"]["retro_ok"].fillna(False).astype(bool).sum()
    cohort_rows.append({"study_id": sid, "eligible_2025": n_elig25, "with_2026_label": int(have), "retrospective_sample": int(retro),
                        "attrition_no_label_pct": round(100 * (1 - have / n_elig25), 1), "pct_failing_2026_playing_time_rule": round(100 * (1 - retro / n_elig25), 1)})
    for cohort, mask in (("retrospective (canonical rule)", m["retro_ok"].fillna(False).astype(bool) & m["y"].notna()), ("prospective (2025 eligibility, any 2026 label)", m["y"].notna())):
        mm = m[mask]
        flag = [f[0] for f in PAIRS]
        for mid, gg in mm.groupby("model_id"):
            score_rows.append({"study_id": sid, "cohort": cohort, "model_id": mid, "n": len(gg), "wrmse": L.wrmse(gg.y.to_numpy(), gg.pred.to_numpy(), gg.w.to_numpy()),
                               "rmse_unweighted": float(np.sqrt(((gg.y - gg.pred) ** 2).mean())), "mae": float((gg.y - gg.pred).abs().mean())})
        pairs = PAIRS + [(f"flagship {mid.split('|')[0]} vs B0", mid, "B0|ridge") for mid in mm.model_id.unique() if mid.startswith("B0+")]
        for label, a, b in pairs:
            A, Bm = mm[mm.model_id == a], mm[mm.model_id == b]
            if A.empty or Bm.empty:
                continue
            bs = L.paired_cluster_bootstrap(A, Bm)
            base = L.wrmse(Bm.y.to_numpy(), Bm.pred.to_numpy(), Bm.w.to_numpy())
            comp_rows.append({"study_id": sid, "cohort": cohort, "comparison": label, "model_a": a, "model_b": b, **bs, "pct_of_b": 100 * bs["delta_rmse"] / base})
pd.DataFrame(score_rows).to_csv(H / "scores_2026.csv", index=False)
C = pd.DataFrame(comp_rows); C.to_csv(H / "comparisons_2026.csv", index=False)
pd.DataFrame(cohort_rows).to_csv(H / "cohort_attrition_2026.csv", index=False)
pd.set_option("display.width", 250)
print(pd.DataFrame(cohort_rows).to_string(index=False))
r = C[C.cohort.str.startswith("retro")][["study_id", "comparison", "delta_rmse", "ci_low", "ci_high", "pct_of_b", "n_rows"]]
print(r.to_string(index=False, float_format=lambda x: f"{x:+.5f}"))
