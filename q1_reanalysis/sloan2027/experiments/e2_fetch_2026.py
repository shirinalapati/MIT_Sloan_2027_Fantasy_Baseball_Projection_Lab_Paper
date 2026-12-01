"""E2 step 2 (after frozen predictions were committed): fetch 2026 season tables needed for labels only.
Uses the canonical pull functions with DATA_RAW redirected to an isolated, git-ignored folder."""
import json, shutil, sys
from datetime import datetime, timezone
from pathlib import Path
W = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(W / "src"))
RAW = W / "sloan2027/holdout2026/raw_2026"; RAW.mkdir(parents=True, exist_ok=True)
import psl.config as cfg
cfg.DATA_RAW = RAW
from psl.data import pull as P, bwar as BW, assemble_components as AC
assert P.DATA_RAW == RAW and BW.DATA_RAW == RAW and AC.DATA_RAW == RAW
log = {"started": datetime.now(timezone.utc).isoformat(timespec="seconds")}
P.pull_savant_batters(seasons=[2026]); P.pull_savant_pitchers(seasons=[2026])
P.pull_mlb_group("hitting", seasons=[2026]); P.pull_mlb_group("pitching", seasons=[2026])
AC.SEASON_START = AC.SEASON_END = 2026
AC.pull_mlb_fielding(); AC.pull_oaa()
shutil.copy2(RAW / "mlb_fielding_2026_2026.parquet", RAW / "mlb_fielding_2015_2025.parquet")
shutil.copy2(RAW / "savant_oaa_2026_2026.parquet", RAW / "savant_oaa_2015_2025.parquet")
BW.SEASON_START = BW.SEASON_END = 2026
BW.player_season_batting_value(force=True); BW.player_season_pitching_value(force=True)
log["finished"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
log["files"] = {p.name: p.stat().st_size for p in sorted(RAW.glob("*.parquet"))}
(W / "sloan2027/results/holdout2026/fetch_log_2026.json").write_text(json.dumps(log, indent=2))
print(json.dumps(log, indent=1))
