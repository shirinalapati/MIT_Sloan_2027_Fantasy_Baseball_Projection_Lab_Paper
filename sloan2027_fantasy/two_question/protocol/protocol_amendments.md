# Protocol amendments log

| # | Date | Commit | Change | Reason | Results seen before the change? |
|---|---|---|---|---|---|
| 0 | 2026-11-25 | (registration commit; hash recorded by the next commit) | v1.0 registered | — | no direct-target results existed |
| 0a | 2026-11-25 | 91233dd | Registration commit hash recorded | — | — |
| 1 | 2026-11-25 | (this commit) | **Post hoc P1 (exploratory):** refit HR direct model with only admitted metrics that are not history-derivative (`C_proc`), and compare C_proc vs A and C vs C_proc. Unadjusted; labelled post hoc everywhere. | The HR admitted set includes ISO, wOBA and wRC+, which contain home runs; the reader needs to know whether the gain comes from process metrics or from re-expressed HR history. | **yes** — primary results were seen; this does not change any primary result or verdict |
| 2 | 2026-11-25 | (this commit) | **Post hoc P2 (sensitivity):** clip HR and SB forecasts at zero for every model (A, B, C, D) and repeat the three primary comparisons. Primary results stay unclipped as registered. | Ridge forecasts of counts fell below zero for 1–7% of rows (e.g., an SB forecast of −0.6). | **yes** — results seen; does not change any primary result |
