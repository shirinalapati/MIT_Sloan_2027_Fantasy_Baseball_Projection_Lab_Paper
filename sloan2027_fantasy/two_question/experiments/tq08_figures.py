"""TQ figures for the two-question manuscript (same palette and typography as sloan2027_fantasy/figures/make_figures.py).
Every plotted value is also written to two_question/figures/data/*.csv.

  fig_q_two_questions      the two research questions and the three routes to a fantasy forecast (schematic)
  fig_q_direct_forest      direct admission vs baseline vs bridge for HR, SB, ERA, WHIP (pooled 2021-2025; 2026 hollow)
  fig_q_per_season         season-by-season change in error, 2021-2025 (+2026 exploratory)
  fig_q_cases              declared player cases: baseline -> direct forecast -> realised, in native units
  fig_q_decision           illustrative selection exercise: realised value vs the baseline ranking, per season
"""
from __future__ import annotations

import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

import tq_lib as Q  # noqa: E402

OUT = Q.TQ / "figures"
DATA = OUT / "data"
DATA.mkdir(parents=True, exist_ok=True)
BLUE, ORANGE, AQUA, YELLOW, MAGENTA, GREEN, VIOLET, RED = "#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"
INK, INK2, MUTED, GRID, BASE = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7"
mpl.rcParams.update({"font.family": "Arial", "font.size": 9, "axes.titlesize": 9, "axes.titleweight": "bold", "axes.labelsize": 9,
                     "xtick.labelsize": 8.5, "ytick.labelsize": 8.5, "legend.fontsize": 8.3, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.edgecolor": BASE, "axes.linewidth": 0.8, "xtick.color": INK2, "ytick.color": INK2,
                     "axes.labelcolor": INK, "text.color": INK, "grid.color": GRID, "grid.linewidth": 0.6, "savefig.dpi": 300,
                     "pdf.fonttype": 42, "svg.fonttype": "none", "axes.titlelocation": "left", "legend.frameon": False,
                     "axes.unicode_minus": True})
TL = {"hr": "Home runs (HR)", "sb": "Stolen bases (SB)", "era": "ERA", "whip": "WHIP"}
UNIT_SHORT = {"hr": "HR", "sb": "SB", "era": "ER/9", "whip": "(BB+H)/IP"}
CASE_TITLE = {"hr": "Home runs (season total)", "sb": "Stolen bases (season total)", "era": "ERA (earned runs per 9 IP)", "whip": "WHIP (walks + hits per IP)"}
FMT = {"hr": "{:.2f}", "sb": "{:.2f}", "era": "{:.3f}", "whip": "{:.3f}"}


def m(txt: str) -> str:
    return txt.replace("-", "−")


def save(fig, name):
    for ext in ("png", "pdf", "svg"):
        fig.savefig(OUT / f"{name}.{ext}", bbox_inches="tight", facecolor="white")
    plt.close(fig)


