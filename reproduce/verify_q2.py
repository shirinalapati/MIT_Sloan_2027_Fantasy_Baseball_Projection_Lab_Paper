"""Recompute every published Question 2 result from the published forecasts and the rebuilt outcomes, and compare.

Inputs
  data/predictions/q2_direct_target_predictions.csv.gz   this study's forecasts (in the repository)
  local/reproduce/q2_outcomes.csv                         outcomes rebuilt from the MLB Stats API by reproduce/q2_outcomes.py
Compared against
  sloan2027_fantasy/two_question/results/nested_target_model_comparisons.csv   (primary, secondary, descriptive, sensitivity rows)
  sloan2027_fantasy/two_question/results/retrospective_2026.csv                (2026 rows; no p-values)
Method (as registered): RMSE weighted by w; ΔRMSE% = (RMSE_first - RMSE_second) / RMSE_second x 100; 95% paired player-cluster
bootstrap with 2,000 draws from numpy default_rng(42), one generator per comparison, players sorted by MLBAM id; two-sided bootstrap
p; Holm over the 12 primary comparisons; Benjamini-Hochberg within target over the 8 secondary comparisons.
Usage: python reproduce/verify_q2.py      (exit code 0 when every value matches to 1e-9)
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
RES = REPO / "sloan2027_fantasy/two_question/results"
SEED, NBOOT = 42, 2000
OUTER = [2021, 2022, 2023, 2024, 2025]
TOL = 1e-9


def wrmse(y, p, w) -> float:
    return float(np.sqrt(np.sum(w * (y - p) ** 2) / np.sum(w)))


def boot_counts(n: int) -> np.ndarray:
    rng = np.random.default_rng(SEED)
    M = np.empty((NBOOT, n))
    for i in range(NBOOT):
        M[i] = np.bincount(rng.integers(0, n, n), minlength=n)
    return M


_CACHE: dict = {}


def compare(W: pd.DataFrame, a: str, b: str, wcol: str = "w") -> dict:
    m = W.dropna(subset=["y", wcol, a, b])
    y, w, pa, pb = (m[c].to_numpy(float) for c in ("y", wcol, a, b))
    g = pd.DataFrame({"c": m.mlbam_id.to_numpy(), "w": w, "ea": w * (y - pa) ** 2, "eb": w * (y - pb) ** 2}).groupby("c", sort=True).sum()
    sw, sa, sb = g.w.to_numpy(), g.ea.to_numpy(), g.eb.to_numpy()
    ra, rb = np.sqrt(sa.sum() / sw.sum()), np.sqrt(sb.sum() / sw.sum())
    M = _CACHE.setdefault(len(g), boot_counts(len(g)))
    tw = M @ sw
    d = np.sqrt((M @ sa) / tw) - np.sqrt((M @ sb) / tw)
    dp = 100 * d / np.sqrt((M @ sb) / tw)
    p2 = min(1.0, 2 * min((1 + (d >= 0).sum()) / (NBOOT + 1), (1 + (d <= 0).sum()) / (NBOOT + 1)))
    per = [(T, wrmse(gg.y.to_numpy(), gg[a].to_numpy(), gg[wcol].to_numpy()) - wrmse(gg.y.to_numpy(), gg[b].to_numpy(), gg[wcol].to_numpy()))
           for T, gg in m.groupby("outcome_season")]
    return {"rmse_a": ra, "rmse_b": rb, "delta_pct": 100 * (ra - rb) / rb, "ci_low_pct": float(np.quantile(dp, 0.025)),
            "ci_high_pct": float(np.quantile(dp, 0.975)), "p_two_sided": p2, "n_rows": len(m), "n_players": len(g),
            "seasons_improved": int(sum(x < 0 for _, x in per))}


def holm(p: np.ndarray) -> np.ndarray:
    m, out, run = len(p), np.empty(len(p)), 0.0
    for rank, i in enumerate(np.argsort(p, kind="mergesort")):
        run = max(run, min(1.0, (m - rank) * p[i]))
        out[i] = run
    return out


def bh(p: np.ndarray) -> np.ndarray:
    m, out, run = len(p), np.empty(len(p)), 1.0
    for r, i in enumerate(np.argsort(p, kind="mergesort")[::-1]):
        run = min(run, p[i] * m / (m - r))
        out[i] = min(1.0, run)
    return out


def main() -> int:
    pred = pd.read_csv(REPO / "data/predictions/q2_direct_target_predictions.csv.gz")
    out_path = REPO / "local/reproduce/q2_outcomes.csv"
    if not out_path.exists():
        sys.exit("Run reproduce/q2_outcomes.py first (it downloads the season totals from the MLB Stats API).")
    outc = pd.read_csv(out_path)
    key = ["target", "window_T", "mlbam_id", "season"]
    wide = {}
    for t, g in pred.groupby("target"):
        W = g.pivot(index=key[1:], columns="model_id", values="pred").reset_index()
        W = W.merge(outc[outc.target == t].drop(columns="target"), on=key[1:], how="left", validate="one_to_one")
        wide[t] = W.sort_values(key[1:]).reset_index(drop=True)

    pub = pd.read_csv(RES / "nested_target_model_comparisons.csv")
    rows = []
    for r in pub.itertuples(index=False):
        a, b = r.comparison.split(" vs ")
        W = wide[r.target][wide[r.target].window_T.isin(OUTER)]
        wcol = "w"
        if r.variant == "realised-IP weights":
            wcol = "ip_T"
        elif r.variant == "IP >= 50 cohort":
            W = W[W.ip_T >= 50]
        rows.append({"file": "comparisons", "target": r.target, "comparison": r.comparison, "variant": r.variant, "family": r.family, **compare(W, a, b, wcol)})
    rec = pd.DataFrame(rows)
    prim = rec.family.eq("primary")
    rec.loc[prim, "p_adj"] = holm(rec.loc[prim, "p_two_sided"].to_numpy())
    for t in rec.target.unique():
        sec = rec.family.eq("secondary") & rec.target.eq(t)
        rec.loc[sec, "p_adj"] = bh(rec.loc[sec, "p_two_sided"].to_numpy())

    r26 = pd.read_csv(RES / "retrospective_2026.csv")
    rows26 = []
    for r in r26.itertuples(index=False):
        a, b = r.comparison.split(" vs ")
        rows26.append({"file": "2026", "target": r.target, "comparison": r.comparison, "variant": "2026",
                       **compare(wide[r.target][wide[r.target].window_T == 2026], a, b)})
    rec26 = pd.DataFrame(rows26)

    checks = []
    m = rec.merge(pub, on=["target", "comparison", "variant"], suffixes=("", "_pub"))
    for c in ("rmse_a", "rmse_b", "delta_pct", "ci_low_pct", "ci_high_pct", "p_two_sided", "p_adj", "n_rows", "n_players", "seasons_improved"):
        both = m[[c, f"{c}_pub"]].dropna()
        checks.append(("comparisons", c, len(both), float((both[c] - both[f"{c}_pub"]).abs().max()) if len(both) else 0.0))
    m26 = rec26.merge(r26, on=["target", "comparison"], suffixes=("", "_pub"))
    for c in ("rmse_a", "rmse_b", "delta_pct", "ci_low_pct", "ci_high_pct", "n_rows", "n_players"):
        checks.append(("2026", c, len(m26), float((m26[c] - m26[f"{c}_pub"]).abs().max())))
    rep = pd.DataFrame(checks, columns=["file", "column", "values_compared", "max_abs_difference"])
    rep["status"] = np.where(rep.max_abs_difference <= TOL, "MATCH", "DIFFERS")
    (REPO / "local/reproduce").mkdir(parents=True, exist_ok=True)
    rec.to_csv(REPO / "local/reproduce/q2_recomputed_comparisons.csv", index=False)
    print(f"Recomputed {len(rec)} comparison rows and {len(rec26)} 2026 rows from the published forecasts.\n")
    print(rep.to_string(index=False))
    headline = rec[prim].assign(result=lambda d: d.apply(lambda x: f"{x.delta_pct:+.2f}% [{x.ci_low_pct:+.2f}, {x.ci_high_pct:+.2f}] Holm p {x.p_adj:.3f}", axis=1))
    print("\nPrimary comparisons (outcome seasons 2021-2025):")
    print(headline[["target", "comparison", "result"]].to_string(index=False))
    ok = (rep.status == "MATCH").all()
    print("\nALL MATCH" if ok else "\nSOME VALUES DIFFER (see table above)")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
