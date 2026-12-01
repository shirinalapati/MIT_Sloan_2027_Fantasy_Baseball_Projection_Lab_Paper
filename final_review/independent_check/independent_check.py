#!/usr/bin/env python3
"""Independent numeric audit (read-only) of the Sloan 2027 two-question paper.

Re-derives the key Question 1 (Q1) and Question 2 (Q2) numbers from the lowest-level saved artifacts with code written
for this audit (nothing is imported from the study pipeline), and compares them with the summary tables, the paper text
(the blind DOCX, read in memory) and the app data. Writes, inside this folder only:

    claims_check.csv                one row per checked claim; status MATCH / MISMATCH / NOT_REPRODUCIBLE / NOTE
    recomputed_q2_comparisons.csv   full-precision recomputation of every Q2 comparison used in the checks

Run with an interpreter that has pandas, numpy, pyarrow and scipy (nothing is installed by this script), e.g.
    PSL_ROOT=<path to the original study's sloan-2027 worktree> python3 -B independent_check.py   # needs pandas, numpy, scipy, pyarrow
Deterministic: bootstrap seed 42 exactly as declared (plus fixed alternative seeds 1-20 for a Monte Carlo check); no
network; nothing outside this folder is written. The protected Q1 worktree is opened read-only.

Status rule: a number "as stated" is a MATCH when every recomputed value rounds to it at the precision it is displayed
with (or agrees to 1e-6 when the statement is a full-precision CSV value). A value that is off only because an
intermediate value was rounded first (double rounding) is reported as NOTE, not MATCH or MISMATCH.
"""
from __future__ import annotations

import hashlib
import html
import json
import os
import re
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

# ----------------------------------------------------------------------------------------------------------- paths
REPO = Path(__file__).resolve().parents[2]
TQ = REPO / "sloan2027_fantasy" / "two_question"
RES = TQ / "results"
DATA = TQ / "data"
LOCAL = REPO / "local" / "two_question"
APP_JSON = REPO / "app" / "public" / "data" / "direct_targets.json"
FIGDATA = TQ / "figures" / "data"


def _paper_docx() -> Path:
    """The paper folder is being rewritten by another process: use the newest top-level blind DOCX if one exists,
    otherwise the archived 2026-11-25 blind DOCX (the last complete manuscript)."""
    top = sorted((p for p in (TQ / "paper").glob("*.docx") if "blind" in p.name.lower()), key=lambda p: p.stat().st_mtime)
    if top:
        return top[-1]
    arch = sorted((TQ / "paper").glob("archive_*/*blind*.docx"), key=lambda p: p.stat().st_mtime)
    if arch:
        return arch[-1]
    return TQ / "paper" / "sloan_2027_two_question_named.docx"


PAPER_DOCX = _paper_docx()
Q1W = Path(os.environ.get("PSL_ROOT", REPO.parent / "Future_Predictor" / ".worktrees" / "sloan-2027"))  # protected worktree: READ ONLY
Q1 = Q1W / "sloan2027"
OUT = Path(__file__).resolve().parent
assert OUT == REPO / "final_review" / "independent_check", f"refusing to run outside the audit folder: {OUT}"

TARGETS = ["hr", "sb", "era", "whip"]
GROUP = {"hr": "hitter", "sb": "hitter", "era": "pitcher", "whip": "pitcher"}
OUTER = [2021, 2022, 2023, 2024, 2025]
SEED, NBOOT = 42, 2000
PRIMARY = [("C", "A"), ("B", "A"), ("C", "B")]
SECONDARY = [("D", "C"), ("D", "B"), ("B_all", "A"), ("KS_ridge", "C"), ("KS_ridge_tuned", "C"), ("KS_enet", "C"), ("KS_lgbm", "C"), ("A2", "A")]
REL = lambda p: str(p).replace(str(REPO) + "/", "").replace(str(Q1W) + "/", "[Q1 worktree]/")

ROWS: list[dict] = []
DETAIL: list[dict] = []


def add(cid, claim, expected, recomputed, src, method, abs_diff, status, note=""):
    ROWS.append({"claim_id": cid, "claim": claim, "expected": expected, "recomputed": recomputed,
                 "source_files": src if isinstance(src, str) else "; ".join(REL(s) for s in src),
                 "method": method, "abs_diff": abs_diff if abs_diff is None or isinstance(abs_diff, str) else float(abs_diff),
                 "status": status, "note": note})


# ----------------------------------------------------------------------------------------------------------- helpers
NUM = re.compile(r"[−\-+]?\d+(?:\.\d+)?")


def parse_nums(s: str) -> list[tuple[float, int]]:
    """Numbers as displayed, with their number of decimals ('−4.8%' -> (-4.8, 1)). Unicode minus is handled."""
    out = []
    for tok in NUM.findall(str(s).replace(",", "")):
        t = tok.replace("−", "-")
        out.append((float(t), len(t.split(".")[1]) if "." in t else 0))
    return out


def judge_display(stated: str, values, idx=None) -> tuple[float, str, str]:
    """Compare recomputed values with numbers parsed from a displayed statement, at the displayed precision."""
    nums = parse_nums(stated)
    if idx is not None:
        nums = [nums[i] for i in idx]
    values = list(np.atleast_1d(np.asarray(values, float)))
    assert len(nums) == len(values), (stated, nums, values)
    diffs, strict_ok, double_ok = [], True, True
    for (v, nd), r in zip(nums, values):
        d = abs(v - r)
        diffs.append(d)
        if d > 0.5 * 10 ** (-nd) + 1e-9:
            strict_ok = False
            if abs(round(round(r, nd + 1), nd) - v) > 1e-9:
                double_ok = False
    if strict_ok:
        return max(diffs), "MATCH", ""
    if double_ok:
        return max(diffs), "NOTE", "double rounding: the displayed value comes from rounding an already-rounded number; strict rounding of the recomputed value differs by one unit in the last displayed digit"
    return max(diffs), "MISMATCH", ""


def judge_full(expected, recomputed, tol=1e-6) -> tuple[float, str]:
    e = np.atleast_1d(np.asarray(expected, float))
    r = np.atleast_1d(np.asarray(recomputed, float))
    d = float(np.nanmax(np.abs(e - r))) if len(e) else 0.0
    same_nan = bool((np.isnan(e) == np.isnan(r)).all())
    return d, ("MATCH" if (d <= tol and same_nan) else "MISMATCH")


def tri(p, lo, hi, nd=2):
    return f"{p:+.{nd}f} [{lo:+.{nd}f}, {hi:+.{nd}f}]"


def wrmse(y, p, w) -> float:
    y, p, w = (np.asarray(v, float) for v in (y, p, w))
    return float(np.sqrt(np.sum(w * (y - p) ** 2) / np.sum(w)))


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


_COUNTS: dict = {}


def counts(n_clusters: int, n_boot: int = NBOOT, seed: int = SEED, cache: bool = True) -> np.ndarray:
    """Cluster multiplicities of each bootstrap draw: n_boot sequential draws of n_clusters indices with replacement
    from default_rng(seed) (one generator per comparison, as the declared scheme does)."""
    key = (n_clusters, n_boot, seed)
    if key in _COUNTS:
        return _COUNTS[key]
    rng = np.random.default_rng(seed)
    M = np.empty((n_boot, n_clusters))
    for i in range(n_boot):
        M[i] = np.bincount(rng.integers(0, n_clusters, n_clusters), minlength=n_clusters)
    if cache:
        _COUNTS[key] = M
    return M


def app_equal(x, app_value) -> bool:
    """The app exporter rounds every float to 5 decimals (tq10_export_app.py)."""
    return app_value is not None and abs(round(float(x), 5) - float(app_value)) < 1e-9


def holm(p) -> np.ndarray:
    p = np.asarray(p, float)
    m, out, run = len(p), np.empty(len(p)), 0.0
    for rank, i in enumerate(np.argsort(p, kind="mergesort")):
        run = max(run, min(1.0, (m - rank) * p[i]))
        out[i] = run
    return out


def bh(p) -> np.ndarray:
    p = np.asarray(p, float)
    m, out, run = len(p), np.empty(len(p)), 1.0
    for r, i in enumerate(np.argsort(p, kind="mergesort")[::-1]):
        run = min(run, p[i] * m / (m - r))
        out[i] = min(1.0, run)
    return out


# ----------------------------------------------------------------------------------------------------------- Q2 data
P = pd.read_parquet(LOCAL / "predictions.parquet")
HS = pd.read_parquet(LOCAL / "hitter_sample.parquet")
PS = pd.read_parquet(LOCAL / "pitcher_sample.parquet")
for s in (HS, PS):
    s["season"] = s["season"].astype(int)
CMP = pd.read_csv(RES / "nested_target_model_comparisons.csv")
R26 = pd.read_csv(RES / "retrospective_2026.csv")
UNC = pd.read_csv(RES / "uncertainty.csv")
PERY = pd.read_csv(RES / "per_year.csv")
UNITS = pd.read_csv(RES / "units_interpretation.csv")
ATT = pd.read_csv(RES / "attrition.csv")
MAN = pd.read_csv(DATA / "cohort_manifest.csv")
CASES = pd.read_csv(RES / "player_forecasts" / "direct_target_cases.csv")
DVS = pd.read_csv(RES / "decision_value_summary.csv")
DV = pd.read_csv(RES / "decision_value.csv")
APP = json.loads(APP_JSON.read_text())

# paper text (read in memory from the DOCX zip; nothing written)
with zipfile.ZipFile(PAPER_DOCX) as z:
    _x = z.read("word/document.xml").decode("utf8")
PAPER = html.unescape(re.sub(r"<[^>]+>", "", re.sub(r"</w:p>", "\n", _x)))
PAPER_FLAT = re.sub(r"\s+", " ", PAPER)


def in_paper(s: str) -> bool:
    return re.sub(r"\s+", " ", s) in PAPER_FLAT


add("INPUTS", "Input snapshot used by this audit (SHA-256 prefixes)", "", "; ".join(
    f"{REL(p)}={sha(p)[:12]}" for p in (LOCAL / "predictions.parquet", RES / "nested_target_model_comparisons.csv", APP_JSON, PAPER_DOCX)),
    "", "sha256 of files as read", None, "NOTE",
    f"paper DOCX mtime {pd.Timestamp(PAPER_DOCX.stat().st_mtime, unit='s')} UTC; another process is editing the paper folder, so paper checks refer to this snapshot")

# ----------------------------------------------------------------------------------------------------------- 1. universe
t7 = pd.read_csv(Q1 / "tables" / "table7_reason_codes_208.csv")
t1 = pd.read_csv(Q1 / "tables" / "table1_targets_populations.csv")
mult = pd.read_csv(Q1 / "results" / "multiplicity" / "canonical_208_tests_cluster_bh.csv")
q1_metrics = set(t7.feature)
add("U1", "Q1: 208 metric x target evaluations over 163 distinct metrics and 6 targets", "208 / 163 / 6",
    f"{len(t7)} / {t7.feature.nunique()} / {t7.study_id.nunique()}", [Q1 / "tables/table7_reason_codes_208.csv"],
    "count rows, distinct feature, distinct study_id", 0 if (len(t7), t7.feature.nunique(), t7.study_id.nunique()) == (208, 163, 6) else 1,
    "MATCH" if (len(t7), t7.feature.nunique(), t7.study_id.nunique()) == (208, 163, 6) else "MISMATCH",
    "per target: " + ", ".join(f"{k} {v}" for k, v in t7.study_id.value_counts().items()))
same = set(zip(t7.study_id, t7.feature)) == set(zip(mult.study_id, mult.feature)) and len(mult) == 208
add("U2", "Q1: the 208-test multiplicity file covers exactly the same (target, metric) pairs; table 1 candidate counts sum to 208",
    "same 208 pairs; sum 208", f"same pairs: {same}; table1 sum {int(t1['Candidates evaluated'].sum())}",
    [Q1 / "results/multiplicity/canonical_208_tests_cluster_bh.csv", Q1 / "tables/table1_targets_populations.csv"],
    "set equality of (study_id, feature); column sum", 0 if same and t1["Candidates evaluated"].sum() == 208 else 1,
    "MATCH" if same and t1["Candidates evaluated"].sum() == 208 else "MISMATCH")

ev = pd.read_csv(RES / "direct_feature_evaluations.csv")
pairs = ev[["target", "feature"]].drop_duplicates()
elig = pd.read_csv(DATA / "metric_target_eligibility.csv")
el_ev = elig[elig.status == "evaluated"][["target", "metric"]]
reg = pd.read_csv(DATA / "target_registry_new.csv").set_index("target")
pc = pairs.target.value_counts().to_dict()
exp_pc = {"hr": 49, "sb": 36, "era": 58, "whip": 58}
ok_u3 = (len(pairs) == 201 and pc == exp_pc and set(map(tuple, pairs.to_numpy())) == set(map(tuple, el_ev.to_numpy()))
         and reg.n_candidates_evaluated.to_dict() == exp_pc and APP["meta"]["n_new_evaluations"] == 201)
add("U3", "Q2: 201 new metric x category evaluations (HR 49, SB 36, ERA 58, WHIP 58)", "201 (49/36/58/58)",
    f"{len(pairs)} ({pc['hr']}/{pc['sb']}/{pc['era']}/{pc['whip']}); eligibility 'evaluated' rows {len(el_ev)}; "
    f"registry {reg.n_candidates_evaluated.to_dict()}; app meta {APP['meta']['n_new_evaluations']}",
    [RES / "direct_feature_evaluations.csv", DATA / "metric_target_eligibility.csv", DATA / "target_registry_new.csv", APP_JSON],
    "distinct (target, feature) in the evaluation table; set equality with eligibility status=='evaluated'", 0 if ok_u3 else 1,
    "MATCH" if ok_u3 else "MISMATCH",
    f"each pair is evaluated in {sorted(ev.groupby(['target','feature']).window_T.nunique().unique())} windows (2021-2026): "
    f"{len(ev)} window-level rows = 201 x 6; counted once per pair")
