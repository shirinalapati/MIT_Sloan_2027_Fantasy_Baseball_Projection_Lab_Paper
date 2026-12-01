"""E2 label builder: next-season outcome labels for one season Y using the canonical builders.

Run in a fresh process:  python e2_labels.py <Y> <raw_source_dir>
  * <raw_source_dir> holds canonical-named season tables (any seasons); rows for Y are copied
    into an isolated workspace sloan2027/holdout2026/iso_<Y>/raw under the SAME file names,
  * psl.config DATA_* paths are redirected to the isolated workspace before psl.data is imported,
  * canonical assemble_hitters / assemble_pitchers / component builders run unchanged,
  * season-Y label columns are written to iso_<Y>/labels_<Y>.parquet (one row per study x player).
Protocol §6: validated on Y=2025 against canonical panels before any 2026 data is downloaded.
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

import pandas as pd

W = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(W / "src"))
RAW_FILES = {  # file -> season column
    "savant_batter_custom_2015_2025.parquet": "year", "savant_batter_extra_2015_2025.parquet": "year",
    "savant_pitcher_custom_2015_2025.parquet": "year", "savant_pitcher_extra_2015_2025.parquet": "year",
    "mlb_hitting_2015_2025.parquet": "season", "mlb_hitting_splits_2015_2025.parquet": "season",
    "mlb_pitching_2015_2025.parquet": "season", "mlb_pitching_splits_2015_2025.parquet": "season",
    "mlb_fielding_2015_2025.parquet": "season", "savant_oaa_2015_2025.parquet": "year",
    "bwar_bat_player_season.parquet": "season", "bwar_pitch_player_season.parquet": "season",
}
LABEL_COLS = {
    "hitting_woba": ("hitter_seasons", ["woba", "pa"]),
    "pitching_fip": ("pitcher_seasons", ["fip", "ip", "starter_role", "k_bb_pct", "era"]),
    "baserunning_rv": ("baserunning_seasons", ["br_rv_rate", "br_rv", "br_rv_per_600pa", "pa"]),
    "defense_rv": ("defense_seasons", ["def_rv_rate", "def_rv", "def_inn"]),
    "overall_war": ("war_hitter_seasons", ["war_rate", "war", "pa"]),
    "pitcher_war": ("war_pitcher_seasons", ["war_rate", "war", "ip", "starter_role"]),
}


def _season_col(df: pd.DataFrame, preferred: str) -> str:
    for c in (preferred, "season", "year", "year_ID", "Season"):
        if c in df.columns:
            return c
    raise KeyError(f"no season column among {list(df.columns)[:20]}")


def build(year: int, raw_source: Path) -> Path:
    iso = W / "sloan2027" / "holdout2026" / f"iso_{year}"
    if iso.exists():
        shutil.rmtree(iso)
    (iso / "raw").mkdir(parents=True)
    (iso / "processed").mkdir()
    shutil.copytree(W / "data" / "external", iso / "external")
    shutil.copy2(W / "data" / "raw" / "chadwick_people.parquet", iso / "raw" / "chadwick_people.parquet")
    for name, scol in RAW_FILES.items():
        src = raw_source / name
        if not src.exists():
            print(f"WARN missing raw {name}")
            continue
        df = pd.read_parquet(src)
        c = _season_col(df, scol)
        part = df[pd.to_numeric(df[c], errors="coerce") == year]
        part.to_parquet(iso / "raw" / name, index=False)
        print(f"raw {name}: {len(part)} rows for {year}")

    import psl.config as cfg
    cfg.DATA_RAW, cfg.DATA_PROCESSED, cfg.DATA_EXTERNAL = iso / "raw", iso / "processed", iso / "external"
    from psl.data import assemble as A  # noqa: E402  (imports after redirect)
    from psl.data import assemble_components as AC  # noqa: E402
    assert A.DATA_RAW == iso / "raw" and AC.DATA_PROCESSED == iso / "processed"

    hitters, pitchers = A.assemble_hitters(), A.assemble_pitchers()
    hitters.to_parquet(iso / "processed" / "hitter_seasons.parquet", index=False)
    pitchers.to_parquet(iso / "processed" / "pitcher_seasons.parquet", index=False)
    br, _ = AC.build_baserunning_panel()
    br.to_parquet(iso / "processed" / "baserunning_seasons.parquet", index=False)
    # Canonical build_defense_panel assumes Statcast play files exist (it reads the play-derived
    # `epcaa` column unconditionally). Play-derived columns are FEATURES, not labels; the label
    # (BRef fielding+catcher runs per 1,000 innings) does not use them. Supply an all-NaN
    # reconstruction so the unchanged label code path runs without play files.
    ids = hitters[["mlbam_id", "season"]].drop_duplicates()
    stub = ids.assign(epcaa=float("nan"), def_rv_epcaa=float("nan"), epcaa_rate=float("nan"), def_opp=float("nan"))
    AC.load_plays = lambda years=None: pd.DataFrame({"_stub": [1]})
    AC.reconstruct_defense = lambda plays: stub
    de = AC.build_defense_panel()
    de.to_parquet(iso / "processed" / "defense_seasons.parquet", index=False)
    wh, wp = AC.build_war_hitter_panel(), AC.build_war_pitcher_panel()
    wh.to_parquet(iso / "processed" / "war_hitter_seasons.parquet", index=False)
    wp.to_parquet(iso / "processed" / "war_pitcher_seasons.parquet", index=False)

    frames = []
    for sid, (stem, cols) in LABEL_COLS.items():
        d = pd.read_parquet(iso / "processed" / f"{stem}.parquet")
        d = d[pd.to_numeric(d["season"], errors="coerce") == year]
        keep = [c for c in cols if c in d.columns]
        part = d[["mlbam_id", "season", *keep]].copy()
        part.insert(0, "study_id", sid)
        frames.append(part)
    out = pd.concat(frames, ignore_index=True)
    out.to_parquet(iso / f"labels_{year}.parquet", index=False)
    print("labels:", out.groupby("study_id").size().to_dict())
    return iso / f"labels_{year}.parquet"


if __name__ == "__main__":
    build(int(sys.argv[1]), Path(sys.argv[2]))
