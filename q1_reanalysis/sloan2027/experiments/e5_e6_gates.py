"""E5 gate ablations + E6 threshold sensitivity (protocol §3), nested outer years 2021-2025.

Per-feature gate metrics were computed inside each training window by the canonical engine
(results/nested/admission/*_raw.parquet). A variant re-decides verdicts with `decide_cfg`
(a parameterized transcription of engine.decide_verdict, verified identical at defaults),
re-runs the canonical greedy family step inside the same window, refits ridge on
baseline + S_T, and predicts the identical outer rows.
Ridge-alpha variants recompute the window metrics (full nested admission with alpha patched).
"""
from __future__ import annotations

import json
import sys
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np
import pandas as pd
from joblib import Parallel, delayed

sys.path.insert(0, str(Path(__file__).resolve().parent))
W = Path(__file__).resolve().parents[2]
ADM = W / "sloan2027/results/nested/admission"
OUT = W / "sloan2027/results/gates"


@dataclass(frozen=True)
class Cfg:
    material: float = 0.005
    share: float = 0.6
    min_folds: int = 3
    cov_a: float = 0.70
    cov_b: float = 0.90
    corr: float = 0.92
    sub_n: int = 150
    use_material: bool = True
    use_consistency: bool = True
    use_sign: bool = True
    use_coverage: bool = True
    use_subgroup: bool = True
    use_family: bool = True


D = Cfg()
VARIANTS = {
    "default": D,
    "abl_no_material": replace(D, use_material=False), "abl_no_consistency": replace(D, use_consistency=False),
    "abl_no_sign": replace(D, use_sign=False), "abl_no_coverage": replace(D, use_coverage=False),
    "abl_no_subgroup": replace(D, use_subgroup=False), "abl_no_family": replace(D, use_family=False),
    **{f"thr_material_{v}": replace(D, material=v) for v in (0.0, 0.0025, 0.01, 0.02)},
    **{f"thr_share_{v}": replace(D, share=v) for v in (0.5, 0.75)},
    **{f"thr_minfolds_{v}": replace(D, min_folds=v) for v in (2, 4)},
    "thr_cov_0.5_0.8": replace(D, cov_a=0.5, cov_b=0.8), "thr_cov_0.8_0.95": replace(D, cov_a=0.8, cov_b=0.95),
    **{f"thr_corr_{v}": replace(D, corr=v) for v in (0.85, 0.95)},
    **{f"thr_subn_{v}": replace(D, sub_n=v) for v in (100, 250)},
}


def _num(x):
    try:
        v = float(x)
        return None if np.isnan(v) else v
    except (TypeError, ValueError):
        return None


def decide_cfg(r: dict, c: Cfg) -> str:
    if r["role"] in ("environment", "demographic"):
        return "Context"
    extra = r.get("extra") or {}
    in_baseline = bool(extra.get("in_baseline"))
    delta, br = _num(r.get("oos_rmse_delta")), _num(r.get("baseline_rmse"))
    material = False
    if delta is not None and br:
        material = (abs(delta) >= c.material * br and delta < 0) if c.use_material else delta < 0
    lo, hi = _num(r.get("oos_rmse_ci_low")), _num(r.get("oos_rmse_ci_high"))
    ci_good = None if lo is None or hi is None else hi < 0
    consistent = (_num(r.get("folds_improved")) or 0) >= c.share
    n_folds = int(_num(r.get("n_folds")) or 0)
    enough = n_folds >= c.min_folds
    predictive = bool(material and enough and ((ci_good or consistent) if c.use_consistency else True))
    if predictive and in_baseline and r["role"] == "skill":
        return "Projection"
    redundant = False
    nested, mc = _num(r.get("nested_rmse_delta")), _num(r.get("max_corr_with_baseline"))
    if nested is not None and br:
        redundant = nested > -c.material * br
    elif mc is not None and mc > c.corr and not predictive:
        redundant = True
    unstable_coef = c.use_sign and (_num(r.get("coef_sign_changes")) or 0) >= 2
    cov = _num(r.get("coverage")) or 0
    limited = c.use_coverage and (cov < c.cov_a or (bool(r.get("missing_systematic")) and cov < c.cov_b))
    sub_fail = False
    sg = r.get("subgroup") or {}
    if c.use_subgroup and isinstance(sg, dict):
        large = [p["rmse_delta"] for p in sg.values() if isinstance(p, dict) and p.get("ok") and (p.get("n") or 0) >= c.sub_n and p.get("rmse_delta") is not None]
        if len(large) >= 2 and sum(d > c.material * (br or 0) for d in large) / len(large) >= 0.5:
            sub_fail = True
    if n_folds < c.min_folds and limited:
        return "Insufficient Evidence"
    if predictive and not redundant and not unstable_coef and not sub_fail:
        return "Augmented Projection" if limited else "Projection"
    if predictive and limited:
        return "Augmented Projection"
    if predictive and redundant:
        return "Diagnostic" if r.get("process") else "Exclude"
    if r.get("process"):
        return "Diagnostic"
    return "Exclude"