q2_metrics = set(pairs.feature)
q1_targets = set(t7.study_id)
ov = q1_metrics & q2_metrics
add("U4", "Q1 and Q2 are separate evaluation sets (not one 10-target grid); metric overlap",
    "separate sets", f"Q1 targets {sorted(q1_targets)} vs Q2 targets {sorted(set(pairs.target))}: disjoint={q1_targets.isdisjoint(set(pairs.target))}; "
    f"Q2 distinct metrics {len(q2_metrics)}; overlap with Q1's 163 metrics {len(ov)}; Q2-only {sorted(q2_metrics - q1_metrics)}",
    [Q1 / "tables/table7_reason_codes_208.csv", RES / "direct_feature_evaluations.csv"], "set operations on metric names", None, "NOTE",
    f"{len(ov)} of the {len(q2_metrics)} distinct Q2 metrics also appear among Q1's 163 (same catalog); 208 + 201 = 409 evaluations of "
    f"{len(q1_metrics | q2_metrics)} distinct metric names; ERA and WHIP share one 58-metric pool, HR (49) and SB (36) overlap in {len(set(pairs[pairs.target=='hr'].feature) & set(pairs[pairs.target=='sb'].feature))} metrics")

# ----------------------------------------------------------------------------------------------------------- 2. Q2 integrity
key = ["target", "window_T", "model_id", "mlbam_id", "season"]
n_dup = int(P.duplicated(key).sum())
same_rows = all(g.groupby("model_id").apply(lambda x: frozenset(zip(x.mlbam_id, x.season))).nunique() == 1
                for _, g in P.groupby(["target", "window_T"]))
ycons = P.groupby(["target", "window_T", "mlbam_id", "season"]).y.agg(lambda s: s.isna().all() or (s.notna().all() and s.nunique() == 1)).all()
timing = bool((P.season == P.window_T - 1).all() and (P.outcome_season == P.window_T).all())
npred_nan = int(P.pred.isna().sum())
A_rows = P[P.model_id == "A"]
ychk = []
for t, col, s in (("hr", "y_hr", HS), ("sb", "y_sb", HS), ("era", "y_era", PS), ("whip", "y_whip", PS)):
    m = A_rows[A_rows.target == t].merge(s[["mlbam_id", "season", col, "model_weight"]], on=["mlbam_id", "season"], how="left", validate="many_to_one")
    ychk.append((t, float(np.nanmax(np.abs(m.y - m[col]))), bool((m.y.isna() == m[col].isna()).all()),
                 float(np.max(np.abs(m.w - np.clip(m.model_weight, 1, None))))))
specs = pd.read_csv(RES / "model_specs.csv")
tr_end = specs.train_feature_seasons.str.split("-").str[1].astype(int)
cut_ok = bool((tr_end <= specs.window_T - 2).all())
ok_int = n_dup == 0 and same_rows and ycons and timing and npred_nan == 0 and all(a < 1e-9 and b and c < 1e-9 for _, a, b, c in ychk) and cut_ok
add("I1", "Q2 predictions: identical rows for every model, one outcome per row, outcomes and weights equal the sample's, train/test timing",
    "identical rows; y = sample outcome; w = feature-season weight; training feature seasons <= T-2; test feature season T-1",
    f"dup keys {n_dup}; identical key sets per (target, window) {same_rows}; y consistent across models {ycons}; NaN preds {npred_nan}; "
    f"test season==T-1 & outcome==T {timing}; max|y - sample| " + ", ".join(f"{t} {a:.1e} (NaN pattern equal {b})" for t, a, b, _ in ychk)
    + "; max|w - clip(model_weight,1)| " + ", ".join(f"{t} {c:.1e}" for t, _, _, c in ychk) + f"; specs train end <= T-2: {cut_ok}",
    [LOCAL / "predictions.parquet", LOCAL / "hitter_sample.parquet", LOCAL / "pitcher_sample.parquet", RES / "model_specs.csv"],
    "direct checks on the player-level files", 0 if ok_int else 1, "MATCH" if ok_int else "MISMATCH",
    "hitters w = 1 (unweighted); pitchers w = feature-season IP (min %.1f, all multiples of 1/3)" % P[P.target == "era"].w.min())


sets_ = pd.read_csv(RES / "direct_selected_sets.csv")
bad_tr = []
for _, r_ in sets_.iterrows():
    s_ = HS if GROUP[r_.target] == "hitter" else PS
    ycol = f"y_{r_.target}"
    n_adm = int(((s_.season <= r_.window_T - 2) & s_[ycol].notna()).sum())
    sp = specs[(specs.target == r_.target) & (specs.window_T == r_.window_T) & (specs.model_id == "A")].iloc[0]
    n_mod = int(((s_.season >= 2017) & (s_.season <= r_.window_T - 2) & s_[ycol].notna()).sum())
    if n_adm != r_.n_train or n_mod != sp.n_train or sp.n_test != int((s_.season == r_.window_T - 1).sum()):
        bad_tr.append(f"{r_.target} T{r_.window_T}: admission {r_.n_train} vs {n_adm}; model {sp.n_train} vs {n_mod}")
add("I2", "Q2 leakage guard: admission and model training rows only have outcomes up to T-1 (counts re-derived from the samples)",
    "admission n_train = rows with feature season <= T-2 and a defined outcome; models the same from 2017; test rows = all feature-season T-1 rows",
    f"{len(sets_) - len(bad_tr)} of {len(sets_)} target x window cells consistent", [RES / "direct_selected_sets.csv", RES / "model_specs.csv", LOCAL / "hitter_sample.parquet", LOCAL / "pitcher_sample.parquet"],
    "count sample rows by season and compare with the recorded n_train / n_test", len(bad_tr), "MATCH" if not bad_tr else "MISMATCH",
    "; ".join(bad_tr[:4]) + (" The bridge's upstream Q1 forecasts for feature season f are trained on feature seasons <= f-1 (fb02_upstream.py; checked by code inspection, not re-run)." if not bad_tr else ""))


def wide(t: str, years) -> pd.DataFrame:
    d = P[(P.target == t) & P.window_T.isin(years)]
    W = d.pivot(index=["window_T", "mlbam_id", "season"], columns="model_id", values="pred")
    base = d[d.model_id == "A"].set_index(["window_T", "mlbam_id", "season"])[["y", "w", "ip_T", "outcome_season"]]
    W = W.join(base).reset_index().sort_values(["window_T", "mlbam_id", "season"]).reset_index(drop=True)
    return W[W.y.notna()].reset_index(drop=True)


def q2_compare(W: pd.DataFrame, a: str, b: str, wcol: str = "w", seed: int = SEED, n_boot: int = NBOOT, cache: bool = True) -> dict:
    m = W.dropna(subset=["y", wcol, a, b])
    y, w = m.y.to_numpy(float), m[wcol].to_numpy(float)
    pa, pb = m[a].to_numpy(float), m[b].to_numpy(float)
    g = pd.DataFrame({"c": m.mlbam_id.to_numpy(), "w": w, "ea": w * (y - pa) ** 2, "eb": w * (y - pb) ** 2,
                      "aa": w * np.abs(y - pa), "ab": w * np.abs(y - pb)}).groupby("c", sort=True).sum()
    sw, sa, sb = g.w.to_numpy(), g.ea.to_numpy(), g.eb.to_numpy()
    ra, rb = np.sqrt(sa.sum() / sw.sum()), np.sqrt(sb.sum() / sw.sum())
    M = counts(len(g), n_boot, seed, cache=cache)
    tw = M @ sw
    bA, bB = np.sqrt((M @ sa) / tw), np.sqrt((M @ sb) / tw)
    d = bA - bB
    dp = 100 * d / bB
    p2 = min(1.0, 2 * min((1 + (d >= 0).sum()) / (n_boot + 1), (1 + (d <= 0).sum()) / (n_boot + 1)))
    per = []
    for T, gg in m.groupby("outcome_season"):
        r1, r2 = wrmse(gg.y, gg[a], gg[wcol]), wrmse(gg.y, gg[b], gg[wcol])
        per.append((int(T), len(gg), r1, r2, r1 - r2, 100 * (r1 - r2) / r2))
    per = pd.DataFrame(per, columns=["season", "n", "rmse_a", "rmse_b", "delta", "delta_pct"])
    k = len(per)
    half = stats.t.ppf(0.975, k - 1) * per.delta_pct.std(ddof=1) / np.sqrt(k) if k > 1 else np.nan
    return {"rmse_a": ra, "rmse_b": rb, "delta_rmse": ra - rb, "delta_pct": 100 * (ra - rb) / rb,
            "ci_low_pct": float(np.quantile(dp, 0.025)), "ci_high_pct": float(np.quantile(dp, 0.975)),
            "ci_low": float(np.quantile(d, 0.025)), "ci_high": float(np.quantile(d, 0.975)),
            "mae_a": g.aa.sum() / sw.sum(), "mae_b": g.ab.sum() / sw.sum(), "p_two_sided": p2, "n_rows": len(m), "n_players": len(g),
            "seasons_improved": int((per.delta < 0).sum()), "seasons_tied": int((per.delta.abs() < 1e-12).sum()), "n_seasons": k,
            "season_mean_pct": per.delta_pct.mean(), "season_t_low": per.delta_pct.mean() - half, "season_t_high": per.delta_pct.mean() + half,
            "per_season": per}


WQ = {t: wide(t, OUTER) for t in TARGETS}
W26 = {t: wide(t, [2026]) for t in TARGETS}
REC: dict = {}
for t in TARGETS:
    for a, b in PRIMARY + SECONDARY + [("D", "A"), ("KS_enet", "A"), ("KS_lgbm", "A")]:
        REC[(t, a, b, "main")] = q2_compare(WQ[t], a, b)
    for a, b in PRIMARY + [("D", "A"), ("KS_enet", "C"), ("KS_lgbm", "C")]:
        REC[(t, a, b, "2026")] = q2_compare(W26[t], a, b)
    if GROUP[t] == "pitcher":
        for a, b in PRIMARY:
            REC[(t, a, b, "realised-IP weights")] = q2_compare(WQ[t], a, b, wcol="ip_T")
            REC[(t, a, b, "IP >= 50 cohort")] = q2_compare(WQ[t][WQ[t].ip_T >= 50].reset_index(drop=True), a, b)

# multiplicity, recomputed: Holm over the 12 primary; BH within target over the 8 secondary
prim_keys = [(t, a, b, "main") for t in TARGETS for a, b in PRIMARY]
for k_, adj in zip(prim_keys, holm([REC[k]["p_two_sided"] for k in prim_keys])):
    REC[k_]["p_adj"] = adj
for t in TARGETS:
    sk = [(t, a, b, "main") for a, b in SECONDARY]
    for k_, adj in zip(sk, bh([REC[k]["p_two_sided"] for k in sk])):
        REC[k_]["p_adj"] = adj

for (t, a, b, v), r in REC.items():
    DETAIL.append({"target": t, "comparison": f"{a} vs {b}", "variant": v, **{k: r.get(k) for k in (
        "rmse_a", "rmse_b", "delta_rmse", "delta_pct", "ci_low_pct", "ci_high_pct", "ci_low", "ci_high", "mae_a", "mae_b", "p_two_sided",
        "p_adj", "n_rows", "n_players", "seasons_improved", "seasons_tied", "n_seasons", "season_mean_pct", "season_t_low", "season_t_high")},
        "per_season_delta_pct": "; ".join(f"{int(x.season)}: {x.delta_pct:+.4f}" for x in r["per_season"].itertuples())})


def csv_row(t, a, b, variant="main"):
    g = CMP[(CMP.target == t) & (CMP.comparison == f"{a} vs {b}") & (CMP.variant == variant)]
    assert len(g) == 1, (t, a, b, variant, len(g))
    return g.iloc[0]


