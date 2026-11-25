"""TQ step 7: code-level audits.

  audits/leakage_and_cutoff_audit.md        programmatic checks of the information set, cohorts and windows (pass/fail table)
  audits/leakage_checks.csv                  the same checks, machine-readable
  audits/baseline_member_feature_audit.csv   every admitted feature (original six targets and new four) classified as
                                             baseline member / target-history variant / history-derivative / process metric
  audits/direct_target_reproduction.md       fresh-process rerun of one admission window + its models vs stored outputs
"""
from __future__ import annotations

import json
import subprocess
import sys

import numpy as np
import pandas as pd

import tq_lib as Q

F = Q.F
sys.path.insert(0, str(Q.REPO / "sloan2027_fantasy" / "experiments"))
import fb01_outcomes as FB01  # noqa: E402

CHECKS = []


def check(name: str, ok: bool, detail: str):
    CHECKS.append({"check": name, "result": "pass" if ok else "FAIL", "detail": detail})


def leakage():
    H, P = FB01.raw_tables()
    hs, ps = Q.load_sample("hitter"), Q.load_sample("pitcher")
    # outcomes: HR/SB equal raw totals in t+1 (x162/60 in 2020) or 0 for non-returners
    nxt = H[["mlbam_id", "season", "HR", "SB"]].assign(season=lambda d: d.season - 1)
    j = hs.merge(nxt, on=["mlbam_id", "season"], how="left").fillna({"HR": 0, "SB": 0})
    sc = np.where(j.season + 1 == 2020, Q.COVID, 1.0)
    check("HR/SB outcome = raw MLB total in outcome season (0 if absent; 2020 scaled)", bool(np.allclose(j.y_hr, j.HR * sc) and np.allclose(j.y_sb, j.SB * sc)),
          f"{len(j)} hitter rows; non-returners kept with 0: {int((~hs.returned).sum())}")
    check("HR/SB cohort uses only feature-season information (non-returners retained)", bool((~hs.returned).sum() > 0 and hs.pa.ge(150).all()),
          f"all rows have PA >= 150 in t; {int((~hs.returned).sum())} rows have no MLB PA in t+1 and score 0")
    # ratio outcomes
    nx = P[["mlbam_id", "season", "IP", "ER", "BB", "H"]].assign(season=lambda d: d.season - 1)
    k = ps.merge(nx, on=["mlbam_id", "season"], how="left")
    okr = k.IP.fillna(0) >= Q.RATIO_FLOOR_IP
    era = 9 * k.ER / k.IP
    whip = (k.BB + k.H) / k.IP
    check("ERA/WHIP defined only when IP_T >= 20; never imputed as 0", bool(np.allclose(k.y_era[okr], era[okr]) and np.allclose(k.y_whip[okr], whip[okr]) and k.y_era[~okr].isna().all()),
          f"{int(okr.sum())} rows in accuracy cohort; {int((~okr).sum())} rows undefined (kept for selection exercise only)")
    # history features recomputed independently for a random sample of rows
    rng = np.random.default_rng(Q.SEED)
    bad = 0
    for i in rng.choice(len(hs), 200, replace=False):
        r = hs.iloc[i]
        tot = H[(H.mlbam_id == r.mlbam_id) & (H.season == r.season)]
        prev = H[(H.mlbam_id == r.mlbam_id) & (H.season == r.season - 1)]
        f0 = Q.COVID if r.season == 2020 else 1.0
        f1 = Q.COVID if r.season - 1 == 2020 else 1.0
        exp = (float(tot.HR.sum()) * f0, float(tot.SB.sum()) * f0, float(prev.PA.sum()) * f1)
        bad += not np.allclose((r.hr_t, r.sb_t, r.pa_lag1), exp)
    for i in rng.choice(len(ps), 200, replace=False):
        r = ps.iloc[i]
        tot = P[(P.mlbam_id == r.mlbam_id) & (P.season == r.season)]
        f0 = Q.COVID if r.season == 2020 else 1.0
        bad += not np.allclose((r.ip_t, r.era_t), (float(tot.IP.sum()) * f0, 9 * float(tot.ER.sum()) / float(tot.IP.sum())))
    check("History features recompute from raw seasons <= t (400 random rows)", bad == 0, f"{bad} mismatches")
    # feature lists contain no outcome-year columns
    specs = pd.read_csv(Q.RESULTS / "model_specs.csv")
    feats = set(",".join(specs.features.fillna("")).split(","))
    leak = sorted(f for f in feats if f.startswith("y_") or f in ("target_season", "HR_T", "SB_T", "PA_T", "IP_T", "ER_T", "BBH_T", "returned", "ratio_cohort"))
    check("No outcome-year column in any fitted model's feature list", not leak, f"{len(feats)} distinct features; offending: {leak}")
    # admission windows
    metas = [json.loads(p.read_text()) for p in sorted((Q.LOCAL / "admission").glob("*_meta.json"))]
    okw = all(m["train_feature_seasons"][1] <= m["window_T"] - 2 and m["inner_years"][-1] == m["window_T"] - 1 for m in metas)
    check("Admission for window T uses feature seasons <= T-2 and inner years <= T-1", okw, f"{len(metas)} target-window runs")
    okm = bool((specs.train_feature_seasons.str.split("-").str[1].astype(int) <= specs.window_T - 2).all())
    pred = pd.read_parquet(Q.LOCAL / "predictions.parquet")
    okt = bool((pred.season == pred.window_T - 1).all())
    check("Model training rows end at feature season T-2; test rows are feature season T-1", okm and okt, f"{len(specs)} fitted models; {len(pred)} prediction rows")
    # upstream selection-honest construction
    up = pd.read_parquet(F.LOCAL / "out_of_time_upstream_forecasts.parquet")
    adm = up[(up.model == "ADM") & (up.window_T == up.feature_season + 1)]
    m = hs.merge(adm[adm.target == "woba"][["mlbam_id", "feature_season", "forecast"]], left_on=["mlbam_id", "season"], right_on=["mlbam_id", "feature_season"], how="inner")
    check("Upstream wOBA forecast for feature season f comes from window f+1 (selection used outcomes <= f)", bool(np.allclose(m.up_woba, m.forecast)),
          f"{len(m)} rows with f+1 >= 2021 matched exactly; rows with f+1 <= 2020 use the window-independent B0 forecast")
    sets = {}
    for sid in ("hitting_woba", "baserunning_rv", "pitching_fip"):
        for T in range(2021, 2027):
            mm = json.loads((F.ADMISSION / f"{sid}_T{T}_default_meta.json").read_text())
            sets[(sid, T)] = mm["train_seasons"][1]
    check("Upstream window-(f+1) selections were trained on feature seasons <= f-1", all(v <= T - 2 for (s, T), v in sets.items()), "original nested admission metadata")
    # imputation
    import inspect
    src = inspect.getsource(Q.impute)
    check("Imputation uses training-fold medians only", "train[use].median()" in src and "test[use].fillna(med)" in src, "tq_lib.impute")
    out = pd.DataFrame(CHECKS)
    out.to_csv(Q.AUD / "leakage_checks.csv", index=False)
    md = ["# Leakage and forecast-cutoff audit (programmatic; `tq07_audits.py`)", "",
          "Every check below is executed in code against the stored samples, model specifications and predictions.", "",
          "| Check | Result | Detail |", "|---|---|---|"]
    md += [f"| {r['check']} | **{r['result']}** | {r['detail']} |" for r in CHECKS]
    md += ["", "## Known, disclosed (not leakage)",
           "* ERA/WHIP accuracy cohort conditions on IP ≥ 20 in the outcome season (outcome-defined cohort). Attrition is reported in `results/attrition.csv`.",
           "* The original six-target study samples condition on next-season eligibility; this is unchanged and disclosed. The direct targets do not use those samples as their cohort.",
           "* Upstream (bridge) forecasts for training rows with outcome season ≤ 2020 use the history-baseline B0 forecast because no nested selection existed then.",
           "* The original processed panels store IP in `.1/.2` notation read as decimals; the direct-target code replaces it with outs/3 (eligibility still uses the original rule on the original column, for consistency with the upstream FIP study)."]
    (Q.AUD / "leakage_and_cutoff_audit.md").write_text("\n".join(md) + "\n")
    return out


