# data/

Published datasets created by this study. Read [`../DATA.md`](../DATA.md) first: it explains what is included, what is not, and why.

| Folder or file | Contents |
|---|---|
| `predictions/` | This study's player-level forecasts for every model: Question 1 (nested, robustness, frozen 2026), Question 2 (all models, all windows, post hoc), the bridge inputs and the earlier exploratory linkage. Realized outcomes and playing-time weights are removed. Files are gzip CSV at full float precision. |
| `admission/` | Feature-admission statistics for every yearly window: Question 1 nested windows and Question 2 windows, both before (`raw`) and after (`final`) the family-redundancy step, plus each window's metadata (`*_meta.json`). |
| `derived_inputs/` | The team run-environment index (MLB rows), the in-house Stuff+ score, and a Chadwick player-ID crosswalk (Open Data Commons Attribution License 1.0). |
| `checksums/q2_outcomes.sha256` | Checksum of the Question 2 outcome table the study used. `reproduce/q2_outcomes.py` rebuilds that table from the MLB Stats API and checks it against this checksum. |
| `EXPORT_LOG.json` | For every exported file: source, source SHA-256, rows, columns, columns removed and why, output SHA-256. |
| `DATA_DICTIONARY.csv` | Every column of every published data file: type, rows, missing values, example, description, units or codes, and publication status. |

Keys: `mlbam_id` (MLB Advanced Media player ID), `season` or `feature_season` (season t), `outcome_season` or `target_year` (t+1), and `window_T` or `outer_year` (the season forecast).

**Attribution for the crosswalk:** Chadwick Baseball Bureau register, https://github.com/chadwickbureau/register, Open Data Commons Attribution License 1.0.