SRC_Q2 = [LOCAL / "predictions.parquet", RES / "nested_target_model_comparisons.csv"]
MB = "paired player-cluster bootstrap re-implemented: clusters = mlbam_id (sorted), 2000 sequential draws from default_rng(42), pooled weighted RMSE per draw, percentile CI of 100*(RMSE_a-RMSE_b)/RMSE_b"
for t in TARGETS:
    for a, b in PRIMARY:
        r, c = REC[(t, a, b, "main")], csv_row(t, a, b)
        cid = f"P-{t.upper()}-{a}{b}"
        d1, s1 = judge_full([c.rmse_b, c.rmse_a, c.delta_rmse], [r["rmse_b"], r["rmse_a"], r["delta_rmse"]])
        add(cid + "-rmse", f"Q2 {t.upper()} {a} vs {b}: pooled 2021-25 RMSE_{b} -> RMSE_{a} and absolute difference (native units)",
            f"{c.rmse_b:.6f} -> {c.rmse_a:.6f}; diff {c.delta_rmse:+.6f}", f"{r['rmse_b']:.6f} -> {r['rmse_a']:.6f}; diff {r['delta_rmse']:+.6f}",
            SRC_Q2, "weighted RMSE sqrt(sum w(y-p)^2 / sum w) on identical rows (y not missing), outer windows 2021-2025", d1, s1,
            "weights: " + ("none (w=1)" if GROUP[t] == "hitter" else "feature-season IP"))
        d2, s2 = judge_full([c.delta_pct, c.ci_low_pct, c.ci_high_pct], [r["delta_pct"], r["ci_low_pct"], r["ci_high_pct"]])
        add(cid + "-pct", f"Q2 {t.upper()} {a} vs {b}: dRMSE% [95% CI]", tri(c.delta_pct, c.ci_low_pct, c.ci_high_pct, 4),
            tri(r["delta_pct"], r["ci_low_pct"], r["ci_high_pct"], 4), SRC_Q2, MB, d2, s2)
        d3, s3 = judge_full([c.p_two_sided, c.p_adj], [r["p_two_sided"], r["p_adj"]])
        add(cid + "-p", f"Q2 {t.upper()} {a} vs {b}: two-sided bootstrap p and Holm-adjusted p (12 primary)",
            f"p {c.p_two_sided:.6f}; Holm {c.p_adj:.6f}; verdict '{c.verdict}'", f"p {r['p_two_sided']:.6f}; Holm {r['p_adj']:.6f}",
            SRC_Q2, "p = min(1, 2*min((1+#{d>=0})/2001, (1+#{d<=0})/2001)); Holm step-down recomputed over the 12", d3, s3)
        exp_s = f"{int(c.seasons_improved)}/5; rows {int(c.n_rows)}; players {int(c.n_players)}"
        rec_s = f"{r['seasons_improved']}/5; rows {r['n_rows']}; players {r['n_players']}"
        ps_csv = UNC[(UNC.target == t) & (UNC.comparison == f"{a} vs {b}")].sort_values("season")
        dps = float(np.max(np.abs(ps_csv.delta_pct.to_numpy() - r["per_season"].delta_pct.to_numpy())))
        ok4 = exp_s == rec_s and dps < 1e-6
        add(cid + "-seasons", f"Q2 {t.upper()} {a} vs {b}: seasons won of 5, row and player counts", exp_s, rec_s,
            SRC_Q2 + [RES / "uncertainty.csv"], "per-season weighted RMSE; won = RMSE_a < RMSE_b strictly; per-season dRMSE% vs uncertainty.csv",
            dps, "MATCH" if ok4 else "MISMATCH",
            (f"{r['seasons_tied']} exact tie(s) (C = A where no metric was admitted)" if r["seasons_tied"] else "")
            + f" per-season %: " + ", ".join(f"{int(x.season)} {x.delta_pct:+.2f}" for x in r["per_season"].itertuples())
            + f"; season t-interval {r['season_t_low']:+.2f} to {r['season_t_high']:+.2f}")

# Monte Carlo sensitivity of the bootstrap p-values / Holm verdicts to the seed (not a check of the paper; context)
alt = {k: [] for k in prim_keys}
for sd in range(1, 21):
    ps = [q2_compare(WQ[k[0]], k[1], k[2], seed=sd, cache=False)["p_two_sided"] for k in prim_keys]
    for k_, adj in zip(prim_keys, holm(ps)):
        alt[k_].append(adj)
n_flip = {k: int(((np.array(alt[k]) < 0.05) != (REC[k]["p_adj"] < 0.05)).sum()) for k in prim_keys}


def boot_p_stream(W, a, b, n_boot=20000, seed=SEED, chunk=2000):
    """Same scheme, more draws, streamed in chunks (precision check of the 2,000-draw p-values)."""
    m = W.dropna(subset=["y", "w", a, b])
    y, w = m.y.to_numpy(float), m.w.to_numpy(float)
    g = pd.DataFrame({"c": m.mlbam_id.to_numpy(), "w": w, "ea": w * (y - m[a].to_numpy()) ** 2, "eb": w * (y - m[b].to_numpy()) ** 2}).groupby("c").sum()
    sw, sa, sb = g.w.to_numpy(), g.ea.to_numpy(), g.eb.to_numpy()
    n, rng, ge, le = len(g), np.random.default_rng(seed), 0, 0
    for start in range(0, n_boot, chunk):
        M = np.vstack([np.bincount(rng.integers(0, n, n), minlength=n) for _ in range(min(chunk, n_boot - start))]).astype(float)
        d = np.sqrt((M @ sa) / (M @ sw)) - np.sqrt((M @ sb) / (M @ sw))
        ge, le = ge + int((d >= 0).sum()), le + int((d <= 0).sum())
    return min(1.0, 2 * min((1 + ge) / (n_boot + 1), (1 + le) / (n_boot + 1)))


hp = [boot_p_stream(WQ[k[0]], k[1], k[2]) for k in prim_keys]
hp_holm = holm(hp)
fragile = [k for k in prim_keys if n_flip[k] > 0]
add("P-MC", "Q2 primary Holm verdicts: Monte Carlo stability of the 2,000-draw bootstrap p (seeds 1-20; 20,000 draws)", "verdicts unchanged",
    "Holm p, seed 42 / max over seeds 1-20 / seeds (of 20) with the opposite verdict / 20,000-draw Holm p: "
    + "; ".join(f"{k[0].upper()} {k[1]}v{k[2]} {REC[k]['p_adj']:.3f}/{max(alt[k]):.3f}/{n_flip[k]}/{h_:.3f}" for k, h_ in zip(prim_keys, hp_holm)),
    SRC_Q2, "rerun the declared bootstrap with seeds 1..20 (2,000 draws) and once with 20,000 draws (seed 42); Holm over the 12 each time", None, "NOTE",
    ("verdict depends on the seed for: " + ", ".join(f"{k[0].upper()} {k[1]} vs {k[2]} ({n_flip[k]}/20 seeds)" for k in fragile)
     if fragile else "no verdict depends on the seed")
    + ". The 20,000-draw Holm p is the better estimate of the declared test; bootstrap p has a floor of 2/2001 = 0.0010 at 2,000 draws.")

# ----------------------------------------------------------------------------------------------------------- 3. secondary
for t in TARGETS:
    for a, b in SECONDARY:
        r, c = REC[(t, a, b, "main")], csv_row(t, a, b)
        d, s = judge_full([c.delta_pct, c.ci_low_pct, c.ci_high_pct, c.p_two_sided, c.p_adj],
                          [r["delta_pct"], r["ci_low_pct"], r["ci_high_pct"], r["p_two_sided"], r["p_adj"]])
        if (a, b) in (("KS_enet", "C"), ("D", "C")) or s != "MATCH":
            add(f"S-{t.upper()}-{a}{b}", f"Q2 secondary {t.upper()} {a} vs {b}: dRMSE% [95% CI], raw p, BH within target (8 secondary)",
                f"{tri(c.delta_pct, c.ci_low_pct, c.ci_high_pct, 4)}; p {c.p_two_sided:.4f}; BH {c.p_adj:.4f}; '{c.verdict}'",
                f"{tri(r['delta_pct'], r['ci_low_pct'], r['ci_high_pct'], 4)}; p {r['p_two_sided']:.4f}; BH {r['p_adj']:.4f}",
                SRC_Q2, MB + "; BH recomputed over the 8 secondary comparisons of the target", d, s,
                f"seasons won {r['seasons_improved']}/5")
sec_all = [judge_full([csv_row(t, a, b).delta_pct, csv_row(t, a, b).ci_low_pct, csv_row(t, a, b).ci_high_pct, csv_row(t, a, b).p_adj],
                      [REC[(t, a, b, 'main')]["delta_pct"], REC[(t, a, b, 'main')]["ci_low_pct"], REC[(t, a, b, 'main')]["ci_high_pct"],
                       REC[(t, a, b, 'main')]["p_adj"]]) for t in TARGETS for a, b in SECONDARY]
add("S-ALL", "Q2: all 32 secondary comparisons (8 per category) reproduce", "32 of 32",
    f"{sum(s == 'MATCH' for _, s in sec_all)} of 32 (max abs diff {max(d for d, _ in sec_all):.2e})", SRC_Q2, MB, max(d for d, _ in sec_all),
    "MATCH" if all(s == "MATCH" for _, s in sec_all) else "MISMATCH")
r = REC[("sb", "D", "C", "main")]
d, s, n_ = judge_display("−0.11% [−0.19, −0.03]", [r["delta_pct"], r["ci_low_pct"], r["ci_high_pct"]])
add("S-SB-DC-brief", "Q2 SB hybrid D vs C approximately -0.11% [-0.19, -0.03]", "−0.11% [−0.19, −0.03]",
    tri(r["delta_pct"], r["ci_low_pct"], r["ci_high_pct"], 3), SRC_Q2, MB, d, s,
    f"absolute RMSE difference {r['delta_rmse']:+.4f} SB; BH p {r['p_adj']:.4f}; {r['seasons_improved']}/5 seasons. {n_}")
sens = [(t, a, b, v) for (t, a, b, v) in REC if v in ("realised-IP weights", "IP >= 50 cohort")]
sens_j = [judge_full([csv_row(t, a, b, v).delta_pct, csv_row(t, a, b, v).ci_low_pct, csv_row(t, a, b, v).ci_high_pct],
                     [REC[(t, a, b, v)]["delta_pct"], REC[(t, a, b, v)]["ci_low_pct"], REC[(t, a, b, v)]["ci_high_pct"]]) for t, a, b, v in sens]
add("S-SENS", "Q2 ERA/WHIP sensitivities (realised-IP weights; IP >= 50 cohort) reproduce", f"{len(sens)} rows",
    f"{sum(s == 'MATCH' for _, s in sens_j)} of {len(sens)} match (max abs diff {max(d for d, _ in sens_j):.2e})", SRC_Q2, MB,
    max(d for d, _ in sens_j), "MATCH" if all(s == "MATCH" for _, s in sens_j) else "MISMATCH",
    "the IP >= 50 cohort conditions on realised outcome-season IP (a sensitivity, not a forecast-time cohort)")

# ----------------------------------------------------------------------------------------------------------- 4. 2026
for t in TARGETS:
    r = REC[(t, "C", "A", "2026")]
    c = R26[(R26.target == t) & (R26.comparison == "C vs A")].iloc[0]
    d, s = judge_full([c.delta_pct, c.ci_low_pct, c.ci_high_pct, c.n_rows], [r["delta_pct"], r["ci_low_pct"], r["ci_high_pct"], r["n_rows"]])
    add(f"Y-{t.upper()}-CA", f"Q2 2026 retrospective {t.upper()} C vs A: dRMSE% [95% CI]; interval includes zero",
        f"{tri(c.delta_pct, c.ci_low_pct, c.ci_high_pct, 4)}; n {int(c.n_rows)}",
        f"{tri(r['delta_pct'], r['ci_low_pct'], r['ci_high_pct'], 4)}; n {r['n_rows']}; includes 0: {r['ci_low_pct'] <= 0 <= r['ci_high_pct']}",
        [LOCAL / "predictions.parquet", RES / "retrospective_2026.csv"], MB + " (2026 rows only)", d,
        s if r["ci_low_pct"] <= 0 <= r["ci_high_pct"] else "MISMATCH")
r26j = []
for _, c in R26.iterrows():
    a, b = c.comparison.split(" vs ")
    r = REC[(c.target, a, b, "2026")]
    r26j.append(judge_full([c.rmse_a, c.rmse_b, c.delta_pct, c.ci_low_pct, c.ci_high_pct], [r["rmse_a"], r["rmse_b"], r["delta_pct"], r["ci_low_pct"], r["ci_high_pct"]]))
add("Y-ALL", "Q2 2026: all 24 retrospective rows reproduce", "24 of 24", f"{sum(s == 'MATCH' for _, s in r26j)} of 24 (max abs diff {max(d for d, _ in r26j):.2e})",
    [LOCAL / "predictions.parquet", RES / "retrospective_2026.csv"], MB, max(d for d, _ in r26j), "MATCH" if all(s == "MATCH" for _, s in r26j) else "MISMATCH")
pcols = [c for c in R26.columns if c.startswith("p")]
numeric_p_csv = any(pd.to_numeric(R26[c], errors="coerce").notna().any() for c in pcols)
bad_json = []


def walk(x, path=""):
    if isinstance(x, dict):
        is26 = str(x.get("outcome_season", "")) == "2026" or str(x.get("season", "")) == "2026" or "2026" in str(x.get("years", "")) \
            or "2026" in str(x.get("tier", "")) or x.get("exploratory") is True
        if is26:
            for k_, v in x.items():
                if k_.lower().startswith("p_") or k_.lower() in ("p", "pvalue", "p_value", "q", "q_bh"):
                    if isinstance(v, (int, float)) and not isinstance(v, bool):
                        bad_json.append(f"{path}.{k_}={v}")
        for k_, v in x.items():
            walk(v, f"{path}.{k_}")
    elif isinstance(x, list):
        for i, v in enumerate(x):
            walk(v, f"{path}[{i}]")


walk(APP)
p26_vals = sorted({str(e.get("p_value")) for e in APP["retrospective_2026"]})
n_json_26 = sum(1 for c in APP["comparisons"] if "2026" in str(c.get("years", "")))
ok_y = (not numeric_p_csv) and not bad_json and n_json_26 == 0
add("Y-NOP", "No 2026 result carries a p-value (CSV and app JSON)", "none",
    f"CSV p-columns {pcols} numeric: {numeric_p_csv} (values: {sorted(R26.p_value.astype(str).unique())}); "
    f"JSON 2026 objects with numeric p/q fields: {len(bad_json)}; JSON retrospective_2026.p_value values {p26_vals}; "
    f"JSON comparisons whose years include 2026: {n_json_26}",
    [RES / "retrospective_2026.csv", APP_JSON], "scan columns; recursive scan of every JSON object tagged 2026/exploratory", 0 if ok_y else 1,
    "MATCH" if ok_y else "MISMATCH", "; ".join(bad_json[:5]))

