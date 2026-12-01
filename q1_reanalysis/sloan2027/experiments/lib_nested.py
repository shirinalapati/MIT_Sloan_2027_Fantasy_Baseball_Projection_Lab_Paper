"""Nested chronological admission + fair model comparison (Sloan 2027, protocol §2–§4).

Design: the canonical engine is reused *unchanged*. For an outer test year T we
  * restrict the study sample to training rows (feature seasons <= T-2),
  * restrict the seasons table (reliability/coverage context) to seasons <= T-1,
  * point the canonical expanding-fold generator at inner test years only
    (psl.models.baselines.EXPANDING_TEST_YEARS is a module global read by
    `expanding_folds`), and
  * run admit_feature -> apply_post_admission_rules exactly as run_study does.
Side-files that canonical helpers write to ARTIFACTS go to a per-process scratch dir.
"""
from __future__ import annotations

import json
import os
import sys
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

W = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(W / "src"))
RES = W / "sloan2027" / "results"

import psl.config as cfg  # noqa: E402

_SCRATCH = RES / "_scratch_artifacts" / str(os.getpid())
_SCRATCH.mkdir(parents=True, exist_ok=True)
cfg.ARTIFACTS = _SCRATCH  # must precede importing psl.admission.run

import psl.models.baselines as B  # noqa: E402
from psl.admission import engine as E  # noqa: E402
from psl.admission import run as R  # noqa: E402
from psl.components import studies  # noqa: E402

# If psl.admission.run was imported earlier in this process (e.g., by another test module), its
# module-level ARTIFACTS binding still points at the canonical folder; rebind it explicitly.
R.ARTIFACTS = _SCRATCH
assert R.ARTIFACTS == _SCRATCH
STUDIES = ["hitting_woba", "pitching_fip", "baserunning_rv", "defense_rv", "overall_war", "pitcher_war"]
OUTER_YEARS = [2021, 2022, 2023, 2024, 2025]
INNER_START = 2018
CANONICAL_TEST_YEARS = list(cfg.EXPANDING_TEST_YEARS)


# ----------------------------------------------------------------------------- data
def load(sid: str):
    spec = studies()[sid]
    sample = pd.read_parquet(spec.sample_path).reset_index(drop=True)
    seasons = pd.read_parquet(spec.seasons_path)
    if spec.weight_col and spec.weight_col in sample.columns:
        sample["model_weight"] = pd.to_numeric(sample[spec.weight_col], errors="coerce")
    sample["season"] = sample["season"].astype(int)
    return spec, sample, seasons


def weights(df: pd.DataFrame) -> np.ndarray:
    for c in ("model_weight", "pa", "ip", "def_inn"):
        if c in df.columns:
            return np.clip(pd.to_numeric(df[c], errors="coerce").fillna(1.0).to_numpy(float), 1.0, None)
    return np.ones(len(df))


# ------------------------------------------------------------------- nested admission
def admission_window(sid: str, T: int, inner_start: int = INNER_START, tag: str = "default") -> dict:
    """Run the canonical admission procedure using only information available before outer year T."""
    t0 = time.time()
    spec, sample, seasons = load(sid)
    train = sample[sample["season"] <= T - 2].reset_index(drop=True)
    seasons_win = seasons[pd.to_numeric(seasons["season"], errors="coerce") <= T - 1].copy()
    inner = list(range(inner_start, T))
    B.EXPANDING_TEST_YEARS = inner
    try:
        weak, baseline = R._baselines_for_study(spec, train)
        rows = []
        for fs in spec.features:
            if fs.name not in train.columns:
                continue
            res = E.admit_feature(player_type=spec.player_type, spec=fs, sample=train, seasons=seasons_win,
                                  baseline=baseline, target=spec.target, family_cols=None, component=spec.component)
            rows.append(res.to_dict())
        raw = pd.DataFrame(rows)
        final = R.apply_post_admission_rules(raw.copy(), sample=train, seasons=seasons_win, baseline=baseline,
                                             target=spec.target, families=spec.families, player_type=spec.player_type,
                                             redecide=False, apply_kbb_demotion=spec.apply_kbb_demotion)
    finally:
        B.EXPANDING_TEST_YEARS = CANONICAL_TEST_YEARS
    selected = final.loc[final["verdict"].eq("Projection") & ~final["feature"].isin(baseline), "feature"].tolist()
    out = RES / "nested" / "admission"
    out.mkdir(parents=True, exist_ok=True)
    stem = f"{sid}_T{T}_{tag}"
    R._json_cols(raw).to_parquet(out / f"{stem}_raw.parquet", index=False)
    R._json_cols(final).to_parquet(out / f"{stem}_final.parquet", index=False)
    meta = {"study_id": sid, "outer_year": T, "tag": tag, "inner_years": inner, "train_seasons": [int(train.season.min()), int(train.season.max())],
            "n_train": int(len(train)), "baseline": baseline, "selected": selected, "n_selected": len(selected),
            "verdict_counts": final["verdict"].value_counts().to_dict(), "seconds": round(time.time() - t0, 1)}
    (out / f"{stem}_meta.json").write_text(json.dumps(meta, indent=2))
    return meta


