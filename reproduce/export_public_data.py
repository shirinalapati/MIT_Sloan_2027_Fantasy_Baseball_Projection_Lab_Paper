"""Export every dataset this repository is allowed to publish (author-side script).

What it does
  1. Player-level forecasts made by this study's models (Question 1, Question 2 and the earlier exploratory linkage), with the
     third-party columns removed: realized outcomes (y, y_target), error weights derived from playing time (w) and outcome-season
     innings (ip_T). The forecasts themselves (pred, forecast) are this study's own output and are kept at full precision.
  2. Feature-admission results for every yearly window (Question 1 nested windows and Question 2 windows): metric-level statistics only.
  3. Derived inputs that are this study's own computations: the team run-environment index (MLB rows) and the in-house Stuff+ score.
     Columns that are aggregates of Statcast pitch data (velocity, spin, movement, xwOBA, whiff and CSW rates) are not exported.
  4. A player-ID crosswalk from the Chadwick Bureau register (Open Data Commons Attribution License), limited to players that appear in
     the exported forecasts.
  5. A copy of the Question 1 reanalysis code and aggregate outputs from the original study's research branch (commit 04fddeb), which is
     not public on GitHub: src/ (the psl engine, identical to public main 1571d28), sloan2027/ without the old Question 1 manuscript files
     (and the organizers' template), without run logs and without the window parquet files (exported as CSV in step 2).

Why columns are removed: MLB Advanced Media's notice allows "only individual, non-commercial, non-bulk use" of its data
(http://gdx.mlb.com/components/copyright.txt) and Sports Reference's terms bar copying "a materially significant portion" of its data
(https://www.sports-reference.com/termsofuse.html). See DATA.md for the evidence and for how to rebuild the removed columns.

Requires the author's local files: <repo>/local/ (git-ignored) and the original study's repository (PSL_REPO, default
../Future_Predictor) with its research worktree (PSL_ROOT, default ../Future_Predictor/.worktrees/sloan-2027). Both are read only.
Run:  python reproduce/export_public_data.py
Output: data/ and q1_reanalysis/ (committed), data/EXPORT_LOG.json
"""
from __future__ import annotations

import gzip
import hashlib
import io
import json
import os
import shutil
import subprocess
import tarfile
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
LOCAL = REPO / "local"
PSL_REPO = Path(os.environ.get("PSL_REPO", REPO.parent / "Future_Predictor"))
PSL_ROOT = Path(os.environ.get("PSL_ROOT", PSL_REPO / ".worktrees" / "sloan-2027"))
PSL_COMMIT = "04fddeb"
DATA = REPO / "data"
Q1V = REPO / "q1_reanalysis"
RESTRICTED = {"y": "realized outcome (MLB Stats API / Baseball Savant / Baseball-Reference season data)",
              "y_target": "realized outcome of the Question 1 target (third-party season data)",
              "w": "error weight equal to playing time in the feature season (PA or IP from MLB Stats API)",
              "ip_T": "innings pitched in the outcome season (MLB Stats API)"}
LOG: dict = {"generated_by": "reproduce/export_public_data.py", "psl_commit": PSL_COMMIT, "files": []}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def write_csv(df: pd.DataFrame, rel: str, source: Path | str, dropped: list[str], note: str = "") -> None:
    out = DATA / rel
    out.parent.mkdir(parents=True, exist_ok=True)
    if rel.endswith(".gz"):
        buf = io.StringIO()
        df.to_csv(buf, index=False)
        with open(out, "wb") as fh, gzip.GzipFile(filename="", mode="wb", fileobj=fh, mtime=0) as gz:  # deterministic bytes
            gz.write(buf.getvalue().encode("utf-8"))
    else:
        df.to_csv(out, index=False)
    src = Path(source) if not isinstance(source, Path) else source
    LOG["files"].append({"file": f"data/{rel}", "rows": int(len(df)), "columns": list(map(str, df.columns)),
                         "source": str(src).replace(str(REPO) + "/", "").replace(str(PSL_ROOT), "PSL_ROOT").replace(str(PSL_REPO), "PSL_REPO"),
                         "source_sha256": sha(src) if src.exists() and src.is_file() else None,
                         "dropped_columns": {c: RESTRICTED.get(c, "not needed") for c in dropped}, "sha256": sha(out), "note": note})
    print(f"  {rel:58s} {len(df):>8,d} rows  dropped={dropped}")