# ----------------------------------------------------------------------------------------------------------- 5. cohorts
hr_rows = P[(P.target == "hr") & (P.model_id == "A") & P.window_T.isin(OUTER + [2026])].merge(
    HS[["mlbam_id", "season", "returned", "PA_T", "HR_T", "SB_T", "y_sb"]], on=["mlbam_id", "season"], how="left", validate="one_to_one")
per = []
for T, g in hr_rows.groupby("outcome_season"):
    nonret = g[~g.returned.astype(bool)]
    per.append((int(T), len(g), len(nonret), int((nonret.y == 0).sum()), int(nonret.y.isna().sum()), int((g.y == 0).sum()), int((g.y_sb == 0).sum()),
                round(float((g.y == 0).mean()), 3), round(float((g.y_sb == 0).mean()), 3)))
per = pd.DataFrame(per, columns=["season", "rows", "non_returners", "nonret_y0", "nonret_ynan", "hr_zero", "sb_zero", "hr_zero_share", "sb_zero_share"])
man_h = MAN[MAN.player_group == "hitter"].set_index("outcome_season")
ok_c1 = bool((per.nonret_y0 == per.non_returners).all() and (per.nonret_ynan == 0).all()
             and all(abs(man_h.loc[r.season, "zero_hr_share"] - r.hr_zero_share) < 1e-9 and abs(man_h.loc[r.season, "zero_sb_share"] - r.sb_zero_share) < 1e-9
                     and man_h.loc[r.season, "pool_rows"] == r.rows for r in per.itertuples()))
add("K1", "HR/SB rows keep genuine zeros: non-returners are in the scored rows with outcome 0 (counted per season)",
    "non-returners included with y = 0; zero shares as in cohort_manifest.csv",
    "; ".join(f"{r.season}: rows {r.rows}, non-returners {r.non_returners} (y=0: {r.nonret_y0}), HR=0 {r.hr_zero}, SB=0 {r.sb_zero}" for r in per.itertuples()),
    [LOCAL / "predictions.parquet", LOCAL / "hitter_sample.parquet", DATA / "cohort_manifest.csv"],
    "join model-A prediction rows to the sample's 'returned' flag (PA in t+1 > 0); count outcomes", 0 if ok_c1 else 1, "MATCH" if ok_c1 else "MISMATCH",
    f"2021-25 scored HR/SB rows = {int(per[per.season <= 2025].rows.sum())}; 2021 has only {int(per[per.season == 2021].rows.iloc[0])} rows because the 150-PA rule "
    "was not scaled for the 60-game 2020 feature season (paper says so)")

era_all = P[(P.target == "era") & (P.model_id == "A")].merge(
    PS[["mlbam_id", "season", "IP_T", "ER_T", "BBH_T", "ratio_cohort", "ip", "ip_outs", "ip_t", "ip_panel_notation", "y_whip"]],
    on=["mlbam_id", "season"], how="left", validate="one_to_one")
sc = era_all[era_all.y.notna()]
frac3 = lambda v: np.abs(v * 3 - np.round(v * 3))
ip_ok = float(frac3(PS.IP_T).max()), float(frac3(PS.ip).max())                       # outcome-season and feature-season IP (unscaled)
notation_like = int(((np.round(PS.IP_T % 1, 6) == 0.1) | (np.round(PS.IP_T % 1, 6) == 0.2)).sum() + ((np.round(PS.ip % 1, 6) == 0.1) | (np.round(PS.ip % 1, 6) == 0.2)).sum())
pn = PS.dropna(subset=["ip_panel_notation", "ip_outs"])
outs_from_notation = np.floor(pn.ip_panel_notation) * 3 + np.round((pn.ip_panel_notation % 1) * 10)
conv_ok = float(np.max(np.abs(outs_from_notation / 3 - pn.ip_outs)))
n_notation = int((np.round(pn.ip_panel_notation % 1, 6) > 0).sum())
scale = np.where(PS.season == 2020, 162.0 / 60.0, 1.0)
w_rule = float(np.max(np.abs(PS.ip_t - PS.ip * scale)))                                # weight = feature IP, 2020 scaled by 162/60
w_pred = float(np.max(np.abs(era_all.w - np.clip(era_all.ip_t, 1, None))))
ok_c2 = bool((sc.ip_T >= 20).all() and era_all.loc[era_all.ip_T < 20, "y"].isna().all() and (sc.y_whip > 0).all()
             and np.nanmax(np.abs(sc.y - 9 * sc.ER_T / sc.IP_T)) < 1e-9 and np.nanmax(np.abs(sc.y_whip - sc.BBH_T / sc.IP_T)) < 1e-9
             and max(ip_ok) < 1e-6 and notation_like == 0 and conv_ok < 1e-6 and bool((era_all.ip_T == era_all.IP_T).all())
             and w_rule < 1e-9 and w_pred < 1e-9)
add("K2", "ERA/WHIP scored rows all have outcome-season IP >= 20, no fabricated zero ratios, IP = outs/3 (no .1/.2 decimals)",
    "IP >= 20 for every scored row; ratio undefined (NaN) below 20; IP stored as outs/3",
    f"scored rows {len(sc)} (2021-26), min IP_T {sc.ip_T.min():.3f}; rows with IP_T < 20 and a defined ratio {int(era_all.loc[era_all.ip_T < 20, 'y'].notna().sum())}; "
    f"ERA = 0 rows {int((sc.y == 0).sum())}, WHIP = 0 rows {int((sc.y_whip == 0).sum())}; max|y - 9ER/IP| {np.nanmax(np.abs(sc.y - 9 * sc.ER_T / sc.IP_T)):.1e}; "
    f"max distance of 3*IP from an integer (outcome IP_T, feature ip) {ip_ok[0]:.1e}/{ip_ok[1]:.1e}; values with a .1/.2 fraction {notation_like}; "
    f"{n_notation} panel values written in '.1/.2' notation all convert exactly to outs/3 (max err {conv_ok:.1e}); "
    f"weights w = feature-season IP with 2020 scaled by 162/60 (max err {max(w_rule, w_pred):.1e})",
    [LOCAL / "predictions.parquet", LOCAL / "pitcher_sample.parquet"], "direct checks on scored rows and the pitcher sample", 0 if ok_c2 else 1,
    "MATCH" if ok_c2 else "MISMATCH",
    f"{int((sc.y == 0).sum())} genuine ERA = 0 season(s) with >= 20 IP is a real outcome (0 ER), not an imputed zero")
# effect of the 2020 weight scaling (feature season 2020 = outcome season 2021 rows)
sens_w = {}
for t in ("era", "whip"):
    W = WQ[t].copy()
    W["w_unscaled"] = np.where(W.season == 2020, W.w / (162.0 / 60.0), W.w)
    sens_w[t] = q2_compare(W, "C", "A", wcol="w_unscaled")
add("K2b", "ERA/WHIP weights for the 2021 outcome season use 2020 feature-season IP scaled by 162/60 (x2.7)", "registry: 'IP in feature season'",
    "; ".join(f"{t.upper()} C vs A with unscaled 2020 IP weights: {tri(sens_w[t]['delta_pct'], sens_w[t]['ci_low_pct'], sens_w[t]['ci_high_pct'])} "
              f"(reported {tri(REC[(t, 'C', 'A', 'main')]['delta_pct'], REC[(t, 'C', 'A', 'main')]['ci_low_pct'], REC[(t, 'C', 'A', 'main')]['ci_high_pct'])})" for t in sens_w),
    [LOCAL / "pitcher_sample.parquet", LOCAL / "predictions.parquet"], "recompute with 2021-season weights divided by 2.7", None, "NOTE",
    "a documentation detail (puts the short season on a full-season scale); conclusions unchanged")

att = []
for T, g in PS.groupby("outcome_season"):
    if T < 2021:
        continue
    att.append((int(T), len(g), int(g.ratio_cohort.sum()), float((g.IP_T < 20).mean()), float((~g.ratio_cohort.astype(bool)).mean())))
att = pd.DataFrame(att, columns=["season", "pool", "ip_ge_20", "att_raw", "att_flag"])
a_csv = ATT.set_index("outcome_season")
d_att = max(abs(a_csv.loc[r.season, "attrition_share"] - r.att_raw) for r in att.itertuples())
ok_att = d_att < 1e-9 and all(a_csv.loc[r.season, "pool"] == r.pool and a_csv.loc[r.season, "ip_ge_20"] == r.ip_ge_20 for r in att.itertuples()) and bool((att.att_raw == att.att_flag).all())
a5 = att[att.season <= 2025]
add("K3", "About 25% of pool pitchers fall below 20 IP in the outcome season (attrition.csv)", "24.7%-28.0% (2021-25); ~25% per season",
    "; ".join(f"{r.season}: {r.pool - r.ip_ge_20}/{r.pool} = {100 * r.att_raw:.1f}%" for r in att.itertuples()),
    [LOCAL / "pitcher_sample.parquet", RES / "attrition.csv"], "share of pool rows with IP_T < 20, per outcome season, from the sample", d_att,
    "MATCH" if ok_att else "MISMATCH",
    f"pooled 2021-25: {int((a5.pool - a5.ip_ge_20).sum())}/{int(a5.pool.sum())} = {100 * (a5.pool - a5.ip_ge_20).sum() / a5.pool.sum():.1f}%; "
    "accuracy is conditional on pitching again (a selected group)")

# ----------------------------------------------------------------------------------------------------------- 6. named cases
Pac = P[P.model_id.isin(["A", "C"])].pivot(index=["target", "window_T", "mlbam_id", "season"], columns="model_id", values="pred")
Pac = Pac.join(P[P.model_id == "A"].set_index(["target", "window_T", "mlbam_id", "season"])[["y"]])
for i, c in CASES.iterrows():
    k_ = (c.target, int(c.outcome_season), int(c.mlbam_id), int(c.feature_season))
    if k_ not in Pac.index:
        add(f"N-{i + 1:02d}", f"Case {c.player} {c.target.upper()} {c.feature_season}->{c.outcome_season}", "row present", "row absent",
            [RES / "player_forecasts/direct_target_cases.csv", LOCAL / "predictions.parquet"], "lookup", None, "MISMATCH")
        continue
    q = Pac.loc[k_]
    ea, ec = abs(q.y - q.A), abs(q.y - q.C)
    chg = ec - ea
    d = max(abs(q.A - c.baseline_forecast), abs(q.C - c.direct_forecast), abs(q.y - c.realised), abs(ea - c.abs_error_baseline),
            abs(ec - c.abs_error_direct), abs(chg - c.signed_change_abs_error), abs((q.C - q.A) - c.signed_shift))
    ok = d < 1e-9 and bool(chg < 0) == bool(c.helped) and int(c.outcome_season) == int(c.feature_season) + 1
    add(f"N-{i + 1:02d}", f"Case {c.player} ({c.target.upper()}, {c.feature_season}->{c.outcome_season}, {c.selection.split(' (')[0]})",
        f"A {c.baseline_forecast:.6f}, C {c.direct_forecast:.6f}, y {c.realised:.6f}, d|e| {c.signed_change_abs_error:+.6f}, helped {c.helped}",
        f"A {q.A:.6f}, C {q.C:.6f}, y {q.y:.6f}, d|e| {chg:+.6f}, helped {bool(chg < 0)}",
        [RES / "player_forecasts/direct_target_cases.csv", LOCAL / "predictions.parquet"],
        "lookup (target, window_T = outcome season, mlbam_id, feature season); |e| recomputed", d, "MATCH" if ok else "MISMATCH")

# declared selection rule (protocol §12), re-implemented: extremes, 2 random (one default_rng(42) across targets in order), median shift
rng = np.random.default_rng(SEED)
for t in TARGETS:
    W = WQ[t][["window_T", "mlbam_id", "season", "A", "C", "y"]].copy()
    W["shift"] = W.C - W.A
    W["dabs"] = (W.y - W.C).abs() - (W.y - W.A).abs()
    moved = W[W["shift"].abs() > 0.01]
    pick = {"extreme (largest error reduction": W.dabs.idxmin(), "extreme (largest error increase": W.dabs.idxmax()}
    rnd = list(rng.choice(moved.index.to_numpy(), size=2, replace=False))
    med_val = W["shift"].abs().median()
    gap = (W["shift"].abs() - med_val).abs()
    med = gap.idxmin()
    n_at_med = int((gap < 1e-12).sum())
    cs = CASES[CASES.target == t]
    want = {}
    for _, c in cs.iterrows():
        want.setdefault(c.selection.split(";")[0].split(" among")[0], []).append((int(c.mlbam_id), int(c.feature_season)))
    got = {"extreme (largest error reduction": [(int(W.loc[pick["extreme (largest error reduction"], "mlbam_id"]), int(W.loc[pick["extreme (largest error reduction"], "season"]))],
           "extreme (largest error increase": [(int(W.loc[pick["extreme (largest error increase"], "mlbam_id"]), int(W.loc[pick["extreme (largest error increase"], "season"]))],
           "random draw (seed 42)": [(int(W.loc[j, "mlbam_id"]), int(W.loc[j, "season"])) for j in rnd],
           "median absolute forecast shift": [(int(W.loc[med, "mlbam_id"]), int(W.loc[med, "season"]))]}
    ok_sel = all(sorted(want.get(k2, [])) == sorted(v) for k2, v in got.items())
    mrow = cs[cs.selection.str.startswith("median")].iloc[0]
    rank = int((W["shift"].abs() < abs(mrow.signed_shift) - 1e-12).sum()) + 1
    add(f"N-MED-{t.upper()}", f"{t.upper()} 'median absolute forecast shift' case ({mrow.player} {mrow.feature_season}->{mrow.outcome_season}) is the median-shift row",
        f"|shift| {abs(mrow.signed_shift):.6f}", f"median |C-A| over {len(W)} scored 2021-25 rows = {med_val:.6f}; rank of the case {rank} of {len(W)}; rows at the median {n_at_med}",
        [RES / "player_forecasts/direct_target_cases.csv", LOCAL / "predictions.parquet"],
        "rule from tq06: row minimising | |C-A| - median(|C-A|) | over pooled 2021-25 scored rows (odd n, so an actual row)",
        abs(abs(mrow.signed_shift) - med_val), "MATCH" if abs(abs(mrow.signed_shift) - med_val) < 1e-9 and n_at_med == 1 else "MISMATCH",
        ("SB median is pulled down by the 2021-22 rows where C = A (shift 0 for %.0f%% of rows); " % (100 * (W['shift'].abs() < 1e-12).mean()) if t == "sb" else "")
        + f"case helped: {bool(mrow.helped)}")
    add(f"N-SEL-{t.upper()}", f"{t.upper()}: all five cases follow the declared selection rule (extremes, 2 seeded random draws, median shift)",
        "; ".join(f"{k2}: {sorted(v)}" for k2, v in want.items()), "; ".join(f"{k2}: {sorted(v)}" for k2, v in got.items()),
        [RES / "player_forecasts/direct_target_cases.csv", LOCAL / "predictions.parquet"],
        "re-implemented selection; one default_rng(42) consumed in target order hr, sb, era, whip", 0 if ok_sel else 1, "MATCH" if ok_sel else "MISMATCH")

