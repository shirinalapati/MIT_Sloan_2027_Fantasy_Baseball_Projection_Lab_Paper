# Reproducing the fantasy extension, figures, manuscript and app data

This repository extends the study in [Projection-Signal-Lab](https://github.com/shirinalapati/Projection-Signal-Lab). That repository is left unchanged. The research code here reads its data panels and November 2026 reanalysis outputs from a local checkout. Nothing here writes to that checkout.

## 1. Prerequisites
1. **A Projection-Signal-Lab checkout** with:
   - `data/` and `artifacts/` rebuilt from the original sources. Follow that repository's `REPRODUCING.md`. MLB Advanced Media and Sports Reference terms restrict redistribution, so these files are not shipped. Sports Reference also asks for written permission before automated access.
   - The reanalysis outputs under `sloan2027/results/`. These are produced by `sloan2027/reproducibility/run_all.sh` on the reanalysis branch.
   Set `PSL_ROOT` to that checkout.
2. **Python 3.13** with `pip install -r requirements.txt`. The checkout's `src/` is added to `sys.path` automatically.
3. **External datasets:** the MLB Stats API, Baseball Savant and Baseball-Reference sources are not redistributed; the README's **Data Sources and Reproduction** section gives retrieval instructions, as the conference organizers requested.
4. **For the manuscript:** the organizers' SSAC Word template. Set `SSAC_TEMPLATE=/path/to/template.docx`; the template is not redistributed here.
4. **For the app:** Node 24 and npm 11 (see `app/README.md`).

## 2. Run order (all scripts are deterministic; seed 42)
```bash
export PSL_ROOT=/path/to/Projection-Signal-Lab
cd sloan2027_fantasy/experiments
python fb01_outcomes.py        # pools, fantasy outcomes, coverage and cohort tables                 (~5 s)
python fb02_upstream.py        # out-of-time target forecasts; asserts equality with E1/frozen 2026  (~5 s)
python fb03_bridge.py          # fantasy-bridge models, bootstraps, multiplicity                    (~3 min)
python fb04_decision.py        # illustrative draft backtest                                         (~20 s)
python fbg_era_admission.py    # new-target (ERA) nested admission                                   (~3 min)
python fb05_summaries.py       # summary, negative findings, claims ledger, player-level manifest
python export_app_data.py      # app/public/data/*.json with SHA-256 of every source artifact
cd .. && python figures/make_figures.py          # Figures 1-7 (+ data CSVs)
cd paper && python make_fantasy_refs.py && python build_content.py   # DOCX (blind + named) + claims_to_evidence.csv
cd ../.. && python -m pytest sloan2027_fantasy/tests -q   # 8 tests; data-dependent tests skip without PSL_ROOT
```

## 3. Verifying a rebuild
- **Player-level outputs.** These stay in git-ignored `local/`. Their row counts and SHA-256 hashes are in `sloan2027_fantasy/fantasy/player_level_manifest.json`.
- **Reused reanalysis artifacts.** Hashes are in `sloan2027_fantasy/provenance/reused_artifacts_sha256.csv`.
- **Upstream forecasts.** `fb02_upstream.py` fails unless the upstream test-row forecasts reproduce the E1 and frozen-2026 predictions to 1e-9. The observed maximum difference is 1.8e-15.
- **Timing of the analysis plan.** The protocol (`fantasy/experiment_protocol.md`) and its amendment were pushed as commits `8819791` and `b482448`, before the corresponding models were fit.

## 4. Proof rendering
Microsoft Word was not available. Proofs were made with LibreOffice 26.8.2 using the Caladea font (metric-compatible with Cambria), loaded from a private profile:
`soffice -env:UserInstallation=file:///tmp/lo-profile --headless --convert-to pdf <docx>`, with the Caladea TTFs in `<profile>/user/fonts/`.

## 5. Two-question extension (direct fantasy targets)
After steps 1–2 above (in particular `fb02_upstream.py`), run the direct-target pipeline described in
[`sloan2027_fantasy/two_question/REPRODUCING_two_question.md`](sloan2027_fantasy/two_question/REPRODUCING_two_question.md)
(`tq01_build.py` … `tq10_export_app.py`), then build the manuscript as in section 6.

## 6. Final submission manuscript, audits and app (2026-11-30)
These steps read the committed result files. None of them refits a model.

```bash
export PSL_ROOT=/path/to/Projection-Signal-Lab-research-worktree   # the sloan-2027 worktree of the original study
export SSAC_TEMPLATE=/path/to/SSAC_Paper_Template_official.docx

# 1. Main-text Figures 5-6 (data written to two_question/figures/data/)
python sloan2027_fantasy/two_question/paper/make_final_figures.py

# 2. Blind and named DOCX, plus the printed-number ledger (audits/claims_to_evidence_paper.csv)
#    Needs python-docx 1.2; the author's builds used Python 3.13 with python-docx 1.2.0.
PYTHONDONTWRITEBYTECODE=1 python sloan2027_fantasy/two_question/paper/build_two_question.py
#    -> FINAL_SUBMISSION_BLIND.docx (13 figures, 20 tables, 7 equations, 93 references) and FINAL_SUBMISSION_named.docx (git-ignored)

# 3. Claims ledger: merges the printed numbers, re-derives Question 2 values, fails on any mismatch
(cd sloan2027_fantasy/two_question/experiments && python tq09_ledger.py)

# 4. Independent numeric check (separate code; reads the git-ignored local/ player-level files; needs pyarrow and scipy)
python -B final_review/independent_check/independent_check.py   # writes final_review/independent_check/claims_check.csv

# 5. Python tests
python -m pytest sloan2027_fantasy/tests -q                      # 16 tests

# 6. Proof PDF from the exact DOCX (LibreOffice with Caladea in a private profile; see section 4)
soffice -env:UserInstallation=file:///path/to/lo-profile --headless --convert-to pdf \
  sloan2027_fantasy/two_question/paper/FINAL_SUBMISSION_BLIND.docx
```

**App data.** `app/public/data/direct_targets.json` comes from `tq10_export_app.py`. The new `app/public/data/q1_pooled.json` (the 208 pooled Question 1 estimates with their own player-cluster intervals) comes from:

```bash
cd app && PSL_ROOT=/path/to/research-worktree npm run export-q1-pooled   # reads sloan2027/results/multiplicity/canonical_208_tests_cluster_bh.csv
npm ci && npm run validate-data && npm run typecheck && npm test && npm run build && npx playwright test
```

The end-to-end suite builds the production bundle and serves it on port 4180 (`E2E_PORT` overrides this). It also rewrites the screenshots in `final_review/ui/`.

## 7. Repository-only reproduction (no private data needed)
Everything here runs from a fresh clone of this repository, with no `local/` folder and no Projection-Signal-Lab checkout. It needs:
- Python 3.13 with `pip install -r requirements.txt`;
- internet access to `statsapi.mlb.com`.

These steps were checked in a fresh clone: steps 1–2 on 2026-11-30, and steps 3–4 again on 2026-12-01 after the final manuscript edits. The expected outputs below are from those runs. See `DATA.md` for what is and is not in the repository.

**Step 1: rebuild the Question 2 outcomes from the official MLB Stats API** (about 12 seconds; downloads cached in the git-ignored `local/reproduce/`).
```bash
python reproduce/q2_outcomes.py
```
Expected:
```
rebuilt 9,516 outcome rows -> local/reproduce/q2_outcomes.csv
sha256 rebuilt  6125ff15452d09097a5c60c9c0482eb26c696b0b78fed856bee57202c8ab11d8
sha256 expected 6125ff15452d09097a5c60c9c0482eb26c696b0b78fed856bee57202c8ab11d8
MATCH: the downloaded data reproduce the exact outcome table used in the paper.
```
A mismatch would mean that MLB has since issued official stat corrections. Step 2 then shows how much each result moves.

**Step 2: recompute every published Question 2 result from the published forecasts** (about 2 seconds).
```bash
python reproduce/verify_q2.py
```
Expected: 104 comparison rows (primary, secondary, descriptive, sensitivity) and 24 rows for 2026 recomputed. Every checked column (RMSEs, ΔRMSE %, 95% bootstrap bounds, raw and Holm/BH-adjusted p, rows, players, seasons improved) reports `MATCH` with a maximum absolute difference ≤ 3.4e-14, and the script ends with `ALL MATCH` (exit code 0).

**Step 3: rebuild the manuscript from repository files.**
- **Needs:** the organizers' SSAC Word template, which is not redistributed, and `python-docx` 1.2.
- **Inputs:** the Question 1 tables and aggregates come from the vendored `q1_reanalysis/`.
```bash
PSL_ROOT=$(pwd)/q1_reanalysis SSAC_TEMPLATE=/path/to/SSAC_Paper_Template_official.docx \
  PYTHONDONTWRITEBYTECODE=1 python sloan2027_fantasy/two_question/paper/build_two_question.py
git diff --stat -- sloan2027_fantasy/two_question/audits/claims_to_evidence_paper.csv   # expected: no change
(cd sloan2027_fantasy/two_question/experiments && PSL_ROOT=$(pwd)/../../../q1_reanalysis python tq09_ledger.py)
```
Expected:
- The build prints `FINAL_SUBMISSION_BLIND.docx figures 13 tables 20 equations 7 references 95 claims 828`.
- The ledger of printed numbers, `claims_to_evidence_paper.csv`, is byte-identical to the committed file.
- The text of every paragraph and table row (693 items: 444 paragraphs and 249 table rows) matches the committed DOCX. Only the DOCX bytes differ, because of zip timestamps.
- The ledger reports `re-derived: match 148` and no mismatches.

**Step 4: tests.**
```bash
PSL_ROOT=$(pwd)/q1_reanalysis python -m pytest sloan2027_fantasy/tests -q
```
Expected: `10 passed, 6 skipped`. The six skipped tests need the restricted player-season panels or local linkage outputs.

**What cannot be reproduced from the repository alone:**
- **Fitting the models again** (Question 1 nested selection, the 208 canonical evaluations, the Question 2 models) needs the player-season panels. Those are built from MLB Advanced Media and Baseball-Reference data that cannot be redistributed. Rebuild them with `q1_reanalysis/REPRODUCING_original_study.md` (level C), then run sections 1–6 above. The two Baseball-Reference WAR CSV files must be downloaded by hand; automated download needs Sports Reference's written permission.
- **Regenerating the Question 1 tables** (`q1_reanalysis/sloan2027/tables/make_tables.py`) needs the panels too: its gate module loads `data/processed/hitter_sample_pa150.parquet`. The tables themselves are included, and every Question 1 number in the paper traces to them through the claims ledger.
- **The run-environment index** values are published (`data/derived_inputs/`), but the code that derived them belongs to the author's separate project and is not in any repository.

**Author-side export (for the record).** `python reproduce/export_public_data.py` regenerates `data/` and `q1_reanalysis/` from the author's local files. It is deterministic (byte-identical re-run) and needs `local/` and the original study's repository. `python reproduce/make_data_dictionary.py` regenerates `data/DATA_DICTIONARY.csv`.