def predictions() -> None:
    print("1. forecasts (restricted columns removed)")
    jobs = [
        (LOCAL / "two_question/predictions.parquet", "predictions/q2_direct_target_predictions.csv.gz",
         "Question 2: every model's forecast of next-season HR, SB, ERA or WHIP for each pool player-season and window"),
        (LOCAL / "two_question/predictions_posthoc.parquet", "predictions/q2_posthoc_predictions.csv.gz",
         "Question 2 post hoc models (process-only HR models) labelled post hoc in the paper"),
        (LOCAL / "two_question/upstream_old.parquet", "predictions/q2_old_bridge_upstream_forecasts.csv.gz",
         "Question 1 forecasts used by the older, non-selection-honest bridge (a sensitivity analysis)"),
        (LOCAL / "fantasy/out_of_time_upstream_forecasts.parquet", "predictions/q1_out_of_time_forecasts_for_bridge.csv.gz",
         "Out-of-time Question 1 forecasts that feed the Question 2 bridge and the earlier linkage"),
        (PSL_ROOT / "sloan2027/results/nested/predictions_default.parquet", "predictions/q1_nested_predictions_default.csv.gz",
         "Question 1 nested 2021-2025 forecasts (default inner years) for every model"),
        (PSL_ROOT / "sloan2027/results/nested/predictions_inner2017.parquet", "predictions/q1_nested_predictions_inner2017.csv.gz",
         "Question 1 nested forecasts, pre-specified sensitivity with inner folds from 2017"),
        (PSL_ROOT / "sloan2027/results/robustness/predictions_robustness.parquet", "predictions/q1_robustness_predictions.csv.gz",
         "Question 1 robustness variants (populations, flagship single-metric contrasts)"),
        (PSL_ROOT / "sloan2027/results/holdout2026/frozen_predictions_2026.parquet", "predictions/q1_frozen_predictions_2026.csv.gz",
         "Question 1 forecasts for 2026, frozen before 2026 outcomes were downloaded (SHA-256 recorded in q1_reanalysis)"),
        (LOCAL / "fantasy/downstream_predictions.parquet", "predictions/linkage_downstream_predictions.csv.gz",
         "Earlier exploratory linkage (Appendix D): category forecasts with and without Question 1 forecasts"),
    ]
    for src, rel, note in jobs:
        d = pd.read_parquet(src)
        drop = [c for c in d.columns if c in RESTRICTED]
        write_csv(d.drop(columns=drop), rel, src, drop, note)


def flatten(v):
    if isinstance(v, (list, tuple, dict, np.ndarray)):
        return json.dumps(v.tolist() if isinstance(v, np.ndarray) else v, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o))
    return v


def admission() -> None:
    print("2. feature-admission results by window")
    for tag, folder, rel in (("q2", LOCAL / "two_question/admission", "admission/q2_admission_windows.csv.gz"),
                             ("q1", PSL_ROOT / "sloan2027/results/nested/admission", "admission/q1_nested_admission_windows.csv.gz")):
        frames, metas = [], {}
        for f in sorted(folder.glob("*.parquet")):
            stem = f.stem
            stage = stem.rsplit("_", 1)[1]
            d = pd.read_parquet(f)
            for c in d.columns:
                if d[c].dtype == object:
                    d[c] = d[c].map(flatten)
            d.insert(0, "window_file", stem.rsplit("_", 1)[0])
            d.insert(1, "stage", stage)
            frames.append(d)
        for f in sorted(folder.glob("*_meta.json")):
            metas[f.stem.replace("_meta", "")] = json.loads(f.read_text())
        out = pd.concat(frames, ignore_index=True)
        write_csv(out, rel, folder, [], f"{len(frames)} window files ({tag}); stage raw = before the family step, final = after")
        mp = DATA / rel.replace("_windows.csv.gz", "_meta.json")
        mp.write_text(json.dumps(metas, indent=1, sort_keys=True))
        LOG["files"].append({"file": f"data/{mp.relative_to(DATA)}", "rows": len(metas), "source": "window *_meta.json files", "sha256": sha(mp)})


def derived_inputs() -> None:
    print("3. derived inputs computed by this study")
    pf = pd.read_parquet(PSL_ROOT / "data/external/park_factors.parquet")
    pf = pf[(pf.sport_id == 1) & pf.season.between(2015, 2026)].sort_values(["season", "team_id"]).reset_index(drop=True)
    write_csv(pf[["season", "team_id", "park_factor", "park_n"]], "derived_inputs/run_environment_index_mlb.csv",
              PSL_ROOT / "data/external/park_factors.parquet", ["sport_id"],
              "Same-season team run-environment index used as the 'park' input; produced by the author's separate project (code not in this "
              "repository); MLB rows 2015-2026 only")
    sp = pd.read_parquet(PSL_ROOT / "data/external/stuff_plus_expanding.parquet")
    keep = ["pitcher", "player_name", "season", "role", "arsenal_stuff"]
    write_csv(sp[keep].rename(columns={"pitcher": "mlbam_id", "arsenal_stuff": "stuff_plus_inhouse"}), "derived_inputs/stuff_plus_inhouse.csv",
              PSL_ROOT / "data/external/stuff_plus_expanding.parquet",
              [c for c in sp.columns if c not in keep],
              "In-house Stuff+ (expanding-window expected-whiff model; 100 = average). Statcast aggregates used to compute it are not exported.")


