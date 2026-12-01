"""E1/E4/E5: outer-year predictions for every competitor on identical rows (protocol §2-§3).

For each study x outer year T (2021-2025; tag 'default') the feature sets are:
  B0   strong history baseline (chosen on training rows)
  ADM  baseline + nested Projection set S_T (canonical rules re-run on training rows only)
  FIX  canonical August selective set (chosen on 2019-2025 outcomes: contains look-ahead for these years)
  KS   baseline + every numeric skill candidate with >=5% training coverage
  UNI  baseline + features passing only the incremental-lift gate in the nested window
  FAM  baseline + best single lift-passing member of each family
  CORR KS minus training-only correlation redundancy (|r|>0.92 with a higher-|r|-with-target feature)
Estimators: ridge (alpha=1) for every set; ridge_tuned / enet / lgbm / rf for B0, ADM, KS (E4 question A).
All models: train-only median imputation, canonical weights, predict every outer row.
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


def _predictive(row, frac=0.005, min_folds=3, share=0.6) -> bool:
    d, br = row.get("oos_rmse_delta"), row.get("baseline_rmse")
    if d is None or br is None or pd.isna(d) or pd.isna(br):
        return False
    material = d < 0 and abs(d) >= frac * br
    ci_good = row.get("oos_rmse_ci_high") is not None and not pd.isna(row.get("oos_rmse_ci_high")) and row["oos_rmse_ci_high"] < 0
    consistent = (row.get("folds_improved") or 0) >= share
    return bool(material and (row.get("n_folds") or 0) >= min_folds and (ci_good or consistent))


def feature_sets(sid: str, T: int, tag: str = "default") -> dict[str, list[str]]:
    import lib_nested as L
    spec, sample, _ = L.load(sid)
    train = sample[sample.season <= T - 2]
    adm_dir = W / "sloan2027/results/nested/admission"
    meta = json.loads((adm_dir / f"{sid}_T{T}_{tag}_meta.json").read_text())
    raw = pd.read_parquet(adm_dir / f"{sid}_T{T}_{tag}_raw.parquet")
    base = meta["baseline"]
    skill = [f.name for f in spec.features if f.role == "skill"]
    ks = [c for c in dict.fromkeys([*base, *skill]) if c in train.columns and pd.api.types.is_numeric_dtype(train[c]) and train[c].notna().mean() >= 0.05]
    canon_stem = "hitter" if sid == "hitting_woba" else sid
    fix = json.loads((W / f"artifacts/kitchen_sink_comparison_{canon_stem}.json").read_text())["admitted_audit_features"]
    raw = raw[~raw.feature.isin(base)]
    skill_rows = raw[raw.role.eq("skill")]
    uni = [r.feature for _, r in skill_rows.iterrows() if _predictive(r)]
    fam = []
    for f_name, g in skill_rows[skill_rows.feature.isin(uni)].groupby("family"):
        fam.append(g.sort_values("oos_rmse_delta").feature.iloc[0])
    # correlation-redundancy filter on training rows only
    tr = train[ks]
    y = train[spec.target]
    order = sorted([c for c in ks if c not in base], key=lambda c: -abs(tr[c].corr(y)) if tr[c].notna().sum() > 30 else 0)
    kept = []
    for c in order:
        if all(abs(tr[c].corr(tr[k])) <= 0.92 for k in [*kept, *[b for b in base if b in tr]] if tr[[c, k]].dropna().shape[0] > 30):
            kept.append(c)
    return {"B0": base, "ADM": [*base, *meta["selected"]], "FIX": fix, "KS": ks,
            "UNI": [*base, *uni], "FAM": [*base, *fam], "CORR": [*base, *kept]}


def run_task(sid: str, T: int, tag: str = "default") -> pd.DataFrame:
    import lib_nested as L
    spec, sample, _ = L.load(sid)
    train = sample[sample.season <= T - 2].reset_index(drop=True)
    test = sample[sample.season == T - 1].reset_index(drop=True)
    sets = feature_sets(sid, T, tag)
    frames, info = [], []
    plan = [(fs, "ridge") for fs in sets] + [(fs, est) for fs in ("B0", "ADM", "KS") for est in ("ridge_tuned", "enet", "lgbm", "rf")]
    for fs, est in plan:
        fit = L.fit_outer(est, train, test, sets[fs], spec.target, T)
        mid = f"{fs}|{est}"
        frames.append(L.predictions_frame(sid, T, mid, test, spec.target, fit))
        info.append({"study_id": sid, "outer_year": T, "model_id": mid, "n_features": len(fit.features), "features": ",".join(fit.features), "params": json.dumps(fit.params)})
    out = pd.concat(frames, ignore_index=True)
    out.attrs["info"] = info
    return out, pd.DataFrame(info)


if __name__ == "__main__":
    import lib_nested as L
    tag = sys.argv[1] if len(sys.argv) > 1 else "default"
    years = L.OUTER_YEARS if tag == "default" else [2020, 2021, 2022, 2023, 2024, 2025]
    res = Parallel(n_jobs=9, backend="loky")(delayed(run_task)(s, T, tag) for s in L.STUDIES for T in years)
    preds = pd.concat([r[0] for r in res], ignore_index=True)
    info = pd.concat([r[1] for r in res], ignore_index=True)
    out = W / "sloan2027/results/nested"
    preds.to_parquet(out / f"predictions_{tag}.parquet", index=False)
    info.to_csv(out / f"model_info_{tag}.csv", index=False)
    print(preds.groupby(["study_id"]).size().to_dict(), "models:", preds.model_id.nunique())
