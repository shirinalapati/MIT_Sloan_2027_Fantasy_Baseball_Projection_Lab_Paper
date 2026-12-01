"""E10 negative controls: placebo features through the canonical gates (protocol §5).
Per study: 20 within-season permutations of randomly chosen real numeric skill candidates + 5 Gaussian
noise features (seed 42); each placebo is its own family. Configurations: canonical (train <=2024,
inner years 2019-2025) and nested windows T=2021-2025 (inner years 2018..T-1)."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from joblib import Parallel, delayed

sys.path.insert(0, str(Path(__file__).resolve().parent))
W = Path(__file__).resolve().parents[2]
OUT = W / "sloan2027/results/placebo"


def add_placebos(sample: pd.DataFrame, spec, seed: int = 42):
    from psl.catalog import FeatureSpec
    rng = np.random.default_rng(seed)
    pool = [f.name for f in spec.features if f.role == "skill" and f.name in sample.columns and pd.api.types.is_numeric_dtype(sample[f.name])]
    specs, s = [], sample.copy()
    for k in range(20):
        src = pool[int(rng.integers(0, len(pool)))]
        name = f"placebo_perm{k}_{src}"
        s[name] = s.groupby("season")[src].transform(lambda x: x.sample(frac=1.0, random_state=int(rng.integers(0, 1e9))).to_numpy())
        specs.append(FeatureSpec(name, f"placebo_{k}", (name,), "skill", True, f"permuted {src}"))
    for k in range(5):
        name = f"placebo_noise{k}"
        s[name] = rng.normal(size=len(s))
        specs.append(FeatureSpec(name, f"placebo_noise_{k}", (name,), "skill", True, "Gaussian noise"))
    return s, specs


def window(sid: str, T: int, inner_start: int) -> pd.DataFrame:
    import lib_nested as L
    spec, sample, seasons = L.load(sid)
    sample, pspecs = add_placebos(sample, spec)
    train = sample[sample.season <= T - 2].reset_index(drop=True)
    seasons_win = seasons[pd.to_numeric(seasons["season"], errors="coerce") <= T - 1]
    L.B.EXPANDING_TEST_YEARS = list(range(inner_start, T))
    try:
        _, baseline = L.R._baselines_for_study(spec, train)
        rows = []
        for ps in pspecs:
            r = L.E.admit_feature(player_type=spec.player_type, spec=ps, sample=train, seasons=seasons_win, baseline=baseline, target=spec.target, family_cols=None, component=spec.component)
            rows.append({"study_id": sid, "outer_year": T, "config": "canonical" if inner_start == 2019 else "nested", "placebo": ps.name,
                         "verdict": r.verdict, "oos_rmse_delta": r.oos_rmse_delta, "folds_improved": r.folds_improved, "n_folds": r.n_folds,
                         "ci_high": r.oos_rmse_ci_high, "baseline_rmse": r.baseline_rmse})
    finally:
        L.B.EXPANDING_TEST_YEARS = L.CANONICAL_TEST_YEARS
    return pd.DataFrame(rows)


if __name__ == "__main__":
    import lib_nested as L
    OUT.mkdir(parents=True, exist_ok=True)
    tasks = [(s, 2026, 2019) for s in L.STUDIES] + [(s, T, 2018) for s in L.STUDIES for T in L.OUTER_YEARS]
    R = pd.concat(Parallel(n_jobs=9, backend="loky")(delayed(window)(*t) for t in tasks), ignore_index=True)
    R.to_csv(OUT / "placebo_verdicts.csv", index=False)
    R["admitted"] = R.verdict.isin(["Projection", "Augmented Projection"])
    s = R.groupby(["config", "study_id"]).agg(placebos=("placebo", "size"), admitted=("admitted", "sum"), mean_delta=("oos_rmse_delta", "mean")).reset_index()
    print(s.to_string(index=False)); print("overall false-admission rate:", R.groupby("config").admitted.mean().round(4).to_dict())
    print(R[R.admitted][["config", "study_id", "outer_year", "placebo", "oos_rmse_delta", "folds_improved"]].to_string(index=False))
