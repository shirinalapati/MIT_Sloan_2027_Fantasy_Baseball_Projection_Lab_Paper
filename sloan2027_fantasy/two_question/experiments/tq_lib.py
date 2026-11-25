"""Shared code for the two-question direct fantasy-target extension (RQ2).

Protocol: sloan2027_fantasy/two_question/protocol/direct_fantasy_targets_v1.md (registered in commit 91233dd,
before any direct-target model was fit).

Read-only inputs come from a Projection-Signal-Lab checkout (PSL_ROOT, see fb_lib). Nothing under PSL_ROOT is
written: the original engine's side-files are redirected to a scratch folder under <repo>/local/.
Player-level outputs go to <repo>/local/two_question/ (git-ignored). Aggregate outputs go to two_question/.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
TQ = HERE.parent
REPO = TQ.parents[1]
sys.path.insert(0, str(REPO / "sloan2027_fantasy" / "experiments"))
import fb_lib as F  # noqa: E402  (sets PSL_ROOT and puts PSL_ROOT/src on sys.path; side-effect free)

LOCAL = REPO / "local" / "two_question"
LOCAL.mkdir(parents=True, exist_ok=True)
RESULTS = TQ / "results"
DATA_OUT = TQ / "data"
AUD = TQ / "audits"
for _d in (RESULTS, DATA_OUT, AUD):
    _d.mkdir(parents=True, exist_ok=True)

TARGETS = ["hr", "sb", "era", "whip"]
GROUP = {"hr": "hitter", "sb": "hitter", "era": "pitcher", "whip": "pitcher"}
YCOL = {t: f"y_{t}" for t in TARGETS}
UNITS = {"hr": "HR", "sb": "SB", "era": "earned runs per 9 IP", "whip": "baserunners (BB+H) per IP"}
LABEL = {"hr": "Home runs", "sb": "Stolen bases", "era": "ERA", "whip": "WHIP"}
PRIMARY_UP = {"hr": "up_woba", "sb": "up_br", "era": "up_fip", "whip": "up_fip"}
UP_ALL = {"hitter": ["up_woba", "up_br", "up_fld", "up_hwar"], "pitcher": ["up_fip", "up_pwar"]}
UP_TARGETS = {"hitter": ["woba", "br", "fld", "hwar"], "pitcher": ["fip", "pwar"]}

OUTER = [2021, 2022, 2023, 2024, 2025]
WINDOWS = OUTER + [2026]
INNER_START = 2018
MODEL_TRAIN_START = 2017       # first feature season used to fit the comparison models (protocol §4)
SEED = 42
N_BOOT = 2000
COVID = 162.0 / 60.0
RATIO_FLOOR_IP = 20.0          # ERA/WHIP accuracy cohort: IP in outcome season >= 20 (protocol §2)

BF = {
    "hr": ["age", "age_c2", "pa_t", "pa_lag1", "pa_marcel", "hr_rate_m3", "hr_proj_m3", "hr_t", "park_factor", "is_catcher"],
    "sb": ["age", "age_c2", "pa_t", "pa_lag1", "pa_marcel", "sb_opp_rate_m3", "opp_per_pa_m3", "sb_proj_m3", "sb_t", "sb_rules_era", "is_catcher"],
    "era": ["age", "age_c2", "ip_t", "ip_lag1", "ip_marcel", "starter_role", "gs_share", "era_m3", "era_t", "park_factor"],
    "whip": ["age", "age_c2", "ip_t", "ip_lag1", "ip_marcel", "starter_role", "gs_share", "whip_m3", "whip_t", "park_factor"],
}
BF2 = {
    "hr": ["age", "pa_t", "hr_rate_w2", "park_factor"],
    "sb": ["age", "pa_t", "sb_rate_w2"],
    "era": ["age", "ip_t", "starter_role", "era_w2", "park_factor"],
    "whip": ["age", "ip_t", "starter_role", "whip_w2", "park_factor"],
}


def sample_path(group: str) -> Path:
    return LOCAL / f"{group}_sample.parquet"


def seasons_path(group: str) -> Path:
    return LOCAL / f"{group}_seasons.parquet"


def load_sample(group: str) -> pd.DataFrame:
    s = pd.read_parquet(sample_path(group))
    s["season"] = s["season"].astype(int)
    return s


def candidates(target: str) -> pd.DataFrame:
    e = pd.read_csv(DATA_OUT / "metric_target_eligibility.csv")
    return e[(e.target == target) & (e.status == "evaluated")]


def sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


# ----------------------------------------------------------------------------- original engine (side-files redirected)
_ENGINE = {}


def engine():
    """Import the original admission engine with its ARTIFACTS side-files pointed at <repo>/local (never PSL_ROOT)."""
    if _ENGINE:
        return _ENGINE["B"], _ENGINE["E"], _ENGINE["R"]
    import psl.config as cfg
    scratch = LOCAL / "_engine_scratch" / str(os.getpid())
    scratch.mkdir(parents=True, exist_ok=True)
    cfg.ARTIFACTS = scratch
    import psl.models.baselines as B
    from psl.admission import engine as E
    from psl.admission import run as R
    R.ARTIFACTS = scratch
    _ENGINE.update(B=B, E=E, R=R, canonical=list(cfg.EXPANDING_TEST_YEARS))
    return B, E, R


# ----------------------------------------------------------------------------- estimators (same code as lib_nested)
def weights(df: pd.DataFrame) -> np.ndarray:
    for c in ("model_weight", "pa", "ip", "def_inn"):
        if c in df.columns:
            return np.clip(pd.to_numeric(df[c], errors="coerce").fillna(1.0).to_numpy(float), 1.0, None)
    return np.ones(len(df))


def impute(train: pd.DataFrame, test: pd.DataFrame, feats: list[str], min_cov: float = 0.05):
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
                                 random_state=SEED, n_jobs=1, verbose=-1)
    raise ValueError(kind)


GRIDS = {
    "ridge": [{"alpha": 1.0}],
    "ridge_tuned": [{"alpha": a} for a in (0.01, 0.1, 1.0, 10.0, 100.0, 1000.0)],
    "enet": [{"alpha": a, "l1": l} for a in (1e-4, 1e-3, 1e-2, 0.1, 1.0) for l in (0.1, 0.5, 0.9)],
    "lgbm": [{"num_leaves": nl, "n_estimators": ne, "min_child_samples": mc} for nl in (7, 15) for ne in (100, 300) for mc in (20, 50)],
}
KIND = {"ridge": "ridge", "ridge_tuned": "ridge", "enet": "enet", "lgbm": "lgbm"}


def _fit_pred(kind, params, xtr, ytr, wtr, xte):
    est = make_estimator(kind, params)
    if kind in ("ridge", "enet"):
        est.fit(xtr, ytr, m__sample_weight=wtr)
    else:
        est.fit(xtr, ytr, sample_weight=wtr)
    return est.predict(xte)


def wrmse(y, p, w) -> float:
    return float(np.sqrt(np.average((np.asarray(y, float) - np.asarray(p, float)) ** 2, weights=w)))


def inner_folds(train: pd.DataFrame, T: int, inner_start: int = INNER_START):
    for Y in range(inner_start, T):
        tr = train[train["season"] <= Y - 2]
        te = train[train["season"] == Y - 1]
        if len(tr) >= 40 and len(te) >= 15:
            yield Y, tr, te


@dataclass
class Fitted:
    pred: np.ndarray
    params: dict
    features: list


def fit_outer(estimator: str, train: pd.DataFrame, test: pd.DataFrame, feats: list[str], target: str, T: int) -> Fitted:
    """Tune on inner chronological folds of the training rows only, refit on all training rows, predict test rows."""
    grid, kind = GRIDS[estimator], KIND[estimator]
    best = grid[0]
    if len(grid) > 1:
        scores = []
        for params in grid:
            errs = []
            for _, tr, te in inner_folds(train, T):
                xtr, xte, _ = impute(tr, te, feats)
                errs.append(wrmse(te[target].to_numpy(float), _fit_pred(kind, params, xtr, tr[target].to_numpy(float), weights(tr), xte), weights(te)))
            scores.append(np.mean(errs) if errs else np.inf)
        best = grid[int(np.argmin(scores))]
    xtr, xte, use = impute(train, test, feats)
    pred = _fit_pred(kind, best, xtr, train[target].to_numpy(float), weights(train), xte)
    return Fitted(pred=pred, params=best, features=use)


# ----------------------------------------------------------------------------- uncertainty
def paired_bootstrap(m: pd.DataFrame, a: str, b: str, y="y", w="w", cluster="mlbam_id", n_boot=N_BOOT, seed=SEED) -> dict:
    """ΔRMSE = RMSE(a) − RMSE(b) on pooled weighted errors; resample players (clusters). Two-sided bootstrap p."""
    m = m[[cluster, y, w, a, b]].dropna()
    g = pd.DataFrame({"c": m[cluster].to_numpy(), "w": m[w].to_numpy(),
                      "ea": (m[w] * (m[y] - m[a]) ** 2).to_numpy(), "eb": (m[w] * (m[y] - m[b]) ** 2).to_numpy(),
                      "aa": (m[w] * (m[y] - m[a]).abs()).to_numpy(), "ab": (m[w] * (m[y] - m[b]).abs()).to_numpy()}).groupby("c").sum()
    sw, sa, sb, ma, mb = (g[k].to_numpy() for k in ("w", "ea", "eb", "aa", "ab"))
    ra, rb = np.sqrt(sa.sum() / sw.sum()), np.sqrt(sb.sum() / sw.sum())
    rng = np.random.default_rng(seed)
    P = len(g)
    counts = np.vstack([np.bincount(rng.integers(0, P, P), minlength=P) for _ in range(n_boot)]).astype(float)
    tw, ta, tb = counts @ sw, counts @ sa, counts @ sb
    d = np.sqrt(ta / tw) - np.sqrt(tb / tw)
    dpct = 100 * d / np.sqrt(tb / tw)
    dmae = (counts @ ma - counts @ mb) / tw
    p2 = min(1.0, 2 * min((1 + (d >= 0).sum()) / (n_boot + 1), (1 + (d <= 0).sum()) / (n_boot + 1)))
    return {"rmse_a": float(ra), "rmse_b": float(rb), "delta_rmse": float(ra - rb), "delta_pct": float(100 * (ra - rb) / rb),
            "ci_low": float(np.quantile(d, 0.025)), "ci_high": float(np.quantile(d, 0.975)),
            "ci_low_pct": float(np.quantile(dpct, 0.025)), "ci_high_pct": float(np.quantile(dpct, 0.975)),
            "mae_a": float(ma.sum() / sw.sum()), "mae_b": float(mb.sum() / sw.sum()), "delta_mae": float((ma.sum() - mb.sum()) / sw.sum()),
            "mae_ci_low": float(np.quantile(dmae, 0.025)), "mae_ci_high": float(np.quantile(dmae, 0.975)),
            "p_two_sided": float(p2), "n_rows": int(len(m)), "n_players": int(P), "n_boot": n_boot}


def holm(p: pd.Series) -> pd.Series:
    p = p.astype(float)
    order = p.sort_values().index
    m, adj, running = len(p), {}, 0.0
    for i, idx in enumerate(order):
        running = max(running, min(1.0, (m - i) * p[idx]))
        adj[idx] = running
    return pd.Series(adj).reindex(p.index)


def bh(p: pd.Series) -> pd.Series:
    p = p.astype(float)
    m = len(p)
    order = p.sort_values(ascending=False).index
    adj, running = {}, 1.0
    for r, idx in enumerate(order):
        k = m - r
        running = min(running, p[idx] * m / k)
        adj[idx] = min(1.0, running)
    return pd.Series(adj).reindex(p.index)