# ----------------------------------------------------------------------------------------------------------- 7. Q1 headline numbers
t2 = pd.read_csv(Q1 / "tables" / "table2_nested_and_2026_model_comparison.csv").set_index("Target")
t3 = pd.read_csv(Q1 / "tables" / "table3_flagship_contrasts.csv").set_index("Hypothesis")
t6b = pd.read_csv(Q1 / "tables" / "table6b_unit_translation.csv").set_index("contrast")
rob = pd.read_csv(Q1 / "results" / "robustness" / "robustness_comparisons.csv").query("variant == 'primary'")
nest_csv = pd.read_csv(Q1 / "results" / "nested" / "comparisons_default.csv")
h26 = pd.read_csv(Q1 / "results" / "holdout2026" / "comparisons_2026.csv")
PN = pd.read_parquet(Q1 / "results" / "nested" / "predictions_default.parquet")
PR = pd.read_parquet(Q1 / "results" / "robustness" / "predictions_robustness.parquet").query("variant == 'primary'")
FZ = pd.read_parquet(Q1 / "results" / "holdout2026" / "frozen_predictions_2026.parquet")
LB = pd.read_parquet(Q1 / "holdout2026" / "iso_2026" / "labels_2026.parquet")
ADM = pd.read_parquet(Q1W / "artifacts" / "admission_table.parquet")
LABEL = {"hitting_woba": "wOBA", "pitching_fip": "FIP", "baserunning_rv": "Baserunning rate", "defense_rv": "Fielding rate",
         "overall_war": "Hitter bWAR/600 PA", "pitcher_war": "Pitcher bWAR/200 IP"}


def q1_boot(A: pd.DataFrame, B: pd.DataFrame, n_boot=NBOOT, seed=SEED) -> dict:
    """Q1 convention: rows matched one-to-one on (study, player, season); clusters = players; abs CI; % = abs / pooled RMSE_b."""
    k = ["study_id", "mlbam_id", "season"]
    m = A[k + ["y", "pred", "w"]].merge(B[k + ["pred"]], on=k, suffixes=("_a", "_b"), validate="one_to_one")
    assert len(m) == len(A) == len(B)
    g = pd.DataFrame({"c": m.mlbam_id, "w": m.w, "ea": m.w * (m.y - m.pred_a) ** 2, "eb": m.w * (m.y - m.pred_b) ** 2}).groupby("c", sort=True).sum()
    sw, sa, sb = g.w.to_numpy(), g.ea.to_numpy(), g.eb.to_numpy()
    point = np.sqrt(sa.sum() / sw.sum()) - np.sqrt(sb.sum() / sw.sum())
    M = counts(len(g), n_boot, seed)
    d = np.sqrt((M @ sa) / (M @ sw)) - np.sqrt((M @ sb) / (M @ sw))
    base = wrmse(B.y, B.pred, B.w)
    lo, hi = np.quantile(d, 0.025), np.quantile(d, 0.975)
    return {"delta": point, "lo": lo, "hi": hi, "pct": 100 * point / base, "pct_lo": 100 * lo / base, "pct_hi": 100 * hi / base,
            "n_rows": len(m), "n_players": len(g), "base": base, "p_one": (1 + (d >= 0).sum()) / (n_boot + 1)}


# 7a nested ADM vs B0 and tuned elastic net (KS|enet) vs ADM, per target, from player-level nested predictions
Q1N = {}
for sid in LABEL:
    g = PN[PN.study_id == sid]
    Q1N[(sid, "ADM-B0")] = q1_boot(g[g.model_id == "ADM|ridge"], g[g.model_id == "B0|ridge"])
    Q1N[(sid, "EN-ADM")] = q1_boot(g[g.model_id == "KS|enet"], g[g.model_id == "ADM|ridge"])
    Q1N[(sid, "KS-ADM")] = q1_boot(g[g.model_id == "KS|ridge"], g[g.model_id == "ADM|ridge"])
    r = Q1N[(sid, "KS-ADM")]
    stated = t2.loc[LABEL[sid], "Kitchen-sink ridge vs selected, %"]
    d, s, n_ = judge_display(stated, [r["pct"], r["pct_lo"], r["pct_hi"]])
    add(f"Q1-KS-{sid}", f"Q1 nested 2021-25 all-metric ridge, fixed penalty (KS|ridge) vs selected (ADM), {LABEL[sid]}", stated, tri(r["pct"], r["pct_lo"], r["pct_hi"]),
        [Q1 / "results/nested/predictions_default.parquet", Q1 / "tables/table2_nested_and_2026_model_comparison.csv"],
        "Q1 cluster bootstrap re-implemented (2000 draws, seed 42)", d, s, n_)
exp_adm ={"pitching_fip": "−7.50%", "baserunning_rv": "−5.79%", "hitting_woba": "−2.60%", "pitcher_war": "−1.70%", "defense_rv": "−0.99%", "overall_war": None}
for sid in ["pitching_fip", "baserunning_rv", "hitting_woba", "pitcher_war", "defense_rv", "overall_war"]:
    g = PN[PN.study_id == sid]
    r = q1_boot(g[g.model_id == "ADM|ridge"], g[g.model_id == "B0|ridge"])
    yrs = sum(wrmse(x[x.model_id == "ADM|ridge"].y, x[x.model_id == "ADM|ridge"].pred, x[x.model_id == "ADM|ridge"].w)
              < wrmse(x[x.model_id == "B0|ridge"].y, x[x.model_id == "B0|ridge"].pred, x[x.model_id == "B0|ridge"].w) for _, x in g.groupby("outer_year"))
    stated = t2.loc[LABEL[sid], "Selected vs baseline, % [95% CI]"]
    d, s, n_ = judge_display(stated, [r["pct"], r["pct_lo"], r["pct_hi"]])
    brief = exp_adm[sid]
    extra = ""
    if brief:
        d2, s2, _ = judge_display(brief, [r["pct"]])
        extra = f"brief states {brief}: {s2}"
        s = s if s2 == "MATCH" else "MISMATCH"
    else:
        extra = f"interval includes 0: {r['pct_lo'] <= 0 <= r['pct_hi']} (brief: hitter bWAR interval includes 0)"
        s = s if r["pct_lo"] <= 0 <= r["pct_hi"] else "MISMATCH"
    add(f"Q1-NEST-{sid}", f"Q1 nested 2021-25 selected (ADM) vs history baseline (B0), {LABEL[sid]}", f"{stated}; years better {int(t2.loc[LABEL[sid], 'Years better (of 5)'])}",
        f"{tri(r['pct'], r['pct_lo'], r['pct_hi'])}; years better {yrs}; n {r['n_rows']}",
        [Q1 / "results/nested/predictions_default.parquet", Q1 / "tables/table2_nested_and_2026_model_comparison.csv"],
        "Q1 cluster bootstrap re-implemented (2000 draws, seed 42); % = abs/pooled baseline RMSE (table convention)", d,
        s if yrs == int(t2.loc[LABEL[sid], "Years better (of 5)"]) else "MISMATCH", extra)
    g = PN[PN.study_id == sid]
    r = q1_boot(g[g.model_id == "KS|enet"], g[g.model_id == "ADM|ridge"])
    stated = t2.loc[LABEL[sid], "Kitchen-sink elastic net vs selected, %"]
    d, s, n_ = judge_display(stated, [r["pct"], r["pct_lo"], r["pct_hi"]])
    if sid in ("overall_war", "pitcher_war"):
        b_ = {"overall_war": "−1.72%", "pitcher_war": "−0.78%"}[sid]
        d2, s2, _ = judge_display(b_, [r["pct"]])
        s = s if s2 == "MATCH" else "MISMATCH"
        add(f"Q1-ENET-{sid}", f"Q1 nested 2021-25 tuned elastic net on all candidates (KS|enet) vs selected (ADM), {LABEL[sid]}: beats ADM",
            f"{stated} (brief {b_})", f"{tri(r['pct'], r['pct_lo'], r['pct_hi'])}; CI excludes 0: {r['pct_hi'] < 0}",
            [Q1 / "results/nested/predictions_default.parquet", Q1 / "tables/table2_nested_and_2026_model_comparison.csv"],
            "Q1 cluster bootstrap re-implemented (2000 draws, seed 42)", d, s if r["pct_hi"] < 0 else "MISMATCH",
            "the paper's 'broad models were better for hitter WAR (-2.0%) and pitcher WAR (-0.7%)' quotes the fixed-penalty ridge KS column, not the elastic net")
    else:
        add(f"Q1-ENET-{sid}", f"Q1 nested 2021-25 tuned elastic net (KS|enet) vs selected (ADM), {LABEL[sid]}", stated,
            tri(r["pct"], r["pct_lo"], r["pct_hi"]), [Q1 / "results/nested/predictions_default.parquet", Q1 / "tables/table2_nested_and_2026_model_comparison.csv"],
            "Q1 cluster bootstrap re-implemented (2000 draws, seed 42)", d, s, n_)

# 7b flagship contrasts
FL = {"H1": ("hitting_woba", "xwoba_w2", "xwOBA (2-yr) -> wOBA"), "H2": ("hitting_woba", "ev", "Exit velocity -> wOBA"),
      "H3": ("overall_war", "ev", "Exit velocity -> hitter WAR"), "H4": ("pitching_fip", "stuff_plus", "Stuff+ -> FIP"),
      "H5": ("baserunning_rv", "sprint_speed", "Sprint speed -> baserunning"), "H6": ("pitching_fip", "k_pct", "K% -> FIP"),
      "H7": ("hitting_woba", "sprint_speed", "Sprint speed -> wOBA (expected null)")}
# pooled 2019-25 (lowest saved level: the 208-test file; the row-level canonical predictions were not saved)
fl_p = mult[mult.flagship.fillna("").str.startswith("H") & ~mult.flagship.fillna("").str.contains("null")].sort_values("p")
holm_q1 = dict(zip(zip(fl_p.study_id, fl_p.feature), holm(fl_p.p.to_numpy())))
bh_q1 = dict(zip(zip(mult.study_id, mult.feature), bh(mult.p.to_numpy())))
brief_pooled = {"H5": "−3.99% [−5.11, −2.82]", "H7": "+0.06% [−0.07, +0.20]", "H4": "−0.48% [−0.92, −0.03]", "H1": "−2.44%", "H6": "−1.89%"}
for h, (sid, f, lab) in FL.items():
    m = mult[(mult.study_id == sid) & (mult.feature == f)].iloc[0]
    base = m.cluster_delta_rmse / (m.pct_of_base / 100)
    vals = [m.pct_of_base, 100 * m.cluster_ci_low / base, 100 * m.cluster_ci_high / base]
    stated = t3.loc[h, "2019–25 pooled, % [cluster CI]"]
    d, s, n_ = judge_display(stated, vals)
    extra = ""
    if h in brief_pooled:
        nb = len(parse_nums(brief_pooled[h]))
        d2, s2, _ = judge_display(brief_pooled[h], vals[:nb])
        extra = f"brief '{brief_pooled[h]}': {s2}. "
        s = s if s2 == "MATCH" else "MISMATCH"
    if h != "H7":
        hp, bq = holm_q1[(sid, f)], bh_q1[(sid, f)]
        d3, s3 = judge_full([m.holm_adjusted_p, m.q_bh_all], [hp, bq], tol=1e-9)
        extra += f"Holm (H1-H6) recomputed {hp:.4f} vs file {m.holm_adjusted_p:.4f}; BH q (208) recomputed {bq:.4f} vs file {m.q_bh_all:.4f}; table '{t3.loc[h, 'Holm-adjusted p (H1–H6)']}', '{t3.loc[h, 'BH q (all 208)']}'"
        s = s if s3 == "MATCH" else "MISMATCH"
    add(f"Q1-POOL-{h}", f"Q1 {h} {lab}: pooled 2019-25 dRMSE% [player-cluster CI]", stated, tri(*vals),
        [Q1 / "results/multiplicity/canonical_208_tests_cluster_bh.csv", Q1 / "tables/table3_flagship_contrasts.csv"],
        "from the 208-test file: pct_of_base and cluster CI / implied pooled base RMSE; Holm and BH recomputed from the file's one-sided p", d, s,
        extra + " Player-level canonical predictions were not saved, so the bootstrap itself could not be re-run (estimand: pooled 2019-25 errors, 2000-draw player-cluster bootstrap).")
