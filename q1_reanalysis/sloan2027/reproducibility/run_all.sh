#!/usr/bin/env bash
# One-command reproduction of every Sloan-2027 experiment, table, figure, and the manuscript.
# Prerequisites: repository checkout with data/ and artifacts/ from the research bundle (see REPRODUCING.md),
# Python 3.13 venv with sloan2027/reproducibility/requirements-sloan-lock.txt installed as .venv.
# Approximate runtimes on an 11-core Apple M3 Pro are noted. Steps marked NETWORK need internet.
set -euo pipefail
cd "$(dirname "$0")/../.."
PY=.venv/bin/python
X=sloan2027/experiments
$PY -m pytest tests sloan2027/tests -q -p no:cacheprovider          # 67 + 4 tests  (~40 s)  [note: tests/test_public_figures rewrites research/figures ids]
git checkout -- research/ 2>/dev/null || true
$PY $X/p0_reproduce.py && $PY $X/p0_diff.py && $PY $X/p0_kitchen_population_check.py   # (~4 min)
$PY $X/p0_inventory.py
$PY $X/e1_run_admission.py equiv 6 && $PY $X/e1_run_admission.py primary 9 && $PY $X/e1_run_admission.py inner2017 9   # (~5 min)
$PY $X/e1_predict.py default && $PY $X/e1_evaluate.py default       # (~4 min)
$PY $X/e1_predict.py inner2017 && $PY $X/e1_evaluate.py inner2017   # (~4 min)
$PY $X/e2_labels.py 2025 data/raw && $PY $X/e2_validate_labels.py 2025
# The 2026 holdout: frozen predictions are committed (sha256 in results/holdout2026). Re-scoring needs the 2026 tables:
#   $PY $X/e2_fetch_2026.py                                      # NETWORK; respects source terms (see audits/data_rights_research.md)
#   $PY $X/e2_labels.py 2026 sloan2027/holdout2026/raw_2026 && $PY $X/e2_score_2026.py
$PY $X/e3_audit.py
$PY $X/e5_e6_gates.py verify && $PY $X/e5_e6_gates.py variants && $PY $X/e5_e6_gates.py alpha && $PY $X/e5_e6_evaluate.py   # (~6 min)
$PY $X/e7_multiplicity.py                                            # (~2 min)
$PY $X/e10_placebo.py && $PY $X/e8_e9_e11.py && $PY $X/e8_e10_strata_regime.py   # (~5 min)
$PY $X/e11_e12_players.py
$PY sloan2027/figures/make_figures.py && $PY sloan2027/tables/make_tables.py
$PY sloan2027/paper/build_content.py && $PY $X/make_ledger.py
echo "done"