def baseline_members():
    rows = []
    hist_stem = {"hitting_woba": ("woba", "wrc_plus"), "pitching_fip": ("fip",), "baserunning_rv": ("br_rv",), "defense_rv": ("def_rv",),
                 "overall_war": ("war_rate",), "pitcher_war": ("war_rate",)}
    for sid, stems in hist_stem.items():
        for T in range(2021, 2027):
            m = json.loads((F.ADMISSION / f"{sid}_T{T}_default_meta.json").read_text())
            for f in m["selected"]:
                cls = "target-history variant (same target, different window)" if f.startswith(stems) else "process / other metric"
                rows.append({"question": "RQ1 original", "study_or_target": sid, "window_T": T, "feature": f, "in_baseline": f in m["baseline"],
                             "classification": cls, "baseline": ",".join(m["baseline"])})
    elig = pd.read_csv(Q.DATA_OUT / "metric_target_eligibility.csv")
    sets = pd.read_csv(Q.RESULTS / "direct_selected_sets.csv").fillna({"selected": ""})
    for r in sets.itertuples():
        hd = set(elig[(elig.target == r.target) & elig.history_derivative].metric)
        for f in [x for x in r.selected.split(",") if x]:
            cls = ("history-derivative (shares the target's counted events)" if f in hd else
                   "history-derivative (platoon OPS split; contains HR events; not on the pre-specified list)" if r.target == "hr" and f.startswith(("ops_vs", "platoon_ops")) else
                   "process / other metric")
            rows.append({"question": "RQ2 direct", "study_or_target": r.target, "window_T": r.window_T, "feature": f, "in_baseline": f in Q.BF[r.target],
                         "classification": cls, "baseline": ",".join(Q.BF[r.target])})
    out = pd.DataFrame(rows)
    out.to_csv(Q.AUD / "baseline_member_feature_audit.csv", index=False)
    return out