h4 = mult[(mult.study_id == "pitching_fip") & (mult.feature == "stuff_plus")].iloc[0]
d4, s4, _ = judge_display("0.018 0.062", [holm_q1[("pitching_fip", "stuff_plus")], bh_q1[("pitching_fip", "stuff_plus")]])
add("Q1-H4-adj", "Q1 Stuff+ -> FIP: Holm p 0.018, BH q 0.062", "Holm 0.018; BH q 0.062",
    f"Holm {holm_q1[('pitching_fip', 'stuff_plus')]:.4f}; BH q {bh_q1[('pitching_fip', 'stuff_plus')]:.4f}",
    [Q1 / "results/multiplicity/canonical_208_tests_cluster_bh.csv"], "Holm over H1-H6 and BH over all 208 recomputed from the one-sided cluster p", d4, s4,
    "q = 0.062 > 0.05: not FDR-significant across 208 tests; Holm uses only the 6 flagship tests")

# nested 2021-25 flagships from the robustness predictions (table 3 uses 1,000 draws; table 6b uses 2,000)
brief_nest = {"H5": "−4.75% [−6.16, −3.30]", "H3": "−0.57% [−1.19, +0.05]"}
for h, (sid, f, lab) in FL.items():
    g = PR[PR.study_id == sid]
    A_, B_ = g[g.model_id == f"B0+{f}"], g[g.model_id == "B0"]
    r1, r2 = q1_boot(A_, B_, n_boot=1000), q1_boot(A_, B_, n_boot=2000)
    stated = t3.loc[h, "Nested 2021–25, %"]
    d, s, n_ = judge_display(stated, [r1["pct"], r1["pct_lo"], r1["pct_hi"]])
    u = t6b.loc[f"{sid}:{f}"]
    d6, s6 = judge_full([u.delta_rmse, u.ci_low, u.ci_high], [r2["delta"], r2["lo"], r2["hi"]], tol=1e-9)
    extra = f"table6b (2000 draws) re-derived: {s6} -> {tri(r2['pct'], r2['pct_lo'], r2['pct_hi'])}. "
    if h in brief_nest:
        d2, s2, _ = judge_display(brief_nest[h], [r1["pct"], r1["pct_lo"], r1["pct_hi"]])
        extra += f"brief '{brief_nest[h]}': {s2}. "
        s = s if s2 == "MATCH" else "MISMATCH"
    if h in ("H5", "H3"):
        add(f"Q1-NESTFL-{h}", f"Q1 {h} {lab}: nested 2021-25 (fixed metric added in each outer season) dRMSE% [CI]", stated,
            tri(r1["pct"], r1["pct_lo"], r1["pct_hi"]),
            [Q1 / "results/robustness/predictions_robustness.parquet", Q1 / "tables/table3_flagship_contrasts.csv", Q1 / "tables/table6b_unit_translation.csv"],
            "Q1 cluster bootstrap re-implemented with 1,000 draws (as the robustness script and table 3 use) and with 2,000 (table 6b)", d,
            s if s6 == "MATCH" else "MISMATCH", extra + "Same contrast carries two slightly different CIs in two tables (1,000 vs 2,000 draws).")
    else:
        add(f"Q1-NESTFL-{h}", f"Q1 {h} {lab}: nested 2021-25 dRMSE% [CI] (table 3)", stated, tri(r1["pct"], r1["pct_lo"], r1["pct_hi"]),
            [Q1 / "results/robustness/predictions_robustness.parquet", Q1 / "tables/table3_flagship_contrasts.csv"],
            "Q1 cluster bootstrap re-implemented, 1,000 draws", d, s if s6 == "MATCH" else "MISMATCH", extra)

# 2026 frozen-model check for the flagships (retrospective rule as in the scoring script: PA >= 150 for hitters;
# FIP: IP >= 80 for starters / 30 for relievers in 2026, and K-BB% present)
for h in ("H5", "H7", "H1", "H2", "H3", "H4", "H6"):
    sid, f, lab = FL[h]
    ycol = {"hitting_woba": "woba", "baserunning_rv": "br_rv_rate", "overall_war": "war_rate", "pitching_fip": "fip"}[sid]
    l = LB[LB.study_id == sid].drop_duplicates("mlbam_id").copy()
    l["y"] = l[ycol]
    if sid == "pitching_fip":
        thr = np.where(pd.to_numeric(l.starter_role, errors="coerce") == 1, 80.0, 30.0)
        l["ok"] = (pd.to_numeric(l.ip, errors="coerce") >= thr) & l.k_bb_pct.notna()
    else:
        l["ok"] = pd.to_numeric(l.pa, errors="coerce") >= 150
    m = FZ[FZ.study_id == sid].merge(l[["mlbam_id", "y", "ok"]], on="mlbam_id", how="left")
    m = m[m.ok.fillna(False).astype(bool) & m.y.notna()]
    r = q1_boot(m[m.model_id == f"B0+{f}|ridge"], m[m.model_id == "B0|ridge"])
    stated = t3.loc[h, "2026 holdout, %"]
    d, s, n_ = judge_display(stated, [r["pct"], r["pct_lo"], r["pct_hi"]])
    if h == "H5":
        d2, s2, _ = judge_display("−3.30% [−6.68, +0.09]", [r["pct"], r["pct_lo"], r["pct_hi"]])
        s = s if s2 == "MATCH" else "MISMATCH"
    add(f"Q1-2026-{h}", f"Q1 {h} {lab}: 2026 frozen-model retrospective dRMSE% [CI]", f"{stated}; n {int(t3.loc[h, '2026 n'])}",
        f"{tri(r['pct'], r['pct_lo'], r['pct_hi'])}; n {r['n_rows']}; includes 0: {r['pct_lo'] <= 0 <= r['pct_hi']}",
        [Q1 / "results/holdout2026/frozen_predictions_2026.parquet", Q1 / "holdout2026/iso_2026/labels_2026.parquet", Q1 / "tables/table3_flagship_contrasts.csv"],
        "frozen predictions joined to 2026 labels, PA >= 150 rule; Q1 cluster bootstrap re-implemented (2000 draws)", d,
        s if r["n_rows"] == int(t3.loc[h, "2026 n"]) else "MISMATCH", "exploratory; no p-value")

# fold-mean (canonical 7-fold) estimate for sprint speed -> baserunning
a = ADM[(ADM.study_id == "baserunning_rv") & (ADM.feature == "sprint_speed")].iloc[0]
fd = pd.DataFrame(json.loads(a.fold_rmse_deltas))
fm, fb = fd.rmse_delta.mean(), fd.base_rmse.mean()
vals = [100 * fm / fb, 100 * a.oos_rmse_ci_low / a.baseline_rmse, 100 * a.oos_rmse_ci_high / a.baseline_rmse]
d, s, n_ = judge_display("−4.28% [−5.15, −3.02]", vals)
add("Q1-FOLD-H5", "Q1 sprint speed -> baserunning: canonical fold mean -4.28% [-5.15, -3.02]", "−4.28% [−5.15, −3.02]", tri(*vals),
    [Q1W / "artifacts/admission_table.parquet", Q1 / "results/multiplicity/canonical_208_tests_cluster_bh.csv"],
    "point = mean of the 7 saved fold deltas / mean fold baseline RMSE (re-derived); interval = engine's saved CI / mean fold baseline RMSE (not re-derivable)",
    d, "NOTE",
    f"Point re-derived ({fm:+.6f} / {fb:.6f}); folds improved {int((fd.rmse_delta < 0).sum())}/7. The interval is NOT the same estimand: it is the engine's row-level "
    f"(not player-cluster) 400-draw bootstrap of the POOLED 2019-25 dRMSE, centred near the pooled point ({mult[(mult.study_id=='baserunning_rv')&(mult.feature=='sprint_speed')].cluster_delta_rmse.iloc[0]:+.6f}), "
    "not near the fold mean. Pairing -4.28% with [-5.15, -3.02] mixes estimands; the matched pooled estimate is -3.99% [-5.11, -2.82].")
add("Q1-NR-pooled", "Q1 pooled 2019-25 flagship bootstrap (re-run at player level)", "re-run from saved player-level predictions",
    "not possible: e7_multiplicity.py rebuilds the canonical fold predictions in memory with the engine and saves only the summary file",
    [Q1 / "experiments/e7_multiplicity.py", Q1 / "results/multiplicity/canonical_208_tests_cluster_bh.csv"], "inspection of what was saved", None, "NOT_REPRODUCIBLE",
    "Q1-POOL-* rows therefore check the tables against the lowest saved level (the 208-test summary file); re-running would require running Q1 code, which is out of scope")
add("Q1-NR-foldCI", "Q1 canonical fold-mean interval (e.g. sprint speed [-5.15, -3.02])", "re-derive the interval", "not possible: the engine's 400-draw row bootstrap of the concatenated fold predictions was not saved",
    [Q1W / "src/psl/models/baselines.py", Q1W / "artifacts/admission_table.parquet"], "inspection of what was saved", None, "NOT_REPRODUCIBLE",
    "only the fold-mean point can be re-derived (from the saved per-fold deltas); see Q1-FOLD-H5")
out7 = mult[mult.canonical_point_outside_own_ci]
k6 = mult[(mult.study_id == "pitching_fip") & (mult.feature == "k_pct")].iloc[0]
add("Q1-FOLD-OUT", "Canonical fold-mean point lies outside its own interval for 7 of 208 evaluations (paper says so)", "7 of 208",
    f"{len(out7)} of 208: " + ", ".join(f"{x.study_id}:{x.feature}" for x in out7.itertuples()),
    [Q1 / "results/multiplicity/canonical_208_tests_cluster_bh.csv"], "count rows with fold mean outside [canonical_ci_low, canonical_ci_high]", 0 if len(out7) == 7 else 1,
    "MATCH" if len(out7) == 7 else "MISMATCH",
    f"includes flagship H6 K% -> FIP: fold mean {k6.mean_fold_delta_canonical:+.5f} vs canonical CI [{k6.canonical_ci_low:+.5f}, {k6.canonical_ci_high:+.5f}]; pooled point {k6.cluster_delta_rmse:+.5f} "
    f"({k6.pct_of_base:+.2f}%). Never quote a fold-mean point with the canonical CI.")

# ----------------------------------------------------------------------------------------------------------- 8. units
brief_units = {"hr": "7.89 → 7.74", "sb": "6.24 → 6.21", "era": "1.298 → 1.238", "whip": "0.214 → 0.202"}
for t in TARGETS:
    r = REC[(t, "C", "A", "main")]
    d, s, n_ = judge_display(brief_units[t], [r["rmse_b"], r["rmse_a"]])
    W = WQ[t]
    note = f"MAE {r['mae_b']:.4f} -> {r['mae_a']:.4f}"
    if t == "sb":
        d2, s2, _ = judge_display("0.035", [abs(r["delta_rmse"])])
        note += f"; |dRMSE| = {abs(r['delta_rmse']):.4f} SB (stated ~0.035: {s2})"
        s = s if s2 == "MATCH" else "MISMATCH"
    if GROUP[t] == "pitcher":
        ua, uc = wrmse(W.y, W.A, np.ones(len(W))), wrmse(W.y, W.C, np.ones(len(W)))
        ia, ic = wrmse(W.y, W.A, W.ip_T), wrmse(W.y, W.C, W.ip_T)
        note += (f"; reported values are weighted by FEATURE-season IP (w = ip_t). Unweighted: {ua:.3f} -> {uc:.3f} ({100 * (uc - ua) / ua:+.2f}%); "
                 f"realised-IP weighted: {ia:.3f} -> {ic:.3f} ({100 * (ic - ia) / ia:+.2f}%)")
    u = UNITS[(UNITS.target == t) & (UNITS.comparison == "C vs A")].iloc[0]
    du, su = judge_full([u.rmse_b, u.rmse_a, u.mae_b, u.mae_a], [r["rmse_b"], r["rmse_a"], r["mae_b"], r["mae_a"]])
    add(f"U-{t.upper()}", f"Units: {t.upper()} RMSE baseline -> direct ({brief_units[t]})", brief_units[t], f"{r['rmse_b']:.5f} -> {r['rmse_a']:.5f}",
        SRC_Q2 + [RES / "units_interpretation.csv"], "weighted RMSE on identical rows; units_interpretation.csv cross-checked", d,
        s if su == "MATCH" else "MISMATCH", note)

# per-year RMSE table (2021-2026) for the three primary models
py_d = []
for t in TARGETS:
    W6 = pd.concat([WQ[t], W26[t]])
    for mid in ("A", "B", "C", "D", "KS_enet"):
        for T, g in W6.groupby("outcome_season"):
            c = PERY[(PERY.target == t) & (PERY.model_id == mid) & (PERY.outcome_season == T)].iloc[0]
            py_d.append(abs(c.wrmse - wrmse(g.y, g[mid], g.w)))
add("U-PERYEAR", "per_year.csv RMSE by category x model x season (2021-2026) reproduces (A, B, C, D, KS_enet)", "120 cells",
    f"max abs diff {max(py_d):.2e} over {len(py_d)} cells", SRC_Q2 + [RES / "per_year.csv"], "weighted RMSE per season", max(py_d),
    "MATCH" if max(py_d) < 1e-9 else "MISMATCH")

# ----------------------------------------------------------------------------------------------------------- 9. decision exercise
def z(x):
    return (x - x.mean()) / x.std(ddof=0)