def crosswalk() -> None:
    print("4. Chadwick crosswalk (ODC-By)")
    ids: set[int] = set()
    for f in DATA.glob("predictions/*.csv.gz"):
        ids |= set(pd.read_csv(f, usecols=["mlbam_id"]).mlbam_id.dropna().astype(int).unique())
    ch = pd.read_parquet(PSL_ROOT / "data/raw/chadwick_people.parquet")
    ch = ch[ch.key_mlbam.isin(ids)].sort_values("key_mlbam").reset_index(drop=True)
    write_csv(ch[["key_mlbam", "key_bbref", "key_fangraphs", "key_retro", "name_first", "name_last"]], "derived_inputs/player_id_crosswalk_chadwick.csv",
              PSL_ROOT / "data/raw/chadwick_people.parquet", ["mlb_played_first", "mlb_played_last"],
              "Chadwick Baseball Bureau register, Open Data Commons Attribution License 1.0 (https://github.com/chadwickbureau/register); subset")


def vendor_q1() -> None:
    print("5. Question 1 reanalysis code and aggregate outputs (from the original study's research branch)")
    if Q1V.exists():
        shutil.rmtree(Q1V)
    Q1V.mkdir(parents=True)
    paths = ["src", "pyproject.toml", "requirements-lock.txt", "REPRODUCING.md", "sloan2027"]
    raw = subprocess.run(["git", "-C", str(PSL_REPO), "archive", "--format=tar", PSL_COMMIT, *paths], check=True, capture_output=True).stdout
    n_keep = n_skip = 0
    with tarfile.open(fileobj=io.BytesIO(raw)) as tar:
        for m in tar.getmembers():
            name = m.name
            skip = (name.startswith("sloan2027/paper/") or name.endswith(".parquet") or name.endswith(".log") or "/__pycache__/" in name)
            if skip:
                n_skip += m.isfile()
                continue
            if m.isfile():
                dest = Q1V / name
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(tar.extractfile(m).read())
                n_keep += 1
    (Q1V / "REPRODUCING.md").rename(Q1V / "REPRODUCING_original_study.md")
    # Two vendored files contain a local path with the author's username: make them configurable / generic.
    import re
    sanitized = []
    rules = (("sloan2027/experiments/p0_inventory.py", r'MAIN = Path\("/Users/[^"]+"\)',
              'MAIN = Path(__import__("os").environ.get("PSL_REPO", "../Future_Predictor"))  # was the author\'s local checkout'),
             ("sloan2027/audits/companion_site_audit.md", r"/Users/[^/\s`]+/Future_Predictor", "<PSL_REPO>"))
    for rel, pattern, repl in rules:
        f = Q1V / rel
        txt, n = re.subn(pattern, repl, f.read_text())
        assert n >= 1, rel
        f.write_text(txt)
        sanitized.append(rel)
    LOG.setdefault("q1_reanalysis_sanitized", sanitized)
    # The manuscript builder reads one player-level file from here (only aggregate statements are printed). Publish it without the
    # realized FIP (y) and without the raw metric values (feature_value); the forecasts and forecast changes are this study's own output.
    fc_src = PSL_ROOT / "sloan2027/results/players/forecast_changes.parquet"
    fc = pd.read_parquet(fc_src).drop(columns=["y", "feature_value"])
    fc_dst = Q1V / "sloan2027/results/players/forecast_changes.parquet"
    fc.to_parquet(fc_dst, index=False)
    LOG["files"].append({"file": str(fc_dst.relative_to(REPO)), "rows": int(len(fc)), "columns": list(fc.columns),
                         "source": "PSL_ROOT/sloan2027/results/players/forecast_changes.parquet", "source_sha256": sha(fc_src),
                         "dropped_columns": {"y": RESTRICTED["y"], "feature_value": "raw metric value (third-party season data)"},
                         "note": "read by the manuscript builder (largest Stuff+ adjustments)"})
    n_keep += 1
    LOG["q1_reanalysis"] = {"source": f"Projection-Signal-Lab research branch commit {PSL_COMMIT} (git archive; tracked files only)",
                            "files_copied": n_keep, "files_skipped": n_skip,
                            "skipped": "sloan2027/paper/ (superseded Question 1 manuscript, named copies and the organizers' template), "
                                       "*.parquet window files (exported to data/admission as CSV), *.log run logs (local paths)"}
    print(f"  copied {n_keep} files, skipped {n_skip}")


def main():
    for sub in ("predictions", "admission", "derived_inputs"):
        d = DATA / sub
        if d.exists():
            shutil.rmtree(d)
    predictions()
    admission()
    derived_inputs()
    crosswalk()
    vendor_q1()
    (DATA / "EXPORT_LOG.json").write_text(json.dumps(LOG, indent=1))
    print("wrote data/EXPORT_LOG.json")


if __name__ == "__main__":
    main()