# ------------------------------------------------------------------------ estimators
@dataclass
class Fitted:
    pred: np.ndarray
    params: dict
    features: list


def _impute(train: pd.DataFrame, test: pd.DataFrame, feats: list[str], min_cov: float = 0.05):
    use = [f for f in dict.fromkeys(feats) if f in train.columns and pd.api.types.is_numeric_dtype(train[f])
           and train[f].notna().mean() >= min_cov]
    med = train[use].median()
    return train[use].fillna(med).to_numpy(float), test[use].fillna(med).to_numpy(float), use


def make_estimator(kind: str, params: dict):
    from sklearn.linear_model import ElasticNet, Ridge
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import StandardScaler
    if kind == "ridge":
        return Pipeline([("s", StandardScaler()), ("m", Ridge(alpha=params.get("alpha", 1.0)))])
    if kind == "enet":
        return Pipeline([("s", StandardScaler()), ("m", ElasticNet(alpha=params["alpha"], l1_ratio=params["l1"], max_iter=20000, tol=1e-6))])
    if kind == "lgbm":
        import lightgbm as lgb
        return lgb.LGBMRegressor(num_leaves=params["num_leaves"], n_estimators=params["n_estimators"], min_child_samples=params["min_child_samples"],
                                 learning_rate=0.05, subsample=0.8, subsample_freq=1, colsample_bytree=0.8, reg_lambda=1.0,
                                 random_state=42, n_jobs=1, verbose=-1)
    if kind == "rf":
        from sklearn.ensemble import RandomForestRegressor
        return RandomForestRegressor(n_estimators=500, min_samples_leaf=params["min_samples_leaf"], max_features=0.33, random_state=42, n_jobs=1)
    raise ValueError(kind)


GRIDS = {
    "ridge": [{"alpha": 1.0}],
    "ridge_tuned": [{"alpha": a} for a in (0.01, 0.1, 1.0, 10.0, 100.0, 1000.0)],
    "enet": [{"alpha": a, "l1": l} for a in (1e-4, 1e-3, 1e-2, 0.1, 1.0) for l in (0.1, 0.5, 0.9)],
    "lgbm": [{"num_leaves": nl, "n_estimators": ne, "min_child_samples": mc} for nl in (7, 15) for ne in (100, 300) for mc in (20, 50)],
    "rf": [{"min_samples_leaf": m} for m in (5, 20)],
}
KIND = {"ridge": "ridge", "ridge_tuned": "ridge", "enet": "enet", "lgbm": "lgbm", "rf": "rf"}


def _fit_pred(kind, params, xtr, ytr, wtr, xte):
    est = make_estimator(kind, params)
    if kind in ("ridge", "enet"):
        est.fit(xtr, ytr, m__sample_weight=wtr)
    else:
        est.fit(xtr, ytr, sample_weight=wtr)
    return est.predict(xte)


def wrmse(y, p, w):
    return float(np.sqrt(np.average((y - p) ** 2, weights=w)))