def fig_two_questions():
    fig, ax = plt.subplots(figsize=(6.8, 3.3))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 50)
    ax.axis("off")

    def box(x, y, w, h, title, body, edge, fill="#ffffff", dashed=False):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.4,rounding_size=1.2", linewidth=1.3, edgecolor=edge,
                                    facecolor=fill, linestyle="--" if dashed else "-"))
        ax.text(x + 1.0, y + h - 1.2, title, fontsize=8.0, fontweight="bold", va="top", color=INK)
        ax.text(x + 1.0, y + h - 5.0, body, fontsize=7.1, va="top", color=INK2, linespacing=1.3)

    def arrow(x0, y0, x1, y1, color):
        ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>", mutation_scale=11, linewidth=1.4, color=color))

    box(0.3, 15, 25.6, 20, "Public metrics, season t", "exit velocity, xwOBA,\nsprint speed, K%, K-BB%,\nStuff+, spin, CSW% ...\nThe target's own history\ngoes in the baseline.", INK2)
    box(35, 30, 31, 18, "Q1  Six performance targets", "wOBA, FIP, baserunning rate,\nfielding rate, hitter bWAR/600 PA,\npitcher bWAR/200 IP\n(none is a fantasy category)", BLUE, "#f3f8fe")
    box(35, 1, 31, 18, "Q2  Four fantasy categories", "HR and SB (season totals)\nERA and WHIP (ratios)\nscored directly in 5x5 leagues", ORANGE, "#fef6f2")
    box(77, 15, 22.5, 20, "Decision (illustrative)", "Rank players by HR+SB\nor ERA+WHIP value.\nDid better forecasts\npick better players?", INK2, dashed=True)
    arrow(26.6, 29, 34.4, 38, BLUE)
    ax.text(26.5, 38.5, "admission", fontsize=7.4, color=BLUE, fontweight="bold", ha="center")
    arrow(26.6, 21, 34.4, 11, ORANGE)
    ax.text(26.5, 9.0, "C: direct\nadmission", fontsize=7.4, color=ORANGE, fontweight="bold", ha="center", va="top")
    arrow(50.5, 29.4, 50.5, 19.6, VIOLET)
    ax.text(49.3, 24.5, "B: bridge\nQ1 forecast\nbecomes an input", fontsize=7.1, color=VIOLET, fontweight="bold", ha="right", va="center", linespacing=1.15)
    arrow(66.6, 10, 76.4, 20, INK2)
    ax.text(50.5, 49.6, "A: the category-history baseline is the reference for every Q2 comparison", fontsize=7.3, ha="center", color=INK2)
    save(fig, "fig_q_two_questions")


def fig_forest():
    C = pd.read_csv(Q.RESULTS / "nested_target_model_comparisons.csv")
    C = C[(C.family == "primary") & (C.variant == "main")]
    R = pd.read_csv(Q.RESULTS / "retrospective_2026.csv")
    comps = [("C vs A", "A  Direct admission vs baseline"), ("B vs A", "B  Bridge vs baseline"), ("C vs B", "C  Direct vs bridge")]
    fig, axes = plt.subplots(1, 3, figsize=(6.7, 2.7), sharey=True)
    rows = []
    for ax, (cmp_, title) in zip(axes, comps):
        for i, t in enumerate(Q.TARGETS):
            y = len(Q.TARGETS) - 1 - i
            r = C[(C.target == t) & (C.comparison == cmp_)].iloc[0]
            r6 = R[(R.target == t) & (R.comparison == cmp_)].iloc[0]
            sig = r.p_adj < 0.05
            ax.errorbar(r.delta_pct, y + 0.13, xerr=[[r.delta_pct - r.ci_low_pct], [r.ci_high_pct - r.delta_pct]], fmt="o", color=BLUE,
                        mfc=BLUE if sig else "white", ms=5.2, capsize=0, lw=1.6)
            ax.errorbar(r6.delta_pct, y - 0.17, xerr=[[r6.delta_pct - r6.ci_low_pct], [r6.ci_high_pct - r6.delta_pct]], fmt="o", color=ORANGE,
                        mfc="white", ms=4.6, capsize=0, lw=1.1)
            rows.append({"panel": cmp_, "target": t, "pooled_2021_2025_delta_pct": r.delta_pct, "ci_low": r.ci_low_pct, "ci_high": r.ci_high_pct,
                         "holm_p": r.p_adj, "y2026_delta_pct": r6.delta_pct, "y2026_ci_low": r6.ci_low_pct, "y2026_ci_high": r6.ci_high_pct})
        ax.axvline(0, color=INK2, lw=0.9)
        ax.set_title(title, fontsize=8.4)
        ax.set_xlim(-9, 5)
        ax.grid(axis="x")
        ax.set_xlabel(m("ΔRMSE, % of the second model"), fontsize=8)
        ax.set_xticks([-8, -4, 0, 4])
    axes[0].set_yticks(range(4))
    axes[0].set_yticklabels([TL[t] for t in reversed(Q.TARGETS)])
    h1 = plt.Line2D([], [], color=BLUE, marker="o", lw=1.6, label="2021–2025 pooled (filled = Holm p < 0.05)")
    h2 = plt.Line2D([], [], color=ORANGE, marker="o", mfc="white", lw=1.1, label="2026 retrospective (exploratory; no p-value)")
    fig.legend(handles=[h1, h2], loc="upper center", ncol=2, bbox_to_anchor=(0.55, 1.08), fontsize=7.8)
    fig.text(0.55, -0.13, m("Left of zero = the first-named model has lower error. 95% paired player-cluster bootstrap intervals."), ha="center", fontsize=7.6, color=INK2)
    pd.DataFrame(rows).to_csv(DATA / "fig_q_direct_forest.csv", index=False)
    save(fig, "fig_q_direct_forest")


