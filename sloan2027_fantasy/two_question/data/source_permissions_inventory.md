# Source and permissions inventory (not legal advice)

The competition requires a public repository "with the data used to conduct the research". The underlying sources have their own terms. Nothing below is a legal opinion; the author should confirm with the organizers (see `../paper/organizer_questions_unsent.md`).

| Source | Used for | Terms to respect (as published by the source; verify) | In the public repo? |
|---|---|---|---|
| MLB Stats API (MLB Advanced Media) | season totals (PA, HR, SB, IP/outs, ER, BB, H, …) for outcomes and history | MLBAM copyright notice: data for individual, non-commercial, non-bulk use; redistribution restricted | **No** raw tables. Rebuild scripts in Projection-Signal-Lab; hashes of inputs in `input_hashes.csv` |
| Baseball Savant / Statcast (MLBAM) | process metrics (exit velocity, barrels, xwOBA, sprint speed, pitch traits, …) | same MLBAM notice | **No** raw tables |
| Sports Reference (Baseball-Reference) | bWAR and baserunning/fielding components for the original six-target study | Sports Reference's terms restrict automated collection without permission and limit bulk redistribution | **No** raw tables. Open question: permission for the automated pulls used to build the original panels |
| Derived player-level predictions | forecasts, errors | derived from the above | **No** (kept in git-ignored `local/`; row counts and SHA-256 in manifests). Exception: the 20 declared player cases in `results/player_forecasts/direct_target_cases.csv` (names, public season totals, model forecasts) — **author decision** whether these stay in the public repo and app |
| Aggregate results (RMSE, intervals, verdicts, counts) | paper and app | aggregates of public sports statistics | Yes |
| Code, protocol, schemas | reproduction | author's own | Yes |

**What can be shared without a permissions question:** code, protocol and amendment history, schemas, aggregate result tables, figure data that are aggregates, input file hashes, and instructions to rebuild the panels from the original sources.

**Open questions for the author/organizers:** (1) whether a rebuild script plus hashes satisfies the Sloan open-data requirement when raw redistribution is restricted; (2) whether named player cases (public stats) may appear in the public repo/app; (3) Sports Reference permission for automated access.
