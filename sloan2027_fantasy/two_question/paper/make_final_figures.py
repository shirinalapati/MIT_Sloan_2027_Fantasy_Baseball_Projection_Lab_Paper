"""Main-text figures added for the final submission (presentation only; no new analysis).

  fig_q_headline        Question 2 at a glance: two-step forecast (B), direct forecast (C) and a tuned all-candidate elastic net, each against the
                        category-history baseline (A), on ONE shared percent axis so that the small stolen-base gain is not visually inflated;
                        the retrospective 2026 direct-vs-baseline estimate is shown hollow. Native-unit RMSEs are printed beside each row.
  fig_q_typical_cases   The four declared "median absolute forecast shift" cases (one per category): history-only forecast, forecast after
                        the admitted metrics, and the realised outcome on a native-unit axis that is at least two baseline RMSEs wide.

Every plotted value is read from committed result files and written to two_question/figures/data/<figure>.csv.
Run: python sloan2027_fantasy/two_question/paper/make_final_figures.py
"""
from __future__ import annotations

from pathlib import Path

import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

TQ = Path(__file__).resolve().parents[1]
R = TQ / "results"
OUT = TQ / "figures"
DATA = OUT / "data"
DATA.mkdir(parents=True, exist_ok=True)

BLUE, ORANGE, GREEN, VIOLET = "#2a78d6", "#eb6834", "#1a8a5f", "#6250d6"
INK, INK2, MUTED, GRID, BASE = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7"
mpl.rcParams.update({"font.family": "Arial", "font.size": 9.5, "axes.titlesize": 9.5, "axes.titleweight": "bold", "axes.labelsize": 9.5,
                     "xtick.labelsize": 9, "ytick.labelsize": 9, "legend.fontsize": 8.8, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": BASE, "axes.linewidth": 0.8, "xtick.color": INK2, "ytick.color": INK2, "axes.labelcolor": INK, "text.color": INK,
                     "grid.color": GRID, "grid.linewidth": 0.6, "savefig.dpi": 300, "pdf.fonttype": 42, "svg.fonttype": "none",
                     "axes.titlelocation": "left", "legend.frameon": False, "axes.unicode_minus": True})

TARGETS = ["hr", "sb", "era", "whip"]
NAME = {"hr": "Home runs (HR)", "sb": "Stolen bases (SB)", "era": "Earned-run average (ERA)", "whip": "WHIP (walks + hits per inning)"}
UNIT = {"hr": "HR", "sb": "SB", "era": "ER/9", "whip": "WHIP"}
SHORT = {"hr": "Home runs", "sb": "Stolen bases", "era": "ERA", "whip": "WHIP"}
FMT = {"hr": "{:.2f}", "sb": "{:.2f}", "era": "{:.3f}", "whip": "{:.3f}"}
CASE_FMT = {"hr": "{:.1f}", "sb": "{:.1f}", "era": "{:.2f}", "whip": "{:.3f}"}

cmp = pd.read_csv(R / "nested_target_model_comparisons.csv")
r26 = pd.read_csv(R / "retrospective_2026.csv")
cases = pd.read_csv(R / "player_forecasts" / "direct_target_cases.csv")


def m(s: str) -> str:
    return s.replace("-", "−")


def row(t: str, comparison: str) -> pd.Series:
    d = cmp[(cmp.target == t) & (cmp.comparison == comparison) & (cmp.variant == "main")]
    assert len(d) == 1, (t, comparison)
    return d.iloc[0]


def save(fig, name: str) -> None:
    for ext in ("png", "pdf"):
        fig.savefig(OUT / f"{name}.{ext}", bbox_inches="tight", facecolor="white")
    plt.close(fig)


def fig_headline() -> None:
    series = [("B vs A", "Two-step: Question 1 forecast added (B vs A)", VIOLET, "s", True),
              ("C vs A", "Direct: selected statistics added (C vs A)", BLUE, "o", True),
              ("KS_enet vs A", "Tuned elastic net, all candidates (descriptive)", GREEN, "^", True),
              ("2026 C vs A", "Direct vs baseline, 2026 (retrospective, exploratory)", ORANGE, "o", False)]
    fs = 10.5
    fig, ax = plt.subplots(figsize=(6.5, 4.35))
    rows, ytick, ylab = [], [], []
    step, gap = 0.34, 0.95
    for i, t in enumerate(TARGETS):
        y0 = (len(TARGETS) - 1 - i) * (len(series) * step + gap)
        for j, (cm, lab, col, mk, filled) in enumerate(series):
            y = y0 + (len(series) - 1 - j) * step
            if cm.startswith("2026"):
                d = r26[(r26.target == t) & (r26.comparison == "C vs A")].iloc[0]
            else:
                d = row(t, cm)
            est, lo, hi = d.delta_pct, d.ci_low_pct, d.ci_high_pct
            ax.errorbar(est, y, xerr=[[est - lo], [hi - est]], fmt=mk, ms=6, color=col, mfc=col if filled else "white", mec=col,
                        elinewidth=1.6, capsize=0, zorder=3)
            rows.append({"target": t, "series": cm, "estimate_pct": est, "ci_low_pct": lo, "ci_high_pct": hi})
        c = row(t, "C vs A")
        f = FMT[t]
        ytick.append(y0 + 1.5 * step)
        ylab.append(m(f"{SHORT[t]}\nRMSE {f.format(c.rmse_b)} → {f.format(c.rmse_a)}\n({c.delta_rmse:+.3f} {UNIT[t]})"))
        if i < len(TARGETS) - 1:
            ax.axhline(y0 - gap / 2 - 0.05, color=GRID, lw=0.8)
    ax.axvline(0, color=INK2, lw=1.0, zorder=1)
    ax.set_yticks(ytick)
    ax.set_yticklabels(ylab, fontsize=fs)
    ax.tick_params(axis="y", length=0)
    ax.set_xlim(-9.0, 3.8)
    ticks = [-8, -6, -4, -2, 0, 2]
    ax.set_xticks(ticks)
    ax.set_xticklabels([m(f"{v:+d}%") if v else "0" for v in ticks], fontsize=fs)
    ax.grid(axis="x")
    ax.set_xlabel("Change in forecast error vs the category-history baseline (% of RMSE)\nleft of zero = more accurate", fontsize=fs)
    handles = [plt.Line2D([], [], marker=mk, ls="-", color=col, mfc=col if filled else "white", mec=col, ms=6, lw=1.3, label=lab)
               for _, lab, col, mk, filled in series]
    ax.legend(handles=handles, loc="lower left", bbox_to_anchor=(-0.36, 1.0), ncol=2, fontsize=9.6, handlelength=1.5, columnspacing=1.0)
    save(fig, "fig_q_headline")
    pd.DataFrame(rows).to_csv(DATA / "fig_q_headline.csv", index=False)