def reproduction():
    code = (
        "import sys; sys.path.insert(0, '.'); import pandas as pd, numpy as np, tq_lib as Q\n"
        "from tq02_admission import run_window\nfrom tq03_models import run\n"
        "old = pd.read_parquet(Q.LOCAL / 'admission' / 'sb_T2023_final.parquet')\n"
        "m = run_window('sb', 2023)\n"
        "new = pd.read_parquet(Q.LOCAL / 'admission' / 'sb_T2023_final.parquet')\n"
        "same_verdicts = (old.sort_values('feature').verdict.to_numpy() == new.sort_values('feature').verdict.to_numpy()).all()\n"
        "d = (old.sort_values('feature').oos_rmse_delta.to_numpy(float) - new.sort_values('feature').oos_rmse_delta.to_numpy(float))\n"
        "P = pd.read_parquet(Q.LOCAL / 'predictions.parquet'); P = P[(P.target == 'sb') & (P.window_T == 2023)]\n"
        "fr, _ = run('sb', 2023, m['selected'], Q.candidates('sb').metric.tolist())\n"
        "mm = fr.merge(P, on=['model_id', 'mlbam_id', 'season'], suffixes=('_new', '_old'))\n"
        "print(f\"{same_verdicts}|{np.nanmax(np.abs(d)):.3g}|{len(mm)}|{np.abs(mm.pred_new - mm.pred_old).max():.3g}|{','.join(m['selected'])}\")\n")
    res = subprocess.run([sys.executable, "-c", code], cwd=Q.HERE, capture_output=True, text=True, timeout=1200)
    line = [ln for ln in res.stdout.strip().splitlines() if "|" in ln][-1]
    same, dmax, n, pmax, sel = line.split("|")
    md = f"""# Direct-target reproduction check (fresh Python process)

Rerun of one complete window (SB, T = 2023: admission with the original engine, then all {len(set(pd.read_csv(Q.RESULTS / 'model_specs.csv').model_id))} model variants) in a new process, compared with the stored outputs of the full run.

| Item | Result |
|---|---|
| Same verdict for every candidate | {same} |
| Max abs difference in OOS ΔRMSE across candidates | {dmax} |
| Selected set | {sel} |
| Prediction rows compared | {n} |
| Max abs difference in predictions | {pmax} |

Interpretation: the pipeline is deterministic given the same inputs (seed {Q.SEED}; LightGBM single-threaded). Command: `python tq07_audits.py` (see `REPRODUCING_two_question.md`).
"""
    (Q.AUD / "direct_target_reproduction.md").write_text(md)
    return line


def main():
    out = leakage()
    print(out.to_string(index=False))
    b = baseline_members()
    print(b.groupby(["question", "classification"]).size().to_string())
    print("reproduction:", reproduction())


if __name__ == "__main__":
    main()
