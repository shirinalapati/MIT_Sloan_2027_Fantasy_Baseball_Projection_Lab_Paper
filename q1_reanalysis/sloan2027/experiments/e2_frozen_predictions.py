"""E2 step 1 (before any 2026 download): frozen predictions for 2025 feature rows (protocol §6).

Training rows = canonical study samples (feature seasons 2015-2024, outcomes <= 2025).
Prediction rows = 2025 feature rows from the canonical labeled panels that meet the YEAR-2025 part
of the canonical eligibility rule (2026 playing-time filters are applied only at scoring time).
Models: B0, FIX (canonical August set), ADM (nested window T=2026, inner years 2018-2025), KS (ridge),
KS|enet (tuned on inner years 2018-2025), ADM|lgbm, plus flagship single-feature contrasts B0+f.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lib_nested as L  # noqa: E402
from e1_predict import feature_sets  # noqa: E402
from psl.data.assemble import _ip_threshold  # noqa: E402

W = Path(__file__).resolve().parents[2]
OUT = W / "sloan2027/results/holdout2026"
OUT.mkdir(parents=True, exist_ok=True)
LABELED = {"hitting_woba": "hitter_labeled", "pitching_fip": "pitcher_labeled", "baserunning_rv": "baserunning_labeled",
           "defense_rv": "defense_labeled", "overall_war": "war_hitter_labeled", "pitcher_war": "war_pitcher_labeled"}
FLAGSHIP = {"hitting_woba": ["xwoba_w2", "ev", "sprint_speed"], "overall_war": ["ev"], "pitching_fip": ["stuff_plus", "k_pct"],
            "baserunning_rv": ["sprint_speed"], "defense_rv": [], "pitcher_war": []}


def year_t_eligible(sid: str, d: pd.DataFrame) -> pd.Series:
    if sid in ("hitting_woba", "baserunning_rv", "overall_war"):
        return pd.to_numeric(d["pa"], errors="coerce") >= 150
    if sid == "pitching_fip":
        thr = _ip_threshold(d["season"], d["starter_role"], 80.0, 30.0)
        return pd.to_numeric(d["ip"], errors="coerce") >= thr
    if sid == "defense_rv":
        return pd.to_numeric(d["def_inn"], errors="coerce").fillna(0) >= 200
    return pd.Series(True, index=d.index)  # pitcher_war: canonical sample has no workload floor


frames, info = [], []
for sid in L.STUDIES:
    spec, sample, _ = L.load(sid)
    train = sample.reset_index(drop=True)  # all canonical rows: feature seasons <= 2024
    lab = pd.read_parquet(W / f"data/processed/{LABELED[sid]}.parquet")
    test = lab[pd.to_numeric(lab["season"], errors="coerce") == 2025].copy()
    if spec.weight_col:
        test["model_weight"] = pd.to_numeric(test[spec.weight_col], errors="coerce")
    test = test[year_t_eligible(sid, test)].reset_index(drop=True)
    test["season"] = test["season"].astype(int)
    assert test[spec.target].isna().all(), "2026 labels must not exist yet"
    test[spec.target] = np.nan
    sets = feature_sets(sid, 2026, "default")
    plan = [(k, "ridge") for k in ("B0", "FIX", "ADM", "KS")] + [("KS", "enet"), ("ADM", "lgbm")]
    plan += [(f"B0+{f}", "ridge") for f in FLAGSHIP[sid]]
    for fs, est in plan:
        feats = sets[fs] if fs in sets else [*sets["B0"], fs.split("+", 1)[1]]
        fit = L.fit_outer(est, train, test, feats, spec.target, 2026)
        pf = L.predictions_frame(sid, 2026, f"{fs}|{est}", test, spec.target, fit)
        frames.append(pf)
        info.append({"study_id": sid, "model_id": f"{fs}|{est}", "n_train": len(train), "n_pred": len(test), "features": ",".join(fit.features), "params": json.dumps(fit.params)})
    print(sid, "train", len(train), "predict", len(test), "models", len(plan), flush=True)

P = pd.concat(frames, ignore_index=True).drop(columns=["y"])
path = OUT / "frozen_predictions_2026.parquet"
P.to_parquet(path, index=False)
pd.DataFrame(info).to_csv(OUT / "frozen_models_2026.csv", index=False)
digest = hashlib.sha256(path.read_bytes()).hexdigest()
(OUT / "frozen_predictions_2026.sha256").write_text(f"{digest}  frozen_predictions_2026.parquet\n")
print("rows", len(P), "sha256", digest)
