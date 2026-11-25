# 00 — Baseline ledger: what is verified, what is missing, what threatens reproduction

Snapshot: fantasy repo `6299e9f`; research input `04fddeb`. Hashes in `00_inventories/canonical_checksums.csv`. The machine-readable ledger for every number printed in the new manuscript and app is `audits/claims_to_evidence.csv` (built in Phase 3 from result files, not typed by hand).

## A. Claims carried forward (verified against committed result files at `6299e9f`; recomputed where cheap)
| Claim | Source file | Status |
|---|---|---|
| 402-field registry, 163 unique metrics, 208 metric × target evaluations (not 163 × 6) | original study tables (`PSL_ROOT/sloan2027/results`, app `evaluations.json`, `metrics.json`) | carried; app validator counts 208 rows |
| Nested 2021–2025: admitted sets beat the two-year history baseline for 5 of 6 targets (FIP −7.5%, baserunning −5.8%, wOBA −2.6%, pitcher WAR −1.7%, fielding −1.0%); hitter WAR no gain | `fantasy/…` via app `model_comparisons.json`; original `sloan2027/results/nested` | carried |
| Selection does not reliably beat tuned elastic net; broad models win for WAR, and for FIP in 2026 | same | carried |
| Exploratory bridge: FIP forecast → ERA −1.17% [−1.77, −0.59], → WHIP −1.30% [−2.02, −0.57]; both reversed in 2023; season-level intervals include zero | `fantasy/paired_uncertainty.csv`, `fantasy/by_year.csv` | carried as exploratory |
| wOBA forecast → HR −1.02%, not multiplicity-robust; baserunning forecast → SB no detectable gain | same | carried |
| Illustrative draft backtest: no detectable pick improvement | `fantasy/decision_backtest.csv` | carried |
| Scoped ERA admission check: ERA-specific selection about −5%, FIP transfer about −5.6%, no detectable difference | `fantasy/generalization_era/comparisons.csv` | carried as preliminary; superseded for RQ2 by the registered direct-target study |
| Upstream test-row forecasts reproduce the original E1 and frozen-2026 predictions (max diff < 1e-9) | `audits/fb_upstream_consistency.csv` | **re-verified 2026-11-25** (rerun, byte-identical outputs) |

## B. Weaknesses carried in from earlier referee reviews (status at snapshot)
1. **Baseline-input masquerading.** Target-history variants (e.g., `woba_w3` for wOBA, `br_rv_rate_w3` for baserunning) can be admitted and then read as "new predictors". → Audited in `audits/baseline_member_feature_audit.csv`; in RQ2, aliases and baseline members are excluded and history-derivative metrics are flagged.
2. **Cohort conditioning on future participation** in the six original studies (t+1 eligibility). → Not repairable for RQ1 without changing the original study; disclosed. RQ2 uses year-t pools with zeros (HR/SB) and an explicit conditional cohort with attrition analysis (ERA/WHIP).
3. **Cross-fitting of intermediate forecasts.** The old bridge used the window-T selected set for every training row, so upstream selection had seen those rows' upstream outcomes. → RQ2 uses a selection-honest rule (protocol §9); the old construction is kept only as a labelled comparison.
4. **2026 inference.** Earlier tables placed historical p-values near 2026 rows. → 2026 rows get descriptive intervals only, no p-values (protocol §10.3); app to be checked.
5. **Data rights ambiguity** (MLBAM/Baseball Savant, MLB Stats API, Sports Reference). → `data/source_permissions_inventory.md`; organizer question drafted, unsent.
6. **Conditional information vs causal value.** Admission measures conditional predictive information given a baseline; it does not show that a metric causes performance or that a team should act on it. → Stated in Methods and Discussion.
7. **IP notation in original panels.** `ip` in the original processed panels is the `.1/.2` baseball notation read as a decimal (e.g., 194.2 for 194⅔ IP). Effect on original weights and the 80/30-IP eligibility thresholds is at most 0.2 IP per row and changes no eligibility decision found in spot checks; RQ2 uses outs/3 everywhere. → disclosed in the reproducibility appendix.
8. **Manuscript layout.** Eq. (5) omitted the WHIP component; Table 8 used very small type. → rebuild.

## C. Missing or not available
* xFIP, SIERA, max exit velocity: columns present, 100% missing → not evaluable.
* Archived, licensed pre-season projections (Steamer, ZiPS, ATC, THE BAT): not available → no external projection benchmark.
* Historical ADP, roster positions and replacement levels: not available → decision analysis is an illustrative selection-ranking exercise.
* Microsoft Word: not available on this machine → proofs are LibreOffice renders with a Cambria-metric font; the author must open the DOCX in Word before submitting.

## D. Threats to independent reproduction
* Raw panels cannot be redistributed (MLBAM and Sports Reference terms); reproduction requires rebuilding `PSL_ROOT/data` from source with the original repository's scripts. Sports Reference asks for permission before automated collection.
* Results depend on the exact data pull dates (Statcast revisions); hashes of every input panel are recorded in `data/cohort_manifest.csv`.
* LightGBM results can vary across library versions/thread counts; it is a secondary competitor only.
