"""TQ step 3: out-of-time forecasts from A (BF), A2, B (bridge), B_all, C (direct), D (hybrid) and broad competitors,
all on identical rows (protocol §1, §8, §9, §13).

For window T: training rows = pool rows with feature seasons 2017..T-2 (ratio targets: IP >= 20 in the outcome season);
test rows = every pool row with feature season T-1 (ratio-target accuracy is later scored on IP >= 20 rows only).

Output: local/two_question/predictions.parquet (player-level; git-ignored) and results/model_specs.csv
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd
from joblib import Parallel, delayed

import tq_lib as Q


def feature_sets(target: str, S: list[str], cands: list[str]) -> dict[str, list[str]]:
    bf, prim, grp = Q.BF[target], Q.PRIMARY_UP[target], Q.GROUP[target]
    return {"A": bf, "A2": Q.BF2[target], "B": [*bf, prim], "B_all": [*bf, *Q.UP_ALL[grp]], "C": [*bf, *S],
            "D": [*bf, prim, *S], "B_old": [*bf, "old_" + prim], "KS": [*bf, *cands]}


RUNS = [  # (model_id, feature-set key, estimator, training variant)
    ("A", "A", "ridge_tuned", "main"), ("A2", "A2", "ridge_tuned", "main"), ("B", "B", "ridge_tuned", "main"),
    ("B_all", "B_all", "ridge_tuned", "main"), ("C", "C", "ridge_tuned", "main"), ("D", "D", "ridge_tuned", "main"),
    ("KS_ridge", "KS", "ridge", "main"), ("KS_ridge_tuned", "KS", "ridge_tuned", "main"), ("KS_enet", "KS", "enet", "main"),
    ("KS_lgbm", "KS", "lgbm", "main"),
    # pre-declared sensitivities (protocol §13)
    ("A|alpha1", "A", "ridge", "main"), ("B|alpha1", "B", "ridge", "main"), ("C|alpha1", "C", "ridge", "main"), ("D|alpha1", "D", "ridge", "main"),
    ("B_old", "B_old", "ridge_tuned", "main"),
    ("A|train2015", "A", "ridge_tuned", "train2015"), ("C|train2015", "C", "ridge_tuned", "train2015"),
    ("A|no2020", "A", "ridge_tuned", "no2020"), ("B|no2020", "B", "ridge_tuned", "no2020"), ("C|no2020", "C", "ridge_tuned", "no2020"),
]


def run(target: str, T: int, S: list[str], cands: list[str]) -> tuple[pd.DataFrame, list[dict]]:
    grp, y = Q.GROUP[target], Q.YCOL[target]
    s = Q.load_sample(grp)
    old = pd.read_parquet(Q.LOCAL / "upstream_old.parquet")
    old = old[(old.group == grp) & (old.window_T == T)].pivot_table(index=["mlbam_id", "feature_season"], columns="target", values="forecast").reset_index()
    old.columns = ["mlbam_id", "season", *[f"old_up_{c}" for c in old.columns[2:]]]
    s = s.merge(old, on=["mlbam_id", "season"], how="left", validate="one_to_one")
    fsets = feature_sets(target, S, cands)
    test = s[s.season == T - 1].reset_index(drop=True)
    frames, specs = [], []
    for mid, key, est, variant in RUNS:
        lo = 2015 if variant == "train2015" else Q.MODEL_TRAIN_START
        tr = s[(s.season >= lo) & (s.season <= T - 2) & s[y].notna()]
        if variant == "no2020":
            tr = tr[tr.season + 1 != 2020]
        tr = tr.reset_index(drop=True)
        fit = Q.fit_outer(est, tr, test, fsets[key], y, T)
        frames.append(pd.DataFrame({"target": target, "window_T": T, "model_id": mid, "mlbam_id": test.mlbam_id.astype(int),
                                    "season": test.season.astype(int), "outcome_season": test.season.astype(int) + 1,
                                    "y": test[y].to_numpy(float), "pred": fit.pred, "w": Q.weights(test),
                                    "ip_T": test["IP_T"].to_numpy(float) if grp == "pitcher" else np.nan}))
        specs.append({"target": target, "window_T": T, "model_id": mid, "feature_set": key, "estimator": est, "train_variant": variant,
                      "n_train": len(tr), "train_feature_seasons": f"{int(tr.season.min())}-{int(tr.season.max())}", "n_test": len(test),
                      "n_features_used": len(fit.features), "features": ",".join(fit.features), "params": json.dumps(fit.params)})
    return pd.concat(frames, ignore_index=True), specs


def main():
    sets = pd.read_csv(Q.RESULTS / "direct_selected_sets.csv").fillna({"selected": ""})
    jobs = []
    for t in Q.TARGETS:
        cands = Q.candidates(t).metric.tolist()
        for T in Q.WINDOWS:
            S = [x for x in sets[(sets.target == t) & (sets.window_T == T)].selected.iloc[0].split(",") if x]
            jobs.append((t, T, S, cands))
    out = Parallel(n_jobs=8, backend="loky")(delayed(run)(*j) for j in jobs)
    P = pd.concat([o[0] for o in out], ignore_index=True)
    P.to_parquet(Q.LOCAL / "predictions.parquet", index=False)
    pd.DataFrame([r for o in out for r in o[1]]).to_csv(Q.RESULTS / "model_specs.csv", index=False)
    print(P.groupby(["target", "model_id"]).size().unstack(0).to_string())


if __name__ == "__main__":
    main()
