"""Experiment ledger: every attempted run, with inputs, cutoffs, outputs, status, and a one-line result.
Row counts and hashes are computed from the files on disk; nothing planned is marked executed."""
from __future__ import annotations

import hashlib
from pathlib import Path

import pandas as pd

W = Path(__file__).resolve().parents[2]
S = W / "sloan2027"
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()[:16]
INPUTS = f"bundle_manifest={sha(S / 'BUNDLE_MANIFEST_at_freeze.json')}; protocol={sha(S / 'protocol.md')}"


def rows(p):
    p = S / p
    if not p.exists():
        return ""
    if p.suffix == ".parquet":
        return len(pd.read_parquet(p))
    if p.suffix == ".csv":
        return len(pd.read_csv(p))
    return ""


E = [
    ("P0-ENV", "Environment + tests", "00_environment.txt", "pytest tests (67)", "-", "-", "-", "-", "00_environment.txt", "executed", "67 passed"),
    ("P0-REPRO", "Original code reproduces canonical artifacts", "experiments/p0_reproduce.py", "6 canonical studies", "2019-2025 (canonical folds)", "ridge a=1 + canonical gates", "42", "redirected ARTIFACTS", "results/p0_repro/", "executed", "0 verdict diffs; max metric diff 0.0; 177 s"),
    ("P0-DIFF", "Legacy vs canonical vs rerun", "experiments/p0_diff.py", "-", "-", "-", "-", "tolerances per item", "00_reproduction_diff.csv", "executed", "55/55 checks match"),
    ("P0-POP", "Rows behind published selective vs kitchen-sink RMSE", "experiments/p0_kitchen_population_check.py", "6 studies", "2019-2025", "-", "-", "-", "audits/kitchen_sink_population_check.csv", "executed", "FIP selective 1,699 vs kitchen 1,866 rows"),
    ("P0-2026AUDIT", "No 2026 labels pre-exist", "experiments/p0_inventory.py", "data/, artifacts/", "-", "-", "-", "-", "audits/label_2026_audit.csv", "executed", "no y_* on 2025 rows; partial-2026 rows only in unused external files"),
    ("E1-EQUIV", "Nested harness == canonical when configured canonically", "experiments/e1_run_admission.py equiv", "6 studies", "train<=2024; inner 2019-2025", "canonical rules", "42", "-", "audits/harness_canonical_equivalence.csv", "executed", "0 verdict diffs; 0.0 metric diff"),
    ("E1-NEST", "Admission re-run inside each training window", "experiments/e1_run_admission.py primary", "6 studies", "T=2021..2026; train<=T-2; inner 2018..T-1", "canonical rules", "42", "MIN_FOLDS=3", "results/nested/admission/", "executed", "36 windows; selections stable (Fig 5)"),
    ("E1-PRED", "Outer predictions, identical rows, 19 model variants", "experiments/e1_predict.py default", "6 studies", "outer 2021-2025", "B0/ADM/FIX/KS/UNI/FAM/CORR x ridge; B0/ADM/KS x ridge_tuned/enet/lgbm/rf", "42", "GRIDS in lib_nested.py", "results/nested/predictions_default.parquet", "executed", "see comparisons_default.csv"),
    ("E1-EVAL", "Paired player-cluster bootstrap comparisons", "experiments/e1_evaluate.py default", "-", "outer 2021-2025", "-", "42", "B=2000", "results/nested/comparisons_default.csv", "executed", "ADM beats B0 for 5/6 targets; KS ridge worse for wOBA/FIP; EN-KS ties"),
    ("E1-S2017", "Sensitivity: inner folds from 2017 (outer 2020-2025)", "e1_run_admission.py inner2017; e1_predict.py inner2017; e1_evaluate.py inner2017", "6 studies", "T=2020..2025", "same", "42", "-", "results/nested/comparisons_inner2017.csv", "executed", "see comparisons_inner2017.csv"),
    ("E2-LAB25", "Label pipeline validation on 2025 (full + minimal raw)", "experiments/e2_labels.py 2025; e2_validate_labels.py", "2024 sample rows", "-", "canonical builders", "-", "-", "audits/e2_label_validation_2025.csv", "executed", "2,081/2,081 exact"),
    ("E2-FROZEN", "Frozen 2026 predictions before any 2026 download", "experiments/e2_frozen_predictions.py", "2025 feature rows (year-t eligible)", "train seasons 2015-2024", "B0/FIX/ADM/KS ridge, KS enet, ADM lgbm, flagship", "42", "sha256 af61b2b8...", "results/holdout2026/frozen_predictions_2026.parquet", "executed", "committed f8023bf before fetch"),
    ("E2-FETCH", "Fetch 2026 season tables (labels only)", "experiments/e2_fetch_2026.py", "-", "-", "-", "-", "-", "results/holdout2026/fetch_log_2026.json", "executed", "2026-11-12 06:49 UTC; ~20 requests"),
    ("E2-SCORE", "Score frozen predictions on 2026", "experiments/e2_score_2026.py", "retrospective + prospective cohorts", "outcome 2026", "frozen", "42", "B=2000", "results/holdout2026/comparisons_2026.csv", "executed", "ADM>B0 direction 4/6 (sig 1/6); KS/EN better than ADM for FIP"),
    ("E3-AUDIT", "Leakage/provenance checks on real panels", "experiments/e3_audit.py", "6 panels", "-", "-", "-", "-", "audits/leakage_audit_checks.csv", "executed", "all checks pass"),
    ("E3-TESTS", "Synthetic regression tests (future cannot change past)", "tests/test_temporal_leakage.py", "-", "-", "-", "-", "-", "pytest output", "executed", "4 passed"),
    ("E4-A", "Ridge-derived sets in other estimators", "within E1-PRED", "6 studies", "outer 2021-2025", "ridge_tuned/enet/lgbm/rf", "42", "inner-CV grids", "results/nested/comparisons_default.csv", "executed", "lift transfers; LGBM/RF never beat ridge"),
    ("E4-B", "Re-run admission inside each non-linear estimator", "(not implemented)", "-", "-", "-", "-", "-", "-", "NOT RUN", "skipped for time budget; no estimator-general selection claim made"),
    ("E5-COMP", "Low-complexity comparators", "within E1-PRED", "6 studies", "outer 2021-2025", "UNI, FAM, CORR, EN-KS", "42", "-", "results/nested/comparisons_default.csv", "executed", "FAM≈ADM; UNI/CORR worse for FIP"),
    ("E5-ABL", "One-at-a-time gate ablations", "experiments/e5_e6_gates.py variants", "6 studies", "outer 2021-2025", "decide_cfg (verified == canonical)", "42", "6 ablations", "results/gates/gate_variant_summary.csv", "executed", "only materiality + family step change selections"),
    ("E6-THR", "Threshold sensitivity incl. admission ridge alpha", "experiments/e5_e6_gates.py variants|alpha; e5_e6_evaluate.py", "6 studies", "outer 2021-2025", "grids in protocol §3", "42", "14 settings + alpha 0.1/10", "results/gates/gate_variant_summary.csv", "executed", "0.5% materiality best for FIP; >=1% admits nothing for DEF/WAR"),
    ("E7-MULT", "208 canonical tests: cluster bootstrap, BH, Holm", "experiments/e7_multiplicity.py", "208 rows", "2019-2025 (explored)", "canonical", "42", "B=2000", "results/multiplicity/canonical_208_tests_cluster_bh.csv", "executed", "23/27 Projection q<0.05; 6/6 flagships Holm<0.05"),
    ("E8-POP", "Eligibility/population variants + prospective cohort", "experiments/e8_e9_e11.py", "6 studies", "outer 2021-2025", "B0/FIX/ADM/KS + flagships", "42", "B=1000", "results/robustness/robustness_comparisons.csv", "executed", "lift robust; prospective gains smaller"),
    ("E8-STRATA", "Pre-declared strata", "experiments/e8_e10_strata_regime.py", "6 studies", "outer 2021-2025", "ADM, flagships vs B0", "42", "B=1000", "results/robustness/strata_comparisons.csv", "executed", "0/91 strata significantly harmful"),
    ("E9-TARGETS", "Alternative targets", "experiments/e8_e9_e11.py", "ERA, ISO, approx wRC+, BR/DEF totals, OAA rate, total WAR", "outer 2021-2025", "B0/FIX/ADM/KS", "42", "-", "results/robustness/robustness_comparisons.csv", "executed", "direction holds except OAA-rate target"),
    ("E10-PLACEBO", "Placebo features through canonical + nested gates", "experiments/e10_placebo.py", "25 placebos x 6 studies", "canonical + T=2021-2025", "canonical gates", "42", "-", "results/placebo/placebo_verdicts.csv", "executed", "0/900 admitted"),
    ("E10-REGIME", "Per-year flagship effects (descriptive)", "experiments/e8_e10_strata_regime.py", "7 contrasts", "2019-2025", "-", "-", "-", "results/robustness/regime_per_year.csv", "executed", "K% hurt only in 2020; Stuff+ slightly harmful 2020 and 2023"),
    ("E11-PLAYERS", "Player cohorts, cases, unit translation", "experiments/e11_e12_players.py", "7 contrasts", "outer 2021-2025", "B0 vs B0+f", "42", "B=1000", "results/players/", "executed", "Stuff+ helps top decile, hurts bottom decile"),
    ("E13-FIGS", "Publication figures", "figures/make_figures.py", "-", "-", "-", "-", "-", "figures/*.png|pdf|svg + figures/data/*.csv", "executed", "5 figures, rendered and inspected"),
    ("E14-SITE", "Companion site vs repository", "subagent audit", "research/*.html vs deployed", "-", "-", "-", "-", "audits/companion_site_audit.md", "executed", "deployed site == committed research/ (262 files)"),
    ("E14-PREVIEW", "Local Sloan preview of site", "(not built)", "-", "-", "-", "-", "-", "-", "NOT RUN", "not needed for the manuscript; public site left untouched"),
    ("HOLM-VERIFY", "Holm (1979) reference verification", "WebSearch + Wikipedia + doi.org/Crossref checks", "-", "-", "-", "-", "-", "paper/references.md", "executed", "6(2) 65-70, JSTOR 4615733 confirmed; listed DOI does not resolve (omitted)"),
    ("LAYOUT-PROOF", "Faithful layout render of both DOCX", "LibreOffice 26.8.2 (temporary install) + Caladea", "-", "-", "-", "-", "-", "paper/sloan_2027_manuscript_proof.pdf", "executed", "17 pages inspected; Table 1 kept on one page; LibreOffice removed afterward"),
    ("PUBLIC-BRANCH", "Publishable branch without player-level data", "git plumbing (commit-tree on main 1571d28)", "-", "-", "-", "-", "-", "branch public/sloan-2027", "executed", "8 player-level files + template + named copies excluded from tree and history"),
    ("PUSH-GUARD", "Local pre-push hook blocking research/sloan-2027", "(not installed)", "-", "-", "-", "-", "-", "-", "NOT RUN", "persistent hook not permitted on this machine; documented rule instead"),
    ("MS-BUILD", "Word manuscript (blind + named) from template", "paper/build_content.py", "-", "-", "-", "-", "-", "paper/sloan_2027_manuscript*.docx", "executed", "schema-valid; claims_to_evidence.csv"),
]
cols = ["experiment_id", "hypothesis_or_purpose", "script", "sample", "cutoff_and_test_years", "models_or_feature_sets", "seed", "parameters", "output_paths", "status", "result"]
L = pd.DataFrame(E, columns=cols)
L.insert(4, "input_hashes", INPUTS)
L["output_rows"] = [rows(p.split(" ")[0]) if p not in ("-",) and not p.endswith("/") else "" for p in L.output_paths]
L.to_csv(S / "results/experiment_ledger.csv", index=False)
print(L[["experiment_id", "status", "output_rows"]].to_string(index=False))
