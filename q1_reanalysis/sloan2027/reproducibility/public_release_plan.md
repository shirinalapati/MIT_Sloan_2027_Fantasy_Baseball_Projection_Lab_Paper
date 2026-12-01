# Public release plan (requires author approval before anything is pushed or published)

1. **Code (publishable):** `src/`, `scripts/`, `tests/`, `sloan2027/experiments/`, `sloan2027/tests/`, figure/table/manuscript builders, lockfiles, `REPRODUCING.md`, this package.
2. **Documentation (publishable):** protocol, audits (inventory, risks, leakage, site audit, data-rights summary), experiment ledger, claims-to-evidence audit, FINAL_REPORT.
3. **Aggregate results (likely publishable; confirm with organizers):** summary CSVs of RMSE comparisons, gate sensitivity, placebo rates — no player-level rows.
4. **Player-level outputs (hold until cleared):** prediction parquet files, player cohorts and illustrative cases, processed panels — derived from MLBAM and Sports Reference data whose terms restrict redistribution.
5. **Raw tables (do not publish):** Savant, Stats API, and Baseball-Reference downloads, including the 2026 tables.
6. **Excluded entirely:** the separate non-canonical K%-target work in the main checkout (unrelated take-home material).

Organizer questions to send (by the author): (a) does a repository with code, rebuild scripts, and checksums satisfy the open-data rule when source terms restrict redistribution; (b) may player-level derived tables be shared; (c) should the manuscript contain the repository link and preprint citation under blind review, given the public preprint.

## Status (2026-11-12)
- Done: the 8 player-level files (`results/**/predictions_*.parquet`, `players/forecast_changes.parquet`, `players/illustrative_cases.csv`, `holdout2026/frozen_predictions_2026.parquet`) are untracked and git-ignored on `research/sloan-2027` (still on disk; every analysis reruns).
- Done: branch `public/sloan-2027` = one commit on top of `main` (`1571d28`) with all Sloan work except those files, the organizers' Word template, and the named manuscript copies. None of the excluded files appear anywhere in its history.
- Not installed: a `pre-push` guard was attempted but not permitted on this machine. Rule instead: never push `research/sloan-2027` (its history still contains the player-level files); push only `public/sloan-2027`.
- Pending (author): organizer answers, then `git push origin public/sloan-2027`. The frozen-prediction file stays private; its SHA-256 (`af61b2b8…`) is published so it can be verified if shared on request.
