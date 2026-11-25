# Accepted abstract (verbatim; historical record)

Submitted and accepted for the full-paper stage (acceptance email of 2026-10-31, Paper ID 18). Preserved unchanged as provenance. It is **not** the revised abstract: several of its claims narrowed under stronger validation (see Appendix A of the manuscript), and it predates the two-question extension.

**Title:** One Metric, Different Jobs: Target-Specific Feature Admission for Major League Baseball Player Projection

**Introduction**

Baseball organizations have access to hundreds of traditional, tracking-derived, and process metrics, but a metric that explains player performance does not necessarily improve a future projection. This study asks when a candidate metric should be allowed to change a next-season forecast and when it is better treated as diagnostic or contextual information. The question is important for baseball decision systems because redundant, unstable, or sparsely available inputs can add complexity without improving out-of-sample accuracy.

**Methods**

Using MLB player-season data from 2015–2025, I evaluated candidate features for next-season wOBA, FIP, baserunning run-value rate, fielding run-value rate, hitter WAR rate, and pitcher WAR rate. A registry of 402 fields produced 208 feature-target admission evaluations across 163 unique metrics under component-specific eligibility. Each target used a strong history-aware ridge-regression baseline. Headline results came from seven expanding-window temporal folds with outcomes from 2019–2025, so training data always preceded the feature and outcome seasons. Candidate features were evaluated for incremental out-of-time RMSE improvement, temporal stability, redundancy, coverage, subgroup robustness, and target dependence. Selective admitted-feature models were also compared with broader “kitchen-sink” models.

**Results**

Feature usefulness was strongly target-specific. Two-year xwOBA improved next-season wOBA RMSE by 0.00093 beyond a baseline already containing two-year wOBA and improved all seven folds. Exit velocity also improved future wOBA and hitter WAR. Stuff+ improved next-season FIP RMSE by 0.00730 beyond a two-year FIP baseline, with five of seven folds improving. Sprint speed was highly stable year to year (r ≈ 0.92) but provided essentially no incremental value for future wOBA (ΔRMSE ≈ +0.00003); for baserunning, the same metric improved RMSE by 0.0599 in all seven folds. Selective models outperformed kitchen-sink alternatives for wOBA and FIP, while the broader model performed better for hitter WAR.

**Conclusion**

Baseball metrics should not be classified as universally “predictive” or “non-predictive.” Their role depends on the target, the information already in the model, and whether they contribute repeatable future signal under realistic temporal validation. For baseball operations, this framework provides a reproducible way to decide which metrics should change a projection, which should explain it, and which should remain contextual.