def _load_raw(sid, T, tag):
    import lib_nested as L
    from psl.admission.run import parse_admission_frame
    raw = parse_admission_frame(pd.read_parquet(ADM / f"{sid}_T{T}_{tag}_raw.parquet"))
    meta = json.loads((ADM / f"{sid}_T{T}_{tag}_meta.json").read_text())
    return raw, meta


def select(sid: str, T: int, c: Cfg, tag: str = "default") -> tuple[list[str], list[str]]:
    import lib_nested as L
    raw, meta = _load_raw(sid, T, tag)
    spec, sample, _ = L.load(sid)
    train = sample[sample.season <= T - 2].reset_index(drop=True)
    baseline = meta["baseline"]
    t = raw.copy()
    t["verdict"] = [decide_cfg(r, c) for r in t.to_dict(orient="records")]
    if c.use_family:
        L.B.EXPANDING_TEST_YEARS = meta["inner_years"]
        L.R.MATERIAL_LIFT_FRAC = c.material
        try:
            t = L.R._greedy_family_representatives(t, train, baseline, spec.target, spec.families)
        finally:
            L.B.EXPANDING_TEST_YEARS = L.CANONICAL_TEST_YEARS
            L.R.MATERIAL_LIFT_FRAC = 0.005
    sel = t.loc[t["verdict"].eq("Projection") & ~t["feature"].isin(baseline), "feature"].tolist()
    return baseline, sel


def run_variant(sid: str, T: int, name: str, tag: str = "default") -> pd.DataFrame:
    import lib_nested as L
    c = VARIANTS[name] if name in VARIANTS else D
    spec, sample, _ = L.load(sid)
    train = sample[sample.season <= T - 2].reset_index(drop=True)
    test = sample[sample.season == T - 1].reset_index(drop=True)
    baseline, sel = select(sid, T, c, tag)
    alpha = {"alpha0.1": 0.1, "alpha10": 10.0}.get(tag, 1.0)
    fit = L.fit_outer("ridge", train, test, [*baseline, *sel], spec.target, T) if alpha == 1.0 else _ridge_alpha(train, test, [*baseline, *sel], spec.target, alpha)
    pf = L.predictions_frame(sid, T, f"ADM[{name}{'' if tag == 'default' else '|' + tag}]", test, spec.target, fit)
    pf["selected"] = ",".join(sel)
    return pf


def _ridge_alpha(train, test, feats, target, alpha):
    import lib_nested as L
    xtr, xte, use = L._impute(train, test, feats)
    pred = L._fit_pred("ridge", {"alpha": alpha}, xtr, train[target].to_numpy(float), L.weights(train), xte)
    return L.Fitted(pred=pred, params={"alpha": alpha}, features=use)


def alpha_window(sid, T, alpha):
    import lib_nested as L
    L.B.RIDGE_ALPHA = alpha
    try:
        return L.admission_window(sid, T, tag=f"alpha{alpha:g}")
    finally:
        L.B.RIDGE_ALPHA = 1.0


if __name__ == "__main__":
    import lib_nested as L
    OUT.mkdir(parents=True, exist_ok=True)
    mode = sys.argv[1]
    if mode == "verify":  # decide_cfg(defaults) == canonical verdicts; selection == stored nested selection
        bad, n, sel_bad = 0, 0, []
        for sid in L.STUDIES:
            for T in L.OUTER_YEARS + [2026]:
                raw, meta = _load_raw(sid, T, "default")
                for r in raw.to_dict(orient="records"):
                    n += 1
                    bad += decide_cfg(r, D) != r["verdict"]
                if T in L.OUTER_YEARS and sorted(select(sid, T, D)[1]) != sorted(meta["selected"]):
                    sel_bad.append((sid, T))
        canon = pd.read_parquet(W / "sloan2027/results/nested/admission/pitching_fip_T2026_canonequiv_raw.parquet")
        print(f"verdict rows checked {n}, mismatches {bad}; selection mismatches {sel_bad}")
    elif mode == "variants":
        tasks = [(s, T, v) for v in VARIANTS for s in L.STUDIES for T in L.OUTER_YEARS]
        res = Parallel(n_jobs=9, backend="loky")(delayed(run_variant)(*t) for t in tasks)
        pd.concat(res, ignore_index=True).to_parquet(OUT / "predictions_variants.parquet", index=False)
        print("variant predictions:", len(res))
    elif mode == "alpha":
        tasks = [(s, T, a) for a in (0.1, 10.0) for s in L.STUDIES for T in L.OUTER_YEARS]
        Parallel(n_jobs=9, backend="loky")(delayed(alpha_window)(*t) for t in tasks)
        res = Parallel(n_jobs=9, backend="loky")(delayed(run_variant)(s, T, "default", f"alpha{a:g}") for a in (0.1, 10.0) for s in L.STUDIES for T in L.OUTER_YEARS)
        pd.concat(res, ignore_index=True).to_parquet(OUT / "predictions_alpha.parquet", index=False)
        print("alpha predictions:", len(res))
