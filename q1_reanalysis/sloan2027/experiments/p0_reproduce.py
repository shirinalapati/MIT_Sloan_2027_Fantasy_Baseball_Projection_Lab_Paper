"""P0: re-run the six canonical studies with the EXISTING code, redirecting every write.

psl modules bind `ARTIFACTS` at import time (`from psl.config import ARTIFACTS`), so
patching psl.config before importing psl.admission.run redirects all outputs without
editing canonical source. The redirect dir is seeded with a copy of the canonical
artifacts because run_study reads nothing else from it, but downstream helpers may.
"""
from __future__ import annotations

import json, shutil, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
OUT = ROOT / "sloan2027" / "results" / "p0_repro" / "artifacts"

import psl.config as cfg  # noqa: E402

if OUT.exists():
    shutil.rmtree(OUT)
shutil.copytree(ROOT / "artifacts", OUT, ignore=shutil.ignore_patterns("passports", "figures", "site", "historical"))
cfg.ARTIFACTS = OUT
cfg.FIGURES = OUT / "figures"
cfg.PASSPORTS = OUT / "passports"

from psl.admission import run as R  # noqa: E402

assert R.ARTIFACTS == OUT, "redirect failed"
log = {}
for sid in ["hitting_woba", "pitching_fip", "baserunning_rv", "defense_rv", "overall_war", "pitcher_war"]:
    t = time.time()
    table = R.run_study(sid)
    log[sid] = {"rows": int(len(table)), "seconds": round(time.time() - t, 1)}
    print(sid, log[sid], flush=True)
(OUT.parent / "run_log.json").write_text(json.dumps(log, indent=2))
