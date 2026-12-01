# Phase 0 — Inventory, verification, freeze, pipeline trace

Generated 2026-11-12 in the isolated worktree `.worktrees/sloan-2027` (branch `research/sloan-2027`, created from `1571d28`). The main checkout and its canonical `artifacts/`, `paper/`, `research/`, and data are read-only for this work; their SHA-256 hashes are frozen in `00_immutable_baseline_manifest.json` (873 files).

## 1. What exists

| Area | Contents | Status for this study |
|---|---|---|
| `src/psl/data/` (16 modules) | pulls (Savant, MLB Stats API, bWAR, Chadwick, MLB pbp), Statcast history, expanding Stuff+, panel assembly, history features, component targets | canonical code |
| `src/psl/admission/` | `engine.py` (gates + `decide_verdict`), `run.py` (`run_study`, family tests, greedy family representatives, post-admission rules, kitchen-sink comparison), `redundancy.py` | canonical code |
| `src/psl/models/baselines.py` | `make_ridge` (α=1), `make_elasticnet` (ElasticNetCV, random 5-fold inner CV), `expanding_folds`, `evaluate_features`, `bootstrap_delta` (iid rows, 400 draws) | canonical code |
| `src/psl/site/` + `scripts/05_build_site.py` | static-site generator (≈6.3k lines) writing `research/*.html` (12 pages, 179 passports, figures) | canonical generator; deployment link audited separately (`audits/companion_site_audit.md`) |
| `scripts/` | 16 numbered pipeline scripts + `make_research_bundle.py` | canonical |
| `tests/` | 10 test modules, 67 tests | **67 passed** (worktree venv, 2026-11-12) |
| `data/processed/` | 21 files: 6 study samples, 6 labeled frames, 6 seasons panels, 3 JSON notes | canonical inputs to modeling |
| `data/external/` | **11** files (6 parquet + 5 meta). `REPRODUCING.md` says 13 — a documentation error, corrected on this branch | non-public inputs (see provenance) |
| `data/raw/` (bundle subset) | 26 season-level files; pitch-level Statcast / pbp (~730 MB) only in the main checkout | regenerable |
| `artifacts/` | canonical admission tables (208 rows), kitchen-sink JSONs, model comparisons, ablations, audit/, passports/, historical/ | **canonical baseline** (copied into worktree; originals hashed) |
| `paper/` | `manuscript.tex/.pdf` (23 pp.; LaTeX preprint), figures, tables, supplementary | historical preprint — not the Sloan submission format |
| Notebooks | none found | — |
| Deployment files | no `vercel.json`, `package.json`, `next.config.*` in the repository | see site audit |

**Canonical vs historical vs stale**
- Canonical: `artifacts/admission_table.*` (5 component studies + secondary pitcher WAR = 6 targets, 208 rows), `kitchen_sink_comparison_{hitter|pitching_fip|baserunning_rv|defense_rv|overall_war|pitcher_war}.json`, `docs/paper_packet.md` (numbers authority per `paper/README.md`).
- Historical/archival: `artifacts/historical/admission_pitching_y_k_bb_pct.*` + `docs/archive/kbb_target_study.md` (earlier next-season **K-BB% target** study, explicitly non-canonical). The hitting admission table is a *preserved* output of an earlier code revision (`run_all` → `tag_and_preserve_hitting`); a fresh `run_study('hitting_woba')` reproduces every number exactly (below).
- Stale: `STATUS.md` (dated 2026-08-19) describes the pre-FIP state: pitcher baseline 2-year K-BB%, Stuff+ "Insufficient Evidence" at 19% coverage, pitcher kitchen-sink 11 vs 57 with CI including zero. The canonical FIP study instead has a 2-year FIP baseline, Stuff+ Projection (coverage 100% of the 2,682-row sample via expanding Stuff+), and a 15-vs-63 comparison favoring the selective model. STATUS.md is not used as evidence.
- Out of scope: a separate, non-canonical next-season K%-target branch exists only as untracked files in the main checkout (unrelated take-home work). It is not present on this branch and is excluded from all Sloan work.

## 2. Data flow (as implemented)

