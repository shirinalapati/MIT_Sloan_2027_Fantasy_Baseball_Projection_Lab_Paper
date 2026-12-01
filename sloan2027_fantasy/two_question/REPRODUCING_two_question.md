# Reproducing the two-question (direct fantasy-target) extension

Prerequisites are the same as `../../REPRODUCING.md` (a Projection-Signal-Lab checkout as `PSL_ROOT` with rebuilt data panels; Python 3.13 with `requirements.txt`). The fantasy-bridge step `fb02_upstream.py` must have been run first (it writes the upstream forecasts that the bridge uses).

```bash
export PSL_ROOT=/path/to/Projection-Signal-Lab      # research/sloan-2027 @ 04fddeb was used
cd sloan2027_fantasy/experiments && python fb01_outcomes.py && python fb02_upstream.py
cd ../two_question/experiments
python tq01_build.py        # cohorts, outcomes with genuine zeros, Marcel-style baselines, eligibility   (~5 s)
python tq02_admission.py    # nested admission, 4 targets x 6 windows, original engine                   (~3 min, 8 cores)
python tq03_models.py       # A/A2/B/B_all/C/D + broad competitors + sensitivities, identical rows        (~8 min)
python tq04_inference.py    # bootstrap, Holm/BH, season-level, units, attrition, 2026 descriptive        (~10 s)
python tq04b_posthoc.py     # amendments 1-2 (post hoc, labelled)                                          (~2 min)
python tq05_decision.py     # illustrative selection-ranking exercise                                      (~5 s)
python tq06_cases.py        # declared player cases                                                        (~5 s)
python tq07_audits.py       # leakage/cutoff checks, baseline-member audit, fresh-process reproduction    (~2 min)
python tq08_figures.py      # figures for the paper (PNG/PDF/SVG + data CSVs)
python tq10_export_app.py   # app/public/data/direct_targets.json from the audited result tables
cd ../paper && python make_final_figures.py && python build_two_question.py && cd ../experiments   # main Figures 5-6; FINAL_SUBMISSION_BLIND.docx (+ named, git-ignored); claims_to_evidence_paper.csv
python tq09_ledger.py       # claims_to_evidence.csv for every number in the paper and app (re-derives Q2 values)
```
All steps are deterministic (seed 42). Player-level outputs go to git-ignored `local/two_question/`.