def fig_per_season():
    U = pd.read_csv(Q.RESULTS / "uncertainty.csv")
    R = pd.read_csv(Q.RESULTS / "retrospective_2026.csv")
    fig, axes = plt.subplots(1, 4, figsize=(6.8, 2.35), sharey=False)
    rows = []
    for ax, t in zip(axes, Q.TARGETS):
        for cmp_, col, off in (("C vs A", BLUE, -0.12), ("B vs A", VIOLET, 0.12)):
            g = U[(U.target == t) & (U.comparison == cmp_)].sort_values("season")
            ax.plot(g.season + off, g.delta_pct, "o-", color=col, ms=4, lw=1.2, label="direct vs baseline" if cmp_ == "C vs A" else "two-step vs baseline")
            r6 = R[(R.target == t) & (R.comparison == cmp_)].iloc[0]
            ax.plot(2026 + off, r6.delta_pct, "o", mfc="white", color=col, ms=4)
            rows += [{"target": t, "comparison": cmp_, "season": int(s), "delta_pct": d} for s, d in zip(g.season, g.delta_pct)]
            rows.append({"target": t, "comparison": cmp_, "season": 2026, "delta_pct": r6.delta_pct, "note": "exploratory"})
        ax.axhline(0, color=INK2, lw=0.9)
        ax.set_title(TL[t], fontsize=8.4)
        ax.set_xticks([2021, 2023, 2025, 2026])
        ax.set_xticklabels(["21", "23", "25", "26*"], fontsize=7.8)
        ax.grid(axis="y")
        lo, hi = ax.get_ylim()
        ax.set_ylim(min(lo, -1), max(hi, 1))
    axes[0].set_ylabel(m("ΔRMSE (%)"))
    fig.legend(*axes[0].get_legend_handles_labels(), loc="upper center", ncol=2, bbox_to_anchor=(0.5, 1.1), fontsize=7.8)
    fig.text(0.5, -0.06, "Outcome season. Below zero = lower error than the category-history baseline. *2026: retrospective, exploratory (hollow).", ha="center", fontsize=7.5, color=INK2)
    fig.tight_layout(w_pad=1.0)
    pd.DataFrame(rows).to_csv(DATA / "fig_q_per_season.csv", index=False)
    save(fig, "fig_q_per_season")


