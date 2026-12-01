# Data sources and rights (summary — not legal advice)

Full quotes, URLs, and retrieval dates: `../audits/data_rights_research.md` (retrieved 2026-11-11).

| Source | Used for | Raw redistribution | Derived redistribution | Attribution |
|---|---|---|---|---|
| Baseball Savant (MLB.com Terms of Use) | season leaderboards, Statcast pitches | No without MLB written permission; automated collection restricted | Unclear | none specified |
| MLB Stats API (MLBAM copyright notice) | season stats, splits, fielding | No ("individual, non-commercial, non-bulk use") | Unclear | — |
| Baseball-Reference WAR files (Sports Reference terms) | bWAR, baserunning, fielding, catcher runs | Unclear; some data "completely preclude" redistribution; 20 requests/min | Unclear; terms restrict use for training AI/ML models "in any manner" | Credit SRL as source |
| Chadwick Bureau register | ID crosswalk | Yes, ODC Attribution 1.0 (stated in README) | Yes | ODC-By notice |
| pybaseball | data-access code | MIT (code only; grants no data rights) | — | MIT notice |
| Park factors, player table | baseline inputs | Author's derived files from other projects; built from the sources above | Same restrictions as their sources | — |

Implication: the public repository should carry code, scripts, lockfiles, checksums, and documentation; posting raw or player-level derived tables needs the organizers' guidance and, where applicable, rights-holder permission.