dec = []
PP = P[P.window_T.isin(OUTER) & P.model_id.isin(["A", "B", "C", "D"])]
for T in OUTER:
    h = HS[HS.season == T - 1][["mlbam_id", "y_hr", "y_sb"]].copy()
    p = PS[PS.season == T - 1][["mlbam_id", "ip_marcel", "ip_t", "era_t", "whip_t", "IP_T", "ER_T", "BBH_T"]].copy()
    era_ref = 9 * (p.era_t * p.ip_t / 9).sum() / p.ip_t.sum()
    whip_ref = (p.whip_t * p.ip_t).sum() / p.ip_t.sum()
    h["real"] = z(h.y_hr) + z(h.y_sb)
    p["runs"] = era_ref * p.IP_T / 9 - p.ER_T
    p["bbh"] = whip_ref * p.IP_T - p.BBH_T
    p["real"] = z(p.runs) + z(p.bbh)
    for pol in ("A", "B", "C", "D"):
        g = PP[(PP.window_T == T) & (PP.model_id == pol)]
        hh = h.merge(g[g.target == "hr"][["mlbam_id", "pred"]].rename(columns={"pred": "hr"}), on="mlbam_id").merge(
            g[g.target == "sb"][["mlbam_id", "pred"]].rename(columns={"pred": "sb"}), on="mlbam_id")
        pp = p.merge(g[g.target == "era"][["mlbam_id", "pred"]].rename(columns={"pred": "era"}), on="mlbam_id").merge(
            g[g.target == "whip"][["mlbam_id", "pred"]].rename(columns={"pred": "whip"}), on="mlbam_id")
        hh["proj"] = z(hh.hr) + z(hh.sb)
        pp["proj"] = z((era_ref - pp.era) * pp.ip_marcel / 9) + z((whip_ref - pp.whip) * pp.ip_marcel)
        th, tp = hh.nlargest(150, "proj"), pp.nlargest(100, "proj")
        dec.append({"T": T, "group": "hitter", "pol": pol, "value": th.real.sum(), "runs": np.nan, "ip": np.nan})
        dec.append({"T": T, "group": "pitcher", "pol": pol, "value": tp.real.sum(), "runs": tp.runs.sum(), "ip": tp.IP_T.sum()})
dec = pd.DataFrame(dec)
dv_d = max(abs(DV[(DV.outcome_season == r.T) & (DV.group == r.group) & (DV.policy == r.pol)].realised_value_selected.iloc[0] - r.value) for r in dec.itertuples())
for grp, stated in (("pitcher", "+28.96 [+18.84, +39.07]"), ("hitter", "−2.39 [−7.62, +2.83]")):
    a_ = dec[(dec.group == grp) & (dec.pol == "A")].set_index("T")
    c_ = dec[(dec.group == grp) & (dec.pol == "C")].set_index("T")
    diff = c_.value - a_.value
    mn, sd_, k = diff.mean(), diff.std(ddof=1), len(diff)
    half = stats.t.ppf(0.975, k - 1) * sd_ / np.sqrt(k)
    row = DVS[(DVS.group == grp) & (DVS.policy == "C")].iloc[0]
    d, s, n_ = judge_display(stated, [mn, mn - half, mn + half])
    d_tab, s_tab = judge_full([row.mean_diff_realised_value, row.t_low, row.t_high], [mn, mn - half, mn + half])
    better = int((diff > 0).sum())
    exp_b = 5 if grp == "pitcher" else 2
    note = f"t-interval over {k} season differences, t(0.975, {k - 1}) = {stats.t.ppf(0.975, k - 1):.3f}; table's 'interval' column: '{row.interval}'; per season: " + \
        ", ".join(f"{T} {v:+.2f}" for T, v in diff.items()) + f"; max |realised value - decision_value.csv| over all 40 cells {dv_d:.1e}"
    if grp == "pitcher":
        runs = (c_.runs - a_.runs).mean()
        d3, s3, _ = judge_display("122", [runs])
        note += (f"; runs saved (C picks minus A picks, vs the pool reference ERA) {runs:.2f}/season ('about 122': {s3}); levels vs the reference rate: "
                 f"A picks {a_.runs.mean():.1f}, C picks {c_.runs.mean():.1f} runs/season; extra IP {(c_.ip - a_.ip).mean():.1f}")
        s = s if s3 == "MATCH" else "MISMATCH"
    add(f"D-{grp}", f"Decision exercise, {grp}s top-{100 if grp == 'pitcher' else 150}: direct (C) minus baseline (A) realised z-value, t-interval, seasons better",
        f"{stated}; {exp_b} of 5", f"{tri(mn, mn - half, mn + half)}; {better} of 5",
        [LOCAL / "predictions.parquet", LOCAL / "hitter_sample.parquet", LOCAL / "pitcher_sample.parquet", RES / "decision_value_summary.csv", RES / "decision_value.csv"],
        "re-implemented ranking exercise (pool z-scores, top-N by projected value, realised value with totals), then mean and t-interval over 5 season differences",
        max(d, d_tab), s if (better == exp_b and s_tab == "MATCH") else "MISMATCH", note)

paper_runs = "the direct-model picks allowed about 122 fewer earned runs than the reference rate per season across the 100 picks"
a_ = dec[(dec.group == "pitcher") & (dec.pol == "A")].set_index("T")
c_ = dec[(dec.group == "pitcher") & (dec.pol == "C")].set_index("T")
add("D-wording", "Paper: 'the direct-model picks allowed about 122 fewer earned runs than the reference rate per season across the 100 picks'",
    "122 fewer ER than the reference rate (C picks)", f"C picks: {c_.runs.mean():.1f} runs below the reference rate per season; A picks: {a_.runs.mean():.1f}; difference C - A: {(c_.runs - a_.runs).mean():.1f}",
    [LOCAL / "predictions.parquet", LOCAL / "pitcher_sample.parquet", RES / "decision_value.csv", PAPER_DOCX],
    "re-implemented exercise; compare the stated reference with what 122 measures", abs(c_.runs.mean() - 122), "MISMATCH" if in_paper(paper_runs) else "NOTE",
    "122 is the per-season DIFFERENCE between the direct picks and the baseline picks in runs saved relative to the pool reference ERA, not the direct picks' "
    "level relative to the reference rate (about 422). Table 13 states it correctly as a policy-minus-baseline difference. Part of it is volume (+811 IP). "
    f"Sentence present in paper snapshot: {in_paper(paper_runs)}")

# ----------------------------------------------------------------------------------------------------------- 10. paper and app statements
PS_CHECKS = [  # (id, paper string or alternative phrasings, recomputed values, index of numbers to compare or None)
    ("PAPER-Q2-ERA-CA", ("ERA −4.6% [−6.1, −3.1]", "(−4.6% [−6.1, −3.1])"), REC[("era", "C", "A", "main")], None),
    ("PAPER-Q2-WHIP-CA", ("WHIP −5.4% [−7.0, −3.8]", "(−5.4% [−7.0, −3.8])"), REC[("whip", "C", "A", "main")], None),
    ("PAPER-Q2-HR-CA", ("HR −1.9% [−3.3, −0.5]", "(−1.9% [−3.3, −0.5])"), REC[("hr", "C", "A", "main")], None),
    ("PAPER-Q2-SB-CA", ("SB −0.56% [−0.97, −0.15]", "(−0.56% [−0.97, −0.15])", "−0.56% [−0.97, −0.15]"), REC[("sb", "C", "A", "main")], None),
    ("PAPER-Q2-WHIP-CB", ("beat it only for WHIP (−2.4% [−3.5, −1.3])", "except for WHIP (−2.4% [−3.5, −1.3])", "(−2.4% [−3.5, −1.3])"), REC[("whip", "C", "B", "main")], None),
    ("PAPER-T10-HR-BA", "−1.4% [−2.4, −0.4]*", REC[("hr", "B", "A", "main")], None),
    ("PAPER-T10-HR-CB", "−0.5% [−1.2, +0.2]", REC[("hr", "C", "B", "main")], None),
    ("PAPER-T10-SB-BA", "−0.42% [−0.64, −0.19]*", REC[("sb", "B", "A", "main")], None),
    ("PAPER-T10-SB-CB", "−0.14% [−0.46, +0.19]", REC[("sb", "C", "B", "main")], None),
    ("PAPER-T10-ERA-BA", "−4.1% [−5.7, −2.7]*", REC[("era", "B", "A", "main")], None),
    ("PAPER-T10-ERA-CB", "−0.5% [−1.4, +0.5]", REC[("era", "C", "B", "main")], None),
    ("PAPER-T10-WHIP-BA", "−3.0% [−4.3, −1.8]*", REC[("whip", "B", "A", "main")], None),
    ("PAPER-T11-ERA-enet", "ERA (−1.70% [−2.54, −0.81])", REC[("era", "KS_enet", "C", "main")], None),
    ("PAPER-T11-WHIP-enet", "WHIP (−1.42% [−2.25, −0.54])", REC[("whip", "KS_enet", "C", "main")], None),
    ("PAPER-T11-HR-DC", "worse for home runs (+0.49% [+0.20, +0.78])", REC[("hr", "D", "C", "main")], None),
    ("PAPER-2026-ERA", "ERA −2.2% [−5.4, +1.4]", REC[("era", "C", "A", "2026")], None),
    ("PAPER-2026-WHIP", "WHIP −0.3% [−3.4, +3.3]", REC[("whip", "C", "A", "2026")], None),
    ("PAPER-2026-HR", "HR −0.2% [−3.1, +2.7]", REC[("hr", "C", "A", "2026")], None),
    ("PAPER-2026-SB", "SB −0.19% [−1.34, +1.05]", REC[("sb", "C", "A", "2026")], None),
]
for cid, s_, r, idx in PS_CHECKS:
    alts = s_ if isinstance(s_, tuple) else (s_,)
    s_ = next((x for x in alts if in_paper(x)), alts[0])
    d, s, n_ = judge_display(s_, [r["delta_pct"], r["ci_low_pct"], r["ci_high_pct"]], idx)
    found = in_paper(s_)
    add(cid, f"Paper text/table: '{s_}'", s_, tri(r["delta_pct"], r["ci_low_pct"], r["ci_high_pct"], 3), [PAPER_DOCX, LOCAL / "predictions.parquet"],
        "recomputed value compared at the paper's displayed precision; string located in the DOCX text", d, s if found else "NOT_REPRODUCIBLE",
        ("" if found else "string not found in the current paper snapshot; ") + n_)
# the four 'typical' (median-shift) cases as narrated in the revised manuscript
TYP = [("hr", "Jonah Heim's 2023 forecast from 12.7 to 11.4 when he hit 18 (error 5.3 → 6.6)"),
       ("sb", "Xander Bogaerts's 2024 forecast from 12.4 to 12.6; he stole 13, so the absolute error fell from 0.6 to 0.4 steals"),
       ("era", "Tony Watson's 2021 forecast from 4.18 to 4.44 against a realized 3.92 (error 0.26 → 0.52)"),
       ("whip", "Nick Sandlin's 2024 forecast from 1.226 to 1.273 against a realized 1.266, cutting the error from 0.040 to 0.007")]
for t, s_ in TYP:
    c = CASES[(CASES.target == t) & CASES.selection.str.startswith("median")].iloc[0]
    q = Pac.loc[(t, int(c.outcome_season), int(c.mlbam_id), int(c.feature_season))]
    vals = [q.A, q.C, q.y, abs(q.y - q.A), abs(q.y - q.C)]
    found = in_paper(s_)
    if found:
        d, s, n_ = judge_display(s_, vals, idx=[1, 2, 3, 4, 5])
    else:
        d, s, n_ = None, "NOT_REPRODUCIBLE", ""
    add(f"PAPER-typ-{t.upper()}", f"Paper text, typical (median-shift) case: '{s_}'", s_,
        f"A {q.A:.4f} -> C {q.C:.4f}; realised {q.y:.4f}; |e| {abs(q.y - q.A):.4f} -> {abs(q.y - q.C):.4f}", [PAPER_DOCX, LOCAL / "predictions.parquet"],
        "lookup in predictions; compared at the displayed precision", d, s,
        ("" if found else "sentence not in this paper snapshot (it appears only in the revised manuscript); ") + n_)
s_ = "the direct model cut that typical error by 0.15 home runs"
d, s, n_ = judge_display(s_, [abs(REC[("hr", "C", "A", "main")]["delta_rmse"])])
add("PAPER-HR-0.15", f"Paper text: '{s_}'", s_, f"{abs(REC[('hr', 'C', 'A', 'main')]['delta_rmse']):.4f}", [PAPER_DOCX, LOCAL / "predictions.parquet"],
    "pooled RMSE difference, HR C vs A", d, s if in_paper(s_) else "NOT_REPRODUCIBLE", n_)
ph = re.findall(r".{60}\{[^{}\n]{1,40}\}.{40}", PAPER_FLAT)
add("TEXT-placeholder", "Paper text contains no unrendered template placeholders", "none", f"{len(ph)} found" + (": " + " | ".join(ph[:3]) if ph else ""),
    [PAPER_DOCX], "regex scan for {...} in the DOCX text", len(ph), "MATCH" if not ph else "NOTE",
    "not a numeric issue, but a visible build defect in the manuscript snapshot" if ph else "")
r = REC[("sb", "C", "A", "main")]
s_ = "(−1.06% to +0.20%)"
d, s, n_ = judge_display(s_, [r["season_t_low"], r["season_t_high"]])
add("PAPER-SB-season-t", "Paper: SB season-level t-interval includes zero (−1.06% to +0.20%)", s_, f"{r['season_t_low']:+.3f} to {r['season_t_high']:+.3f}",
    [PAPER_DOCX, LOCAL / "predictions.parquet"], "mean of 5 per-season dRMSE% +/- t(0.975,4) sd/sqrt(5)", d, s if in_paper(s_) else "NOT_REPRODUCIBLE", n_)
