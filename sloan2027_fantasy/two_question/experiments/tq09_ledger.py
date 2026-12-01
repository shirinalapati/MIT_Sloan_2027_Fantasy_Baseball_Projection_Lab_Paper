"""TQ step 9: the machine-readable claim-to-evidence ledger for the two-question manuscript and the app.

Inputs:  audits/claims_to_evidence_paper.csv (written by paper/build_two_question.py: every number printed through a logged getter)
         app/public/data/direct_targets.json (written by tq10_export_app.py)
Output:  audits/claims_to_evidence.csv  — one row per printed number (paper) and per exported app dataset, with result id, source file,
         query, estimator, years, population, unit, estimate, interval definition, multiplicity scope, evidence tier and validation status.
         Question 2 numbers are re-derived from their source files here; Question 1 numbers come from the verified original getters.
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

import tq_lib as Q

Q1_TIER = {
    "sloan2027/tables/table2_nested_and_2026_model_comparison.csv": "2: nested historical (original targets); 2026 columns tier 3",
    "sloan2027/tables/table3_flagship_contrasts.csv": "1-3: original folds, nested and 2026 columns as labelled",
}


def main():
    P = pd.read_csv(Q.AUD / "claims_to_evidence_paper.csv")
    cmp_ = pd.read_csv(Q.RESULTS / "nested_target_model_comparisons.csv")
    units = pd.read_csv(Q.RESULTS / "units_interpretation.csv")
    r26 = pd.read_csv(Q.RESULTS / "retrospective_2026.csv")
    status = []
    for _, r in P.iterrows():
        rid = str(r.get("result_id", "")) if pd.notna(r.get("result_id", np.nan)) else ""
        est = r.get("estimate", np.nan)
        st = "Q1 value from the verified original getters (content_data.py); source artifact logged"
        if rid.startswith("Q2:") and rid.count(":") == 3 and pd.notna(est):
            _, t, c, v = rid.split(":")
            if v == "p_adj":  # adjusted p-value printed through tq_content.pholm (main variant)
                row = cmp_[(cmp_.target == t) & (cmp_.comparison == c) & (cmp_.variant == "main")]
                st = "re-derived: match" if len(row) == 1 and abs(float(row.p_adj.iloc[0]) - float(est)) < 1e-9 else "re-derived: MISMATCH"
            else:
                row = cmp_[(cmp_.target == t) & (cmp_.comparison == c) & (cmp_.variant == v)]
                st = "re-derived: match" if len(row) == 1 and abs(float(row.delta_pct.iloc[0]) - float(est)) < 1e-9 else "re-derived: MISMATCH"
        elif rid.startswith("Q2units:") and pd.notna(est):
            _, t, c, f = rid.split(":")
            row = units[(units.target == t) & (units.comparison == c)]
            st = "re-derived: match" if len(row) == 1 and abs(float(row[f].iloc[0]) - float(est)) < 1e-9 else "re-derived: MISMATCH"
        elif rid.startswith("Q2-2026:") and pd.notna(est):
            _, t, c = rid.split(":")
            row = r26[(r26.target == t) & (r26.comparison == c)]
            st = "re-derived: match" if len(row) == 1 and abs(float(row.delta_pct.iloc[0]) - float(est)) < 1e-9 else "re-derived: MISMATCH"
        elif rid:
            st = "computed from the logged source file at build time"
        status.append(st)
    P["validation_status"] = status
    src_ = P["source_artifact"].astype(str)
    P["question"] = np.where(src_.str.contains("two_question"), "Q2 (direct fantasy targets)",
                             np.where(src_.str.contains("final_review/independent_check"), "Q2 (independent post hoc check)",
                                      np.where(src_.str.contains("fantasy/"), "earlier exploratory linkage", "Q1 (original six targets)")))
    if "tier" not in P.columns:
        P["tier"] = np.nan
    fallback = pd.Series(np.where(P["question"] == "earlier exploratory linkage", "6: exploratory (earlier linkage)",
                                  "1-3: original study (see source artifact)"), index=P.index)
    P["tier"] = P["tier"].fillna(P["source_artifact"].map(Q1_TIER)).fillna(fallback)
    P.insert(1, "deliverable", "manuscript (blind DOCX)")
    # app datasets: every number displayed in the new tab comes from these exported records
    J = json.loads((Q.REPO / "app/public/data/direct_targets.json").read_text())
    shas = {s["key"]: s for s in J["meta"]["source_files"]}
    rows = []
    for key, n in (("comparisons", len(J["comparisons"])), ("retrospective_2026", len(J["retrospective_2026"])), ("per_season", len(J["per_season"])),
                   ("per_year_rmse", len(J["per_year_rmse"])), ("units", len(J["units"])), ("admitted", len(J["admitted"])), ("evaluations", len(J["evaluations"])),
                   ("eligibility", len(J["eligibility"])), ("cases", len(J["cases"])), ("cohorts", len(J["cohorts"])), ("attrition", len(J["attrition"])),
                   ("decision_summary", len(J["decision"]["summary"])), ("decision_per_season", len(J["decision"]["per_season"])), ("posthoc", len(J["posthoc"]))):
        src = shas.get(key) or shas.get(key.replace("decision_", "decision_"))
        rows.append({"deliverable": "web app (app/public/data/direct_targets.json)", "section": f"dataset: {key}", "value_as_printed": f"{n} records",
                     "source_artifact": src["path"] if src else "", "result_id": f"app:{key}", "query": "all rows exported by tq10_export_app.py",
                     "tier": "4-7 as labelled per record", "validation_status": f"exported programmatically; source sha256 {src['sha256'][:12]}…" if src else "exported programmatically",
                     "question": "Q2 (direct fantasy targets)"})
    # figures: every plotted point is written to a data CSV next to the figure
    fig_src = {"fig_q_direct_forest": "results/nested_target_model_comparisons.csv + results/retrospective_2026.csv",
               "fig_q_per_season": "results/uncertainty.csv + results/retrospective_2026.csv",
               "fig_q_cases": "results/player_forecasts/direct_target_cases.csv", "fig_q_decision": "results/decision_value.csv",
               "fig_q_headline": "results/nested_target_model_comparisons.csv + results/retrospective_2026.csv",
               "fig_q_typical_cases": "results/player_forecasts/direct_target_cases.csv + results/nested_target_model_comparisons.csv"}
    fig_maker = {"fig_q_headline": "paper/make_final_figures.py", "fig_q_typical_cases": "paper/make_final_figures.py"}
    for f in sorted((Q.TQ / "figures" / "data").glob("*.csv")):
        n = len(pd.read_csv(f))
        rows.append({"deliverable": "manuscript figure", "section": f"figure data: {f.stem}", "value_as_printed": f"{n} plotted rows",
                     "source_artifact": str(f.relative_to(Q.REPO)), "result_id": f"fig:{f.stem}", "query": f"derived from {fig_src.get(f.stem, 'see tq08_figures.py')}",
                     "tier": "as in source rows", "validation_status": f"written by {fig_maker.get(f.stem, 'tq08_figures.py')} from the source files at plot time",
                     "question": "Q2 (direct fantasy targets)"})
    for f in sorted((Q.REPO / "sloan2027_fantasy" / "figures" / "data").glob("*.csv")):
        rows.append({"deliverable": "manuscript figure (Question 1 / earlier linkage)", "section": f"figure data: {f.stem}", "value_as_printed": f"{len(pd.read_csv(f))} plotted rows",
                     "source_artifact": str(f.relative_to(Q.REPO)), "result_id": f"fig:{f.stem}", "query": "written by sloan2027_fantasy/figures/make_figures.py",
                     "tier": "1-3 or 6 as labelled", "validation_status": "unchanged since 6299e9f (checksums in 00_inventories)", "question": "Q1 / earlier linkage"})
    # cross-check: app comparisons equal the source CSV
    jc = pd.DataFrame(J["comparisons"]).set_index(["target", "comparison", "variant"])
    cc = cmp_.set_index(["target", "comparison", "variant"])
    diff = float((jc.delta_pct - cc.loc[jc.index, "delta_pct"]).abs().max())
    rows.append({"deliverable": "web app", "section": "cross-check", "value_as_printed": f"max |delta_pct(app) - delta_pct(csv)| = {diff:.2e}",
                 "source_artifact": "two_question/results/nested_target_model_comparisons.csv", "result_id": "app:crosscheck:comparisons",
                 "validation_status": "match" if diff < 1e-4 else "MISMATCH", "question": "Q2 (direct fantasy targets)", "tier": ""})
    L = pd.concat([P, pd.DataFrame(rows)], ignore_index=True)
    cols = ["claim_id", "deliverable", "question", "section", "value_as_printed", "result_id", "source_artifact", "query", "estimator", "years", "population",
            "unit", "estimate", "ci_definition", "multiplicity", "tier", "validation_status"]
    for c in cols:
        if c not in L.columns:
            L[c] = np.nan
    L["claim_id"] = range(1, len(L) + 1)
    L[cols].to_csv(Q.AUD / "claims_to_evidence.csv", index=False)
    print(L.validation_status.value_counts().to_string())
    print("question:", L.question.value_counts().to_dict())
    assert not L.validation_status.astype(str).str.contains("MISMATCH").any(), "ledger mismatch"


if __name__ == "__main__":
    main()
