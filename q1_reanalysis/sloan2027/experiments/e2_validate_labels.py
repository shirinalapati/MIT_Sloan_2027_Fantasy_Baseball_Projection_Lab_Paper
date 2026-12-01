"""E2 gate: rebuilt season-Y labels must equal canonical y_* on (Y-1) sample rows (protocol §6)."""
import sys
from pathlib import Path
import numpy as np, pandas as pd
W = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(W / "src"))
from psl.components import studies
Y = int(sys.argv[1]) if len(sys.argv) > 1 else 2025
lab = pd.read_parquet(W / f"sloan2027/holdout2026/iso_{Y}/labels_{Y}.parquet")
TARGET_SRC = {"hitting_woba": ("y_woba", "woba"), "pitching_fip": ("y_fip", "fip"), "baserunning_rv": ("y_br_rv_rate", "br_rv_rate"),
              "defense_rv": ("y_def_rv_rate", "def_rv_rate"), "overall_war": ("y_war_rate", "war_rate"), "pitcher_war": ("y_war_rate", "war_rate")}
rows = []
for sid, (ycol, src) in TARGET_SRC.items():
    s = pd.read_parquet(studies()[sid].sample_path)
    s = s[s.season == Y - 1][["mlbam_id", ycol]]
    l = lab[lab.study_id == sid][["mlbam_id", src]].drop_duplicates("mlbam_id")
    m = s.merge(l, on="mlbam_id", how="left")
    diff = (m[ycol] - m[src]).abs()
    rows.append({"study": sid, "sample_rows_Y-1": len(s), "label_found": int(m[src].notna().sum()),
                 "exact_match(|d|<1e-9)": int((diff < 1e-9).sum()), "max_abs_diff": float(diff.max()) if diff.notna().any() else np.nan})
out = pd.DataFrame(rows); print(out.to_string(index=False))
out.to_csv(W / f"sloan2027/audits/e2_label_validation_{Y}.csv", index=False)
ok = (out["exact_match(|d|<1e-9)"] == out["sample_rows_Y-1"]).all()
print("VALIDATION", "PASSED" if ok else "FAILED")
