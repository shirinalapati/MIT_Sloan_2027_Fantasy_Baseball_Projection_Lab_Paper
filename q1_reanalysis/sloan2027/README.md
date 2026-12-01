# Sloan 2027 workspace — Projection Signal Lab (Paper ID 18, Baseball track)

Branch `research/sloan-2027` (git worktree `.worktrees/sloan-2027`), created from `1571d28`. Canonical study commit: `17da742`. Nothing here has been pushed, published, deployed, emailed, or submitted.

**Status (2026-11-12): all planned phases executed except two items marked NOT RUN in the ledger.** Start with `FINAL_REPORT.md`.

## Where things are
| Path | Contents |
|---|---|
| `protocol.md` | Analysis protocol, frozen at commit `342fb53` before any 2026 data access |
| `00_*.{md,csv,json,txt}` | Phase 0: inventory, immutable-baseline hashes (873 files), reproduction diff, provenance, risk register, environment |
| `audits/` | Leakage audit + checks, harness equivalence, label validation, kitchen-sink population check, 2026-label audit, data-rights research, companion-site audit |
| `experiments/` | Every script (`lib_nested.py` = shared nested-validation library); `make_ledger.py` |
| `tests/test_temporal_leakage.py` | 4 regression tests: future data cannot change earlier features, labels, selections, or predictions |
| `results/` | Row-level predictions (keyed by study × mlbam_id × season), comparisons, gate variants, multiplicity, placebo, robustness, players, 2026 holdout, `experiment_ledger.csv` |
| `figures/`, `tables/` | Publication figures (PNG/PDF/SVG + CSV behind each) and tables, with generating scripts |
| `paper/` | `sloan_2027_manuscript.docx` (blind), `sloan_2027_manuscript_named.docx` (archival), content proof PDF, claims-to-evidence audit, figure map, references, official template |
| `reproducibility/` | One-command `run_all.sh`, Sloan lockfile, SHA-256 manifest, rights summary, public-release plan |

## How to run
```bash
cd .worktrees/sloan-2027
python3.13 -m venv .venv && .venv/bin/pip install -r sloan2027/reproducibility/requirements-sloan-lock.txt
# data/ and artifacts/ come from the research bundle (copied in at Phase 0; verified 632/632)
bash sloan2027/reproducibility/run_all.sh
```

## Completed vs blocked
- Executed: Phase 0 audit; E1 nested admission (+ inner-2017 sensitivity); E2 frozen 2026 holdout; E3 leakage audit + tests; E4 question A (ridge-derived sets in tuned ridge, elastic net, LightGBM, random forest); E5 comparators + gate ablations; E6 thresholds + admission-ridge α; E7 multiplicity; E8 eligibility, prospective cohort, strata; E9 alternative targets; E10 placebo + regime view; E11/E12 player analysis + unit translation; E13 figures; E14 site audit; manuscript (blind + named).
- **NOT RUN:** E4 question B (re-running admission inside non-linear estimators) — time budget; the paper makes no estimator-general selection claim. Local Sloan preview of the companion site — not needed; the public site was left untouched.
- **Needs the author:** send `paper/organizer_email_draft.md`; after the answers, push `public/sloan-2027` and submit via the form (`paper/SUBMISSION_PACKET.md`) by Dec 1, 2026, 8:59 p.m. Pacific.
- **Branches:** `research/sloan-2027` is private (full history and integrity anchors; contains player-level data in history — never push it). `public/sloan-2027` is the publishable version (no player-level data, template, or named copies).