def fig_typical_cases() -> None:
    sel = cases[cases.selection == "median absolute forecast shift"].set_index("target")
    fig, axes = plt.subplots(len(TARGETS), 1, figsize=(6.8, 5.2))
    out = []
    for ax, t in zip(axes, TARGETS):
        r = sel.loc[t]
        rmse_a = row(t, "C vs A").rmse_b  # baseline RMSE, used only to set an honest minimum axis width
        pts = [r.baseline_forecast, r.direct_forecast, r.realised]
        mid = (min(pts) + max(pts)) / 2
        half = max((max(pts) - min(pts)) / 2 * 1.35, rmse_a)
        lo = max(mid - half, 0.0) if t in ("hr", "sb") else mid - half
        ax.set_xlim(lo, lo + 2 * half)
        ax.set_ylim(-0.6, 0.6)
        ax.set_yticks([])
        ax.spines["left"].set_visible(False)
        ax.plot([r.baseline_forecast, r.direct_forecast], [0, 0], color=BASE, lw=2.4, zorder=1)
        ax.scatter([r.baseline_forecast], [0], s=46, facecolor="white", edgecolor=INK2, linewidth=1.3, zorder=3)
        ax.scatter([r.direct_forecast], [0], s=46, color=BLUE, zorder=4)
        ax.scatter([r.realised], [0], s=52, marker="D", color=ORANGE, zorder=2)
        cf = CASE_FMT[t]
        verdict = "smaller: the metrics helped" if r.helped else "larger: the metrics hurt"
        ax.set_title(f"{NAME[t]}: {r.player}, {int(r.feature_season)} → {int(r.outcome_season)}", fontsize=9.2, loc="left", pad=16)
        ax.text(0.0, 1.03, f"history-only {cf.format(r.baseline_forecast)} → with metrics {cf.format(r.direct_forecast)}; actual "
                           f"{cf.format(r.realised)}. Absolute error {cf.format(r.abs_error_baseline)} → {cf.format(r.abs_error_direct)} {UNIT[t]} ({verdict}).",
                transform=ax.transAxes, ha="left", va="bottom", fontsize=8.5, color=INK2)
        ax.tick_params(axis="x", labelsize=8.5)
        out.append({"target": t, "player": r.player, "feature_season": int(r.feature_season), "outcome_season": int(r.outcome_season),
                    "baseline_forecast": r.baseline_forecast, "direct_forecast": r.direct_forecast, "realised": r.realised,
                    "abs_error_baseline": r.abs_error_baseline, "abs_error_direct": r.abs_error_direct,
                    "abs_error_change_recomputed": abs(r.realised - r.direct_forecast) - abs(r.realised - r.baseline_forecast),
                    "signed_change_abs_error_file": r.signed_change_abs_error, "helped": bool(r.helped), "axis_min_half_width_rmse": rmse_a})
    handles = [plt.Line2D([], [], marker="o", ls="", mfc="white", mec=INK2, color=INK2, label="history-only forecast (A)"),
               plt.Line2D([], [], marker="o", ls="", color=BLUE, label="forecast after admitted metrics (C)"),
               plt.Line2D([], [], marker="D", ls="", color=ORANGE, label="actual next season")]
    fig.legend(handles=handles, loc="lower center", bbox_to_anchor=(0.5, -0.035), ncol=3, fontsize=8.6)
    fig.tight_layout(h_pad=1.6, rect=(0, 0.03, 1, 1))
    save(fig, "fig_q_typical_cases")
    d = pd.DataFrame(out)
    assert (abs(d.abs_error_change_recomputed - d.signed_change_abs_error_file) < 1e-9).all(), "case arithmetic does not reproduce"
    assert all((d.abs_error_change_recomputed < 0) == d.helped), "helped flag disagrees with the error change"
    d.to_csv(DATA / "fig_q_typical_cases.csv", index=False)


if __name__ == "__main__":
    fig_headline()
    fig_typical_cases()
    print("wrote fig_q_headline and fig_q_typical_cases to", OUT)
