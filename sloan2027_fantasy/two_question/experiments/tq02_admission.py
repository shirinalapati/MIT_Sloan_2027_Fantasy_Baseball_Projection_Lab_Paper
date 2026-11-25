"""TQ step 2: nested direct-target feature admission with the original engine (protocol §7).

For each target in {HR, SB, ERA, WHIP} and window T in 2021..2026:
  training rows  = pool rows with feature season <= T-2 (and a defined target: ERA/WHIP need IP >= 20 in the outcome season)
  reliability    = season panel restricted to seasons <= T-1
  inner years    = 2018..T-1 (the original engine's expanding folds pointed at inner years only)
  baseline       = BF (category history + opportunity + age/role/park)
  candidates     = metric_target_eligibility.csv rows with status 'evaluated'
S_T = verdict 'Projection' and not a baseline member. Window 2026 is the retrospective/exploratory window.

Outputs
  results/direct_feature_evaluations.csv   every candidate x target x window: verdict, rationale, evidence
  results/direct_selected_sets.csv         S_T per target and window
  local/two_question/admission/*.parquet   full engine tables (raw + final)
"""
from __future__ import annotations

import json
import time
from dataclasses import replace

import numpy as np
import pandas as pd
from joblib import Parallel, delayed

import tq_lib as Q

ADM_DIR = Q.LOCAL / "admission"
ADM_DIR.mkdir(parents=True, exist_ok=True)


def feature_specs(target: str):
    from psl.catalog import BASERUNNING_FEATURES, HITTER_FEATURES, PITCHER_FEATURES
    cand = Q.candidates(target)
    if Q.GROUP[target] == "hitter":
        pool = (list(BASERUNNING_FEATURES) + list(HITTER_FEATURES)) if target == "sb" else list(HITTER_FEATURES)
    else:
        pool = list(PITCHER_FEATURES)
    by_name = {}
    for s in pool:
        by_name.setdefault(s.name, s)
    specs = [by_name[m] for m in cand.metric]
    fams: dict[str, list] = {}
    for s in specs:
        fams.setdefault(s.family, []).append(s.name)
    return tuple(specs), {k: tuple(v) for k, v in fams.items()}


def run_window(target: str, T: int) -> dict:
    t0 = time.time()
    B, E, R = Q.engine()
    grp = Q.GROUP[target]
    y = Q.YCOL[target]
    sample = Q.load_sample(grp)
    sample = sample[sample[y].notna()].reset_index(drop=True)
    seasons = pd.read_parquet(Q.seasons_path(grp))
    train = sample[sample.season <= T - 2].reset_index(drop=True)
    seasons_win = seasons[pd.to_numeric(seasons.season, errors="coerce") <= T - 1].copy()
    specs, families = feature_specs(target)
    baseline = list(Q.BF[target])
    inner = list(range(Q.INNER_START, T))
    B.EXPANDING_TEST_YEARS = inner
    try:
        rows = []
        for fs in specs:
            res = E.admit_feature(player_type=grp, spec=fs, sample=train, seasons=seasons_win, baseline=baseline,
                                  target=y, family_cols=None, component=f"fantasy_{target}")
            rows.append(res.to_dict())
        raw = pd.DataFrame(rows)
        final = R.apply_post_admission_rules(raw.copy(), sample=train, seasons=seasons_win, baseline=baseline, target=y,
                                             families=families, player_type=grp, redecide=False, apply_kbb_demotion=False)
    finally:
        B.EXPANDING_TEST_YEARS = Q._ENGINE["canonical"]
    selected = final.loc[final.verdict.eq("Projection") & ~final.feature.isin(baseline), "feature"].tolist()
    stem = f"{target}_T{T}"
    R._json_cols(raw).to_parquet(ADM_DIR / f"{stem}_raw.parquet", index=False)
    R._json_cols(final).to_parquet(ADM_DIR / f"{stem}_final.parquet", index=False)
    meta = {"target": target, "window_T": T, "inner_years": inner, "train_feature_seasons": [int(train.season.min()), int(train.season.max())],
            "n_train": int(len(train)), "baseline": baseline, "selected": selected, "n_candidates": len(specs),
            "verdict_counts": final.verdict.value_counts().to_dict(), "seconds": round(time.time() - t0, 1)}
    (ADM_DIR / f"{stem}_meta.json").write_text(json.dumps(meta, indent=2))
    return meta


def tidy(target: str, T: int, elig: pd.DataFrame) -> pd.DataFrame:
    f = pd.read_parquet(ADM_DIR / f"{target}_T{T}_final.parquet")
    keep = ["feature", "family", "role", "process", "verdict", "rationale", "oos_rmse_delta", "oos_rmse_ci_low", "oos_rmse_ci_high",
            "folds_improved", "n_folds", "baseline_rmse", "coverage", "reliability_pearson", "coef_sign_changes", "max_corr_with_baseline",
            "max_corr_partner", "same_pop_n", "family_representative", "family_redundant"]
    f = f[[c for c in keep if c in f.columns]].copy()
    f.insert(0, "window_T", T)
    f.insert(0, "target", target)
    f["delta_pct_of_baseline"] = 100 * f["oos_rmse_delta"] / f["baseline_rmse"]
    f["tier"] = "retrospective 2026 window (exploratory)" if T == 2026 else "nested historical (new direct target)"
    hd = elig[elig.target == target].set_index("metric")["history_derivative"]
    f["history_derivative"] = f.feature.map(hd).fillna(False)
    f["selected"] = f.verdict.eq("Projection") & ~f.feature.isin(Q.BF[target])
    return f


def main():
    jobs = [(t, T) for t in Q.TARGETS for T in Q.WINDOWS]
    metas = Parallel(n_jobs=8, backend="loky")(delayed(run_window)(t, T) for t, T in jobs)
    elig = pd.read_csv(Q.DATA_OUT / "metric_target_eligibility.csv")
    ev = pd.concat([tidy(t, T, elig) for t, T in jobs], ignore_index=True)
    ev.to_csv(Q.RESULTS / "direct_feature_evaluations.csv", index=False)
    sets = pd.DataFrame([{"target": m["target"], "window_T": m["window_T"], "n_train": m["n_train"], "inner_years": f"{m['inner_years'][0]}-{m['inner_years'][-1]}",
                          "n_candidates": m["n_candidates"], "n_selected": len(m["selected"]), "selected": ",".join(m["selected"]),
                          "verdict_counts": json.dumps(m["verdict_counts"]), "seconds": m["seconds"]} for m in metas])
    sets.to_csv(Q.RESULTS / "direct_selected_sets.csv", index=False)
    print(sets[["target", "window_T", "n_train", "n_candidates", "n_selected", "selected", "seconds"]].to_string(index=False))


if __name__ == "__main__":
    main()
