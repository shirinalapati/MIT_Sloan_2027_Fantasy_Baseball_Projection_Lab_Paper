"""P0: immutable baseline manifest, 2026-label audit, source-data provenance (read-only)."""
from __future__ import annotations
import hashlib, json, subprocess
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd

W = Path(__file__).resolve().parents[2]
MAIN = Path(__import__("os").environ.get("PSL_REPO", "../Future_Predictor"))  # was the author's local checkout
S = W / "sloan2027"
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()

# 1. Immutable baseline manifest: canonical files in the MAIN checkout + supplied PDFs.
groups = {
    "canonical_artifacts": sorted((MAIN / "artifacts").rglob("*")),
    "paper": sorted((MAIN / "paper").glob("*.*")) + sorted((MAIN / "paper" / "figures").glob("*.*")),
    "public_site_pages": sorted((MAIN / "research").rglob("*.html")),
    "processed_panels": sorted((MAIN / "data" / "processed").glob("*")),
    "external_inputs": sorted((MAIN / "data" / "external").glob("*")),
    "evidence_docs": [MAIN / "docs" / "paper_packet.md", MAIN / "docs" / "methodology_audit.md", MAIN / "STATUS.md", MAIN / "README.md", MAIN / "REPRODUCING.md"],
    "supplied_documents": [Path.home() / "Downloads" / "Paper Template.pdf", Path.home() / "Downloads" / "MIT SSAC 2027 Abstract — One Metric, Different Jobs.pdf", Path.home() / "Downloads" / "Claude_Code_Opus_Sloan_2027_Master_Prompt.md"],
}
manifest = {"created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "purpose": "Hashes of canonical/historical files that Sloan-2027 work must not modify. Re-verify at final gate.",
            "main_checkout_head": subprocess.run(["git", "-C", str(MAIN), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip(),
            "canonical_study_commit": "17da742b3160f2944498a7a889e8bdb7db6f8738", "files": []}
for g, paths in groups.items():
    for p in paths:
        if p.is_file() and "kpct_branch" not in p.name and "k_pct_pre2025" not in p.name and "pitching_k_pct" not in p.name and "y_k_pct" not in p.name and not p.name.startswith("k_pct_"):
            manifest["files"].append({"group": g, "path": str(p).replace(str(Path.home()), "~"), "bytes": p.stat().st_size, "sha256": sha(p)})
(S / "00_immutable_baseline_manifest.json").write_text(json.dumps(manifest, indent=1))
print("manifest files:", len(manifest["files"]))

# 2. 2026 label audit: any season/year >= 2026, and any y_* label on feature season 2025.
rows = []
for p in sorted((W / "data").rglob("*.parquet")) + sorted((W / "artifacts").rglob("*.parquet")):
    try:
        df = pd.read_parquet(p)
    except Exception as e:  # noqa: BLE001
        rows.append({"file": str(p.relative_to(W)), "issue": f"unreadable: {e}"}); continue
    for c in [c for c in df.columns if c in ("season", "year", "test_year", "target_year", "Season", "year_ID")]:
        v = pd.to_numeric(df[c], errors="coerce")
        n26 = int((v >= 2026).sum())
        if n26:
            rows.append({"file": str(p.relative_to(W)), "issue": f"{c}>=2026 rows", "n": n26, "max": int(v.max())})
    if "season" in df.columns:
        ycols = [c for c in df.columns if c.startswith("y_")]
        s25 = pd.to_numeric(df["season"], errors="coerce") == 2025
        for c in ycols:
            n = int(df.loc[s25, c].notna().sum())
            if n:
                rows.append({"file": str(p.relative_to(W)), "issue": f"label {c} present on feature season 2025 (i.e., a 2026 outcome)", "n": n})
aud = pd.DataFrame(rows)
aud.to_csv(S / "audits" / "label_2026_audit.csv", index=False)
print(aud.to_string() if len(aud) else "no 2026 rows/labels found")

# 3. Provenance: every raw/external input with its retrieval sidecar.
prov = []
for p in sorted((W / "data" / "raw").glob("*.parquet")) + sorted((W / "data" / "external").glob("*.parquet")):
    meta = p.with_suffix(".meta.json")
    m = json.loads(meta.read_text()) if meta.exists() else {}
    df = pd.read_parquet(p)
    scol = next((c for c in ("season", "year", "year_ID") if c in df.columns), None)
    src = str(m.get("source", ""))
    origin = ("Baseball Savant (MLBAM)" if "savant" in p.name else "MLB Stats API (MLBAM)" if p.name.startswith("mlb_") else
              "Baseball-Reference WAR files" if "bwar" in p.name else "Chadwick Bureau register" if "chadwick" in p.name else
              "author pipeline: Stuff+ from public Statcast (scripts/11)" if "expanding" in p.name else
              "author sibling project (Stuff_Quality) — derived from MLBAM Statcast" if ("arsenal" in p.name or "pitch_type_scores" in p.name) else
              "author sibling project (Prospect_Lab) — derived" if p.name in ("park_factors.parquet", "players_canonical.parquet") else "unknown")
    prov.append({"file": str(p.relative_to(W)), "origin": origin, "source_recorded": src.replace(str(Path.home()), "~")[:160],
                 "retrieved_at": m.get("retrieved_at"), "rows": len(df), "cols": df.shape[1],
                 "season_min": int(pd.to_numeric(df[scol], errors="coerce").min()) if scol else None,
                 "season_max": int(pd.to_numeric(df[scol], errors="coerce").max()) if scol else None,
                 "sha256": sha(p), "public_regenerable": "yes (scripts)" if origin.split()[0] in ("Baseball", "MLB", "Chadwick") or "scripts/11" in origin else "no",
                 "redistribution_status": "see audits/data_rights_research.md (pending)"})
pd.DataFrame(prov).to_csv(S / "00_source_data_provenance.csv", index=False)
print("provenance rows:", len(prov))
