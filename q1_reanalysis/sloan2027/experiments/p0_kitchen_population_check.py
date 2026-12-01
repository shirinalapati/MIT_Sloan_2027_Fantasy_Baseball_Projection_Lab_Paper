"""P0 evidence: rows used by the published selective vs kitchen-sink comparison, per fold."""
import json, sys
from pathlib import Path
import pandas as pd
W = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(W / "src"))
from psl.components import studies
from psl.models.baselines import evaluate_features
from psl.admission.run import _evaluate_trainonly_imputed
REP = W / "sloan2027" / "results" / "p0_repro" / "artifacts"
rows = []
for sid, spec in studies().items():
    if sid == "pitching_kbb": continue
    j = json.loads((REP / f"kitchen_sink_comparison_{sid}.json").read_text())
    s = pd.read_parquet(spec.sample_path)
    if spec.weight_col: s = s.copy(); s["model_weight"] = pd.to_numeric(s[spec.weight_col], errors="coerce")
    feats = j["admitted_audit_features"]
    adm = evaluate_features(s, feats, spec.target)
    kitchen = [c for c in dict.fromkeys([*spec.baseline, *[f.name for f in spec.features if f.role == "skill"]]) if c in s.columns and pd.api.types.is_numeric_dtype(s[c]) and s[c].notna().mean() >= 0.05]
    kit = _evaluate_trainonly_imputed(s, kitchen, spec.target)
    a = adm["folds"].set_index("test_year")["n"]; k = kit["folds"].set_index("test_year")["n"]
    rows.append({"study": sid, "selective_features": len(feats), "kitchen_features": kit["n_features"],
                 "selective_test_rows_total": int(a.sum()), "kitchen_test_rows_total": int(k.sum()),
                 "rows_dropped_by_selective_complete_case": int(k.sum() - a.sum()),
                 "pct_dropped": round(100 * (k.sum() - a.sum()) / k.sum(), 1),
                 "selective_includes_hardcoded_list": sid == "hitting_woba",
                 "bootstrap_rows_common": j["bootstrap"].get("n")})
df = pd.DataFrame(rows); df.to_csv(W / "sloan2027" / "audits" / "kitchen_sink_population_check.csv", index=False); print(df.to_string())