```
public sources                           author-derived inputs (non-public)
 Savant custom/extra/arsenal ─┐           park_factors (Prospect_Lab, same-season team runs/PA)
 MLB Stats API season+splits ─┤           players_canonical (Prospect_Lab)
 bWAR daily files (BRef) ─────┤           [fallback only] frozen arsenal + pitch-type scores (Stuff_Quality)
 Chadwick register ───────────┤
 Statcast pitch-level ── scripts/10 ──► scripts/11 expanding Stuff+ (fit on seasons ≤ t, score t)
 MLB game feeds / Statcast plays ── scripts/12,16 ─► baserunning/defense reconstructions
          │
          ▼  scripts/01 pull → data/raw
 src/psl/data/assemble.py (+assemble_components.py)
   player-season join on MLBAM id × season; FIP = (13HR+3(BB+HBP)−2K)/IP + same-season constant
   (fallback when Savant FIP missing); history features: lag1, IP/PA-weighted 2-y/3-y, yoy, league-z
          │
          ▼  add_next_season_targets (season t features ↔ season t+1 outcomes)
 *_labeled.parquet ──► eligibility filters (USE t+1 PLAYING TIME: PA≥150 both years; SP/RP IP floors
                       both years, 2020 = 25/10) ──► *_sample.parquet  (study populations)
          │
          ▼  src/psl/admission (per study)
 strong history baseline (ridge α=1, weights = year-t PA/IP/inn)
   for each candidate: complete-case incremental OOS on outer years 2019–2025 (7 expanding folds:
   train seasons ≤ T−2, features T−1, outcome T) + iid row bootstrap; coverage; reliability (text only);
   coefficient sign changes; subgroup OOS; VIF/corr (redundancy rule effectively inactive for
   predictive features) → decide_verdict
   → greedy family representatives (demote family members without extra OOS lift)
   → [pitching] identity annotations (K-BB% = K% − BB%)
          │
          ▼
 admission_*.parquet ─► combine_tables (assert_audited_admission_table hard-codes headline verdicts)
          │                └► admission_table (208 rows, 163 features)
          ├─► _model_comparison: selective (= baseline + Projection reps; HITTING USES A HARD-CODED
          │     7-FEATURE LIST) vs kitchen-sink (baseline + all numeric skill features, train-median
          │     imputation) on the SAME 2019–2025 folds used for admission
          └─► passports, figures, site (research/*.html), paper figures/tables
```

## 3. Verification performed (all executed 2026-11-12)

| Check | Result | Evidence |
|---|---|---|
| Bundle data integrity vs `BUNDLE_MANIFEST.json` | 632/632 SHA-256 match | copied manifest `BUNDLE_MANIFEST_at_freeze.json` |
| Test suite (`PYTHONPATH=src pytest tests -q`) | 67 passed in 9.1 s | `00_environment.txt` |
| Re-run all 6 studies with existing code, outputs redirected | 208 rows; **0 verdict differences; max abs gate-metric difference 0.0** in every study; all abstract/paper numbers reproduce (xwOBA −0.000931 7/7; Stuff+ −0.007299 5/7; sprint r 0.916, +0.000028 wOBA, −0.059867 BR 7/7; six selective/kitchen RMSE pairs; 402/208/163) | `00_reproduction_diff.csv`, `results/p0_repro/` (177 s total) |
| Rows behind the published selective vs kitchen-sink RMSE | FIP: selective scored on 1,699 rows vs kitchen-sink 1,866 (8.9% fewer); other targets ≤0.1% | `audits/kitchen_sink_population_check.csv` |
| 2026 labels in workspace | none: no `y_*` value on any 2025 feature-season row; only external `park_factors` (200 rows) and fallback `pitch_type_scores` (3,558 rows) contain partial-2026 rows, neither joined to any panel row | `audits/label_2026_audit.csv` |
| Source provenance | 19 raw/external inputs with origin, retrieval time, rows, hash | `00_source_data_provenance.csv` |

Reproduction caveat: verdicts are reproduced *by the same code on the same data*; this establishes computational reproducibility only, not validity of the comparison design (see `00_validation_risks.md`).
