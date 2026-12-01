"""TQ step 10: export the audited direct fantasy-target results to the web app (app/public/data/direct_targets.json).

Reads only committed aggregate result files (never hand-edited numbers) and records the SHA-256 of each source file.
Player-level content is limited to the 20 declared player cases (public season totals + model forecasts).
"""
from __future__ import annotations

import json
import math
import subprocess
from datetime import datetime, timezone

import numpy as np
import pandas as pd

import tq_lib as Q

OUT = Q.REPO / "app" / "public" / "data" / "direct_targets.json"
SRC = {
    "comparisons": Q.RESULTS / "nested_target_model_comparisons.csv",
    "retrospective_2026": Q.RESULTS / "retrospective_2026.csv",
    "per_season": Q.RESULTS / "uncertainty.csv",
    "per_year_rmse": Q.RESULTS / "per_year.csv",
    "units": Q.RESULTS / "units_interpretation.csv",
    "admitted": Q.RESULTS / "direct_selected_sets.csv",
    "evaluations": Q.RESULTS / "direct_feature_evaluations.csv",
    "eligibility": Q.DATA_OUT / "metric_target_eligibility.csv",
    "registry": Q.DATA_OUT / "target_registry_new.csv",
    "cohorts": Q.DATA_OUT / "cohort_manifest.csv",
    "attrition": Q.RESULTS / "attrition.csv",
    "cases": Q.RESULTS / "player_forecasts" / "direct_target_cases.csv",
    "decision_per_season": Q.RESULTS / "decision_value.csv",
    "decision_summary": Q.RESULTS / "decision_value_summary.csv",
    "posthoc": Q.RESULTS / "posthoc_history_derivative.csv",
    "negative_findings": Q.RESULTS / "negative_findings.md",
    "protocol": Q.TQ / "protocol" / "direct_fantasy_targets_v1.md",
}
MODEL_NAMES = {"A": "Category-history baseline", "A2": "Simple two-year baseline", "B": "Bridge (baseline + original-target forecast)",
               "B_all": "Full bridge (all same-group forecasts)", "C": "Direct admission", "D": "Hybrid (bridge + direct)",
               "KS_ridge": "All candidates, ridge (alpha = 1)", "KS_ridge_tuned": "All candidates, tuned ridge", "KS_enet": "All candidates, tuned elastic net",
               "KS_lgbm": "All candidates, tuned LightGBM"}
TARGET_TEXT = {
    "hr": {"why": "Tests whether contact quality (exit velocity, barrels, xwOBA) adds to HR history and projected playing time; pairs with the wOBA bridge.",
           "misses": "Injuries, lineup or park changes, swing changes; playing time is forecast only from past plate appearances.",
           "bridge_label": "wOBA forecast"},
    "sb": {"why": "Tests sprint speed and attempt behaviour beyond SB history and on-base opportunities; pairs with the baserunning bridge, which measures run value, not steal volume.",
           "misses": "Manager green light, lineup slot, and the 2023-2024 rule environment (one announced-rule indicator only).",
           "bridge_label": "baserunning run-value forecast"},
    "era": {"why": "Tests whether FIP-type skill and pitch traits transfer to actual run prevention; pairs with the FIP bridge.",
            "misses": "Defense, sequencing, park and luck on balls in play.", "bridge_label": "FIP forecast"},
    "whip": {"why": "Tests walk and hit suppression, which FIP partly ignores; pairs with the FIP bridge.",
             "misses": "Hits on balls in play (BABIP) and defense.", "bridge_label": "FIP forecast"},
}


def clean(v):
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (np.floating, float)):
        return None if (math.isnan(v) or math.isinf(v)) else round(float(v), 5)
    if isinstance(v, (np.bool_,)):
        return bool(v)
    return v


def records(df: pd.DataFrame, cols: list[str] | None = None) -> list[dict]:
    d = df[cols] if cols else df
    return [{k: clean(v) for k, v in r.items()} for r in d.to_dict(orient="records")]