def inner_folds(train: pd.DataFrame, T: int, inner_start: int = INNER_START):
    for Y in range(inner_start, T):
        tr = train[train["season"] <= Y - 2]
        te = train[train["season"] == Y - 1]
        if len(tr) >= 40 and len(te) >= 15:
            yield Y, tr, te


def fit_outer(estimator: str, train: pd.DataFrame, test: pd.DataFrame, feats: list[str], target: str, T: int) -> Fitted:
    """Tune on inner chronological folds (training rows only), refit on all training rows, predict test."""
    grid = GRIDS[estimator]
    kind = KIND[estimator]
    best = grid[0]
    if len(grid) > 1:
        scores = []
        for params in grid:
            errs = []
            for _, tr, te in inner_folds(train, T):
                xtr, xte, _ = _impute(tr, te, feats)
                errs.append(wrmse(te[target].to_numpy(float), _fit_pred(kind, params, xtr, tr[target].to_numpy(float), weights(tr), xte), weights(te)))
            scores.append(np.mean(errs))
        best = grid[int(np.argmin(scores))]
    xtr, xte, use = _impute(train, test, feats)
    pred = _fit_pred(kind, best, xtr, train[target].to_numpy(float), weights(train), xte)
    return Fitted(pred=pred, params=best, features=use)


def predictions_frame(sid, T, model_id, test, target, fitted: Fitted) -> pd.DataFrame:
    return pd.DataFrame({"study_id": sid, "mlbam_id": test["mlbam_id"].astype(int).to_numpy(), "season": test["season"].astype(int).to_numpy(),
                         "target_year": test["season"].astype(int).to_numpy() + 1, "outer_year": T, "model_id": model_id,
                         "y": test[target].to_numpy(float), "pred": fitted.pred, "w": weights(test),
                         "n_features": len(fitted.features), "params": json.dumps(fitted.params)})


# ----------------------------------------------------------------------- uncertainty
def paired_cluster_bootstrap(a: pd.DataFrame, b: pd.DataFrame, n_boot: int = 2000, seed: int = 42) -> dict:
    """ΔRMSE = RMSE(a) − RMSE(b) on pooled weighted errors; rows matched on key; resample players."""
    key = ["study_id", "mlbam_id", "season"]
    m = a[key + ["y", "pred", "w"]].merge(b[key + ["pred"]], on=key, suffixes=("_a", "_b"), validate="one_to_one")
    if len(m) != len(a) or len(m) != len(b):
        raise ValueError(f"unmatched rows: a={len(a)} b={len(b)} matched={len(m)}")
    m["ea"] = m["w"] * (m["y"] - m["pred_a"]) ** 2
    m["eb"] = m["w"] * (m["y"] - m["pred_b"]) ** 2
    g = m.groupby("mlbam_id")[["w", "ea", "eb"]].sum()
    sw, sa, sb = g["w"].to_numpy(), g["ea"].to_numpy(), g["eb"].to_numpy()
    point = float(np.sqrt(sa.sum() / sw.sum()) - np.sqrt(sb.sum() / sw.sum()))
    rng = np.random.default_rng(seed)
    P = len(g)
    counts = np.vstack([np.bincount(rng.integers(0, P, P), minlength=P) for _ in range(n_boot)]).astype(float)
    tw, ta, tb = counts @ sw, counts @ sa, counts @ sb
    d = np.sqrt(ta / tw) - np.sqrt(tb / tw)
    return {"delta_rmse": point, "ci_low": float(np.quantile(d, 0.025)), "ci_high": float(np.quantile(d, 0.975)),
            "p_improve_one_sided": float((1 + (d >= 0).sum()) / (n_boot + 1)), "n_rows": int(len(m)), "n_players": int(P), "n_boot": n_boot}


def per_year_table(preds: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for (sid, mid, T), g in preds.groupby(["study_id", "model_id", "outer_year"]):
        rows.append({"study_id": sid, "model_id": mid, "outer_year": T, "n": len(g), "wrmse": wrmse(g.y.to_numpy(), g.pred.to_numpy(), g.w.to_numpy()),
                     "rmse_unweighted": float(np.sqrt(((g.y - g.pred) ** 2).mean())), "mae_unweighted": float((g.y - g.pred).abs().mean())})
    return pd.DataFrame(rows)
