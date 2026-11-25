# Reviewer executive summary (two-question manuscript, Paper ID 18)

Numbers below are read from the committed result files when this summary was generated (`two_question/results/`). ΔRMSE is % of the second model's RMSE; negative favours the first model; 95% paired player-cluster bootstrap intervals; outcome seasons 2021–2025 unless noted.

## What the paper asks
1. **Q1 (original, preserved):** which public metrics add out-of-time information for six performance targets (208 evaluations, unchanged).
2. **Q2 (new, registered before fitting):** does the same admission procedure help forecast HR, SB, ERA and WHIP directly, compared with a Marcel-style category-history baseline (A) and a selection-honest bridge from the Q1 forecasts (B)? 201 new metric × target evaluations.

## Q2 primary results (12 comparisons, Holm-adjusted)
| Target | Direct vs baseline (C vs A) | Bridge vs baseline (B vs A) | Direct vs bridge (C vs B) | Units (C vs A) |
|---|---|---|---|---|
| HR | -1.89% [-3.28, -0.54] (Holm/BH p 0.036) | -1.41% [-2.41, -0.41] (Holm/BH p 0.036) | -0.48% [-1.16, +0.18] (Holm/BH p 0.498) | RMSE 7.885 → 7.737; median abs. shift 1.287; helped 54% / hurt 46% |
| SB | -0.56% [-0.97, -0.15] (Holm/BH p 0.036) | -0.42% [-0.64, -0.19] (Holm/BH p 0.012) | -0.14% [-0.46, +0.19] (Holm/BH p 0.578) | RMSE 6.243 → 6.208; median abs. shift 0.179; helped 36% / hurt 31% |
| ERA | -4.61% [-6.08, -3.10] (Holm/BH p 0.012) | -4.13% [-5.68, -2.70] (Holm/BH p 0.012) | -0.51% [-1.41, +0.48] (Holm/BH p 0.578) | RMSE 1.298 → 1.238; median abs. shift 0.262; helped 55% / hurt 45% |
| WHIP | -5.41% [-7.04, -3.76] (Holm/BH p 0.012) | -3.05% [-4.33, -1.82] (Holm/BH p 0.012) | -2.44% [-3.50, -1.25] (Holm/BH p 0.012) | RMSE 0.214 → 0.202; median abs. shift 0.047; helped 56% / hurt 44% |

## Secondary / robustness
- Tuned elastic net (all candidates) vs direct: ERA -1.70% [-2.54, -0.81] (Holm/BH p 0.003); WHIP -1.42% [-2.25, -0.54] (Holm/BH p 0.004); HR -0.03% [-0.72, +0.72] (Holm/BH p 0.984); SB -0.62% [-1.68, +0.24] (Holm/BH p 0.276).
- Hybrid vs direct: SB -0.11% [-0.19, -0.03] (BH p 0.013, negligible); HR +0.49% [+0.20, +0.78] (BH p 0.003, worse); ERA and WHIP no detectable difference.
- 2026 retrospective (exploratory, no p-values): HR -0.22% [-3.13, +2.72]; SB -0.19% [-1.34, +1.05]; ERA -2.16% [-5.45, +1.40]; WHIP -0.25% [-3.41, +3.26].
- Post hoc (labelled): process-only HR model still beats baseline; clipping negative count forecasts changes nothing.

## Decision exercise (illustrative; no ADP/positions)
- hitter: direct vs baseline realised value -2.4 [-7.6, +2.8], better in 2/5 seasons.
- pitcher: direct vs baseline realised value +29.0 [+18.8, +39.1], better in 5/5 seasons.

## Evidence tiers and caveats
- 2021–2025 results are nested but retrospective; 2026 had been played and partly inspected.
- ERA/WHIP accuracy is conditional on IP ≥ 20 next season (~25% attrition; attrited pitchers had worse baseline forecasts).
- No external projection systems, ADP or roster positions; playing time not modelled separately.
- Data rights: raw MLBAM/Sports Reference panels not redistributed; rebuild scripts + checksums provided.

## Disposition
READY WITH DECLARED LIMITATIONS (see FINAL_REPORT.md for the unresolved author decisions: Word layout check, anonymity/repository link, data-rights question, deployment approval).
