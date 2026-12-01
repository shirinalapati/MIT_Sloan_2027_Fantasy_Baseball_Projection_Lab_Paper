"""P0: reproduction diff — legacy (abstract/paper) vs canonical artifacts vs fresh re-run."""
from __future__ import annotations
import json
from pathlib import Path
import numpy as np, pandas as pd

W = Path(__file__).resolve().parents[2]
CAN, REP = W / "artifacts", W / "sloan2027" / "results" / "p0_repro" / "artifacts"
STEMS = {"hitting_woba": "admission_hitting_y_woba", "pitching_fip": "admission_pitching_y_fip", "baserunning_rv": "admission_baserunning_y_br_rv_rate",
         "defense_rv": "admission_defense_y_def_rv_rate", "overall_war": "admission_overall_y_war_rate", "pitcher_war": "admission_pitcher_overall_y_war_rate"}
KIT = {"hitting_woba": "hitting_woba", "pitching_fip": "pitching_fip", "baserunning_rv": "baserunning_rv", "defense_rv": "defense_rv", "overall_war": "overall_war", "pitcher_war": "pitcher_war"}
rows = []
def add(item, legacy_src, legacy, can, rep, tol=None, note=""):
    def f(x):
        try: return float(x)
        except (TypeError, ValueError): return np.nan
    lv, cv, rv = f(legacy), f(can), f(rep)
    if tol is None:
        status = "match" if str(can) == str(rep) and (legacy is None or str(legacy) == str(can)) else "DIFF"
    else:
        ok_cr = abs(cv - rv) <= tol if not (np.isnan(cv) or np.isnan(rv)) else False
        ok_lc = True if legacy is None else (abs(lv - cv) <= tol if not (np.isnan(lv) or np.isnan(cv)) else False)
        status = "match" if ok_cr and ok_lc else ("legacy_vs_canonical_DIFF" if ok_cr else "canonical_vs_rerun_DIFF")
    rows.append({"item": item, "legacy_source": legacy_src, "legacy_value": legacy, "canonical_artifact": can, "reproduced": rep, "tolerance": tol, "status": status, "note": note})

can_tabs, rep_tabs = {}, {}
for sid, stem in STEMS.items():
    c = pd.read_parquet(CAN / f"{stem}.parquet").drop_duplicates("feature").set_index("feature")
    r = pd.read_parquet(REP / f"{stem}.parquet").drop_duplicates("feature").set_index("feature")
    can_tabs[sid], rep_tabs[sid] = c, r
    same_feats = c.index.sort_values().equals(r.index.sort_values())
    vd = int((c["verdict"] != r["verdict"].reindex(c.index)).sum())
    num = [x for x in ["oos_rmse_delta", "oos_rmse_ci_low", "oos_rmse_ci_high", "folds_improved", "n_folds", "coverage", "baseline_rmse", "reliability_pearson", "vif"] if x in c.columns]
    md = max(float(np.nanmax(np.abs(pd.to_numeric(c[x], errors="coerce") - pd.to_numeric(r[x].reindex(c.index), errors="coerce")))) if c[x].notna().any() else 0.0 for x in num)
    add(f"{sid}: feature set", "", None, len(c), len(r), None, "same feature names" if same_feats else "feature names differ")
    add(f"{sid}: verdict mismatches", "", None, 0, vd, 0, "count of features whose verdict differs canonical vs re-run")
    add(f"{sid}: max |numeric diff| (gate metrics)", "", None, 0.0, md, 1e-12, ",".join(num))
    meta_diff = sorted(set(c.columns) ^ set(r.columns))
    if meta_diff:
        add(f"{sid}: column set", "", None, "", ";".join(meta_diff), None, "metadata-only columns differ")

def g(sid, feat, col):
    return can_tabs[sid].loc[feat, col], rep_tabs[sid].loc[feat, col]
