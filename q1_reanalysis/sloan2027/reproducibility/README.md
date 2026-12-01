# Sloan 2027 reproducibility package

**One command:** `bash sloan2027/reproducibility/run_all.sh` reruns every experiment, table, figure, and both manuscript files (about 40 minutes on an 11-core laptop). Prerequisites: the repository's `data/` and `artifacts/` from the research bundle (see `../../REPRODUCING.md`) and a Python 3.13 environment from `requirements-sloan-lock.txt` (the original lockfile plus `lightgbm 4.7.0`, `python-docx 1.2.0`, `narwhals`, `defusedxml`).

| File | Purpose |
|---|---|
| `run_all.sh` | Ordered reproduction script with runtimes; network steps (2026 fetch) are commented and optional |
| `requirements-sloan-lock.txt` | Exact package versions used for every Sloan result |
| `data_manifest.json` | SHA-256 of every Sloan-2027 file plus the protocol and frozen-prediction hashes |
| `licenses_and_rights.md` | What each data source permits (summary of `../audits/data_rights_research.md`) |
| `public_release_plan.md` | What can be published, what cannot, and the open questions for organizers |

Integrity anchors (commits on the private branch `research/sloan-2027`; the publishable branch `public/sloan-2027` carries the same files as one squashed commit, so verify by the SHA-256 values below):
- Analysis protocol frozen before any 2026 data access: commit `342fb53`, `protocol.md` SHA-256 `18b2c229c7fd20e2f011ae2532f62fe6233888d41a3bd19cd13680f1ec1e3720`.
- Frozen 2026 predictions committed before download: commit `f8023bf`, SHA-256 `af61b2b8c506a53bef7085fc2b3f4d684d37ed3e159775993828e0dd886de855`; 2026 tables fetched 2026-11-12 06:49 UTC (`results/holdout2026/fetch_log_2026.json`).
- Canonical baseline: 873 hashed files in `../00_immutable_baseline_manifest.json` (re-verified at the final gate).

Not redistributed here: raw and rebuilt source tables (`holdout2026/iso_*`, `holdout2026/raw_2026`), which are git-ignored. Rebuilding them requires running the fetch step under the sources' terms.
