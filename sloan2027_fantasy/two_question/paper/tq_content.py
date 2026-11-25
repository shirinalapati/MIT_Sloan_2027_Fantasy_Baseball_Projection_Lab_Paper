"""Getters for Research Question 2 numbers printed in the two-question manuscript.

Every value is read from a committed result file at build time and logged (with result id, source file, row query,
estimator, years, population, unit, interval definition, multiplicity scope and evidence tier) into build_manuscript.CLAIMS.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

TQ = Path(__file__).resolve().parents[1]
REPO = TQ.parents[1]
R = TQ / "results"
DD = TQ / "data"
import sys  # noqa: E402

sys.path.insert(0, str(REPO / "sloan2027_fantasy" / "paper"))
from build_manuscript import CLAIMS, m  # noqa: E402

REL = lambda p: str(Path(p).relative_to(REPO))  # noqa: E731
F_CMP, F_UNITS, F_R26 = R / "nested_target_model_comparisons.csv", R / "units_interpretation.csv", R / "retrospective_2026.csv"
F_SETS, F_EVAL, F_ELIG = R / "direct_selected_sets.csv", R / "direct_feature_evaluations.csv", DD / "metric_target_eligibility.csv"
F_COH, F_ATT, F_DEC, F_DECS = DD / "cohort_manifest.csv", R / "attrition.csv", R / "decision_value.csv", R / "decision_value_summary.csv"
F_CASES, F_POST, F_PY = R / "player_forecasts" / "direct_target_cases.csv", R / "posthoc_history_derivative.csv", R / "per_year.csv"
F_UNC, F_SPECS = R / "uncertainty.csv", R / "model_specs.csv"

cmp = pd.read_csv(F_CMP)
units = pd.read_csv(F_UNITS)
r26 = pd.read_csv(F_R26)
sets = pd.read_csv(F_SETS).fillna({"selected": ""})
evals = pd.read_csv(F_EVAL)
elig = pd.read_csv(F_ELIG)
coh = pd.read_csv(F_COH)
att = pd.read_csv(F_ATT)
dec = pd.read_csv(F_DEC)
decs = pd.read_csv(F_DECS)
cases = pd.read_csv(F_CASES)
post = pd.read_csv(F_POST)
unc = pd.read_csv(F_UNC)
specs = pd.read_csv(F_SPECS)

TARGETS = ["hr", "sb", "era", "whip"]
TL = {"hr": "HR", "sb": "SB", "era": "ERA", "whip": "WHIP"}
UNIT = {"hr": "home runs", "sb": "stolen bases", "era": "earned runs per 9 IP", "whip": "walks + hits per IP"}
UFMT = {"hr": ".2f", "sb": ".2f", "era": ".3f", "whip": ".3f"}
POP = {"hr": "hitters with >=150 PA in feature season; non-returners scored 0", "sb": "hitters with >=150 PA in feature season; non-returners scored 0",
       "era": "pitchers meeting the FIP IP rule in feature season; accuracy cohort IP>=20 in outcome season",
       "whip": "pitchers meeting the FIP IP rule in feature season; accuracy cohort IP>=20 in outcome season"}
TIER_NEW = "4: new retrospective direct fantasy-target evaluation (2021-2025)"


def log(value: str, src: Path, sec: str, **meta) -> str:
    CLAIMS.append({"section": sec, "value_as_printed": value, "source_artifact": REL(src), **meta})
    return value


def _f(x: float, nd: int) -> str:
    out = f"{x:+.{nd}f}"
    return out[1:] if float(out) == 0 else out


def crow(t: str, comparison: str, variant: str = "main") -> pd.Series:
    d = cmp[(cmp.target == t) & (cmp.comparison == comparison) & (cmp.variant == variant)]
    assert len(d) == 1, (t, comparison, variant, len(d))
    return d.iloc[0]


def cpct(t: str, comparison: str, sec: str, variant: str = "main", nd: int = 1, brackets: bool = True) -> str:
    r = crow(t, comparison, variant)
    s = m(f"{_f(r.delta_pct, nd)}% [{_f(r.ci_low_pct, nd)}, {_f(r.ci_high_pct, nd)}]" if brackets else f"{_f(r.delta_pct, nd)}%")
    return log(s, F_CMP, sec, result_id=f"Q2:{t}:{comparison}:{variant}", query=f"target=={t} & comparison=={comparison} & variant=={variant}",
               estimator="tuned ridge (inner chronological folds)" if "|alpha1" not in comparison else "ridge alpha=1", years="2021-2025 pooled",
               population=POP[t], unit="% of second model's RMSE", estimate=r.delta_pct, ci_definition=r.ci_type, multiplicity=r.adjustment,
               tier=TIER_NEW if r.family in ("primary", "secondary") else f"{TIER_NEW} ({r.family})", validation="computed from source at build time")


def cval(t: str, comparison: str, field: str, fmt: str, sec: str, variant: str = "main", scale: float = 1.0) -> str:
    r = crow(t, comparison, variant)
    v = r[field] * scale
    return log(m(format(v, fmt)), F_CMP, sec, result_id=f"Q2:{t}:{comparison}:{variant}:{field}", query=f"target=={t} & comparison=={comparison}; column {field}",
               years="2021-2025 pooled", population=POP[t], estimate=float(v), tier=TIER_NEW, multiplicity=r.adjustment, validation="computed from source at build time")


def pholm(t: str, comparison: str, sec: str) -> str:
    r = crow(t, comparison)
    s = "< 0.001" if r.p_adj < 0.001 else f"{r.p_adj:.3f}"
    return log(s, F_CMP, sec, result_id=f"Q2:{t}:{comparison}:p_adj", query=f"target=={t} & comparison=={comparison}; p_adj", estimate=float(r.p_adj),
               multiplicity=r.adjustment, tier=TIER_NEW, validation="computed from source at build time")


def urow(t: str, comparison: str) -> pd.Series:
    d = units[(units.target == t) & (units.comparison == comparison)]
    assert len(d) == 1
    return d.iloc[0]


def uval(t: str, comparison: str, field: str, fmt: str, sec: str, scale: float = 1.0) -> str:
    v = urow(t, comparison)[field] * scale
    return log(m(format(v, fmt)), F_UNITS, sec, result_id=f"Q2units:{t}:{comparison}:{field}", query=f"target=={t} & comparison=={comparison}; {field}",
               years="2021-2025 pooled", population=POP[t], unit=UNIT[t] if "share" not in field else "share of player-seasons", estimate=float(v),
               tier=TIER_NEW, validation="computed from source at build time")


def rmse_arrow(t: str, comparison: str, sec: str) -> str:
    u = urow(t, comparison)
    f = UFMT[t]
    return log(m(f"{u.rmse_b:{f}} → {u.rmse_a:{f}}"), F_UNITS, sec, result_id=f"Q2units:{t}:{comparison}:rmse", unit=UNIT[t],
               query=f"target=={t} & comparison=={comparison}; rmse_b, rmse_a", years="2021-2025 pooled", population=POP[t], tier=TIER_NEW,
               validation="computed from source at build time")


def mae_arrow(t: str, comparison: str, sec: str) -> str:
    u = urow(t, comparison)
    f = UFMT[t]
    return log(m(f"{u.mae_b:{f}} → {u.mae_a:{f}}"), F_UNITS, sec, result_id=f"Q2units:{t}:{comparison}:mae", unit=UNIT[t],
               query=f"target=={t} & comparison=={comparison}; mae_b, mae_a", years="2021-2025 pooled", population=POP[t], tier=TIER_NEW,
               validation="computed from source at build time")


def r26pct(t: str, comparison: str, sec: str, nd: int = 1) -> str:
    d = r26[(r26.target == t) & (r26.comparison == comparison)].iloc[0]
    s = m(f"{_f(d.delta_pct, nd)}% [{_f(d.ci_low_pct, nd)}, {_f(d.ci_high_pct, nd)}]")
    return log(s, F_R26, sec, result_id=f"Q2-2026:{t}:{comparison}", query=f"target=={t} & comparison=={comparison}", years="2026 (retrospective)",
               population=POP[t], unit="% of second model's RMSE", estimate=float(d.delta_pct), ci_definition=d.ci_type, multiplicity="none; no p-value reported",
               tier="5: retrospective 2026 direct-target check (exploratory)", validation="computed from source at build time")


def postpct(t: str, comparison: str, sec: str, nd: int = 1) -> str:
    d = post[(post.target == t) & (post.comparison == comparison)].iloc[0]
    s = m(f"{_f(d.delta_pct, nd)}% [{_f(d.ci_low_pct, nd)}, {_f(d.ci_high_pct, nd)}]")
    return log(s, F_POST, sec, result_id=f"Q2-posthoc:{t}:{comparison}", query=f"target=={t} & comparison=={comparison}", years="2021-2025 pooled",
               population=POP[t], estimate=float(d.delta_pct), multiplicity="none (post hoc, unadjusted)", tier="6: exploratory / post hoc",
               validation="computed from source at build time")


def n_evaluated(t: str | None = None) -> int:
    d = elig[elig.status == "evaluated"]
    return int(len(d) if t is None else (d.target == t).sum())


def selected(t: str, T: int) -> list[str]:
    return [x for x in sets[(sets.target == t) & (sets.window_T == T)].selected.iloc[0].split(",") if x]


def admitted_counts(t: str) -> pd.Series:
    """Number of windows (2021-2026) in which each metric was admitted."""
    rows = []
    for T in range(2021, 2027):
        rows += selected(t, T)
    return pd.Series(rows).value_counts() if rows else pd.Series(dtype=int)


def decision(group: str, policy: str) -> pd.Series:
    return decs[(decs.group == group) & (decs.policy == policy)].iloc[0]


def dval(group: str, policy: str, field: str, fmt: str, sec: str) -> str:
    v = decision(group, policy)[field]
    return log(m(format(v, fmt)), F_DECS, sec, result_id=f"Q2decision:{group}:{policy}:{field}", query=f"group=={group} & policy=={policy}; {field}",
               years="2021-2025 (season-level)", estimate=float(v), tier="7: illustrative selection-ranking exercise", validation="computed from source at build time")


def coh_rows(group: str) -> pd.DataFrame:
    return coh[(coh.player_group == group) & coh.outcome_season.between(2021, 2025)]


def logv(value: str, src: Path, sec: str, rid: str, **meta) -> str:
    return log(value, src, sec, result_id=rid, validation="computed from source at build time", **meta)
