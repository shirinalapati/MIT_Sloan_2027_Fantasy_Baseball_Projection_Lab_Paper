"""Rebuild the Question 2 outcomes from the official MLB Stats API, for exactly the player-seasons in the published forecasts.

The repository publishes this study's forecasts (data/predictions/q2_direct_target_predictions.csv.gz) but not the realized season
totals, because MLB Advanced Media allows "only individual, non-commercial, non-bulk use" of its data
(http://gdx.mlb.com/components/copyright.txt). This script downloads the totals for you and rebuilds, for every forecast row:
  y     the realized outcome: home runs or stolen bases in the outcome season (0 if the player did not play), or ERA = 9*ER/IP and
        WHIP = (BB+H)/IP with IP = outs/3, defined only when IP >= 20 in the outcome season (protocol section 2)
  w     the error weight: 1 for HR and SB; innings pitched in the feature season for ERA and WHIP (2020 innings scaled by 162/60)
  ip_T  innings pitched in the outcome season (pitchers only; used by two pre-declared sensitivity analyses)
It then checks the rebuilt table against the SHA-256 of the table the study actually used (data/checksums/q2_outcomes.sha256).

Usage
  python reproduce/q2_outcomes.py               # download (cached in local/reproduce/), rebuild, verify the checksum
  python reproduce/q2_outcomes.py --reference   # author only: write the reference checksum from the study's own local files
Output: local/reproduce/q2_outcomes.csv (git-ignored; do not commit it).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
PRED = REPO / "data/predictions/q2_direct_target_predictions.csv.gz"
CHECKSUM = REPO / "data/checksums/q2_outcomes.sha256"
WORK = REPO / "local/reproduce"
API = ("https://statsapi.mlb.com/api/v1/stats?stats=season&group={group}&season={season}&playerPool=all&limit={limit}"
       "&offset={offset}&sportId=1")
UA = {"User-Agent": "fantasy-projection-lab-reproduce/1.0 (research reproduction script)"}
COVID = 162.0 / 60.0
RATIO_FLOOR_IP = 20.0
GROUP = {"hr": "hitting", "sb": "hitting", "era": "pitching", "whip": "pitching"}
FIELDS = {"hitting": {"homeRuns": "HR", "stolenBases": "SB"}, "pitching": {"outs": "OUTS", "earnedRuns": "ER", "baseOnBalls": "BB", "hits": "H"}}
KEY = ["target", "window_T", "mlbam_id", "season"]
COLS = [*KEY, "outcome_season", "y", "w", "ip_T"]


def fetch(group: str, season: int) -> pd.DataFrame:
    """Season totals for every player (one row per player and season; traded players combined), as the study's pull.py did."""
    cache = WORK / f"statsapi_{group}_{season}.json"
    if cache.exists():
        rows = json.loads(cache.read_text())
    else:
        rows, offset, limit = [], 0, 1000
        while True:
            req = urllib.request.Request(API.format(group=group, season=season, limit=limit, offset=offset), headers=UA)
            with urllib.request.urlopen(req, timeout=60) as r:
                splits = json.load(r).get("stats", [{}])[0].get("splits", [])
            for sp in splits:
                stat = sp.get("stat") or {}
                rows.append({"mlbam_id": (sp.get("player") or {}).get("id"), "season": int(sp.get("season", season)),
                             **{k: stat.get(k) for k in FIELDS[group]}})
            if len(splits) < limit:
                break
            offset += limit
            time.sleep(0.2)
        WORK.mkdir(parents=True, exist_ok=True)
        cache.write_text(json.dumps(rows))
        time.sleep(0.2)
    d = pd.DataFrame(rows).rename(columns=FIELDS[group])
    for c in FIELDS[group].values():
        d[c] = pd.to_numeric(d[c], errors="coerce").fillna(0.0)
    assert not d.duplicated(["mlbam_id", "season"]).any(), f"duplicate player rows in {group} {season}"
    return d


