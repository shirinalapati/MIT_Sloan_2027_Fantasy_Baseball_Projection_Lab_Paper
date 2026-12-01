"""Extension E1 (protocol_extension_v1.md §2): HR and SB forecasts as playing time x per-PA rate.

For each window T (2021-2026): training rows = hitter pool rows with feature seasons 2017..T-2; test rows = feature season T-1.
  PA model:   target PA_{t+1} (0 for non-returners; outcome-season-2020 PA scaled by 162/60), features PA_FEATS, tuned ridge,
              unweighted; one model per window, shared by HR and SB.
  Rate model: returners only (PA_{t+1} > 0), target HR_{t+1}/PA_{t+1} or SB_{t+1}/PA_{t+1} (raw totals), weighted by PA_{t+1},
              tuned ridge. E1a: BF[target]; E1b: BF[target] + the window's admitted metrics (results/direct_selected_sets.csv).
  Forecast:   max(0, PA_hat) * max(0, rate_hat).
Hyperparameters are tuned only on inner chronological folds of the training rows (tq_lib.fit_outer).

Output: local/extension/predictions_e1.parquet (player-level, git-ignored); extension/results/ex01_model_specs.csv
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

EXT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(EXT.parent / "experiments"))
import tq_lib as Q  # noqa: E402

LOCAL_EXT = Q.REPO / "local" / "extension"
LOCAL_EXT.mkdir(parents=True, exist_ok=True)
RES = EXT / "results"
RES.mkdir(parents=True, exist_ok=True)
PA_FEATS = ["age", "age_c2", "pa_t", "pa_lag1", "pa_marcel", "is_catcher"]


def main():
    sets = pd.read_csv(Q.RESULTS / "direct_selected_sets.csv").fillna({"selected": ""})
    s = Q.load_sample("hitter").copy()
    sc = np.where(s.outcome_season == 2020, Q.COVID, 1.0)
    s["pa_next"] = s["PA_T"].to_numpy(float) * sc
    for t, col in (("hr", "HR_T"), ("sb", "SB_T")):
        s[f"{t}_rate_next"] = np.where(s["PA_T"] > 0, s[col] / s["PA_T"].where(s["PA_T"] > 0), np.nan)
    frames, specs = [], []
    for T in Q.WINDOWS:
        test = s[s.season == T - 1].reset_index(drop=True)
        tr = s[(s.season >= Q.MODEL_TRAIN_START) & (s.season <= T - 2)].reset_index(drop=True)
        pa = Q.fit_outer("ridge_tuned", tr, test, PA_FEATS, "pa_next", T)
        specs.append({"window_T": T, "component": "PA model", "target": "hr,sb", "n_train": len(tr), "n_test": len(test),
                      "features": ",".join(pa.features), "params": json.dumps(pa.params)})
        rtr = tr[tr["PA_T"] > 0].copy()
        rtr["model_weight"] = rtr["PA_T"].to_numpy(float)  # rate models weighted by PA in t+1
        for t in ("hr", "sb"):
            S = [x for x in sets[(sets.target == t) & (sets.window_T == T)].selected.iloc[0].split(",") if x]
            for mid, feats in (("E1a", Q.BF[t]), ("E1b", [*Q.BF[t], *S])):
                rf = Q.fit_outer("ridge_tuned", rtr.reset_index(drop=True), test, feats, f"{t}_rate_next", T)
                pred = np.maximum(pa.pred, 0.0) * np.maximum(rf.pred, 0.0)
                frames.append(pd.DataFrame({"target": t, "window_T": T, "model_id": mid, "mlbam_id": test.mlbam_id.astype(int),
                                            "season": test.season.astype(int), "outcome_season": test.season.astype(int) + 1,
                                            "y": test[Q.YCOL[t]].to_numpy(float), "pred": pred, "w": Q.weights(test), "ip_T": np.nan,
                                            "pa_hat": pa.pred, "rate_hat": rf.pred}))
                specs.append({"window_T": T, "component": f"rate model {mid}", "target": t, "n_train": len(rtr), "n_test": len(test),
                              "features": ",".join(rf.features), "params": json.dumps(rf.params)})
        print(f"window {T}: PA alpha {pa.params['alpha']}; n_train {len(tr)} (returners {len(rtr)}); n_test {len(test)}")
    E = pd.concat(frames, ignore_index=True)
    E.to_parquet(LOCAL_EXT / "predictions_e1.parquet", index=False)
    pd.DataFrame(specs).to_csv(RES / "ex01_model_specs.csv", index=False)
    print(E.groupby(["target", "model_id"]).size().to_string())


if __name__ == "__main__":
    main()
