# Final gate (Pass 5) — executed 2026-11-12

Clean environment: `git archive` of branch `research/sloan-2027` into an empty scratch folder; `data/` and `artifacts/` copied from the verified research bundle; fresh CPython 3.13.3 venv from `sloan2027/reproducibility/requirements-sloan-lock.txt`; empty `HOME`, no inherited environment variables.

| Check | Result |
|---|---|
| Lockfile install | succeeded |
| `pytest tests sloan2027/tests` (67 original + 4 new) | first run 70 passed, 1 failed: the new nested-leakage test hit an import-order bug in `lib_nested.py` (a module imported earlier by the original suite kept the canonical artifacts path; the library's safety assertion stopped it before any write). Fixed in commit `4b8de97`; rerun **71 passed** |
| Nested harness in canonical configuration (6 studies) | 0 verdict mismatches; max abs ΔRMSE difference 0.0 vs canonical tables |
| Manuscript rebuilt from committed results | `claims_to_evidence.csv` byte-identical to the committed file (146 claims) |
| Immutable baseline (main checkout, 873 files) | 873/873 unchanged |
| DOCX template contract | Letter; margins 1/1/1.1/1.2 in; fonts Cambria + Cambria Math only; title 18 pt bold; track 14 pt "Baseball"; "Paper ID: 18"; footer logo present; schema validation passed (both files) |
| Blind copy anonymity | no name, institution, links, or metadata in any DOCX part |
| 2026 frozen predictions | SHA-256 re-verified inside `e2_score_2026.py` before scoring |

Not verifiable here: rendering with Cambria in Microsoft Word (Cambria is not installed on this machine); the PDF in `paper/` is a content proof rendered with a substitute font.
