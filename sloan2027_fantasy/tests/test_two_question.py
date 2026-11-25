"""Invariants of the committed two-question (direct fantasy-target) results. Runs without PSL_ROOT: it reads only committed files."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest

TQ = Path(__file__).resolve().parents[1] / "two_question"
REPO = TQ.parents[1]


@pytest.fixture(scope="module")
def cmp_():
    return pd.read_csv(TQ / "results" / "nested_target_model_comparisons.csv")


def test_twelve_primary_comparisons_holm_adjusted(cmp_):
    prim = cmp_[(cmp_.family == "primary") & (cmp_.variant == "main")]
    assert len(prim) == 12
    assert set(prim.comparison) == {"C vs A", "B vs A", "C vs B"}
    assert set(prim.target) == {"hr", "sb", "era", "whip"}
    assert (prim.p_adj >= prim.p_two_sided - 1e-12).all()  # Holm never lowers a p-value
    assert prim.adjustment.str.contains("Holm").all()
    assert ((prim.ci_low_pct <= prim.delta_pct) & (prim.delta_pct <= prim.ci_high_pct)).all()


def test_verdicts_follow_registered_rule(cmp_):
    d = cmp_[cmp_.family.isin(["primary", "secondary"]) & (cmp_.variant == "main")]
    for _, r in d.iterrows():
        expected = ("adds information (player level)" if r.delta_rmse < 0 else "worse (player level)") if r.p_adj < 0.05 else "no detectable difference"
        assert r.verdict == expected, (r.target, r.comparison)


def test_2026_rows_have_no_p_values():
    r26 = pd.read_csv(TQ / "results" / "retrospective_2026.csv")
    assert r26.p_value.astype(str).str.startswith("not reported").all()
    app = json.loads((REPO / "app" / "public" / "data" / "direct_targets.json").read_text())
    assert all(r["p_value"] is None for r in app["retrospective_2026"])


def test_eligibility_counts_and_separation_from_original_208():
    e = pd.read_csv(TQ / "data" / "metric_target_eligibility.csv")
    ev = e[e.status == "evaluated"]
    assert ev.groupby("target").size().to_dict() == {"era": 58, "hr": 49, "sb": 36, "whip": 58}
    assert len(ev) == 201  # new evaluations, never added to the original 208
    assert not ev.metric.str.startswith("y_").any()
    bf = pd.read_csv(TQ / "data" / "target_registry_new.csv").set_index("target").baseline_BF.str.split(",")
    for t, feats in bf.items():
        assert not set(ev[ev.target == t].metric) & set(feats), f"baseline member evaluated as candidate for {t}"


def test_player_cases_signs_and_units():
    c = pd.read_csv(TQ / "results" / "player_forecasts" / "direct_target_cases.csv")
    assert len(c) == 20 and c.groupby("target").size().eq(5).all()
    assert (c.helped == (c.signed_change_abs_error < 0)).all()
    recomputed = (c.realised - c.direct_forecast).abs() - (c.realised - c.baseline_forecast).abs()
    assert (recomputed - c.signed_change_abs_error).abs().max() < 1e-9


def test_claims_ledger_has_no_mismatch():
    L = pd.read_csv(TQ / "audits" / "claims_to_evidence.csv")
    assert len(L) > 700
    assert not L.validation_status.astype(str).str.contains("MISMATCH").any()
    assert (L.validation_status == "re-derived: match").sum() >= 100


def test_leakage_audit_passed():
    chk = pd.read_csv(TQ / "audits" / "leakage_checks.csv")
    assert len(chk) >= 9 and (chk.result == "pass").all()


def test_protocol_registered_before_results():
    amend = (TQ / "protocol" / "protocol_amendments.md").read_text()
    assert "91233dd" in amend and "post hoc" in amend.lower()
