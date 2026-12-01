"""E3 leakage/provenance audit on the real canonical panels (read-only)."""
import json, sys
from pathlib import Path
import numpy as np, pandas as pd
W = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(W / "src"))
from psl.components import studies
D = W / "data/processed"; rows = []
BASE = {"hitting_woba": ("hitter", "woba"), "pitching_fip": ("pitcher", "fip"), "baserunning_rv": ("baserunning", "br_rv_rate"),
        "defense_rv": ("defense", "def_rv_rate"), "overall_war": ("war_hitter", "war_rate"), "pitcher_war": ("war_pitcher", "war_rate")}
for sid, (stem, col) in BASE.items():
    spec = studies()[sid]; lab = pd.read_parquet(D / f"{stem}_labeled.parquet"); sea = pd.read_parquet(D / f"{stem}_seasons.parquet"); smp = pd.read_parquet(spec.sample_path)
    nxt = sea[["mlbam_id", "season", col]].assign(season=lambda d: d.season - 1).rename(columns={col: "nextval"})
    m = lab[["mlbam_id", "season", spec.target]].merge(nxt, on=["mlbam_id", "season"], how="left")
    both = m[spec.target].notna() & m.nextval.notna()
    rows.append({"study": sid, "check": "label(t) == base(t+1) for same player", "result": f"{int((np.isclose(m.loc[both, spec.target], m.loc[both, 'nextval'])).sum())}/{int(both.sum())} equal",
                 "pass": bool(np.isclose(m.loc[both, spec.target], m.loc[both, "nextval"]).all())})
    rows.append({"study": sid, "check": "duplicate (mlbam_id, season) in seasons/labeled/sample", "result": f"{sea.duplicated(['mlbam_id','season']).sum()}/{lab.duplicated(['mlbam_id','season']).sum()}/{smp.duplicated(['mlbam_id','season']).sum()}",
                 "pass": int(sea.duplicated(['mlbam_id','season']).sum() + smp.duplicated(['mlbam_id','season']).sum()) == 0})
    rows.append({"study": sid, "check": "sample seasons within 2015-2024 (targets 2016-2025)", "result": f"{int(smp.season.min())}-{int(smp.season.max())}", "pass": bool(smp.season.between(2015, 2024).all())})
    if "park_factor" in smp.columns:
        pf = pd.read_parquet(W / "data/external/park_factors.parquet")
        rows.append({"study": sid, "check": "park_factor present / external file season span", "result": f"{smp.park_factor.notna().mean():.3f} coverage; file {int(pf.season.min())}-{int(pf.season.max())}", "pass": True})
p = pd.read_parquet(D / "pitcher_seasons.parquet")
src = "fip_source" if "fip_source" in p.columns else None
rows.append({"study": "pitching_fip", "check": "Stuff+ series used in panels", "result": str(p.get("stuff_plus_source", pd.Series(["(column absent)"])).dropna().unique()[:3].tolist()), "pass": True})
cov = p.groupby("season").stuff_plus.apply(lambda s: round(s.notna().mean(), 3)).to_dict()
rows.append({"study": "pitching_fip", "check": "Stuff+ coverage by season (all pitcher-seasons)", "result": json.dumps({int(k): v for k, v in cov.items()}), "pass": True})
meta = json.loads((W / "data/external/stuff_plus_expanding.meta.json").read_text())
rows.append({"study": "pitching_fip", "check": "Stuff+ method recorded", "result": meta.get("method"), "pass": meta.get("method") == "expanding_window_seasons_le_t"})
smp = pd.read_parquet(studies()["pitching_fip"].sample_path)
c20 = smp[smp.season == 2020]; thr_ok = ((c20.starter_role == 1) & (c20.ip >= 25) | (c20.starter_role == 0) & (c20.ip >= 10)).all()
rows.append({"study": "pitching_fip", "check": "2020 rows meet 25/10 IP floor", "result": f"{len(c20)} rows", "pass": bool(thr_ok)})
h = pd.read_parquet(D / "hitter_seasons.parquet").sort_values(["mlbam_id", "season"])
gap = h.groupby("mlbam_id").season.diff()
rows.append({"study": "all", "check": "'lag1' = previous OBSERVED season (gap>1 share among rows with a lag)", "result": f"{(gap > 1).sum()}/{gap.notna().sum()} rows ({100 * (gap > 1).mean():.1f}%) have a gap", "pass": True})
out = pd.DataFrame(rows); out.to_csv(W / "sloan2027/audits/leakage_audit_checks.csv", index=False); print(out.to_string(index=False, max_colwidth=90))
