# Original study vs. direct fantasy-target extension

| | Research Question 1 (original, preserved) | Research Question 2 (new direct targets) |
|---|---|---|
| Targets | next-season wOBA, FIP, baserunning run-value rate, fielding run-value rate, hitter bWAR/600 PA, pitcher bWAR/200 IP | next-season HR total, SB total, ERA, WHIP |
| Fantasy categories? | none of the six is a fantasy category | all four are standard 5×5 categories (4 of 10) |
| Evaluation count | **208** metric × target evaluations, 163 unique metrics, registry of 402 fields (unchanged) | counted separately (see `../results/direct_feature_evaluations.csv`); never added to 208 |
| Cohort | conditions on next-season eligibility | year-t pool; genuine zeros for HR/SB; ERA/WHIP conditional on IP ≥ 20 with attrition analysis |
| Baseline | two-year target history + age/opportunity/park | Marcel-style three-year category history + opportunity + age/role/park |
| Folds | accepted abstract: 7 expanding folds, outcomes 2019–2025; nested 2021–2025; retrospective 2026 | nested 2021–2025 primary; retrospective 2026 exploratory |
| Status of evidence | tiers 1–3 | tiers 4–5 (new), plus illustrative decision exercise (tier 7) |
| Exploratory fantasy bridge (old) | — | kept as exploratory linkage (six-target forecasts → ten categories, points, values); distinct from the direct-target study |