def fig_cases():
    D = pd.read_csv(Q.RESULTS / "player_forecasts" / "direct_target_cases.csv")
    short = {"extreme (largest error reduction; chosen for illustration)": "extreme: most helped",
             "extreme (largest error increase; chosen for illustration)": "extreme: most hurt",
             "random draw (seed 42) among rows whose forecast moved > 0.01": "random draw",
             "median absolute forecast shift": "median shift"}
    fig, axes = plt.subplots(2, 2, figsize=(6.8, 4.6))
    for ax, t in zip(axes.ravel(), Q.TARGETS):
        g = D[D.target == t].reset_index(drop=True)
        for i, r in g.iterrows():
            y = len(g) - 1 - i
            ax.plot([r.baseline_forecast, r.direct_forecast], [y, y], color=BASE, lw=2.2, zorder=1)
            ax.scatter(r.baseline_forecast, y, s=26, facecolor="white", edgecolor=INK2, zorder=3, linewidth=1.1)
            ax.scatter(r.direct_forecast, y, s=26, color=BLUE, zorder=3)
            ax.scatter(r.realised, y, s=30, marker="D", color=ORANGE, zorder=2)
            ax.text(1.03, y, ("helped" if r.helped else "hurt"), transform=ax.get_yaxis_transform(), fontsize=7.2,
                    color=GREEN if r.helped else RED, va="center", ha="left", clip_on=False)
        ax.set_yticks(range(len(g)))
        ax.set_yticklabels([f"{r.player} {r.feature_season}→{str(r.outcome_season)[2:]}\n({short[r.selection]})" for _, r in g.iloc[::-1].iterrows()], fontsize=7.0)
        ax.set_title(CASE_TITLE[t], fontsize=8.4)
        ax.grid(axis="x")
    h = [plt.Line2D([], [], marker="o", ls="", mfc="white", mec=INK2, label="baseline forecast"),
         plt.Line2D([], [], marker="o", ls="", color=BLUE, label="direct-admission forecast"),
         plt.Line2D([], [], marker="D", ls="", color=ORANGE, label="realised")]
    fig.legend(handles=h, loc="upper center", ncol=3, bbox_to_anchor=(0.5, 1.03), fontsize=7.8)
    fig.tight_layout(h_pad=1.2, w_pad=5.5)
    D.to_csv(DATA / "fig_q_cases.csv", index=False)
    save(fig, "fig_q_cases")


def fig_decision():
    D = pd.read_csv(Q.RESULTS / "decision_value.csv")
    fig, axes = plt.subplots(1, 2, figsize=(6.7, 2.45))
    rows = []
    for ax, grp, title in ((axes[0], "hitter", "A  Hitters: rank by HR + SB value (top 150)"), (axes[1], "pitcher", "B  Pitchers: rank by ERA + WHIP value (top 100)")):
        a = D[(D.group == grp) & (D.policy == "A")].set_index("outcome_season")
        for pol, col, off, lab in (("B", VIOLET, -0.2, "two-step"), ("C", BLUE, 0.0, "direct"), ("D", AQUA, 0.2, "hybrid")):
            g = D[(D.group == grp) & (D.policy == pol)].set_index("outcome_season")
            diff = g.realised_value_selected - a.realised_value_selected
            ax.bar(diff.index + off, diff.values, width=0.2, color=col, label=lab)
            rows += [{"group": grp, "policy": pol, "season": int(s), "realised_value_minus_A": v} for s, v in diff.items()]
        ax.axhline(0, color=INK2, lw=0.9)
        ax.set_title(title, fontsize=8.2)
        ax.set_xticks(range(2021, 2026))
        ax.grid(axis="y")
    axes[0].set_ylabel("Realised value vs baseline ranking\n(summed category z-scores)", fontsize=8)
    fig.legend(*axes[1].get_legend_handles_labels(), loc="upper center", ncol=3, bbox_to_anchor=(0.5, 1.09), fontsize=7.8)
    fig.text(0.5, -0.07, "Illustrative selection exercise: no ADP, roster positions or replacement level. Above zero = the policy's picks realised more category value.", ha="center", fontsize=7.4, color=INK2)
    fig.tight_layout(w_pad=2.0)
    pd.DataFrame(rows).to_csv(DATA / "fig_q_decision.csv", index=False)
    save(fig, "fig_q_decision")


def main():
    fig_two_questions()
    fig_forest()
    fig_per_season()
    fig_cases()
    fig_decision()
    print(sorted(p.name for p in OUT.glob("*.png")))


if __name__ == "__main__":
    main()
