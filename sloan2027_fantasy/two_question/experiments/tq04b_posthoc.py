"""TQ post hoc analysis P1 (protocol amendment 1; added AFTER the primary results were seen; exploratory).

Question: how much of the direct-admission gain comes from admitted metrics that share the target's own counted events
(history-derivative metrics, e.g. ISO, wOBA and wRC+ contain home runs) rather than from process metrics?
Model C_proc = BF + admitted metrics that are NOT history-derivative, refit on the same rows, windows and tuning.
Model C_proc_strict additionally drops platoon OPS splits (they also contain HR events but were not on the
pre-specified history-derivative list).
For SB, ERA and WHIP no history-derivative metric was ever admitted, so C_proc = C and nothing is refit.

Output: results/posthoc_history_derivative.csv; appends C_proc predictions to local/two_question/predictions_posthoc.parquet
"""
from __future__ import annotations

import pandas as pd

import tq_lib as Q
from tq03_models import feature_sets  # noqa: F401  (same feature-set conventions)

PLATOON_OPS = {"ops_vs_lhp", "ops_vs_rhp", "platoon_ops_diff"}


def main():
    sets = pd.read_csv(Q.RESULTS / "direct_selected_sets.csv").fillna({"selected": ""})
    elig = pd.read_csv(Q.DATA_OUT / "metric_target_eligibility.csv")
    P = pd.read_parquet(Q.LOCAL / "predictions.parquet")
    frames, rows = [], []
    for t in Q.TARGETS:
        hd = set(elig[(elig.target == t) & elig.history_derivative].metric)
        grp, y = Q.GROUP[t], Q.YCOL[t]
        s = Q.load_sample(grp)
        any_hd = False
        for T in Q.WINDOWS:
            S = [x for x in sets[(sets.target == t) & (sets.window_T == T)].selected.iloc[0].split(",") if x]
            proc = [x for x in S if x not in hd]
            strict = [x for x in proc if x not in PLATOON_OPS]  # platoon OPS splits also contain HR events
            any_hd |= len(proc) < len(S)
            test = s[s.season == T - 1].reset_index(drop=True)
            tr = s[(s.season >= Q.MODEL_TRAIN_START) & (s.season <= T - 2) & s[y].notna()].reset_index(drop=True)
            for mid, fs in (("C_proc", proc), ("C_proc_strict", strict)):
                fit = Q.fit_outer("ridge_tuned", tr, test, [*Q.BF[t], *fs], y, T)
                frames.append(pd.DataFrame({"target": t, "window_T": T, "model_id": mid, "mlbam_id": test.mlbam_id.astype(int),
                                            "season": test.season.astype(int), "outcome_season": test.season.astype(int) + 1,
                                            "y": test[y].to_numpy(float), "pred": fit.pred, "w": Q.weights(test)}))
            rows.append({"target": t, "window_T": T, "admitted": ",".join(S), "history_derivative_admitted": ",".join(x for x in S if x in hd),
                         "process_only_set": ",".join(proc), "strict_process_set": ",".join(strict)})
    Pp = pd.concat(frames, ignore_index=True)
    Pp.to_parquet(Q.LOCAL / "predictions_posthoc.parquet", index=False)
    out = []
    for t in Q.TARGETS:
        d = pd.concat([P[(P.target == t) & P.model_id.isin(["A", "C"])], Pp[Pp.target == t]])
        d = d[d.window_T.isin(Q.OUTER)]
        W = d.pivot_table(index=["window_T", "mlbam_id", "season"], columns="model_id", values="pred").reset_index()
        W = W.merge(d[d.model_id == "A"][["window_T", "mlbam_id", "season", "y", "w"]], on=["window_T", "mlbam_id", "season"])
        W = W[W.y.notna()]
        for a, b in (("C_proc", "A"), ("C_proc_strict", "A"), ("C", "C_proc")):
            r = Q.paired_bootstrap(W, a, b)
            out.append({"target": t, "comparison": f"{a} vs {b}", **{k: r[k] for k in ("rmse_a", "rmse_b", "delta_rmse", "delta_pct", "ci_low_pct", "ci_high_pct", "delta_mae", "n_rows")},
                        "status": "post hoc (amendment 1), exploratory; unadjusted", "note": "C_proc identical to C (no history-derivative metric admitted)" if t != "hr" else ""})
    # P2 (amendment 2, post hoc): ridge count forecasts can fall below zero; clip HR/SB forecasts at 0 for every model
    for t in ("hr", "sb"):
        d = P[(P.target == t) & P.model_id.isin(["A", "B", "C", "D"]) & P.window_T.isin(Q.OUTER)]
        W = d.pivot_table(index=["window_T", "mlbam_id", "season"], columns="model_id", values="pred").reset_index()
        W = W.merge(d[d.model_id == "A"][["window_T", "mlbam_id", "season", "y", "w"]], on=["window_T", "mlbam_id", "season"])
        neg = {m: float((W[m] < 0).mean()) for m in ("A", "B", "C", "D")}
        for m in ("A", "B", "C", "D"):
            W[m + "_clip0"] = W[m].clip(lower=0)
        for a, b in (("C_clip0", "A_clip0"), ("B_clip0", "A_clip0"), ("C_clip0", "B_clip0")):
            r = Q.paired_bootstrap(W, a, b)
            out.append({"target": t, "comparison": f"{a} vs {b}", **{k: r[k] for k in ("rmse_a", "rmse_b", "delta_rmse", "delta_pct", "ci_low_pct", "ci_high_pct", "delta_mae", "n_rows")},
                        "status": "post hoc (amendment 2), sensitivity; unadjusted",
                        "note": "share of rows with negative forecast before clipping: " + ", ".join(f"{m} {v:.1%}" for m, v in neg.items())})
    pd.DataFrame(out).to_csv(Q.RESULTS / "posthoc_history_derivative.csv", index=False)
    pd.DataFrame(rows).to_csv(Q.RESULTS / "posthoc_process_only_sets.csv", index=False)
    print(pd.DataFrame(out)[["target", "comparison", "delta_pct", "ci_low_pct", "ci_high_pct"]].round(3).to_string(index=False))


if __name__ == "__main__":
    main()