s_ = "sprint speed improved baserunning forecasts (−4.75% [−6.16, −3.30])"
g = PR[PR.study_id == "baserunning_rv"]
r = q1_boot(g[g.model_id == "B0+sprint_speed"], g[g.model_id == "B0"], n_boot=1000)
d, s, n_ = judge_display(s_, [r["pct"], r["pct_lo"], r["pct_hi"]])
add("PAPER-abs-H5", f"Paper abstract: '{s_}' (nested 2021-25)", "−4.75% [−6.16, −3.30]", tri(r["pct"], r["pct_lo"], r["pct_hi"], 3),
    [PAPER_DOCX, Q1 / "results/robustness/predictions_robustness.parquet"], "nested flagship re-derived (1,000 draws, as table 3)", d,
    s if in_paper(s_) else "NOT_REPRODUCIBLE", n_ + (" -4.748 rounds to -4.7 at one decimal; '-4.8' comes from rounding -4.75 (table 3) again" if s == "NOTE" else ""))
Q1_PAPER = [  # (id, string as printed in the paper, recomputed key); final build prints Q1 values at 2 decimals (no double rounding)
    ("PAPER-Q1-woba", "wOBA: −2.60% [−4.39, −0.88]", ("hitting_woba", "ADM-B0")),
    ("PAPER-Q1-fip", "FIP: −7.50% [−9.38, −5.48]", ("pitching_fip", "ADM-B0")),
    ("PAPER-Q1-br", "baserunning: −5.79% [−7.54, −4.05]", ("baserunning_rv", "ADM-B0")),
    ("PAPER-Q1-fld", "fielding: −0.99% [−1.63, −0.33]", ("defense_rv", "ADM-B0")),
    ("PAPER-Q1-pwar", "pitcher WAR: −1.70% [−2.35, −1.02]", ("pitcher_war", "ADM-B0")),
    ("PAPER-Q1-hwar", "For hitter WAR it did not (−0.29% [−0.86, +0.25]", ("overall_war", "ADM-B0")),
    ("PAPER-Q1-KS-woba", "wOBA (+2.61% [+1.04, +4.07], KS minus selected)", ("hitting_woba", "KS-ADM")),
    ("PAPER-Q1-KS-fip", "FIP (+5.19% [+2.91, +7.57])", ("pitching_fip", "KS-ADM")),
    ("PAPER-Q1-KS-hwar", "hitter WAR (−2.04% [−3.30, −0.79])", ("overall_war", "KS-ADM")),
    ("PAPER-Q1-KS-pwar", "pitcher WAR (−0.68% [−0.97, −0.42])", ("pitcher_war", "KS-ADM")),
    ("PAPER-Q1-EN-woba", "wOBA (−0.36% [−1.23, +0.50])", ("hitting_woba", "EN-ADM")),
    ("PAPER-Q1-EN-fip", "FIP (+0.20% [−1.03, +1.43])", ("pitching_fip", "EN-ADM")),
]
for cid, s_, k_ in Q1_PAPER:
    r = Q1N[k_]
    d, s, n_ = judge_display(s_, [r["pct"], r["pct_lo"], r["pct_hi"]])
    add(cid, f"Paper Q1 text: '{s_}' (nested 2021-25, {k_[1]})", s_, tri(r["pct"], r["pct_lo"], r["pct_hi"], 3),
        [PAPER_DOCX, Q1 / "results/nested/predictions_default.parquet"], "nested comparison re-derived (2000 draws); compared at the paper's displayed precision", d,
        s if in_paper(s_) else "NOT_REPRODUCIBLE", ("" if in_paper(s_) else "string not found in the paper snapshot; ") + n_)
nest_pcts = {}
for sid in LABEL:
    g = PN[PN.study_id == sid]
    nest_pcts[sid] = q1_boot(g[g.model_id == "ADM|ridge"], g[g.model_id == "B0|ridge"])["pct"]
five = [abs(nest_pcts[s]) for s in LABEL if s != "overall_war"]
s_ = "five targets (1.0–7.5% lower RMSE)"
d, s, n_ = judge_display(s_, [min(five), max(five)])
add("PAPER-abs-Q1range", f"Paper abstract: admitted metrics lowered error for {s_} but not hitter WAR", "1.0–7.5%",
    f"{min(five):.3f}-{max(five):.3f}% (hitter WAR {nest_pcts['overall_war']:+.3f}%, CI includes 0)", [PAPER_DOCX, Q1 / "results/nested/predictions_default.parquet"],
    "nested ADM vs B0 re-derived per target", d, s if in_paper(s_) else "NOT_REPRODUCIBLE", n_)
s_ = "7.89 → 7.74 (−1.9% [−3.3, −0.5])"
add("PAPER-units-text", "Paper text: RMSE moves (ERA 1.298 → 1.238; WHIP 0.214 → 0.202; HR 7.89 → 7.74; SB 6.24 → 6.21)",
    "strings present", f"present: ERA {in_paper('1.298 → 1.238')}, WHIP {in_paper('0.214 → 0.202')}, HR {in_paper('7.89 → 7.74')}, SB {in_paper('6.24 → 6.21')}",
    [PAPER_DOCX], "string search; numbers checked in U-* rows", 0, "MATCH" if all(in_paper(x) for x in ("1.298 → 1.238", "0.214 → 0.202", "7.89 → 7.74", "6.24 → 6.21")) else "NOT_REPRODUCIBLE")
for s_, grp in (("+29.0 [+18.8, +39.1]", "pitcher"), ("−2.4 [−7.6, +2.8]", "hitter")):
    a_ = dec[(dec.group == grp) & (dec.pol == "A")].set_index("T")
    c_ = dec[(dec.group == grp) & (dec.pol == "C")].set_index("T")
    diff = c_.value - a_.value
    half = stats.t.ppf(0.975, 4) * diff.std(ddof=1) / np.sqrt(5)
    d, s, n_ = judge_display(s_, [diff.mean(), diff.mean() - half, diff.mean() + half])
    add(f"PAPER-T13-{grp}", f"Paper Table 13 direct vs baseline, {grp}s: '{s_}'", s_, tri(diff.mean(), diff.mean() - half, diff.mean() + half),
        [PAPER_DOCX, LOCAL / "predictions.parquet"], "re-implemented decision exercise", d, s if in_paper(s_) else "NOT_REPRODUCIBLE", n_)

# new figure data written for the revised paper (read-only check against the recomputation)
fh_path, ft_path = FIGDATA / "fig_q_headline.csv", FIGDATA / "fig_q_typical_cases.csv"
if fh_path.exists():
    fh = pd.read_csv(fh_path)
    dfh = []
    for _, c in fh.iterrows():
        v = "2026" if c.series.startswith("2026") else "main"
        a, b = c.series.replace("2026 ", "").split(" vs ")
        r = REC[(c.target, a, b, v)]
        dfh.append(max(abs(c.estimate_pct - r["delta_pct"]), abs(c.ci_low_pct - r["ci_low_pct"]), abs(c.ci_high_pct - r["ci_high_pct"])))
    add("FIG-headline", "New figure data fig_q_headline.csv (B vs A, C vs A, KS_enet vs A, 2026 C vs A per category) equals the recomputation",
        f"{len(fh)} rows", f"max abs diff {max(dfh):.2e}", [fh_path, LOCAL / "predictions.parquet"], "row-by-row comparison with the recomputed bootstrap", max(dfh),
        "MATCH" if max(dfh) < 1e-6 else "MISMATCH",
        "KS_enet vs A is a descriptive comparison in the registered plan (no p-value or multiplicity family); 2026 rows are exploratory")
if ft_path.exists():
    ft = pd.read_csv(ft_path)
    dft, ok_ft = [], True
    for _, c in ft.iterrows():
        q = Pac.loc[(c.target, int(c.outcome_season), int(CASES[(CASES.target == c.target) & (CASES.player == c.player)].mlbam_id.iloc[0]), int(c.feature_season))]
        dft.append(max(abs(q.A - c.baseline_forecast), abs(q.C - c.direct_forecast), abs(q.y - c.realised),
                       abs((abs(q.y - q.C) - abs(q.y - q.A)) - c.abs_error_change_recomputed)))
        med = CASES[(CASES.target == c.target) & CASES.selection.str.startswith("median")].player.iloc[0]
        ok_ft &= (med == c.player) and (bool(c.helped) == bool(abs(q.y - q.C) < abs(q.y - q.A)))
    add("FIG-typical", "New figure data fig_q_typical_cases.csv: the four 'typical' cases are the median-shift rows and their numbers match",
        "Heim HR 2022->23, Bogaerts SB 2023->24, Watson ERA 2020->21, Sandlin WHIP 2023->24", " | ".join(f"{c.player} {c.target.upper()} {c.feature_season}->{c.outcome_season}" for _, c in ft.iterrows())
        + f"; max abs diff {max(dft):.2e}", [ft_path, LOCAL / "predictions.parquet", RES / "player_forecasts/direct_target_cases.csv"],
        "lookup in predictions; identity with the declared median-shift case", max(dft), "MATCH" if (max(dft) < 1e-9 and ok_ft) else "MISMATCH",
        "helped: " + ", ".join(f"{c.player} {bool(c.helped)}" for _, c in ft.iterrows()) + " (2 of 4 typical cases were hurt)")

# app JSON vs recomputation
app_c = pd.DataFrame(APP["comparisons"])
FLD = ["delta_pct", "ci_low_pct", "ci_high_pct", "p_adj", "rmse_a", "rmse_b"]
n_cmp, n_bad, dd = 0, [], []
for _, c in app_c.iterrows():
    k_ = (c.target, c.model_a, c.model_b, c.variant)
    if k_ in REC and c.family in ("primary", "secondary"):
        n_cmp += 1
        r = REC[k_]
        dd.append(max(abs(c[f] - r[f]) for f in FLD))
        if not all(app_equal(r[f], c[f]) for f in FLD):
            n_bad.append(f"{c.target} {c.comparison}")
csv_k = CMP.set_index(["target", "comparison", "variant"])
app_csv_bad = [f"{c.target} {c.comparison} {c.variant}" for _, c in app_c.iterrows()
               if not all(app_equal(csv_k.loc[(c.target, c.comparison, c.variant), f], c[f]) for f in ("delta_pct", "ci_low_pct", "ci_high_pct", "rmse_a", "rmse_b"))]
add("APP-cmp", "App direct_targets.json: 12 primary + 32 secondary comparisons equal the recomputation; all 104 rows equal the CSV",
    "identical after the exporter's rounding to 5 decimals",
    f"{n_cmp} rows vs recomputation: {n_cmp - len(n_bad)} equal after rounding (max raw abs diff {max(dd):.1e}); 104 rows vs CSV: {104 - len(app_csv_bad)} equal",
    [APP_JSON, LOCAL / "predictions.parquet", RES / "nested_target_model_comparisons.csv"], "round(recomputed, 5) == app value, field by field", max(dd),
    "MATCH" if not n_bad and not app_csv_bad and len(app_c) == 104 else "MISMATCH", "; ".join((n_bad + app_csv_bad)[:5]))
a26 = pd.DataFrame(APP["retrospective_2026"])
bad26 = [f"{c.target} {c.comparison}" for _, c in a26.iterrows()
         if not all(app_equal(REC[(c.target, *c.comparison.split(" vs "), "2026")][f], c[f]) for f in ("delta_pct", "ci_low_pct", "ci_high_pct", "rmse_a", "rmse_b"))]
add("APP-2026", "App 2026 rows equal the recomputation", "identical after rounding to 5 decimals", f"{len(a26) - len(bad26)} of {len(a26)} equal",
    [APP_JSON, LOCAL / "predictions.parquet"], "round(recomputed, 5) == app value", None, "MATCH" if not bad26 and len(a26) == 24 else "MISMATCH", "; ".join(bad26))
ac = pd.DataFrame(APP["cases"])
cf = ["baseline_forecast", "direct_forecast", "realised", "signed_change_abs_error"]
bad_c = [i for i in range(len(ac)) if not all(app_equal(CASES.loc[i, f], ac.loc[i, f]) for f in cf) or ac.loc[i, "player"] != CASES.loc[i, "player"]]
adv = pd.DataFrame(APP["decision"]["summary"]).sort_values(["group", "policy"]).reset_index(drop=True)
dvs_s = DVS.sort_values(["group", "policy"]).reset_index(drop=True)
bad_d = [i for i in range(len(adv)) if not all(app_equal(dvs_s.loc[i, f], adv.loc[i, f]) for f in ("mean_diff_realised_value", "t_low", "t_high"))]
add("APP-cases-decision", "App cases (20) and decision summary (6) equal the CSVs (themselves verified above)", "identical after rounding to 5 decimals",
    f"cases {len(ac) - len(bad_c)} of {len(ac)} equal; decision summary {len(adv) - len(bad_d)} of {len(adv)} equal",
    [APP_JSON, RES / "player_forecasts/direct_target_cases.csv", RES / "decision_value_summary.csv"], "round(csv, 5) == app value", None,
    "MATCH" if not bad_c and not bad_d else "MISMATCH")

# ----------------------------------------------------------------------------------------------------------- write
C = pd.DataFrame(ROWS, columns=["claim_id", "claim", "expected", "recomputed", "source_files", "method", "abs_diff", "status", "note"])
C.to_csv(OUT / "claims_check.csv", index=False)
pd.DataFrame(DETAIL).to_csv(OUT / "recomputed_q2_comparisons.csv", index=False)
pd.set_option("display.width", 250)
pd.set_option("display.max_colwidth", 120)
print(C.status.value_counts().to_string())
print(C[C.status != "MATCH"][["claim_id", "status", "expected", "recomputed"]].to_string(index=False))