def build(keys: pd.DataFrame) -> pd.DataFrame:
    seasons = sorted(set(keys.season) | set(keys.outcome_season))
    hit = pd.concat([fetch("hitting", s) for s in seasons], ignore_index=True)
    pit = pd.concat([fetch("pitching", s) for s in seasons], ignore_index=True)
    pit["IP"] = pit["OUTS"] / 3.0  # never parse the ".1/.2" inningsPitched text
    pit["BBH"] = pit["BB"] + pit["H"]
    out = []
    for t, g in keys.groupby("target"):
        g = g.copy()
        if GROUP[t] == "hitting":
            nxt = hit[["mlbam_id", "season", "HR", "SB"]].rename(columns={"season": "outcome_season"})
            g = g.merge(nxt, on=["mlbam_id", "outcome_season"], how="left")
            sc = np.where(g.outcome_season == 2020, COVID, 1.0)
            g["y"] = g[t.upper()].fillna(0.0) * sc
            g["w"] = 1.0
            g["ip_T"] = np.nan
        else:
            nxt = pit[["mlbam_id", "season", "IP", "ER", "BBH"]].rename(columns={"season": "outcome_season", "IP": "IP_T", "ER": "ER_T", "BBH": "BBH_T"})
            cur = pit[["mlbam_id", "season", "IP"]].rename(columns={"IP": "IP_t"})
            g = g.merge(nxt, on=["mlbam_id", "outcome_season"], how="left").merge(cur, on=["mlbam_id", "season"], how="left")
            for c in ("IP_T", "ER_T", "BBH_T", "IP_t"):
                g[c] = g[c].fillna(0.0)
            ok = g["IP_T"] >= RATIO_FLOOR_IP
            num = 9.0 * g["ER_T"] if t == "era" else g["BBH_T"]
            g["y"] = np.where(ok, num / g["IP_T"].where(ok), np.nan)
            g["w"] = g["IP_t"] * np.where(g.season == 2020, COVID, 1.0)
            g["ip_T"] = g["IP_T"]
        out.append(g[COLS])
    return pd.concat(out, ignore_index=True)


def canonical(df: pd.DataFrame) -> str:
    """A text form that does not depend on float formatting or row order (values rounded to 9 decimals)."""
    d = df[COLS].sort_values(KEY).reset_index(drop=True)
    lines = [",".join(COLS)]
    for r in d.itertuples(index=False):
        vals = [str(r.target), str(int(r.window_T)), str(int(r.mlbam_id)), str(int(r.season)), str(int(r.outcome_season))]
        vals += ["nan" if pd.isna(v) else f"{float(v):.9f}" for v in (r.y, r.w, r.ip_T)]
        lines.append(",".join(vals))
    return "\n".join(lines) + "\n"


def keys_from_published() -> pd.DataFrame:
    p = pd.read_csv(PRED, usecols=[*KEY, "outcome_season", "model_id"])
    return p[p.model_id == "A"].drop(columns="model_id").drop_duplicates(KEY).reset_index(drop=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reference", action="store_true", help="author only: checksum of the study's own outcome table (needs local/)")
    a = ap.parse_args()
    if a.reference:
        src = pd.read_parquet(REPO / "local/two_question/predictions.parquet")
        ref = src[src.model_id == "A"][COLS].drop_duplicates(KEY)
        digest = hashlib.sha256(canonical(ref).encode()).hexdigest()
        CHECKSUM.parent.mkdir(parents=True, exist_ok=True)
        CHECKSUM.write_text(f"{digest}  q2_outcomes (canonical text of {len(ref)} rows: {','.join(COLS)}; values rounded to 9 decimals)\n")
        print("reference checksum written:", digest, len(ref), "rows")
        return 0
    keys = keys_from_published()
    rebuilt = build(keys)
    WORK.mkdir(parents=True, exist_ok=True)
    rebuilt.to_csv(WORK / "q2_outcomes.csv", index=False)
    digest = hashlib.sha256(canonical(rebuilt).encode()).hexdigest()
    expected = CHECKSUM.read_text().split()[0]
    print(f"rebuilt {len(rebuilt):,} outcome rows -> local/reproduce/q2_outcomes.csv")
    print(f"sha256 rebuilt  {digest}\nsha256 expected {expected}")
    if digest == expected:
        print("MATCH: the downloaded data reproduce the exact outcome table used in the paper.")
        return 0
    print("MISMATCH: the downloaded totals differ from the study's snapshot (for example, later official stat corrections). "
          "Run reproduce/verify_q2.py anyway: it reports how much each result moves.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
