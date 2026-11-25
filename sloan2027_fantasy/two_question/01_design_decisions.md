# 01 — Design decisions, priorities and risks (before fitting)

## Priority order (bounded by the 2026-12-01 deadline)
1. Registered protocol committed before any direct-target fit (done in this commit).
2. Data build: cohorts, outcomes with genuine zeros, Marcel-style baselines, eligibility matrix, selection-honest upstream forecasts, leakage assertions in code.
3. Nested admission for HR, SB, ERA, WHIP (windows 2021–2026), then models A/B/C/D/broad on identical rows, then inference.
4. Audits: leakage/cutoff, baseline-member features, reproduction rerun, claims ledger.
5. Decision exercise and player cases.
6. Manuscript rebuild (DOCX in the official template) and proof QA.
7. App extension (new Direct Fantasy Forecasts tab, two-question entrance, explorer groups, casebook cases), tests and responsive QA.
8. Referee-style review and final disposition.

If time is short: SB and ERA must complete fully; HR and WHIP next. A target that cannot be completed is reported as not evaluated.

## Key choices and why
| Decision | Choice | Why | Risk |
|---|---|---|---|
| Counting-target cohort | year-t pool (PA ≥ 150) with genuine zeros | fantasy drafts cannot condition on future playing time | zeros make RMSE dominated by playing-time misses; report MAE and the zero share |
| Ratio-target cohort | conditional on IP_T ≥ 20, with attrition analysis | ERA/WHIP undefined without innings; never assign 0 | selection on future participation; quantified, not removed |
| Baseline strength | Marcel-style 3-year history + opportunity + age + role, tuned ridge | prompt requires a non-strawman baseline | a stronger baseline makes metric gains harder to show — intended |
| Model-comparison rows | feature seasons 2017+ for all models | identical rows; upstream forecasts start in 2017 | fewer training rows; sensitivity with 2015+ for A and C |
| Bridge cross-fitting | selection-honest (window f+1 set; B0 before 2021) | no upstream selection uses the row's own outcome | earlier training rows carry B0 forecasts (weaker bridge signal) |
| Gates | unchanged original values | avoid tuning gates to new targets | 0.5% material lift may be practically tiny in HR/SB units — judged in units |
| Multiplicity | Holm over 12 primary; BH secondary within target | pre-specified families | low power with five seasons |
| External projections | not used | no licensed archived pre-season snapshots | cannot say how the models compare with Steamer/ZiPS |
| 2026 | retrospective, exploratory, no p-values | season already played and inspected | none — labelled |

## Infeasible or deferred (recorded, not hidden)
* xFIP and SIERA (empty columns), max EV (empty).
* Two-part participation × conditional-rate model for ERA/WHIP: not attempted as a primary model (time); the conditional cohort + attrition analysis option from the brief is used instead.
* Projected-PA decomposition of HR/SB error into rate vs playing time: descriptive only (share of error from zero-outcome rows).