A = "accepted abstract (Oct 2026)"; P = "paper/manuscript.tex + prompt §B"
c, r = g("hitting_woba", "xwoba_w2", "oos_rmse_delta"); add("xwOBA(2y)->wOBA dRMSE", A, -0.00093, c, r, 1e-5)
c, r = g("hitting_woba", "xwoba_w2", "folds_improved"); add("xwOBA(2y)->wOBA folds improved (share of 7)", A, 1.0, c, r, 1e-9)
c, r = g("pitching_fip", "stuff_plus", "oos_rmse_delta"); add("Stuff+->FIP dRMSE", A, -0.00730, c, r, 1e-5)
c, r = g("pitching_fip", "stuff_plus", "folds_improved"); n = can_tabs["pitching_fip"].loc["stuff_plus", "n_folds"]
add("Stuff+->FIP folds improved (share)", A + ": 5 of 7", 5 / 7, c, r, 1e-9, f"n_folds={n}")
c, r = g("hitting_woba", "sprint_speed", "reliability_pearson"); add("sprint speed year-to-year r", A + " (r~0.92)", 0.92, c, r, 0.005)
c, r = g("hitting_woba", "sprint_speed", "oos_rmse_delta"); add("sprint speed->wOBA dRMSE", A + " (~+0.00003)", 0.00003, c, r, 5e-6)
c, r = g("baserunning_rv", "sprint_speed", "oos_rmse_delta"); add("sprint speed->BR rate dRMSE", A, -0.0599, c, r, 5e-5)
c, r = g("baserunning_rv", "sprint_speed", "folds_improved"); add("sprint speed->BR folds improved", A + " (7/7)", 1.0, c, r, 1e-9)
for sid, feat in [("hitting_woba", "ev"), ("overall_war", "ev")]:
    c, r = g(sid, feat, "verdict"); add(f"EV verdict for {sid}", A + " ('improved')", "Projection", c, r, None)
legacy_kit = {"hitting_woba": (0.03427, 0.03524), "pitching_fip": (0.90763, 0.94441), "baserunning_rv": (1.32104, 1.32293),
              "defense_rv": (7.21248, 7.21182), "overall_war": (2.07007, 2.05883), "pitcher_war": (5.17718, 5.17374)}
for sid, (ls, lk) in legacy_kit.items():
    cj = json.loads((CAN / f"kitchen_sink_comparison_{'hitter' if sid == 'hitting_woba' else KIT[sid]}.json").read_text()); rj = json.loads((REP / f"kitchen_sink_comparison_{KIT[sid]}.json").read_text())
    add(f"{sid}: selective RMSE", P, ls, cj["admitted_rmse"], rj["admitted_rmse"], 5e-6)
    add(f"{sid}: kitchen-sink RMSE", P, lk, cj["kitchen_rmse"], rj["kitchen_rmse"], 5e-6)
    add(f"{sid}: bootstrap kitchen-minus-selective", "", None, cj["bootstrap"].get("rmse_delta_kitchen_minus_admitted"), rj["bootstrap"].get("rmse_delta_kitchen_minus_admitted"), 1e-12,
        f"CI [{cj['bootstrap'].get('rmse_ci_low'):.5f},{cj['bootstrap'].get('rmse_ci_high'):.5f}] n_boot_rows={cj['bootstrap'].get('n')}")
    add(f"{sid}: selective feature count", "", None, cj["admitted_audit_n"], rj["admitted_audit_n"], 0)
reg = pd.read_csv(CAN / "feature_registry.csv"); tab = pd.read_parquet(CAN / "admission_table.parquet")
add("registry fields", A, 402, len(reg), len(reg), 0, "registry not re-generated (needs raw scan); counted from artifact")
add("feature-target evaluations", A, 208, len(tab), sum(len(t) for t in rep_tabs.values()), 0)
add("unique features", A, 163, tab["feature"].nunique(), pd.concat([t.reset_index()["feature"] for t in rep_tabs.values()]).nunique(), 0)
out = pd.DataFrame(rows); out.to_csv(W / "sloan2027" / "00_reproduction_diff.csv", index=False)
print(out[["item", "legacy_value", "canonical_artifact", "reproduced", "status"]].to_string(max_colwidth=46))
