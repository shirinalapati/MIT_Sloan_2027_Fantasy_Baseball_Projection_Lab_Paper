"""Publication figures for the Sloan 2027 manuscript (static PNG/PDF/SVG + the CSV behind each).
Palette: reference categorical slots 1-3 (blue, orange, aqua; validated all-pairs, light surface) and the
single-hue blue ramp; recessive chrome; sans-serif type; every figure ships its data in figures/data/."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

W = Path(__file__).resolve().parents[2]
R = W / "sloan2027/results"
F = W / "sloan2027/figures"
(F / "data").mkdir(parents=True, exist_ok=True)
BLUE, ORANGE, AQUA = "#2a78d6", "#eb6834", "#1baf7a"
INK, INK2, MUTED, GRID, AXIS = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7"
RAMP_HI, RAMP_LO = "#256abf", "#e8f0fb"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": AXIS, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6,
                     "axes.axisbelow": True, "legend.frameon": False, "savefig.dpi": 300, "figure.facecolor": "white", "axes.facecolor": "white"})
TARGET_LABEL = {"hitting_woba": "wOBA", "pitching_fip": "FIP", "baserunning_rv": "Baserunning rate", "defense_rv": "Fielding rate",
                "overall_war": "Hitter WAR/600 PA", "pitcher_war": "Pitcher WAR/200 IP"}
ORDER = ["hitting_woba", "pitching_fip", "baserunning_rv", "defense_rv", "overall_war", "pitcher_war"]


def save(fig, name):
    for ext in ("png", "pdf", "svg"):
        fig.savefig(F / f"{name}.{ext}", bbox_inches="tight")
    plt.close(fig)


def pct_ci(delta, lo, hi, pct):
    base = delta / (pct / 100.0) if pct not in (0, None) and not np.isclose(pct, 0) else np.nan
    return pct, 100 * lo / base, 100 * hi / base


# ---------------------------------------------------------------- Figure 1: framework
def fig1():
    fig, ax = plt.subplots(figsize=(7.2, 3.4)); ax.set_axis_off(); ax.set_xlim(0, 10); ax.set_ylim(0, 5)
    def box(x, y, w, h, text, fc="#f4f7fc", ec=BLUE, bold=False):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.12", fc=fc, ec=ec, lw=1.0))
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=7.2, color=INK, weight="bold" if bold else "normal")
    def arrow(x1, y1, x2, y2):
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="-|>", color=INK2, lw=0.9))
    box(0.1, 3.3, 1.9, 1.2, "Candidate\nmetric\n(year t)", bold=True)
    box(2.4, 3.3, 2.1, 1.2, "Named target\n(year t+1) and its\nhistory baseline")
    box(4.9, 3.3, 2.3, 1.2, "Incremental\nout-of-time test in\ntraining years only\n(lift ≥ 0.5% of RMSE)")
    box(7.6, 3.3, 2.3, 1.2, "Family redundancy:\nkeep a member only\nif it adds lift beyond\nthe best one kept")
    for a, b in ((2.0, 2.4), (4.5, 4.9), (7.2, 7.6)):
        arrow(a, 3.9, b, 3.9)
    roles = [("Projection", BLUE), ("Augmented\nProjection", BLUE), ("Diagnostic", ORANGE), ("Context", AQUA), ("Exclude", MUTED), ("Insufficient\nEvidence", MUTED)]
    for i, (r, c) in enumerate(roles):
        x = 0.25 + i * 1.62
        ax.add_patch(FancyBboxPatch((x, 1.55), 1.42, 0.8, boxstyle="round,pad=0.02,rounding_size=0.1", fc="white", ec=c, lw=1.2))
        ax.text(x + 0.71, 1.95, r, ha="center", va="center", fontsize=7.5, color=INK)
    arrow(8.75, 3.3, 8.75, 2.45)
    ax.text(5.0, 2.75, "verdict is conditional on target, baseline, population, estimator, and era", ha="center", fontsize=7.5, color=INK2, style="italic")
    ax.text(5.0, 0.95, "Nested evaluation: for outer year T, every decision above uses only seasons ≤ T−2 (inner folds 2018…T−1);", ha="center", fontsize=7.5, color=INK2)
    ax.text(5.0, 0.6, "the selected model then forecasts season T−1 → T. Outer years 2021–2025; frozen 2026 holdout.", ha="center", fontsize=7.5, color=INK2)
    save(fig, "fig1_framework")


# ---------------------------------------------------------------- Figure 2: flagship contrasts, three evidence sources
def fig2():
    mult = pd.read_csv(R / "multiplicity/canonical_208_tests_cluster_bh.csv")
    rob = pd.read_csv(R / "robustness/robustness_comparisons.csv").query("variant == 'primary'")
    h26 = pd.read_csv(R / "holdout2026/comparisons_2026.csv"); h26 = h26[h26.cohort.str.startswith("retro")]
    rows = [("xwOBA (2-yr) → wOBA", "hitting_woba", "xwoba_w2"), ("Exit velocity → wOBA", "hitting_woba", "ev"), ("Exit velocity → hitter WAR", "overall_war", "ev"),
            ("Stuff+ → FIP", "pitching_fip", "stuff_plus"), ("Strikeout rate → FIP", "pitching_fip", "k_pct"),
            ("Sprint speed → baserunning", "baserunning_rv", "sprint_speed"), ("Sprint speed → wOBA", "hitting_woba", "sprint_speed")]
    recs = []
    for label, sid, f in rows:
        m = mult[(mult.study_id == sid) & (mult.feature == f)].iloc[0]
        recs.append({"contrast": label, "source": "Original years 2019–2025 (explored)", **dict(zip(["pct", "lo", "hi"], pct_ci(m.cluster_delta_rmse, m.cluster_ci_low, m.cluster_ci_high, m.pct_of_base)))})
        r = rob[(rob.study_id == sid) & (rob.comparison == f"B0+{f} vs B0")].iloc[0]
        recs.append({"contrast": label, "source": "Outer years 2021–2025 (no selection involved)", **dict(zip(["pct", "lo", "hi"], pct_ci(r.delta_rmse, r.ci_low, r.ci_high, r.pct_of_b)))})
        h = h26[(h26.study_id == sid) & (h26.comparison == f"flagship B0+{f} vs B0")].iloc[0]
        recs.append({"contrast": label, "source": "Frozen 2026 holdout", **dict(zip(["pct", "lo", "hi"], pct_ci(h.delta_rmse, h.ci_low, h.ci_high, h.pct_of_b)))})
    d = pd.DataFrame(recs); d.to_csv(F / "data/fig2_flagship_contrasts.csv", index=False)
    fig, ax = plt.subplots(figsize=(7.2, 4.0))
    srcs = d.source.unique(); cols = [BLUE, ORANGE, AQUA]; labels = [r[0] for r in rows]
    for j, (s, c) in enumerate(zip(srcs, cols)):
        g = d[d.source == s].set_index("contrast").loc[labels]
        y = np.arange(len(labels)) + (j - 1) * 0.24
        ax.errorbar(g.pct, y, xerr=[g.pct - g.lo, g.hi - g.pct], fmt="o", ms=5, color=c, ecolor=c, elinewidth=1.4, capsize=0, label=s)
    ax.axvline(0, color=INK2, lw=0.8)
    ax.set_yticks(np.arange(len(labels))); ax.set_yticklabels(labels); ax.invert_yaxis(); ax.grid(axis="y", visible=False)
    ax.set_xlabel("Change in out-of-time RMSE vs history baseline (% of baseline RMSE; negative = better)")
    ax.legend(loc="upper center", bbox_to_anchor=(0.42, -0.14), ncol=3, fontsize=7.2)
    ax.text(1.0, -0.27, "Bars: 95% player-cluster bootstrap intervals", transform=ax.transAxes, ha="right", fontsize=7, color=MUTED)
    save(fig, "fig2_target_dependence_flagships")


# ---------------------------------------------------------------- Figure 3: model comparisons by target
def fig3():
    nest = pd.read_csv(R / "nested/comparisons_default.csv"); h26 = pd.read_csv(R / "holdout2026/comparisons_2026.csv"); h26 = h26[h26.cohort.str.startswith("retro")]
    comps = [("Selected vs baseline", "ADM vs B0 (selection policy lift)", "ADM vs B0"), ("Kitchen-sink ridge vs selected", "KS vs ADM (kitchen minus selective)", "KS vs ADM (kitchen minus selective)"),
             ("Kitchen-sink tuned elastic net vs selected", "EN-KS vs ADM (tuned elastic net on kitchen)", "EN-KS vs ADM"), ("LightGBM vs ridge (selected features)", "LGBM ADM vs ridge ADM", "LGBM ADM vs ridge ADM")]
    recs = []
    for sid in ORDER:
        for lab, cn, c26 in comps:
            a = nest[(nest.study_id == sid) & (nest.comparison == cn)].iloc[0]; b = h26[(h26.study_id == sid) & (h26.comparison == c26)].iloc[0]
            for src, r in (("Nested 2021–2025", a), ("Frozen 2026", b)):
                pct = r.pct_of_b if "pct_of_b" in r else np.nan
                recs.append({"target": TARGET_LABEL[sid], "comparison": lab, "source": src, **dict(zip(["pct", "lo", "hi"], pct_ci(r.delta_rmse, r.ci_low, r.ci_high, pct)))})
    d = pd.DataFrame(recs); d.to_csv(F / "data/fig3_model_comparisons.csv", index=False)
    fig, axes = plt.subplots(2, 3, figsize=(7.4, 5.0), sharex=True, sharey=True)
    labs = [c[0] for c in comps]
    for ax, sid in zip(axes.ravel(), ORDER):
        g = d[d.target == TARGET_LABEL[sid]]
        for j, (src, col) in enumerate((("Nested 2021–2025", BLUE), ("Frozen 2026", ORANGE))):
            gg = g[g.source == src].set_index("comparison").loc[labs]
            y = np.arange(len(labs)) + (j - 0.5) * 0.28
            ax.errorbar(gg.pct, y, xerr=[gg.pct - gg.lo, gg.hi - gg.pct], fmt="o", ms=4, color=col, ecolor=col, elinewidth=1.2, capsize=0, label=src)
        ax.axvline(0, color=INK2, lw=0.8); ax.set_title(TARGET_LABEL[sid], fontsize=8.5, color=INK, loc="left"); ax.grid(axis="y", visible=False)
        ax.set_yticks(np.arange(len(labs))); ax.set_yticklabels(labs, fontsize=7); ax.invert_yaxis() if sid == ORDER[0] else None
        ax.set_xlim(-9.5, 6.5)
    fig.tight_layout(rect=(0, 0.04, 1, 0.95))
    fig.supxlabel("ΔRMSE as % of the second model's RMSE (negative = first-named model better); bars = 95% player-cluster bootstrap", fontsize=7.5, color=INK2)
    h, l = axes[0, 0].get_legend_handles_labels(); fig.legend(h, l, loc="upper center", ncol=2, fontsize=7.5, frameon=False)
    save(fig, "fig3_model_comparisons")


# ---------------------------------------------------------------- Figure 4: player-level forecast changes by decile
def fig4():
    fc = pd.read_parquet(R / "players/forecast_changes.parquet")
    panels = [("pitching_fip:stuff_plus", "Stuff+ decile →\nnext-season FIP", "FIP (runs per 9 IP)"),
              ("baserunning_rv:sprint_speed", "Sprint-speed decile →\nbaserunning rate", "BR runs per 100 times on base"),
              ("hitting_woba:sprint_speed", "Sprint-speed decile →\nnext-season wOBA", "wOBA")]
    recs = []
    fig, axes = plt.subplots(1, 3, figsize=(7.6, 3.0))
    for ax, (key, title, unit) in zip(axes, panels):
        g = fc[fc.contrast == key].copy()
        g["dec"] = g.groupby("outer_year").feature_value.transform(lambda x: pd.qcut(x.rank(method="first"), 10, labels=False)) + 1
        s = g.groupby("dec").agg(model_adjustment=("change", "mean"), realized_vs_baseline=("y", "mean"), base=("pred_base", "mean"), n=("change", "size")).reset_index()
        s["realized_vs_baseline"] = g.groupby("dec").apply(lambda x: (x.y - x.pred_base).mean(), include_groups=False).to_numpy()
        s["contrast"] = key; recs.append(s)
        ax.plot(s.dec, s.model_adjustment, "-o", color=BLUE, lw=2, ms=4, label="Model adjustment (with − without)")
        ax.plot(s.dec, s.realized_vs_baseline, "-o", color=ORANGE, lw=2, ms=4, label="Realized outcome − baseline forecast")
        ax.axhline(0, color=INK2, lw=0.8); ax.set_title(f"{title}\n[{unit}]", fontsize=7.8, loc="left", color=INK); ax.set_xticks([1, 5, 10]); ax.set_xlabel("decile (1 = lowest)", fontsize=7.5)
    axes[0].legend(loc="upper center", bbox_to_anchor=(1.75, -0.28), ncol=2, fontsize=7.5)
    pd.concat(recs).to_csv(F / "data/fig4_decile_adjustments.csv", index=False)
    fig.tight_layout(w_pad=2.2)
    save(fig, "fig4_player_deciles")


# ---------------------------------------------------------------- Figure 5: selection stability
def fig5():
    adm = R / "nested/admission"; recs = []
    for sid in ORDER:
        stem = "hitter" if sid == "hitting_woba" else sid
        fix = set(json.loads((W / f"artifacts/kitchen_sink_comparison_{stem}.json").read_text())["admitted_audit_features"])
        for T in (2021, 2022, 2023, 2024, 2025, 2026):
            m = json.loads((adm / f"{sid}_T{T}_default_meta.json").read_text())
            for f in set(m["selected"]) | (fix - set(m["baseline"])):
                recs.append({"target": TARGET_LABEL[sid], "feature": f, "window": T, "selected": f in m["selected"], "canonical_august": f in fix})
    d = pd.DataFrame(recs); d.to_csv(F / "data/fig5_selection_stability.csv", index=False)
    d["row"] = d.target + " · " + d.feature
    rows = d.drop_duplicates("row")[["target", "feature", "row", "canonical_august"]]
    rows["t"] = rows.target.map({TARGET_LABEL[s]: i for i, s in enumerate(ORDER)}); rows = rows.sort_values(["t", "feature"])
    M = d.pivot_table(index="row", columns="window", values="selected", aggfunc="max").reindex(rows.row).fillna(False).astype(float)
    fig, ax = plt.subplots(figsize=(5.6, 0.22 * len(M) + 1.0))
    from matplotlib.colors import ListedColormap
    ax.imshow(M.to_numpy(), cmap=ListedColormap([RAMP_LO, RAMP_HI]), aspect="auto", vmin=0, vmax=1)
    ax.set_xticks(range(M.shape[1])); ax.set_xticklabels([f"{c}" if c < 2026 else "2026\nwindow" for c in M.columns], fontsize=7)
    ax.set_yticks(range(len(M))); ax.set_yticklabels([r + ("  ◆" if c else "") for r, c in zip(rows.row, rows.canonical_august)], fontsize=6.6)
    ax.set_xticks(np.arange(-0.5, M.shape[1]), minor=True); ax.set_yticks(np.arange(-0.5, len(M)), minor=True)
    ax.grid(which="minor", color="white", linewidth=2); ax.grid(which="major", visible=False); ax.tick_params(which="minor", length=0)
    ax.set_xlabel("Outer forecast year (selection uses only earlier seasons)", fontsize=7.5)
    ax.text(1.0, 1.01, "■ selected   ◆ in canonical August set", transform=ax.transAxes, ha="right", va="bottom", fontsize=7, color=INK2)
    save(fig, "fig5_selection_stability")


if __name__ == "__main__":
    for f in (fig1, fig2, fig3, fig4, fig5):
        f(); print("ok", f.__name__)