def main():
    cmp_ = pd.read_csv(SRC["comparisons"])
    cmp_["p_adj"] = cmp_["p_adj"].where(cmp_["family"].isin(["primary", "secondary"]))
    r26 = pd.read_csv(SRC["retrospective_2026"])
    unc = pd.read_csv(SRC["per_season"])
    py = pd.read_csv(SRC["per_year_rmse"])
    py = py[py.model_id.isin(["A", "A2", "B", "C", "D", "KS_enet", "KS_lgbm", "KS_ridge_tuned"])]
    units = pd.read_csv(SRC["units"])
    sets = pd.read_csv(SRC["admitted"]).fillna({"selected": ""})
    ev = pd.read_csv(SRC["evaluations"])
    elig = pd.read_csv(SRC["eligibility"])
    reg = pd.read_csv(SRC["registry"])
    coh = pd.read_csv(SRC["cohorts"])
    att = pd.read_csv(SRC["attrition"])
    cases = pd.read_csv(SRC["cases"])
    dps = pd.read_csv(SRC["decision_per_season"])
    dsum = pd.read_csv(SRC["decision_summary"])
    post = pd.read_csv(SRC["posthoc"])

    per_season = records(unc.assign(exploratory=False)[["target", "comparison", "season", "n", "delta", "delta_pct", "exploratory"]])
    for r in r26[r26.comparison.isin(["C vs A", "B vs A", "C vs B"])].itertuples():
        per_season.append({"target": r.target, "comparison": r.comparison, "season": 2026, "n": int(r.n_rows), "delta": clean(r.delta_rmse),
                           "delta_pct": clean(r.delta_pct), "exploratory": True})
    targets = []
    for r in reg.itertuples():
        targets.append({"id": r.target, "label": r.label, "unit": r.unit, "group": r.player_group, "definition": r.definition, "cohort": r.cohort,
                        "missing_policy": r.missing_policy, "weights": r.weights, "baseline_features": r.baseline_BF.split(","),
                        "simple_baseline_features": r.baseline_A2.split(","), "primary_bridge": r.primary_bridge, "bridge_label": TARGET_TEXT[r.target]["bridge_label"],
                        "n_candidates_evaluated": int(r.n_candidates_evaluated), "why_chosen": TARGET_TEXT[r.target]["why"], "what_it_misses": TARGET_TEXT[r.target]["misses"]})
    admitted = [{"target": r.target, "window_T": int(r.window_T), "n_train": int(r.n_train), "n_candidates": int(r.n_candidates),
                 "selected": [x for x in r.selected.split(",") if x],
                 "tier": "retrospective 2026 window (full history through 2025)" if r.window_T == 2026 else "nested historical"} for r in sets.itertuples()]
    ev_cols = ["target", "window_T", "feature", "family", "verdict", "rationale", "delta_pct_of_baseline", "baseline_rmse", "oos_rmse_delta", "folds_improved", "n_folds", "coverage",
               "reliability_pearson", "coef_sign_changes", "max_corr_partner", "history_derivative", "selected"]
    hd_all = set(zip(elig.target[elig.history_derivative], elig.metric[elig.history_derivative]))
    ev["history_derivative"] = [((t, f) in hd_all) or (t == "hr" and str(f).startswith(("ops_vs", "platoon_ops"))) for t, f in zip(ev.target, ev.feature)]
    ev["rationale"] = ev["rationale"].where(ev["window_T"] == 2026)  # full text only for the full-history window (keeps the file small)
    git = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=Q.REPO, capture_output=True, text=True).stdout.strip()
    out = {
        "meta": {
            "built_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "repo_head_at_export": git,
            "protocol": {"file": str(SRC["protocol"].relative_to(Q.REPO)), "registered_commit": "91233dd",
                         "amendments": ["1 (post hoc): process-only HR model separating history-derivative metrics",
                                        "2 (post hoc): HR/SB forecasts clipped at zero (sensitivity)"]},
            "primary_years": "2021-2025 (nested, retrospective)", "exploratory_years": "2026 (retrospective; season already played and partly inspected)",
            "multiplicity": "Holm over 12 primary comparisons (C vs A, B vs A, C vs B for each target); Benjamini-Hochberg within target for secondary comparisons; none for sensitivity, descriptive, post hoc or 2026 rows",
            "interval": "95% paired player-cluster bootstrap (2,000 draws, seed 42); delta % of the second model's RMSE; negative favours the first-named model",
            "model_names": MODEL_NAMES,
            "source_files": [{"key": k, "path": str(p.relative_to(Q.REPO)), "sha256": Q.sha256(p)} for k, p in SRC.items()],
            "tiers": ["1 original historical evidence", "2 nested historical (original targets)", "3 retrospective 2026 (original targets)",
                      "4 new retrospective direct fantasy-target evaluation (2021-2025)", "5 retrospective 2026 direct-target check (exploratory)",
                      "6 exploratory / post hoc", "7 illustrative or hypothetical"],
            "n_new_evaluations": int((elig.status == "evaluated").sum()),
        },
        "targets": targets,
        "cohorts": records(coh),
        "attrition": records(att),
        "comparisons": records(cmp_[["target", "comparison", "model_a", "model_b", "model_a_name", "model_b_name", "family", "variant", "unit", "years",
                                     "rmse_a", "rmse_b", "delta_rmse", "delta_pct", "ci_low_pct", "ci_high_pct", "mae_a", "mae_b", "delta_mae",
                                     "p_two_sided", "p_adj", "adjustment", "verdict", "seasons_improved", "n_seasons", "season_t_low_pct",
                                     "season_t_high_pct", "loso_min_pct", "loso_max_pct", "n_rows", "n_players", "weights", "tier"]].fillna({"verdict": ""})),
        "retrospective_2026": [dict(**{k: clean(v) for k, v in r.items() if k in ("target", "comparison", "unit", "outcome_season", "rmse_a", "rmse_b", "delta_rmse",
                                                                              "delta_pct", "ci_low_pct", "ci_high_pct", "delta_mae", "n_rows", "n_players", "ci_type", "tier")},
                                    p_value=None) for r in r26.to_dict(orient="records")],
        "per_season": per_season,
        "per_year_rmse": records(py),
        "units": records(units),
        "admitted": admitted,
        "evaluations": records(ev[ev_cols]),
        "eligibility": records(elig[["target", "metric", "family", "role", "status", "reason", "history_derivative", "pool_coverage", "description"]]),
        "cases": records(cases),
        "decision": {"per_season": records(dps), "summary": records(dsum),
                     "note": "Illustrative selection-ranking exercise: no ADP, roster positions or replacement level; top 150 hitters (HR+SB z-scores) and top 100 pitchers (volume-weighted ERA+WHIP value, same projected innings for every policy)."},
        "posthoc": records(post),
        "negative_findings_md": SRC["negative_findings"].read_text(),
    }
    # integrity checks before writing
    assert len(out["targets"]) == 4 and {t["id"] for t in out["targets"]} == set(Q.TARGETS)
    prim = [c for c in out["comparisons"] if c["family"] == "primary" and c["variant"] == "main"]
    assert len(prim) == 12 and all(c["p_adj"] is not None for c in prim)
    assert all(r["p_value"] is None for r in out["retrospective_2026"])
    assert all(c["ci_low_pct"] <= c["delta_pct"] + 1e-9 or c["family"] == "sensitivity" for c in prim)
    assert not pd.Series([(e["target"], e["window_T"], e["feature"]) for e in out["evaluations"]]).duplicated().any()
    OUT.write_text(json.dumps(out, separators=(",", ":"), ensure_ascii=False))
    print(OUT, round(OUT.stat().st_size / 1024), "KB;", {k: len(v) if isinstance(v, list) else "" for k, v in out.items()})


if __name__ == "__main__":
    main()
