"""Publication tables (CSV) with units and provenance; every value is read from a results artifact."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

W = Path(__file__).resolve().parents[2]
R, T = W / "sloan2027/results", W / "sloan2027/tables"
sys.path.insert(0, str(W / "src")); sys.path.insert(0, str(W / "sloan2027/experiments"))
from psl.components import studies  # noqa: E402
from e5_e6_gates import decide_cfg, D  # noqa: E402

ORDER = ["hitting_woba", "pitching_fip", "baserunning_rv", "defense_rv", "overall_war", "pitcher_war"]
LABEL = {"hitting_woba": "wOBA", "pitching_fip": "FIP", "baserunning_rv": "Baserunning rate", "defense_rv": "Fielding rate",
         "overall_war": "Hitter bWAR/600 PA", "pitcher_war": "Pitcher bWAR/200 IP"}
UNIT = {"hitting_woba": "wOBA points", "pitching_fip": "runs per 9 IP", "baserunning_rv": "BRef baserunning runs per 100 times on base",
        "defense_rv": "BRef fielding+catcher runs per 1,000 innings", "overall_war": "wins per 600 PA", "pitcher_war": "wins per 200 IP"}
def ci(p, lo, hi, nd=2): return f"{p:+.{nd}f} [{lo:+.{nd}f}, {hi:+.{nd}f}]"
def pct_triplet(r): base = r.delta_rmse / (r.pct_of_b / 100); return r.pct_of_b, 100 * r.ci_low / base, 100 * r.ci_high / base

# T1 targets and populations
rows = []
for sid in ORDER:
    s = studies()[sid]; smp = pd.read_parquet(s.sample_path)
    rows.append({"Target": LABEL[sid], "Definition (season t+1)": s.target_label, "Unit": UNIT[sid], "Player-seasons (t→t+1)": len(smp),
                 "Feature seasons": f"{int(smp.season.min())}–{int(smp.season.max())}", "History baseline": ", ".join(s.baseline),
                 "Candidates evaluated": len(s.features), "Loss weight": s.weight_col})
pd.DataFrame(rows).to_csv(T / "table1_targets_populations.csv", index=False)

# T2 nested selection-policy results + 2026
nest = pd.read_csv(R / "nested/comparisons_default.csv"); summ = pd.read_csv(R / "nested/summary_models_default.csv")
h26 = pd.read_csv(R / "holdout2026/comparisons_2026.csv"); h26 = h26[h26.cohort.str.startswith("retro")]
s26 = pd.read_csv(R / "holdout2026/scores_2026.csv"); s26 = s26[s26.cohort.str.startswith("retro")]
rows = []
for sid in ORDER:
    g = nest[nest.study_id == sid].set_index("comparison"); gs = summ[summ.study_id == sid].set_index("model_id"); h = h26[h26.study_id == sid].set_index("comparison")
    a, k, e = g.loc["ADM vs B0 (selection policy lift)"], g.loc["KS vs ADM (kitchen minus selective)"], g.loc["EN-KS vs ADM (tuned elastic net on kitchen)"]
    rows.append({"Target": LABEL[sid], "Outer rows 2021–25": int(a.n_rows), "Baseline RMSE": round(gs.loc["B0|ridge", "pooled_wrmse"], 4),
                 "Selected RMSE": round(gs.loc["ADM|ridge", "pooled_wrmse"], 4), "Mean features added": round(gs.loc["ADM|ridge", "mean_n_features"] - gs.loc["B0|ridge", "mean_n_features"], 1),
                 "Selected vs baseline, % [95% CI]": ci(*pct_triplet(a)), "Years better (of 5)": int(a.years_a_better),
                 "Kitchen-sink ridge vs selected, %": ci(*pct_triplet(k)), "Kitchen-sink elastic net vs selected, %": ci(*pct_triplet(e)),
                 "Kitchen-sink features": int(gs.loc["KS|ridge", "mean_n_features"]),
                 "2026 n": int(h.loc["ADM vs B0", "n_rows"]), "2026 selected vs baseline, %": ci(*pct_triplet(h.loc["ADM vs B0"])),
                 "2026 kitchen-sink ridge vs selected, %": ci(*pct_triplet(h.loc["KS vs ADM (kitchen minus selective)"])),
                 "2026 elastic net vs selected, %": ci(*pct_triplet(h.loc["EN-KS vs ADM"]))})
pd.DataFrame(rows).to_csv(T / "table2_nested_and_2026_model_comparison.csv", index=False)

# T3 flagship contrasts across evidence sources
mult = pd.read_csv(R / "multiplicity/canonical_208_tests_cluster_bh.csv"); rob = pd.read_csv(R / "robustness/robustness_comparisons.csv").query("variant == 'primary'")
FL = [("H1", "xwOBA (2-yr) → wOBA", "hitting_woba", "xwoba_w2"), ("H2", "Exit velocity → wOBA", "hitting_woba", "ev"), ("H3", "Exit velocity → hitter WAR", "overall_war", "ev"),
      ("H4", "Stuff+ → FIP", "pitching_fip", "stuff_plus"), ("H5", "Sprint speed → baserunning", "baserunning_rv", "sprint_speed"),
      ("H6", "Strikeout rate → FIP", "pitching_fip", "k_pct"), ("H7", "Sprint speed → wOBA (expected null)", "hitting_woba", "sprint_speed")]
rows = []
for hid, lab, sid, f in FL:
    m = mult[(mult.study_id == sid) & (mult.feature == f)].iloc[0]; r = rob[(rob.study_id == sid) & (rob.comparison == f"B0+{f} vs B0")].iloc[0]
    h = h26[(h26.study_id == sid) & (h26.comparison == f"flagship B0+{f} vs B0")].iloc[0]
    base = m.cluster_delta_rmse / (m.pct_of_base / 100)
    rows.append({"Hypothesis": hid, "Contrast": lab, "Published ΔRMSE (mean of 7 folds)": f"{m.mean_fold_delta_canonical:+.5f}",
                 "2019–25 pooled, % [cluster CI]": ci(m.pct_of_base, 100 * m.cluster_ci_low / base, 100 * m.cluster_ci_high / base),
                 "Holm-adjusted p (H1–H6)": "" if pd.isna(m.holm_adjusted_p) else f"{m.holm_adjusted_p:.3f}", "BH q (all 208)": f"{m.q_bh_all:.3f}",
                 "Nested 2021–25, %": ci(*pct_triplet(r)), "2026 holdout, %": ci(*pct_triplet(h)), "2026 n": int(h.n_rows)})
pd.DataFrame(rows).to_csv(T / "table3_flagship_contrasts.csv", index=False)

# T4 2026 cohort attrition
pd.read_csv(R / "holdout2026/cohort_attrition_2026.csv").assign(Target=lambda d: d.study_id.map(LABEL)).to_csv(T / "table4_2026_cohort_attrition.csv", index=False)

# T5 gate ablations / thresholds
gv = pd.read_csv(R / "gates/gate_variant_summary.csv")
rows = []
for v, g in gv.groupby("variant"):
    changed = g[g.jaccard_vs_default < 0.999]
    sig = g[((g.d_vs_default_hi < 0) | (g.d_vs_default_lo > 0)) & (g.d_vs_default.abs() >= 1e-4)]  # ignore negligible |Δ| < 0.0001
    rows.append({"Variant": v.replace("ADM[", "").replace("]", ""), "Targets whose selection changed": ", ".join(changed.study_id.map(LABEL)) or "none",
                 "Targets with RMSE different from default (CI excludes 0)": ", ".join(f"{LABEL[s]} ({d:+.4f})" for s, d in zip(sig.study_id, sig.d_vs_default)) or "none",
                 "Mean Jaccard vs default": round(g.jaccard_vs_default.mean(), 2)})
pd.DataFrame(rows).sort_values("Variant").to_csv(T / "table5_gate_ablation_threshold_sensitivity.csv", index=False)

# T6 player cohorts + unit translation
pd.read_csv(R / "players/cohort_effects.csv").to_csv(T / "table6_player_cohorts.csv", index=False)
pd.read_csv(R / "players/unit_translation.csv").to_csv(T / "table6b_unit_translation.csv", index=False)

# T7 reason codes for all 208 canonical rows (splits "Diagnostic")
from psl.admission.run import parse_admission_frame  # noqa: E402
can = parse_admission_frame(pd.read_parquet(W / "artifacts/admission_table.parquet"))
def reason(r):
    v = r["verdict"]
    if v == "Context": return "Context (role/environment)"
    if v in ("Projection", "Augmented Projection"): return v
    pre = decide_cfg(dict(r), D)
    if v == "Diagnostic" and (bool(r.get("family_redundant")) or pre in ("Projection", "Augmented Projection")):
        return "Diagnostic — predictive alone, redundant with a kept family member"
    if v == "Diagnostic": return "Diagnostic — no material incremental lift"
    return f"{v} — no material incremental lift"
can["reason_code"] = [reason(r) for r in can.to_dict(orient="records")]
can[["study_id", "feature", "verdict", "reason_code", "oos_rmse_delta", "folds_improved", "family_redundant"]].to_csv(T / "table7_reason_codes_208.csv", index=False)
cnt = can.groupby(["reason_code"]).size().rename("rows").reset_index(); cnt.to_csv(T / "table7b_reason_code_counts.csv", index=False)
print(cnt.to_string(index=False))
print(can[can.feature.isin(["k_pct", "k_bb_pct", "k_bb_pct_w2", "k_bb_pct_w3", "bb_pct"])][["study_id", "feature", "verdict", "reason_code", "oos_rmse_delta"]].to_string(index=False))
