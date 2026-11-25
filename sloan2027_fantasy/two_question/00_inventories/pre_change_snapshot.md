# Pre-change snapshot (2026-11-25, before any two-question work)

| Item | Value |
|---|---|
| Fantasy repository | `MIT_Sloan_2027_Fantasy_Baseball_Projection_Lab_Paper`, `main` = `6299e9f640f584f8730071a5015c5b4dd56301f4` (same as `origin/main`; no uncommitted changes) |
| Work branch | `research/sloan27-two-question-fantasy`, created from `6299e9f`. Not pushed. |
| Tracked files | 195; SHA-256 of each in `canonical_checksums.csv` |
| Frozen app data | `app_freeze_6299e9f/` (copies of the 9 JSON files in `app/public/data/` at `6299e9f`) |
| Read-only research input (`PSL_ROOT`) | Projection-Signal-Lab worktree `research/sloan-2027` at `04fddeb063bfb84d3613ac7cb178e122400466d3`, clean |
| Original repository | Projection-Signal-Lab `main` at `1571d2848355a452bf89e866ab93caa29d048715`. Untouched. Its local working tree has unrelated uncommitted and untracked files (including Phillies-related files) that are outside this work and are not read, copied or modified. |
| Original site | https://future-predictor-green.vercel.app/ — not redeployed, not modified |
| Fantasy app | not deployed (no Vercel project linked from this workspace) |

## Phase 0 test record (actual runs, 2026-11-25 ~02:12 PT; full log in `../audits/phase0_test_log.txt`)
| Command | Result |
|---|---|
| `pytest sloan2027_fantasy/tests -q` (PSL_ROOT set) | 8 passed, 1.75 s |
| `npm run validate-data` | OK, 9 files (7 pinned known exceptions noted) |
| `npm run typecheck` | passed |
| `npm test` (vitest) | 14 files, 68 tests passed |
| `npm run build` | built (vite 5.4.21) |
| `npx playwright test` | 13 passed (31 s). Note: reused an already running Vite dev server on port 4173 rather than `vite preview`. |
| `npm ci` | not rerun (would have deleted `node_modules` under a running dev server); the installed tree matches `package-lock.json` from the last clean install |
| `fb02_upstream.py` (upstream reproduction) | reran; all reference rows matched, max abs diff < 1e-9; tracked outputs byte-identical (no git diff) |

## Manuscript at snapshot
`paper/sloan_2027_fantasy_revised_proof.pdf`: **38 pages** (`pdfinfo`), LibreOffice 26.8.2 render. Page 22 inspected at 70 dpi: Equation (5) is no longer clipped, but it shows only the AVG and ERA components; the WHIP component is described in the sentence above it but is absent from the equation. Table 8 (page 22) uses very small type with eight columns. Both are fixed in the two-question manuscript.
