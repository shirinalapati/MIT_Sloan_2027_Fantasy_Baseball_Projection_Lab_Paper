"""TQ step 6: player cases by the declared selection procedure (protocol §12).

Per target, from pooled 2021-2025 test rows (accuracy cohort), comparing C (direct) with A (BF):
  (i)  the largest reduction and the largest increase in absolute error  -> 'extreme (chosen for illustration)'
  (ii) two rows at random (seed 42) among rows whose forecast moved by more than 0.01 units -> 'random'
  (iii) the row at the median absolute forecast shift -> 'median shift'
Each case lists the lead process metric fixed a priori by mechanism (HR: exit velocity; SB: sprint speed; ERA and WHIP:
strikeout rate) with its pool percentile in the feature season, plus every admitted metric for that window.

Output: results/player_forecasts/direct_target_cases.csv (derived predictions + public season stats for 24 rows only)
"""
from __future__ import annotations

import numpy as np
import pandas as pd

import tq_lib as Q

LEAD = {"hr": ("ev", "average exit velocity (mph)"), "sb": ("sprint_speed", "sprint speed (ft/s)"),
        "era": ("k_pct", "strikeout rate"), "whip": ("k_pct", "strikeout rate")}
MECH = {"hr": "Harder contact (exit velocity) and expected power (xwOBA/xISO) move the HR forecast beyond HR history and projected PA.",
        "sb": "Sprint speed moves the SB forecast beyond SB history, attempts and projected opportunities (admitted from the 2023 window on).",
        "era": "Strikeout and K-BB% skill (plus pitch traits) move the ERA forecast toward what the pitcher's skills imply rather than last year's ERA.",
        "whip": "Strikeout, called-strike/whiff and strike-throwing rates move the WHIP forecast toward the walks and hits the skills imply."}
MISSES = {"hr": "It does not know about injuries, lineup changes, park moves or a new swing.",
          "sb": "It does not know about managerial green lights, lineup slot or injuries; steals also depend on attempts, which speed only partly predicts.",
          "era": "It ignores defense behind the pitcher, sequencing, park and luck on balls in play.",
          "whip": "Hits on balls in play (BABIP) are noisy and depend on defense; the forecast cannot see them in advance."}


def main():
    P = pd.read_parquet(Q.LOCAL / "predictions.parquet")
    sets = pd.read_csv(Q.RESULTS / "direct_selected_sets.csv").fillna({"selected": ""})
    rng = np.random.default_rng(Q.SEED)
    out = []
    for t in Q.TARGETS:
        grp = Q.GROUP[t]
        s = Q.load_sample(grp)
        d = P[(P.target == t) & P.window_T.isin(Q.OUTER) & P.model_id.isin(["A", "C"])]
        W = d.pivot_table(index=["window_T", "mlbam_id", "season"], columns="model_id", values="pred").reset_index()
        W = W.merge(d[d.model_id == "A"][["window_T", "mlbam_id", "season", "y"]], on=["window_T", "mlbam_id", "season"])
        W = W[W.y.notna()].reset_index(drop=True)
        W["shift"] = W.C - W.A
        W["abs_err_change"] = (W.y - W.C).abs() - (W.y - W.A).abs()
        moved = W[W["shift"].abs() > 0.01]
        picks = [(W.abs_err_change.idxmin(), "extreme (largest error reduction; chosen for illustration)"),
                 (W.abs_err_change.idxmax(), "extreme (largest error increase; chosen for illustration)")]
        for i in rng.choice(moved.index.to_numpy(), size=2, replace=False):
            picks.append((int(i), "random draw (seed 42) among rows whose forecast moved > 0.01"))
        med = (W["shift"].abs() - W["shift"].abs().median()).abs().idxmin()
        picks.append((med, "median absolute forecast shift"))
        lead, lead_label = LEAD[t]
        for idx, why in picks:
            r = W.loc[idx]
            row = s[(s.mlbam_id == r.mlbam_id) & (s.season == r.season)].iloc[0]
            pool = s[s.season == r.season]
            S = [x for x in sets[(sets.target == t) & (sets.window_T == r.window_T)].selected.iloc[0].split(",") if x]
            pct = float((pool[lead] < row[lead]).mean() * 100) if pd.notna(row[lead]) else np.nan
            out.append({"target": t, "selection": why, "player": row.get("full_name") or row.get("name"), "mlbam_id": int(r.mlbam_id),
                        "feature_season": int(r.season), "outcome_season": int(r.season) + 1,
                        "lead_metric": lead_label, "lead_metric_value": float(row[lead]) if pd.notna(row[lead]) else np.nan,
                        "lead_metric_pool_percentile": round(pct, 0) if pd.notna(pct) else np.nan,
                        "admitted_metrics_in_window": ",".join(S) if S else "(none admitted; C = A)",
                        "history_context": (f"HR {row.hr_t:.0f} in {int(r.season)}, Marcel-style HR/PA {row.hr_rate_m3:.3f}" if t == "hr" else
                                            f"SB {row.sb_t:.0f} in {int(r.season)}, Marcel-style SB per opportunity {row.sb_opp_rate_m3:.3f}" if t == "sb" else
                                            f"ERA {row.era_t:.2f} over {row.ip_t:.1f} IP in {int(r.season)}" if t == "era" else
                                            f"WHIP {row.whip_t:.2f} over {row.ip_t:.1f} IP in {int(r.season)}"),
                        "baseline_forecast": float(r.A), "direct_forecast": float(r.C), "realised": float(r.y),
                        "signed_shift": float(r["shift"]), "abs_error_baseline": float(abs(r.y - r.A)), "abs_error_direct": float(abs(r.y - r.C)),
                        "signed_change_abs_error": float(r.abs_err_change), "helped": bool(r.abs_err_change < 0),
                        "unit": Q.UNITS[t], "mechanism": MECH[t], "what_it_misses": MISSES[t],
                        "repeated_player_note": ""})
    D = pd.DataFrame(out)
    rep = D.groupby("mlbam_id").size()
    D["repeated_player_note"] = D.mlbam_id.map(lambda i: f"player appears {rep[i]} times in this table (repeated observations, not independent cases)" if rep[i] > 1 else "")
    (Q.RESULTS / "player_forecasts").mkdir(exist_ok=True)
    D.to_csv(Q.RESULTS / "player_forecasts" / "direct_target_cases.csv", index=False)
    print(D[["target", "selection", "player", "feature_season", "baseline_forecast", "direct_forecast", "realised", "signed_change_abs_error", "lead_metric_value", "lead_metric_pool_percentile"]].round(2).to_string(index=False))


if __name__ == "__main__":
    main()
