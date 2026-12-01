"""Two-question manuscript for Paper ID 18 (MIT Sloan SSAC 2027, Baseball track).

Question 1 (original six performance targets) reuses the verified text blocks of sloan2027_fantasy/paper/build_content.py, executed
unchanged except for cross-reference renumbering and table font sizes (see BLOCKS); Question 2 (direct HR/SB/ERA/WHIP targets) and the
new framing are written here, with every number read from committed result files through tq_content getters and logged.

Run:  PSL_ROOT=... python sloan2027_fantasy/two_question/paper/build_two_question.py
Out:  two_question/paper/sloan_2027_two_question_blind.docx (+ _named.docx, git-ignored), two_question/audits/claims_to_evidence_paper.csv
"""
from __future__ import annotations

import re
import sys
import textwrap
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
TQ = HERE.parent
REPO = TQ.parents[1]
OLD = REPO / "sloan2027_fantasy" / "paper"
OLDFIGS = REPO / "sloan2027_fantasy" / "figures"
TQFIGS = TQ / "figures"
sys.path.insert(0, str(OLD))
sys.path.insert(0, str(HERE))

import docx  # noqa: E402
from docx.enum.text import WD_ALIGN_PARAGRAPH  # noqa: E402
from docx.shared import Inches  # noqa: E402

import build_manuscript as BM  # noqa: E402
from build_manuscript import CLAIMS, Builder, ev, m, num, pct, r_, sub, frac, dl  # noqa: E402
import content_data as D  # noqa: E402
from bibliography import bibliography  # noqa: E402
import tq_content as Q  # noqa: E402
from tq_practice import section_practice  # noqa: E402

TITLE = "One Metric, Different Jobs: Target-Specific Feature Admission for Major League Baseball Player Projection"
H, Pi = "hitter", "pitcher"
TF, AV, DM, JT = "target_forecast_added", "admitted_vs_history_target_forecast", "direct_metric_added", "joint_target_forecasts"
LIFT, KSR, KEN = "Selected vs baseline, % [95% CI]", "Kitchen-sink ridge vs selected, %", "Kitchen-sink elastic net vs selected, %"
L26, K26, E26 = "2026 selected vs baseline, %", "2026 kitchen-sink ridge vs selected, %", "2026 elastic net vs selected, %"

FIG_ORDER = ["fig_q_two_questions", "fig1_decision_flow", "fig2_classification_map", "fig3_model_comparisons", "fig4_year_by_year",
             "fig_q_direct_forest", "fig_q_per_season", "fig5_player_stories_stuff", "fig_q_cases", "fig_q_decision", "fig6_fantasy_linkage"]
TAB_ORDER = ["six targets", "four direct", "cohorts", "labels", "unstable", "comparisons", "q1 units", "flagships", "admitted", "q2 main",
             "broad", "q2 cases", "decision", "audit", "claims", "ablations", "families", "eligibility", "secondary", "q1 cases"]
FN = {k: i + 1 for i, k in enumerate(FIG_ORDER)}
TN = {k: i + 1 for i, k in enumerate(TAB_ORDER)}


def acc(e):
    return f'<m:acc><m:accPr><m:chr m:val="̂"/></m:accPr><m:e>{e}</m:e></m:acc>'


def nsum(lo, hi, e):
    return BM.nary("∑", lo, hi, e)


BM.EQ["marcel"] = (sub(r_("r"), r_("i,t")) + r_("=") +
                   frac(nsum(r_("k=0"), r_("2"), sub(r_("w"), r_("k")) + sub(r_("X"), r_("i,t−k"))) + r_("+R·") + sub(r_("λ"), r_("t")),
                        nsum(r_("k=0"), r_("2"), sub(r_("w"), r_("k")) + sub(r_("D"), r_("i,t−k"))) + r_("+R")))
BM.EQ["team"] = (sub(r_("ERA"), r_("team")) + r_("=") + frac(r_("9·∑ER"), r_("∑IP")) + r_(",      ") + sub(r_("WHIP"), r_("team")) + r_("=") +
                 frac(r_("∑") + dl(r_("BB+H")), r_("∑IP")))
BM.EQ["pvalue"] = (sub(r_("v"), r_("i")) + r_("=z") +
                   dl(frac(dl(sub(r_("ERA"), r_("ref")) + r_("−") + sub(acc(r_("ERA")), r_("i"))) + sub(acc(r_("IP")), r_("i")), r_("9"))) + r_("+z") +
                   dl(dl(sub(r_("WHIP"), r_("ref")) + r_("−") + sub(acc(r_("WHIP")), r_("i"))) + sub(acc(r_("IP")), r_("i"))))


class TQBuilder(Builder):
    """Builder that takes figures from either figure folder and checks figure/table order against the plan."""

    def __init__(self, blind):
        super().__init__(blind)
        self.tables_seen: list[str] = []

    def figure(self, png, caption, width=6.5):
        self.fig_n += 1
        stem = png.replace(".png", "")
        assert FIG_ORDER[self.fig_n - 1] == stem, f"figure order: {stem} inserted as Figure {self.fig_n}"
        path = (TQFIGS if stem.startswith("fig_q") else OLDFIGS) / f"{stem}.png"
        self.doc.add_picture(str(path), width=Inches(width))
        pic = self.doc.paragraphs[-1]
        pic.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pic.paragraph_format.keep_with_next = True
        p = self._fresh(self.p_body)
        p.append(self._run(f"Figure {self.fig_n}. ", 20, bold=True))
        self._rich(p, caption, 20)
        self._append(p)
        return self.fig_n

    def unnumbered(self, text, page_break=False):
        super().unnumbered(text, page_break=page_break)
        docx.text.paragraph.Paragraph(self.body[len(self.body) - 2], self.doc._body).paragraph_format.keep_with_next = True

    def table(self, df, caption, widths, font=16, note=None, keep_together=True):
        from docx.oxml import OxmlElement
        from docx.oxml.ns import qn
        self.tables_seen.append(caption[:70])
        n = super().table(df, caption, widths, font=font, note=note, keep_together=keep_together)
        tbl = self.doc.tables[-1]._tbl
        for gc, w in zip(tbl.tblGrid.findall(qn("w:gridCol")), widths):
            gc.set(qn("w:w"), str(int(w * 1440)))
        pr = tbl.tblPr
        lay = pr.find(qn("w:tblLayout"))
        if lay is None:
            lay = OxmlElement("w:tblLayout")
            pr.append(lay)
        lay.set(qn("w:type"), "fixed")
        return n


# ---------------------------------------------------------------------------- reuse of verified Question 1 blocks
SRC = (OLD / "build_content.py").read_text().splitlines()
REF = re.compile(r"\b(?:Section|Table|Figure) \d+(?:\.\d+)?[A-D]?")
BLOCKS = {  # name: (first line, last line, reference map, extra literal replacements)
    "pre1": (30, 47, {}, []),
    "pre2": (332, 365, {}, []),
    "six_table": (116, 136, {"Section 8": "Section 8"}, [("font=14)", "font=16)")]),
    "six_tail": (159, 177, {"Section 3.3": "Section 2.3", "Section 8": "Sections 8 and 10"}, [("Section 8 tests them", "Sections 8 and 10 test them")]),
    "data": (185, 217, {"Section 8": "Section 8"}, [("The fantasy analysis in Section 8 therefore uses **forecast-date pools**",
                                                     "The fantasy analyses (Sections 8 and 10) therefore use **forecast-date pools**")]),
    "methods_a": (221, 268, {"Section 6.2": "Section 7.2", "Table 3": "Table 4", "Section 5.3": "Section 6.3"}, [("font=15)", "font=16)")]),
    "methods_kbb": (269, 283, {"Section 5.1": "Section 6.1"}, [('b.h2("5.4 Strikeout rate versus K-BB%")',
                                                                'b.para("**G.1 Strikeout rate versus K-BB% (FIP study).**", keep_next=True, space_after=4)')]),
    "methods_b": (284, 308, {}, []),
    "res1": (312, 330, {"Figure 2": "Figure 3"}, []),
    "fig2": (367, 370, {}, []),
    "res2": (373, 425, {"Figure 3A": "Figure 4A", "Table 5": "Table 7"}, [("font=14)", "font=16)")]),
    "res3": (427, 442, {"Figure 4": "Figure 5"}, []),
    "res4": (444, 463, {"Table 6": "Table 8"}, [("font=15)", "font=16)")]),
    "res5_text": (465, 483, {"Section 6.2": "Section 7.2"}, [('b.h2("6.5 Which gates change the answer")',
                                                              'b.para("**G.2 Which gates change the answer.**", keep_next=True, space_after=4)')]),
    "res5_fig": (484, 487, {}, []),
    "stories_main": (491, 525, {"Figure 5": "Figure 8"}, []),
    "stories_extra": (526, 553, {"Table 7": "Table 20"}, [("font=14)", "font=15)")]),
    "frontoffice": (745, 759, {}, []),
    "appA": (791, 815, {"Table 9": "Table 15", "Section 10.4": "Section 11.4", "Table 4": "Table 5", "Table 5": "Table 7", "Section 6.1": "Section 7.1"},
             [('(Path(__file__).resolve().parents[2] / "app/content/study_notes.md")', '(REPO / "app/content/study_notes.md")'),
              ("font=14)", "font=15)")]),
    "appB": (816, 821, {}, []),
    "appD": (836, 843, {}, []),
    "appE": (844, 851, {}, [("font=12, keep_together=False)", "font=14, keep_together=False)")]),
}


def run_block(name: str, ns: dict):
    a, z, refmap, extra = BLOCKS[name]
    code = textwrap.dedent("\n".join(SRC[a - 1:z]))
    for old, new in extra:
        assert old in code, (name, old)
        code = code.replace(old, new)
    missing = sorted({r for r in REF.findall(code) if r not in refmap})
    assert not missing, f"block {name}: unmapped cross-references {missing}"
    code = REF.sub(lambda mm: refmap[mm.group(0)], code)
    exec(compile(code, f"<build_content.py:{name}>", "exec"), ns)


# ---------------------------------------------------------------------------- bibliography (existing + newly verified sources)
LIT = {
    "lit:R13": "Schwartz, N. (2024, July 16). *Where did the stolen bases go?* Pitcher List. Retrieved November 25, 2026, from https://pitcherlist.com/where-did-the-stolen-bases-go/",
    "lit:R15": "Major League Baseball. (2022, September 9). *MLB announces rule changes for 2023 season* [Press release]. Retrieved November 25, 2026, from https://www.mlb.com/press-release/press-release-mlb-announces-rule-changes-for-2023-season",
    "lit:R16": "Petriello, M. (2023, April 12). *3 things you didn't know about all the SB in 2023*. MLB.com. Retrieved November 25, 2026, from https://www.mlb.com/news/mlb-stolen-base-increase-in-2023-breakdown",
    "lit:R19": "Richards, D. (2020, April 9). *The relative value of FIP, xFIP, SIERA, and xERA pt. II*. Pitcher List. Retrieved November 25, 2026, from https://pitcherlist.com/the-relative-value-of-fip-xfip-siera-and-xera-pt-ii/",
    "lit:R28": "Zimmerman, J. (2025, January 17). *2024 projection review: Batter playing time*. FanGraphs (RotoGraphs). Retrieved November 25, 2026, from https://fantasy.fangraphs.com/2024-projection-review-batter-playing-time",
    "lit:R31": "MLB.com. (n.d.). *Earned run average (ERA)*. MLB glossary. Retrieved November 25, 2026, from https://www.mlb.com/glossary/standard-stats/earned-run-average",
    "lit:R32": "MLB.com. (n.d.). *Walks and hits per inning pitched (WHIP)*. MLB glossary. Retrieved November 25, 2026, from https://www.mlb.com/glossary/standard-stats/walks-and-hits-per-inning-pitched",
    "lit:R33": "Zimmerman, J. (2014, February 13). *Fantasy rankings prep (2 of 3)*. FanGraphs (RotoGraphs). Retrieved November 25, 2026, from https://fantasy.fangraphs.com/fantasy-rankings-prep-2-of-3/",
    "lit:R05": "Reader comment (2026, May 12, 10:36 a.m.) on M. Podhorzer, *Hitter pull FB% gainers & decliners — May 12, 2026*. FanGraphs (RotoGraphs). Retrieved November 25, 2026, from https://fantasy.fangraphs.com/hitter-pull-fb-gainers-decliners-may-12-2026/#comment-992682",
    "lit:R14": "Reader comment (2018, November 27, 12:50 p.m.) on A. Chamberlain, *How sprint speed relates to stolen bases*. FanGraphs (RotoGraphs). Retrieved November 25, 2026, from https://fantasy.fangraphs.com/how-sprint-speed-relates-to-stolen-bases#comment-951726",
    "lit:R25": "Reader comment (2023, March 10, 10:25 a.m.) and reply on D. Appelman, *PitchingBot and Stuff+ pitch modeling is now on FanGraphs!* FanGraphs. Retrieved November 25, 2026, from https://blogs.fangraphs.com/pitchingbot-and-stuff-pitch-modeling-are-now-on-fangraphs/#comment-5408494",
    "lit:R30": "Reader comment (2025, January 17, 2:42 p.m.) on J. Zimmerman, *2024 projection review: Batter playing time*. FanGraphs (RotoGraphs). Retrieved November 25, 2026, from https://fantasy.fangraphs.com/2024-projection-review-batter-playing-time#comment-988089",
}


def full_bibliography(blind: bool) -> dict:
    bib = dict(bibliography(blind))
    # corrections found by the 2026-11-25 source re-verification (two_question/literature/audit_notes.md §3)
    fixes = [("fa:S32", "How fantasy baseball projections are calculated and how best to use them", "Inside the projections process"),
             ("fa:S25", "2023 MLB rule changes: pitch clock, end of shift, bigger bases", "2023 MLB rule changes: Pitch clock, end of shift and more"),
             ("fa:S30", "The Lineup Builder (Derek Favret) / Razzball.", "The Lineup Builder / Razzball.")]
    for k, old, new in fixes:
        assert old in bib[k], (k, bib[k])
        bib[k] = bib[k].replace(old, new)
    bib.update(LIT)
    return bib


def families():
    sys.path.insert(0, str(D.PSL_ROOT / "src"))
    from psl.catalog import HITTER_FAMILIES, PITCHER_FAMILIES
    out = []
    for ptype, fam in (("Hitter", HITTER_FAMILIES), ("Pitcher", PITCHER_FAMILIES)):
        for k, v in fam.items():
            out.append([ptype, k.replace("_", " "), ", ".join(v)])
    return out


# ---------------------------------------------------------------------------- helpers for Question 2 text
def ev_row(t, T, feat):
    d = Q.evals[(Q.evals.target == t) & (Q.evals.window_T == T) & (Q.evals.feature == feat)]
    assert len(d) == 1, (t, T, feat)
    return d.iloc[0]


def evv(t, T, feat, field, fmt, sec):
    v = ev_row(t, T, feat)[field]
    return Q.logv(m(format(v, fmt)), Q.F_EVAL, sec, f"Q2eval:{t}:{T}:{feat}:{field}", estimate=float(v) if not isinstance(v, str) else v,
                  query=f"target=={t} & window_T=={T} & feature=={feat}; {field}", tier="4: nested historical (new direct target)")


def cohv(group, T, field, fmt, sec, scale=1.0):
    d = Q.coh[(Q.coh.player_group == group) & (Q.coh.outcome_season == T)].iloc[0]
    v = d[field] * scale
    return Q.logv(m(format(v, fmt)), Q.F_COH, sec, f"cohort:{group}:{T}:{field}", estimate=float(v), query=f"player_group=={group} & outcome_season=={T}; {field}")


def casev(t, idx, field, fmt, sec):
    d = Q.cases[Q.cases.target == t].reset_index(drop=True).iloc[idx]
    v = d[field]
    s = m(format(v, fmt)) if fmt else str(v)
    return Q.logv(s, Q.F_CASES, sec, f"case:{t}:{idx}:{field}", query=f"target=={t}, case row {idx}; {field}", tier="player case (declared rule)")


def sel_txt(t):
    cnt = Q.admitted_counts(t)
    hd = set(Q.elig[(Q.elig.target == t) & Q.elig.history_derivative].metric)
    nice = {"ev": "exit velocity", "xwoba_w2": "two-year xwOBA", "xiso": "xISO", "iso": "ISO", "woba": "wOBA", "woba_w3": "three-year wOBA",
            "wrc_plus": "wRC+", "ops_vs_rhp": "OPS vs RHP", "ld_pct": "line-drive rate", "sprint_speed": "sprint speed", "k_pct": "K%",
            "k_bb_pct": "K-BB%", "k_bb_pct_w2": "two-year K-BB%", "k_bb_pct_w3": "three-year K-BB%", "k_bb_pct_z": "K-BB% z-score",
            "xwoba_against": "xwOBA allowed", "xba": "xBA allowed", "offspeed_velo": "off-speed velocity", "ff_velo": "four-seam velocity",
            "avg_spin": "spin rate", "extension": "extension", "whiff_rate": "whiff rate", "stuff_plus": "Stuff+ (in-house)", "csw_rate": "CSW%",
            "z_contact_pct": "zone-contact rate", "strike_pct": "strike%", "whiff_fb": "fastball whiff rate", "k_bb_vs_rhb": "K-BB% vs RHB",
            "k_bb_vs_lhb": "K-BB% vs LHB"}
    parts = []
    for f, k in cnt.items():
        lab = nice.get(f, f) + ("†" if f in hd or (t == "hr" and f.startswith("ops_vs")) else "")
        parts.append(f"{lab} ({k})")
    return Q.logv(", ".join(parts), Q.F_SETS, "Table 9", f"admitted:{t}", query=f"target=={t}; selected sets windows 2021-2026",
                  tier="4: nested historical (new direct target); window 2026 = retrospective")


# ---------------------------------------------------------------------------- the manuscript
def build(blind: bool) -> TQBuilder:
    CLAIMS.clear()
    b = TQBuilder(blind)
    c = b.cite
    S = D.SRC
    ns = dict(b=b, c=c, D=D, S=S, ev=ev, m=m, num=num, pct=pct, pd=pd, blind=blind, H=H, Pi=Pi, TF=TF, AV=AV, DM=DM, JT=JT, LIFT=LIFT, KSR=KSR,
              KEN=KEN, L26=L26, K26=K26, E26=E26, Path=Path, REPO=REPO, families=families)
    run_block("pre1", ns)
    run_block("pre2", ns)
    lo5, hi5 = ns["lo5"], ns["hi5"]
    cp = Q.cpct
    proto_ref = "commit withheld for review" if blind else "commit 91233dd"
    nE = Q.n_evaluated()

    b.title_block(TITLE)
    # ============================================================================ Abstract
    b.para(
        "**Abstract.** A statistic that describes a player well does not automatically improve next season's forecast, and a better forecast of an underlying skill "
        "does not automatically improve a forecast of what a fantasy league scores. This paper asks both questions with one auditable admission rule on MLB "
        "player-seasons from 2015–2025. **Question 1** re-tests the original study's six next-season performance targets (wOBA, FIP, baserunning and fielding "
        "run-value rates, hitter and pitcher bWAR rates; 208 metric–target evaluations). With selection repeated inside each training window, admitted metrics "
        f"lowered out-of-time error for five targets ({ev(m(f'{lo5:.1f}–{hi5:.1f}%'), S['t2'], 'abstract')} lower RMSE) but not hitter WAR, and the same metric "
        f"did different jobs: sprint speed improved baserunning forecasts ({D.T3('H5', 'Nested 2021–25, %', 1, 'abstract')}) and added nothing to wOBA. "
        "**Question 2**, registered before any model was fit, applies the same procedure directly to four 5×5 categories, home runs, stolen bases, ERA and WHIP, "
        "against a Marcel-style category-history baseline and against a two-stage bridge that feeds the Question 1 forecasts into the category model "
        f"({Q.logv(str(nE), Q.F_ELIG, 'abstract', 'n_new_evaluations')} new metric–target evaluations; outcome seasons 2021–2025). Direct admission lowered error for all "
        f"four: ERA {cp('era', 'C vs A', 'abstract')}, WHIP {cp('whip', 'C vs A', 'abstract')}, HR {cp('hr', 'C vs A', 'abstract')} and SB "
        f"{cp('sb', 'C vs A', 'abstract', nd=2)}, the last only {Q.cval('sb', 'C vs A', 'delta_rmse', '.3f', 'abstract', scale=-1)} steals of RMSE. "
        "It tied the bridge for HR, SB and ERA and beat it only for WHIP "
        f"({cp('whip', 'C vs B', 'abstract')}); a tuned elastic net on all candidates beat it for ERA and WHIP; and in a retrospective 2026 check no interval excluded zero. "
        "In an illustrative ranking exercise, skill-based ERA and WHIP forecasts picked pitchers who saved more runs in every season, while better hitter forecasts "
        "did not pick better hitters. A metric's role depends on the target, and forecasting the scored category directly did at least as well as routing through "
        "an intermediate skill.", size=21)

    # ============================================================================ 1 Introduction
    b.h1("1. Introduction: two questions a fantasy manager should ask")
    b.para(
        "Sprint speed is one of the most stable statistics a public analyst can download: a player's value this season predicts next season's with year-to-year "
        f"r = {num(ns['sprint_w'].reliability_r, '.2f', S['fig1'], '1')}. It sharply improves forecasts of next-season baserunning value and adds nothing to forecasts "
        "of next-season wOBA. That is the study's original point: a metric's usefulness depends on what is being forecast, and a stable metric is not automatically a "
        f"useful one {c('shmueli')}. A fantasy manager needs one more step. Leagues do not score baserunning run value or wOBA; they score stolen bases, home runs, "
        "ERA and WHIP. Does sprint speed help forecast *steals*? And is it better to use it directly in a steals forecast, or indirectly, through a forecast of "
        "baserunning value?")
    b.para("This paper answers two connected but separate questions, with the same admission rule and the same seasons:")
    b.bullets([
        "**Question 1 (original study, preserved).** For six next-season *performance* targets (wOBA, FIP, baserunning run-value rate, fielding run-value rate, "
        "hitter bWAR per 600 PA and pitcher bWAR per 200 IP), which public metrics add reliable out-of-time information beyond a strong target-specific history "
        "baseline, which are useful only as description or context, and when should an analyst leave a metric out?",
        "**Question 2 (new, registered).** For four *fantasy-scored* outcomes (next-season HR, SB, ERA and WHIP), does the same procedure find useful metrics, and "
        "do directly admitted forecasts beat a category-history baseline and a two-stage bridge built from the Question 1 forecasts? Does better category accuracy "
        "change who would be selected?",
    ])
    b.para(
        "The two questions need different designs. The six performance targets are rates that exclude playing time, and the original samples condition on players "
        "who played again. Fantasy categories are totals and ratios, and a manager drafting in March cannot condition on who stays healthy. Question 2 therefore uses "
        "draft-day pools in which a player who never returns scores zero home runs and steals, treats ERA and WHIP as undefined (never zero) for pitchers who did not "
        "pitch, and compares models on identical players. It was registered in the repository before any direct-target model was fit "
        f"({proto_ref}); the original study's 208 evaluations are reported unchanged and the {nE} new evaluations are counted separately.")
    b.para("The intended reader is a fantasy manager or public analyst. The contributions are specific and checkable:")
    b.bullets([
        "**An auditable admission rule with its human choices labelled** (Section 6), applied to targets chosen to differ (Section 3) and to four scored categories "
        "chosen for baseball reasons before any result existed (Section 4).",
        "**Stronger validation of the original six-target results**: nested chronological selection, identical-row comparisons with broad models, placebo metrics "
        "and a retrospective 2026 check (Section 7). Appendix A follows every claim of the accepted abstract.",
        "**A registered direct test on fantasy categories** with a Marcel-style baseline, genuine zeros and a selection-honest forecast bridge (Section 8): "
        "is it better to predict the category directly or through an intermediate skill target?",
        "**Player-level evidence in baseball units**, including the adjustments that made forecasts worse (Section 9), and an **illustrative selection exercise** "
        "that asks whether better forecasts pick better players (Section 10).",
        "**A companion web application** that keeps every original result and adds the direct fantasy-target results.",
    ])
    b.para(
        "The paper does not claim that its labels are universal baseball facts, that thinner models beat broad ones, or that public single-number metrics can replace "
        "the tracking, medical and scouting information of professional organizations (Section 11.4). It publishes no 2027 forecasts or draft advice.")
    b.figure("fig_q_two_questions.png",
             "The two research questions. Question 1 admits public metrics for six performance targets. Question 2 forecasts four fantasy categories directly (C), "
             "through a bridge that turns a Question 1 forecast into an input (B), or both (D, hybrid); every Question 2 comparison uses the category-history "
             "baseline (A) as its reference. The dashed box is an illustrative selection exercise (Section 10), not a draft optimizer.")

    # ============================================================================ 2 Prior work and fantasy practice
    b.h1("2. Prior work and fantasy practice")
    section_practice(b, D)
    b.para(
        "**Community views.** The audit also recorded dated reader discussions on FanGraphs and RotoGraphs: for example, skepticism that pulled fly-ball gains "
        f"persist {c('lit:R05')}, the view that speed matters less than a player's willingness and opportunity to run {c('lit:R14')}, debate about how much pitch-quality "
        f"models add {c('lit:R25')}, and frustration with playing-time projections {c('lit:R30')}. Reddit communities could not be accessed with the study's tools, so no "
        "Reddit content is used. These comments are opinions, used as hypotheses rather than evidence. In a bounded search the audit found no public head-to-head test "
        "of forecasting a fantasy category directly against routing it through a skill forecast, and no out-of-time test of sprint speed for steals since the 2023 "
        "rule changes; Question 2 provides one version of each.")

    # ============================================================================ 3 Why these six performance targets?
    b.h1("3. Why These Six Performance Targets?")
    b.para(
        "The six targets were chosen for general MLB projection before the fantasy framing existed, and they are kept unchanged. They cover four *components* of a "
        "player's contribution (hitting, the pitcher's own run prevention, baserunning, fielding) and two *aggregate* value rates that combine components (hitter and "
        "pitcher WAR). The design question was whether a metric's usefulness depends on what is being forecast. Answering it needs targets that overlap, such as wOBA "
        "and hitter WAR, and targets that should not respond to the same inputs, such as baserunning versus wOBA, or fielding versus anything a hitter does at the "
        "plate. All six are *rates*: they measure performance per opportunity and deliberately leave out playing time.")
    b.para(
        "None of the six is a standard fantasy scoring category. Default rotisserie formats score runs, home runs, RBI, stolen bases and batting average for hitters, "
        f"and wins, saves, strikeouts, ERA and WHIP for pitchers {c('fa:S01')}. The six can matter to a fantasy manager only as *intermediate* indicators, which is why "
        "Question 2 tests them as bridge inputs instead of assuming they help. Table 1 states, for each target, what it measures, why it was used, its hypothesized "
        "fantasy link, and what it does not establish; Box 1 defines the summary statistics involved.")
    run_block("six_table", ns)
    b.para("**Each target in brief: construct, role, and what the paper found.**", keep_next=True, space_after=4)
    b.bullets([
        f"**wOBA.** Weights each way of reaching base by its run value. Two-year xwOBA and exit velocity were admitted in every window, and the admitted set beat "
        f"the two-year baseline ({D.T2('hitting_woba', LIFT, sec='3')}), mostly beyond what a third season of wOBA adds ({D.HIST('hitting_woba', 'ADM vs B0+3yr', sec='3')}). "
        f"As a bridge input, the wOBA forecast improved direct HR forecasts ({cp('hr', 'B vs A', '3')}) about as much as the metrics admitted directly for HR (Section 8.2).",
        f"**FIP.** The label uses Baseball Savant's FIP where available and otherwise FIP computed from MLB Stats API counts, with a same-season constant estimated "
        f"from unweighted pitcher means (noisier than the published constant). The admitted strikeout and pitch-quality metrics gave the largest lift "
        f"({D.T2('pitching_fip', LIFT, sec='3')}). As a bridge input, the FIP forecast improved ERA ({cp('era', 'B vs A', '3')}) and WHIP ({cp('whip', 'B vs A', '3')}) "
        "forecasts beyond category history (Section 8.2).",
        "**Baserunning rate.** Baseball-Reference baserunning runs (stolen-base and caught-stealing runs plus advancement, outs on the bases and pickoffs, not "
        f"double plays {c('bref_war_pos')}) per 100 times on base. Sprint speed and attempt rate were admitted ({D.T2('baserunning_rv', LIFT, sec='3')}). As a bridge input, "
        f"the forecast improved stolen-base forecasts by a detectable but tiny amount ({cp('sb', 'B vs A', '3', nd=2)}); sprint speed admitted directly for SB did no "
        "better (Section 8.2).",
        f"**Fielding rate.** Baseball-Reference fielding and catcher runs, which rest on Defensive Runs Saved {c('bref_war_pos')}. The only admitted input was a third "
        f"season of fielding history ({D.HIST('defense_rv', 'B0+3yr vs B0', sec='3')} for that history alone). In the earlier exploratory linkage the fielding forecast "
        "added nothing to fantasy value (Section 8.5), as a boundary case should.",
        f"**Hitter bWAR/600 PA.** Combines batting, running, fielding, position and replacement level. Selection did not beat the baseline "
        f"({D.T2('overall_war', LIFT, sec='3')}); a third season of WAR history alone helped more ({D.HIST('overall_war', 'B0+3yr vs B0', sec='3')}). In the exploratory "
        "linkage its forecast mainly carried playing-time information (Section 8.5).",
        f"**Pitcher bWAR/200 IP.** Runs-allowed based, with defense and park adjustments {c('bref_war_pitch')}, and no workload floor, so its pitchers overlap with but "
        f"differ from FIP's. Selection helped ({D.T2('pitcher_war', LIFT, sec='3')}) through two-year K-BB%; its forecast added little to fantasy value (Section 8.5).",
    ])
    run_block("six_tail", ns)

    # ============================================================================ 4 Why HR, SB, ERA and WHIP?
    b.h1("4. Why HR, SB, ERA and WHIP?")
    b.para(
        "Question 2 needs outcomes that a fantasy league actually scores. Home runs, stolen bases, ERA and WHIP were fixed before any direct-target model was fit "
        "because each maps onto one of the strongest Question 1 tests, not because their effects were known to be positive. Home runs test whether contact quality "
        "transfers from wOBA to a counted power outcome. Stolen bases test whether sprint speed's value for baserunning carries over to steal volume, which also "
        "depends on attempts and opportunity. ERA tests whether FIP-type skill transfers to actual run prevention, and WHIP tests walk and hit suppression, which FIP "
        f"partly ignores. Table 2 defines each target; the ratio definitions follow MLB's glossary {c('lit:R31', 'lit:R32')}.")
    t2 = pd.DataFrame([
        ["**HR**", "Season total of home runs (count)", "Hitters with ≥150 PA in season t; a hitter with no MLB plate appearance in t+1 scores 0", "Contact quality (exit velocity, barrels, xwOBA) beyond HR history and projected PA; pairs with the wOBA bridge", "Injuries, lineup or park changes, swing changes"],
        ["**SB**", "Season total of stolen bases (count)", "Same hitter pool, zeros included", "Sprint speed and attempt behaviour beyond SB history and on-base opportunities; pairs with the baserunning bridge (run value, not volume)", "Manager green light, lineup slot, the 2023–2024 rule environment (one announced-rule indicator)"],
        ["**ERA**", "9 × earned runs / IP, with IP = outs/3 (earned runs per 9 IP)", "Pitchers meeting the FIP study's innings rule in t; defined only if IP ≥ 20 in t+1; never set to 0", "FIP-type skill and pitch traits beyond ERA history; pairs with the FIP bridge", "Defense, sequencing, park, luck on balls in play"],
        ["**WHIP**", "(walks + hits) / IP; walks include intentional walks; hit-by-pitches excluded", "Same pitcher pool and IP ≥ 20 rule", "Walk and hit suppression, which FIP partly ignores; pairs with the FIP bridge", "Hits on balls in play, defense"],
    ], columns=["Target", "Definition and unit", "Cohort and missing outcomes", "Why it was chosen", "What a forecast cannot see"])
    b.table(t2, "The four direct fantasy targets of Question 2 (registered protocol §2). Season t is the feature season and t+1 the outcome season. Counting totals "
            "in the 60-game 2020 season are scaled by 162/60.", widths=[0.55, 1.45, 1.55, 1.75, 1.25], font=16)
    b.para(
        "These are four of the ten standard 5×5 categories. Runs, RBI, batting average, wins, saves and strikeouts, and formats such as OBP, quality starts, holds or "
        "points, are outside the direct extension. Two design rules follow from fantasy use. First, **playing time is part of the outcome** for counting categories: "
        "the forecast must cover players who get hurt, demoted or released, so HR and SB use pools defined only by season t and score genuine zeros. Second, **ratios "
        "need innings**: ERA and WHIP are undefined for a pitcher who does not pitch, so their accuracy is scored on pitchers with at least 20 innings in t+1, and the "
        "attrition this causes is measured rather than hidden (Section 5.4). The registered protocol records the four targets, cohorts, baselines, candidate rules, "
        "primary comparisons and multiplicity families. It also discloses what was known when it was written: the earlier exploratory linkage (Section 8.5) and a "
        "narrower ERA check. All four targets were completed; two analyses added after the results were seen are labelled post hoc (Appendix F).")

    # ============================================================================ 5 Data, cohorts and time
    b.h1("5. Data, cohorts and time")
    run_block("data", ns)
    b.h2("5.4 Direct fantasy-target cohorts")
    hp = Q.coh_rows(H)
    pp = Q.coh_rows(Pi)
    b.para(
        "The direct targets use the same forecast-date pools. In outcome seasons 2021–2025 the hitter pool holds "
        f"{Q.logv(f'{int(hp.pool_rows.sum()):,}', Q.F_COH, '5.4', 'pool:hitter:2021-2025')} player-seasons and the pitcher pool "
        f"{Q.logv(f'{int(pp.pool_rows.sum()):,}', Q.F_COH, '5.4', 'pool:pitcher:2021-2025')}. Table 3 shows how much of each pool produced nothing the next season. "
        f"Between {Q.logv(f'{100 * hp.zero_sb_share.min():.0f}%', Q.F_COH, '5.4', 'zero_sb:min')} and {Q.logv(f'{100 * hp.zero_sb_share.max():.0f}%', Q.F_COH, '5.4', 'zero_sb:max')} "
        "of pool hitters stole no bases (some never returned), and "
        f"{Q.logv(m(f'{100 * pp.attrition_share_ip_lt_20.min():.0f}–{100 * pp.attrition_share_ip_lt_20.max():.0f}%'), Q.F_COH, '5.4', 'attrition:range')} of pool pitchers "
        "threw fewer than 20 innings, so their ERA and WHIP are undefined. The 2021 hitter pool is small because the 150-PA rule was not scaled for the 60-game 2020 "
        "season.")
    t3 = pd.DataFrame([[str(int(T)), cohv(H, T, "pool_rows", ",.0f", "Table 3"), cohv(H, T, "zero_hr_share", ".0f", "Table 3", 100) + "%",
                        cohv(H, T, "zero_sb_share", ".0f", "Table 3", 100) + "%", cohv(Pi, T, "pool_rows", ",.0f", "Table 3"),
                        cohv(Pi, T, "ratio_cohort_rows", ",.0f", "Table 3"), cohv(Pi, T, "attrition_share_ip_lt_20", ".0f", "Table 3", 100) + "%"]
                       for T in range(2021, 2027)],
                      columns=["Outcome season", "Hitter pool", "0 HR next season", "0 SB next season", "Pitcher pool", "ERA/WHIP cohort (IP ≥ 20)", "Attrition (IP < 20)"])
    b.table(t3, "Direct-target cohorts by outcome season (2026 retrospective). Hitters: at least 150 PA in season t; pitchers: the FIP study's innings rule in t.",
            widths=[0.9, 0.85, 0.95, 0.95, 0.85, 1.1, 0.95], font=16)
    a21 = Q.att[Q.att.outcome_season == 2021].iloc[0]
    b.para(
        "Attrition is not random. Pitchers who fell below 20 innings had worse baseline ERA forecasts than those who stayed (2021: "
        f"{Q.logv(f'{a21.mean_A_forecast_era_attrited:.2f}', Q.F_ATT, '5.4', 'att:2021:era_attrited')} against "
        f"{Q.logv(f'{a21.mean_A_forecast_era_retained:.2f}', Q.F_ATT, '5.4', 'att:2021:era_retained')}) and were more often relievers, so ERA and WHIP accuracy describes "
        "a selected group of pitchers who kept their jobs. Rookies and players below the season-t thresholds are outside every pool.")

    # ============================================================================ 6 Methodology
    b.h1("6. Methodology: how a metric earns admission")
    b.figure("fig1_decision_flow.png",
             "How a metric earns admission. Steps 1–4 and the gate box are statistical; the two dashed boxes are human-specified rules recorded in the metric catalog. "
             "The worked example uses the canonical seven-fold evaluation (outcome seasons 2019–2025): the same metric, sprint speed, is admitted for baserunning and labelled "
             "Diagnostic for wOBA. Feature-family definitions are also human-specified (Appendix E). "
             f"Source: canonical admission artifacts ({'commit withheld for review' if blind else 'commit 17da742'}).")
    run_block("methods_a", ns)
    run_block("methods_b", ns)
    b.h2("6.5 Direct fantasy targets: baseline, comparisons and inference")
    b.para(
        "**Category-history baseline (A).** Each direct target has a baseline built only from the category's own history, opportunity, age, role and park. Its core "
        f"is a Marcel-style rate {c('marcel')} (Equation 5): a three-season, recency-weighted rate regressed toward the league rate λ, where X is the counted event, D "
        "its opportunity, w = (5, 4, 3) for hitters and (3, 2, 1) for pitchers, and R is fixed in advance (1,200 PA for HR, 400 times on first base for steals, 120 IP "
        "for ERA and WHIP).")
    b.equation("marcel")
    b.para(
        "Projected playing time uses the Marcel-style rule 0.5·PA_t + 0.1·PA_t−1 + 200 (innings: 0.5·IP_t + 0.1·IP_t−1 + 60 for starters, 25 for relievers). The baseline "
        "then adds the projected total, last season's total and opportunity, age and age squared, role and park, all fed to a ridge regression tuned on earlier seasons. "
        "It is inspired by Marcel but is not an exact reimplementation. FIP, wOBA, baserunning value and every process metric are *not* in the baseline: they enter only "
        "through the bridge (B) or as candidates for direct admission (C). A simpler two-year baseline is kept as a sensitivity check. No public projection system could "
        "serve as a benchmark, because archived, licensed pre-season snapshots were not available (Section 2.2).")
    t6 = pd.DataFrame([
        ["A", "Category-history baseline", "nothing (reference)", "How far does category history alone go?"],
        ["B", "Two-stage bridge", "the out-of-time Question 1 forecast: wOBA → HR, baserunning → SB, FIP → ERA and WHIP", "Does an intermediate skill forecast help?"],
        ["C", "Direct admission", "metrics admitted for this category inside each training window", "Does predicting the scored category directly help?"],
        ["D", "Hybrid", "both the bridge forecast and the directly admitted metrics", "Do the two routes complement each other?"],
        ["Broad", "All candidates", "every eligible candidate: ridge (α = 1 or tuned), tuned elastic net, tuned LightGBM", "Does selection beat a well-regularized broad model?"],
    ], columns=["Code", "Model", "Added to the baseline", "Question it answers"])
    b.table(t6, "Question 2 comparisons. Every model is scored on the same out-of-time players and seasons. The 12 primary comparisons (C vs A, B vs A and C vs B for "
            "each target) are Holm-adjusted as one family; the rest are secondary (Benjamini–Hochberg within target) or sensitivity analyses.",
            widths=[0.6, 1.3, 2.75, 1.9], font=16)
    b.para(
        f"**Direct admission (C).** The original engine and gates (Equation 3) are rerun for each category inside each outer window, with the category-history "
        f"baseline. After programmatic eligibility rules, {nE} metric–category pairs were evaluated: "
        f"{Q.logv(str(Q.n_evaluated('hr')), Q.F_ELIG, '6.6', 'n_eval:hr')} for HR, {Q.logv(str(Q.n_evaluated('sb')), Q.F_ELIG, '6.6', 'n_eval:sb')} for SB and "
        f"{Q.logv(str(Q.n_evaluated('era')), Q.F_ELIG, '6.6', 'n_eval:era')} each for ERA and WHIP. The rules exclude baseline members and the target's own history "
        "in another form, list context variables without evaluating them, screen out families with no plausible link (speed metrics for home runs, power metrics for "
        "steals), and record three metrics as not evaluable because their columns are empty (xFIP, SIERA, maximum exit velocity). Metrics that share the target's "
        "counted events, such as ISO and wOBA for home runs, are evaluated but flagged as *history-derivative* and never described as new process discoveries. "
        "Intentional departures from the original studies, all registered in advance: counting targets are unweighted, ratio targets are weighted by season-t innings, "
        "and the cohorts keep players who did not return.")
    b.para(
        "**A selection-honest bridge (B).** The bridge's training rows need Question 1 forecasts that were genuinely out of time. For a row with feature season f, the "
        "bridge uses the admitted-model forecast whose metric set was chosen in the nested window f+1, using outcomes up to f only, and whose coefficients were fit "
        "on earlier seasons. Before 2021, when the procedure would have had too few inner windows to admit anything, it uses the history-baseline forecast. No upstream "
        "metric set is ever chosen using a row's own outcome season; the earlier linkage did not have this property, and its construction is kept only as a "
        "sensitivity check.")
    b.para(
        "**Estimators, rows and inference.** Models A–D are ridge regressions with the penalty tuned on inner chronological folds, trained on feature seasons 2017 "
        "onward (so that every training row has an upstream forecast) and scored on outer seasons 2021–2025. Differences in RMSE are reported in category units and as a "
        "percentage of the reference model's RMSE, with 95% paired bootstrap intervals that resample players (2,000 draws) and two-sided bootstrap p-values. A "
        "comparison *adds information* when its Holm-adjusted p is below 0.05 and the error falls; season-level consistency (seasons improved of five, and a t-interval "
        "over the five season estimates) is reported beside every verdict. The 2026 season is a retrospective check with descriptive intervals only.")
    b.para(
        "**A worked example: Projection, Diagnostic and Exclude for fantasy categories.** In the 2025 window (training outcomes through 2024):")
    b.bullets([
        f"exit velocity lowered HR error by {evv('hr', 2025, 'ev', 'delta_pct_of_baseline', '.2f', '6.6')}% in {evv('hr', 2025, 'ev', 'folds_improved', '.0%', '6.6')} of inner "
        "windows and was admitted (**Projection**);",
        f"Barrel% helped on its own ({evv('hr', 2025, 'barrel_pct', 'delta_pct_of_baseline', '.2f', '6.6')}%) but was redundant once exit velocity, from the same family, "
        "was kept; because it carries a process flag it is **Diagnostic**, not Exclude;",
        f"sprint speed lowered SB error by {evv('sb', 2025, 'sprint_speed', 'delta_pct_of_baseline', '.2f', '6.6')}% and was admitted, while stolen-base attempt rate added "
        f"nothing beyond the stolen-base history already in the baseline ({evv('sb', 2025, 'attempt_rate', 'delta_pct_of_baseline', '+.2f', '6.6')}%; **Diagnostic**);",
        f"two-year baserunning run value added nothing to SB ({evv('sb', 2025, 'br_rv_rate_w2', 'delta_pct_of_baseline', '+.2f', '6.6')}%) and has no process flag, so it "
        "is **Exclude** for this target, which says nothing about its value for baserunning.",
    ])

    # ============================================================================ 7 Results for Question 1
    b.h1("7. Results for Question 1: what survives stronger validation")
    run_block("res1", ns)
    run_block("fig2", ns)
    run_block("res2", ns)
    run_block("res3", ns)
    run_block("res5_fig", ns)
    run_block("res4", ns)
    b.para("Gate ablations and placebo metrics are in Appendix G.2: the materiality threshold and the family step move forecast error; several other gates change "
           "only labels, and no placebo metric was ever admitted.")

    # ============================================================================ 8 Results for Question 2
    b.h1("8. Results for Question 2: forecasting the categories fantasy leagues score")
    b.h2("8.1 What the procedure admitted for each category")
    b.para(
        "Table 9 lists every metric admitted in at least one window. Three patterns stand out. For home runs, the admitted process metrics were exit velocity and "
        "expected power (two-year xwOBA or xISO), alongside history-derivative metrics that re-express home runs (ISO, wOBA forms, wRC+ and OPS against right-handers). "
        "Barrel% and hard-hit rate helped alone but were redundant once exit velocity was kept. For steals, the only metric ever admitted was sprint speed, and only from "
        "the 2023 window onward, once the training data reached the seasons around the rule changes. For ERA and WHIP, strikeout rate and K-BB% windows were admitted "
        "in every window, joined by pitch traits (fastball velocity, spin, extension), CSW% and, in some windows, the in-house Stuff+; two- and three-year FIP were "
        "never admitted beyond them.")
    vc = Q.evals[Q.evals.window_T == 2026].groupby(["target", "verdict"]).size().unstack(fill_value=0)
    t9 = pd.DataFrame([[f"**{Q.TL[t]}**", Q.logv(str(Q.n_evaluated(t)), Q.F_ELIG, "Table 9", f"n_eval:{t}"), sel_txt(t),
                        Q.logv(" / ".join(str(int(vc.loc[t].get(v, 0))) for v in ("Projection", "Diagnostic", "Exclude")), Q.F_EVAL, "Table 9", f"verdicts2026:{t}")]
                       for t in Q.TARGETS], columns=["Target", "Candidates evaluated", "Admitted metrics (number of windows of 6, 2021–2026)", "Full-history verdicts: Projection / Diagnostic / Exclude"])
    b.table(t9, "Metrics admitted for each direct target. Windows 2021–2025 are nested historical; the 2026 window uses all outcomes through 2025 and gives the "
            "full-history verdicts (retrospective). † history-derivative: the metric shares the target's counted events and is not a new process discovery.",
            widths=[0.6, 0.9, 3.6, 1.45], font=16)

    b.h2("8.2 Direct admission, the bridge and the baseline on identical players")
    rows = []
    for t in Q.TARGETS:
        star = lambda cm: "*" if Q.crow(t, cm).p_adj < 0.05 else ""  # noqa: E731
        rows.append([f"**{Q.TL[t]}** ({Q.UNIT[t]})", Q.cval(t, "C vs A", "n_rows", ",.0f", "Table 10"), Q.rmse_arrow(t, "C vs A", "Table 10"),
                     cp(t, "C vs A", "Table 10", nd=1 if t != "sb" else 2) + star("C vs A"), cp(t, "B vs A", "Table 10", nd=1 if t != "sb" else 2) + star("B vs A"),
                     cp(t, "C vs B", "Table 10", nd=1 if t != "sb" else 2) + star("C vs B"),
                     Q.cval(t, "C vs A", "seasons_improved", ".0f", "Table 10") + "/5"])
    b.table(pd.DataFrame(rows, columns=["Target (unit)", "Player-seasons", "RMSE: baseline → direct", "Direct vs baseline (C vs A)", "Bridge vs baseline (B vs A)",
                                        "Direct vs bridge (C vs B)", "Seasons direct beat baseline"]),
            "Question 2 primary results, outcome seasons 2021–2025 pooled, identical players. ΔRMSE as % of the second model's RMSE with 95% paired player-cluster "
            "intervals; negative favors the first-named model. * Holm-adjusted p < 0.05 across the 12 primary comparisons (p-values in Table 19).",
            widths=[1.15, 0.75, 1.0, 1.05, 1.05, 1.05, 0.7], font=16)
    b.para(
        f"**Direct admission beat the category-history baseline for all four categories** (Table 10; Figure 6). The largest gains were for the ratios: the RMSE for "
        f"ERA moved {Q.rmse_arrow('era', 'C vs A', '8.2')} earned runs per nine innings ({cp('era', 'C vs A', '8.2')}) and for WHIP {Q.rmse_arrow('whip', 'C vs A', '8.2')} "
        f"({cp('whip', 'C vs A', '8.2')}), both improving in all five seasons. For home runs it moved {Q.rmse_arrow('hr', 'C vs A', '8.2')} ({cp('hr', 'C vs A', '8.2')}), "
        f"also in all five seasons. Steals improved least: {Q.rmse_arrow('sb', 'C vs A', '8.2')} stolen bases ({cp('sb', 'C vs A', '8.2', nd=2)}). Nothing was admitted "
        "for steals in the 2021 and 2022 windows, so the direct and baseline forecasts coincide in those seasons, and the season-level interval for steals includes zero "
        f"({Q.cval('sb', 'C vs A', 'season_t_low_pct', '+.2f', '8.2')}% to {Q.cval('sb', 'C vs A', 'season_t_high_pct', '+.2f', '8.2')}%).")
    b.para(
        "**In baseball units.** The typical (median) direct forecast differed from the baseline's by "
        f"{Q.uval('era', 'C vs A', 'abs_shift_median', '.2f', '8.2')} earned runs per nine innings (90th percentile {Q.uval('era', 'C vs A', 'abs_shift_p90', '.2f', '8.2')}), "
        f"{Q.uval('whip', 'C vs A', 'abs_shift_median', '.3f', '8.2')} WHIP, {Q.uval('hr', 'C vs A', 'abs_shift_median', '.1f', '8.2')} home runs (90th percentile "
        f"{Q.uval('hr', 'C vs A', 'abs_shift_p90', '.1f', '8.2')}) and {Q.uval('sb', 'C vs A', 'abs_shift_median', '.2f', '8.2')} steals. The direct forecast was closer to the "
        f"outcome for {Q.uval('era', 'C vs A', 'share_helped', '.0%', '8.2')} of pitcher-seasons for ERA ({Q.uval('era', 'C vs A', 'share_hurt', '.0%', '8.2')} farther), "
        f"{Q.uval('whip', 'C vs A', 'share_helped', '.0%', '8.2')} for WHIP and {Q.uval('hr', 'C vs A', 'share_helped', '.0%', '8.2')} of hitter-seasons for home runs. "
        "Mean absolute error moved from "
        f"{Q.mae_arrow('era', 'C vs A', '8.2')} for ERA and {Q.mae_arrow('hr', 'C vs A', '8.2')} for home runs. These are changes in forecast error, not runs saved "
        "or fantasy points.")
    b.para(
        f"**The bridge helped too, almost as much.** Adding the Question 1 forecast to the baseline improved ERA ({cp('era', 'B vs A', '8.2')}), WHIP "
        f"({cp('whip', 'B vs A', '8.2')}), home runs ({cp('hr', 'B vs A', '8.2')}) and steals ({cp('sb', 'B vs A', '8.2', nd=2)}). Head to head, direct admission and "
        f"the bridge showed no detectable difference for home runs ({cp('hr', 'C vs B', '8.2')}), steals ({cp('sb', 'C vs B', '8.2', nd=2)}) or ERA "
        f"({cp('era', 'C vs B', '8.2')}). Direct admission was better only for WHIP ({cp('whip', 'C vs B', '8.2')}), in all five seasons. A plausible mechanism is that "
        "WHIP counts hits on balls in play, which FIP leaves out, while the WHIP-specific candidates (strike%, zone-contact rate, CSW%) carry information about walks "
        "and contact allowed. For the other three categories, the intermediate forecast already carried the relevant skill.")
    b.figure("fig_q_direct_forest.png",
             "Question 2 primary comparisons for each category. Blue: outcome seasons 2021–2025 pooled (filled when Holm-adjusted p < 0.05). Orange: the retrospective "
             "2026 season (exploratory; no p-values). ΔRMSE as % of the second-named model's RMSE; 95% paired player-cluster intervals; left of zero favors the first-named "
             "model. Source: results/nested_target_model_comparisons.csv and results/retrospective_2026.csv.")
    b.figure("fig_q_per_season.png",
             "Season-by-season change in error against the category-history baseline: direct admission (blue) and the bridge (violet), outcome seasons 2021–2025, with the "
             "retrospective 2026 season hollow. For steals, nothing was admitted in the 2021 and 2022 windows, so the direct model equals the baseline in those seasons. "
             "Five seasons give very coarse season-level inference. Source: results/uncertainty.csv.")

    b.h2("8.3 Broad models and the hybrid")
    rows = []
    for t in Q.TARGETS:
        rows.append([f"**{Q.TL[t]}**", cp(t, "D vs C", "Table 11", nd=2), cp(t, "KS_enet vs C", "Table 11", nd=2), cp(t, "KS_lgbm vs C", "Table 11", nd=2),
                     cp(t, "KS_ridge_tuned vs C", "Table 11", nd=2), cp(t, "KS_ridge vs C", "Table 11", nd=2)])
    b.table(pd.DataFrame(rows, columns=["Target", "Hybrid vs direct (D vs C)", "Tuned elastic net, all candidates", "Tuned LightGBM, all candidates",
                                        "Tuned ridge, all candidates", "Ridge α = 1, all candidates"]),
            "Secondary comparisons against direct admission (outcome seasons 2021–2025, identical players). Each column is the named model minus direct admission; "
            "negative favors the named model. Benjamini–Hochberg adjustment within target is reported in Table 19.", widths=[0.6, 1.2, 1.2, 1.2, 1.2, 1.2], font=16)
    b.para(
        f"**Selection did not beat a well-regularized broad model.** A tuned elastic net on every eligible candidate was more accurate than direct admission for ERA "
        f"({cp('era', 'KS_enet vs C', '8.3', nd=2)}) and WHIP ({cp('whip', 'KS_enet vs C', '8.3', nd=2)}) and tied for home runs and steals; tuned LightGBM tied everywhere. "
        f"Only the lightly regularized all-candidate ridge model lost badly (for WHIP {cp('whip', 'KS_ridge vs C', '8.3', nd=1)}), the same pattern as for the original "
        "targets (Section 7.3). The value of admission is therefore a short, auditable list of metrics with recorded reasons, not superior accuracy.")
    b.para(
        f"**The two routes barely complement each other.** The hybrid beat direct admission only for steals, by a negligible "
        f"{cp('sb', 'D vs C', '8.3', nd=2)}, was worse for home runs ({cp('hr', 'D vs C', '8.3', nd=2)}), and was indistinguishable for ERA and WHIP. "
        "Once the admitted metrics are in the model, the bridge forecast adds almost nothing.")

    b.h2("8.4 Robustness, the 2026 season and post hoc checks")
    b.bullets([
        f"**Pre-declared sensitivities** left every primary conclusion unchanged: a fixed ridge penalty (ERA C vs A {cp('era', 'C|alpha1 vs A|alpha1', '8.4')}); training "
        f"from 2015 (HR {cp('hr', 'C|train2015 vs A|train2015', '8.4')}); dropping 2020 outcomes (SB {cp('sb', 'C|no2020 vs A|no2020', '8.4', nd=2)}); and the older bridge "
        f"construction (ERA {cp('era', 'B_old vs A', '8.4')}).",
        f"**Weighting ratio errors by realized innings**, which is how errors move team ERA and WHIP, made the gains larger: ERA {cp('era', 'C vs A', '8.4', variant='realised-IP weights')} "
        f"and WHIP {cp('whip', 'C vs A', '8.4', variant='realised-IP weights')}; restricting to pitchers with at least 50 innings gave ERA "
        f"{cp('era', 'C vs A', '8.4', variant='IP >= 50 cohort')}.",
        f"**A simpler two-year baseline** was worse than the Marcel-style baseline for HR ({cp('hr', 'A2 vs A', '8.4')}) and SB ({cp('sb', 'A2 vs A', '8.4')}) but not for "
        f"ERA ({cp('era', 'A2 vs A', '8.4')}): a weak baseline would have exaggerated counting-stat metric gains.",
        f"**The 2026 season did not confirm.** Every primary interval included zero: direct versus baseline was ERA {Q.r26pct('era', 'C vs A', '8.4')}, WHIP "
        f"{Q.r26pct('whip', 'C vs A', '8.4')}, HR {Q.r26pct('hr', 'C vs A', '8.4')} and SB {Q.r26pct('sb', 'C vs A', '8.4', nd=2)}. The point estimates favored direct "
        "admission for all four, but one season of about 300–400 players, already played and partly inspected, has little power.",
        f"**Post hoc: how much of the HR gain is re-expressed home-run history?** A strictly process-only model (exit velocity, two-year xwOBA or xISO, line-drive rate) "
        f"still beat the baseline ({Q.postpct('hr', 'C_proc_strict vs A', '8.4')}); the history-derivative metrics added about "
        f"{Q.postpct('hr', 'C vs C_proc', '8.4')} more. Clipping negative count forecasts at zero left every conclusion unchanged (HR {Q.postpct('hr', 'C_clip0 vs A_clip0', '8.4')}).",
    ])

    b.h2("8.5 Relation to the earlier exploratory linkage")
    b.para(
        "An earlier, exploratory analysis linked the six Question 1 forecasts to all ten 5×5 categories, points and a 5×5 value score (Appendix D, Figure 11). Its "
        "category baseline was richer: for pitchers it already contained strikeouts per inning, walks and wins, so the FIP forecast added only about 1% for ERA "
        f"({D.Fp(Pi, 'ERA', TF, 'fip', sec='8.5')}) and WHIP ({D.Fp(Pi, 'WHIP', TF, 'fip', sec='8.5')}), and the wOBA → HR and baserunning → SB links did not survive "
        "adjustment. The registered direct study deliberately keeps its baseline to the category's own history, so its gains include what strikeout rate and contact "
        "quality contribute themselves. The two analyses are consistent once the baselines are compared: skill information helps forecast ERA and WHIP, and the size of "
        "the gain depends on how much skill information the reference model already holds. The linkage's other findings (raw sprint speed carried more steals "
        "information than the baserunning forecast; WAR forecasts mostly carry playing time; no fantasy signal from fielding) remain exploratory.")

    # ============================================================================ 9 Player examples
    b.h1("9. Player examples in baseball units")
    b.h2("9.1 Original targets: Stuff+, strikeout rate, xwOBA and sprint speed")
    run_block("stories_main", ns)
    b.para("Named cases for strikeout rate, xwOBA and sprint speed, chosen by a fixed rule, are in Appendix G.3 (Table 20). In brief, xwOBA's adjustments helped more "
           "often for apparent over-performers (\"sell high\") than for apparent under-performers (\"buy low\"), and sprint speed moved wOBA forecasts by essentially nothing.")
    b.h2("9.2 Direct fantasy targets: cases chosen by a declared rule")
    b.para(
        "For each category, the registered rule picked five player-seasons from the 2021–2025 test rows: the largest improvement and the largest harm in absolute error "
        "when direct admission replaced the baseline (extremes, chosen for illustration), two random draws among forecasts that moved, and the forecast at the median "
        "shift (Figure 9; Table 12). Each player appears once.")
    rows = []
    for t in Q.TARGETS:
        g = Q.cases[Q.cases.target == t].reset_index(drop=True)
        for i, r in g.iterrows():
            f = Q.UFMT[t]
            rows.append([Q.TL[t], f"{r.player}", f"{int(r.feature_season)}→{int(r.outcome_season)}",
                         {"extreme (largest error reduction; chosen for illustration)": "Most helped", "extreme (largest error increase; chosen for illustration)": "Most hurt",
                          "random draw (seed 42) among rows whose forecast moved > 0.01": "Random", "median absolute forecast shift": "Median shift"}[r.selection],
                         casev(t, i, "lead_metric_pool_percentile", ".0f", "Table 13"),
                         casev(t, i, "baseline_forecast", f, "Table 13") + " → " + casev(t, i, "direct_forecast", f, "Table 13"),
                         casev(t, i, "realised", f if t in ("era", "whip") else ".0f", "Table 13"), casev(t, i, "signed_change_abs_error", "+" + f, "Table 13")])
    b.table(pd.DataFrame(rows, columns=["Target", "Player", "Seasons", "Rule", "Lead metric percentile", "Forecast: baseline → direct", "Realized", "Error change"]),
            "Direct-target player cases (declared rule, protocol §12). Lead metric fixed by mechanism before selection: exit velocity (HR), sprint speed (SB), strikeout "
            "rate (ERA, WHIP); percentile within the season-t pool. Error change = |realized − direct| − |realized − baseline| in the target's units; negative = helped. "
            "A linear model can forecast below zero for counts.", widths=[0.5, 1.35, 0.7, 0.85, 0.75, 1.15, 0.6, 0.65], font=15, keep_together=False)
    jd, ruiz, diaz, sp = (Q.cases[Q.cases.target == t].reset_index(drop=True) for t in ("hr", "sb", "era", "whip"))
    b.para(
        f"The extremes show both what the metrics see and what they miss. Aaron Judge's 2023 exit velocity ranked at the top of the pool, and it raised his 2024 home-run "
        f"forecast from {casev('hr', 0, 'baseline_forecast', '.1f', '9.2')} to {casev('hr', 0, 'direct_forecast', '.1f', '9.2')}. He hit "
        f"{casev('hr', 0, 'realised', '.0f', '9.2')}, so the metric moved the forecast the right way, and it was still far too low. Edwin Díaz's 2024 strikeout rate, "
        f"also at the top of the pool, cut his 2025 ERA forecast from {casev('era', 0, 'baseline_forecast', '.2f', '9.2')} to {casev('era', 0, 'direct_forecast', '.2f', '9.2')}; "
        f"his realized ERA was {casev('era', 0, 'realised', '.2f', '9.2')}. The harms are just as instructive. Esteury Ruiz's top-tier sprint speed kept his 2024 steals "
        f"forecast high ({casev('sb', 0, 'direct_forecast', '.1f', '9.2')}, slightly below the baseline's); he stole {casev('sb', 0, 'realised', '.0f', '9.2')} in the majors "
        "that season, and no input here can see a change in role or playing time. For WHIP, Aroldis Chapman's elite strikeout rate lowered his 2024 forecast to "
        f"{casev('whip', 1, 'direct_forecast', '.2f', '9.2')}, but his realized WHIP was {casev('whip', 1, 'realised', '.2f', '9.2')}, about the same as the baseline "
        f"forecast of {casev('whip', 1, 'baseline_forecast', '.2f', '9.2')}. The random and median cases are the typical ones: forecasts moved by a few tenths of a home run, a "
        "fraction of a steal or a few hundredths of WHIP, and helped about as often as they hurt for any single player; the population-wide shares are in Section 8.2.")
    b.figure("fig_q_cases.png",
             "Direct-target player cases: baseline forecast (open circle), direct-admission forecast (blue) and realized outcome (orange diamond), in each category's units. "
             "The extremes are chosen for illustration and are not typical; the random draws and median shift show ordinary cases. Source: "
             "results/player_forecasts/direct_target_cases.csv.")

    # ============================================================================ 10 Fantasy decisions
    b.h1("10. Fantasy decisions: did better forecasts pick better players?")
    b.para(
        "Smaller forecast error does not automatically change who a manager would pick. To test this without a draft simulator, each season's pool was ranked under "
        "each forecast (A, B, C, D) and the top 150 hitters and top 100 pitchers were selected, roughly the active rosters of a 12-team league. Hitters were ranked by "
        "the sum of z-scores of projected home runs and steals. Pitchers were ranked by volume-weighted ratio value (Equation 7), with team ratios always computed from "
        f"totals (Equation 6) {c('lit:R33')} and projected innings the same for every policy, so only the ERA and WHIP forecasts differ. Realized value uses the same formulas with "
        "realized totals, crediting nothing to players who did not play. There is no average draft position, roster position or replacement level, so this is an "
        "illustrative selection-ranking exercise, not a draft optimizer.")
    b.equation("team")
    b.equation("pvalue")
    rows = []
    for g, lab in ((H, "Hitters (top 150; HR + SB)"), (Pi, "Pitchers (top 100; ERA + WHIP)")):
        for pol, plab in (("B", "Bridge"), ("C", "Direct"), ("D", "Hybrid")):
            unit = (Q.dval(g, pol, "mean_diff_hr", "+.1f", "Table 14") + " HR, " + Q.dval(g, pol, "mean_diff_sb", "+.1f", "Table 14") + " SB") if g == H else \
                   (Q.dval(g, pol, "mean_diff_runs_saved", "+.0f", "Table 14") + " ER saved, " + Q.dval(g, pol, "mean_diff_baserunners_saved", "+.0f", "Table 14") + " fewer BB+H, "
                    + Q.dval(g, pol, "mean_diff_ip", "+.0f", "Table 14") + " IP")
            rows.append([lab if pol == "B" else "", plab, Q.dval(g, pol, "mean_diff_realised_value", "+.1f", "Table 14") + " [" + Q.dval(g, pol, "t_low", "+.1f", "Table 14")
                         + ", " + Q.dval(g, pol, "t_high", "+.1f", "Table 14") + "]", Q.dval(g, pol, "seasons_better", ".0f", "Table 14") + "/5", unit,
                         Q.dval(g, pol, "mean_overlap_with_A", ".0f", "Table 14")])
    b.table(pd.DataFrame(rows, columns=["Group", "Policy vs baseline", "Realized value difference [t-interval]", "Seasons better", "Per season, in units (all selected players)",
                                        "Picks shared with baseline"]),
            "Illustrative selection exercise, outcome seasons 2021–2025. Realized value = sum of season-pool category z-scores over the selected players; differences "
            "are policy minus the category-history baseline, averaged over five seasons, with t-intervals over the five season differences (descriptive).",
            widths=[1.25, 0.85, 1.35, 0.6, 1.85, 0.75], font=16)
    b.para(
        f"**Pitchers: yes, in every season.** Ranking by the direct ERA and WHIP forecasts selected pitchers who realized more ratio value than the baseline's picks in "
        f"all five seasons ({Q.dval(Pi, 'C', 'mean_diff_realised_value', '+.1f', '10')} summed z-units per season). In baseball terms, the direct-model picks allowed "
        f"about {Q.dval(Pi, 'C', 'mean_diff_runs_saved', '.0f', '10')} fewer earned runs than the reference rate per season across the 100 picks, roughly ten per team in a "
        f"12-team league. Part of the gain came from volume: those pitchers also threw about {Q.dval(Pi, 'C', 'mean_diff_ip', '.0f', '10')} more innings, because "
        "skill-based forecasts favored pitchers who kept their jobs. The bridge and the hybrid did about as well. The baseline here ranks pitchers by ERA and WHIP history "
        "alone, a deliberately simple reference; public projections already use strikeout skill, so this shows why skill matters, not an edge over consensus rankings.")
    b.para(
        f"**Hitters: no.** The direct-model top 150 realized slightly less home-run-plus-steals value than the baseline's ({Q.dval(H, 'C', 'mean_diff_realised_value', '+.1f', '10')}; "
        f"better in {Q.dval(H, 'C', 'seasons_better', '.0f', '10')} of 5 seasons), and the two rankings shared {Q.dval(H, 'C', 'mean_overlap_with_A', '.0f', '10')} of their 150 "
        "picks. Small accuracy gains for counting categories barely reorder the players who matter, and playing time, which every policy forecasts the same way, dominates "
        "realized totals. The earlier exploratory backtest of full 5×5 value reached the same conclusion: rank agreement improved slightly but the players actually picked "
        f"were not detectably better (Spearman ρ for hitters {num(ns['rho_h_b'], '.3f', S['rv'], '10')} → {num(ns['rho_h_a'], '.3f', S['rv'], '10')}).")
    b.figure("fig_q_decision.png",
             "Illustrative selection exercise: realized category value of each policy's picks minus the category-history baseline's picks, per season. A: hitters ranked by "
             "HR + SB value (top 150). B: pitchers ranked by volume-weighted ERA + WHIP value (top 100; Equation 7). No ADP, positions or replacement level. Source: results/decision_value.csv.")

    # ============================================================================ 11 Discussion
    b.h1("11. Discussion")
    b.h2("11.1 Answers to the two questions")
    b.para(
        "**Question 1.** Public metrics earned a place in next-season performance forecasts for five of six targets, with the clearest gains for FIP and baserunning, "
        "and the same metric did different jobs: sprint speed for baserunning but not for batting, strikeout and pitch-quality metrics for FIP. Several accepted-abstract "
        "claims narrowed under stronger validation (Appendix A), and a tuned elastic net was as accurate as selection.")
    b.para(
        "**Question 2.** The same procedure, applied directly to fantasy categories, admitted sensible metrics (exit velocity and expected power for home runs, sprint "
        "speed for steals, strikeout and command metrics for ERA and WHIP) and beat a category-history baseline for all four categories, with gains large enough to "
        "matter for ERA and WHIP and practically negligible for steals. Predicting the category directly was at least as good as routing it through a Question 1 forecast "
        "and better for WHIP, but the intermediate forecasts were not useless: for HR, SB and ERA they did about as well. For pitchers, better ratio forecasts changed "
        "who would be selected in every season; for hitters they did not.")
    b.h2("11.2 Where fantasy conventional wisdom agrees and disagrees with the evidence")
    audit = pd.DataFrame([
        [f"Barrel% and exit velocity flag power {c('fa:S17', 'lit:R05')}", f"Direct HR: exit velocity admitted in every window; Barrel% redundant once exit velocity is kept; process-only HR model {Q.postpct('hr', 'C_proc_strict vs A', 'Table 15')} (post hoc)", "Supported for exit velocity; Barrel% adds nothing beyond it"],
        [f"xwOBA above wOBA marks an unlucky hitter (buy low); below, regression (sell high) {c('mlb_xwoba', 'szym_xstats')}", f"xwOBA (two-year) → wOBA, outer 2021–25 {D.T3('H1', 'Nested 2021–25, %', sec='Table 15')}; two-year xwOBA also admitted for HR; \"sell high\" held up better than \"buy low\" (Appendix G.3)", "Supported for forecasting; asymmetric"],
        [f"FIP-type skill projects ERA better than ERA itself {c('fa:S19', 'lit:R19')}", f"Direct ERA: K% and K-BB% admitted in every window; FIP history never admitted beyond them; direct {cp('era', 'C vs A', 'Table 15')}, bridge {cp('era', 'B vs A', 'Table 15')}", "Supported for strikeout skill, less for FIP itself"],
        [f"The estimator signal carries over to WHIP {c('fa:S22')}", f"Direct WHIP {cp('whip', 'C vs A', 'Table 15')}; direct beat the FIP bridge {cp('whip', 'C vs B', 'Table 15')}", "Supported; WHIP needs its own inputs"],
        [f"K-BB% is the best quick indicator of pitching skill {c('fa:S21', 'fa:S16')}", "K% and K-BB% windows admitted for ERA and WHIP; BB% alone added nothing to WHIP; FIP study: K% carries the signal (Appendix G.1)", "Qualified: the strikeout part does the work"],
        [f"Stuff+ predicts future results {c('fg_stuff', 'lit:R25')}", f"In-house Stuff+ admitted for ERA in {Q.logv(str(int(Q.admitted_counts('era').get('stuff_plus', 0))), Q.F_SETS, 'Table 15', 'stuffplus:era:windows')} of 6 windows and for WHIP in {Q.logv(str(int(Q.admitted_counts('whip').get('stuff_plus', 0))), Q.F_SETS, 'Table 15', 'stuffplus:whip:windows')}; small for FIP (Section 7.4)", "Weak support; this is not FanGraphs' Stuff+"],
        [f"Fast runners are steals targets; attempts and opportunity matter most {c('fa:S27', 'fa:S28', 'lit:R14')}", f"Direct SB: sprint speed admitted only from the 2023 window; attempt rate added nothing beyond SB history; gain {cp('sb', 'C vs A', 'Table 15', nd=2)}", "Speed helps a little; history already holds the attempt signal"],
        [f"The 2023 rule changes turned speed into steals {c('lit:R15', 'lit:R16', 'lit:R13')}", "Sprint speed entered once training reached 2023 outcomes; the largest steals gain was in 2023 (Figure 7)", "Consistent, but one rule era cannot separate cause"],
        [f"Two-stage skill forecasts are as good as direct category forecasts (implicit in projection practice) {c('fa:S39')}", f"Direct vs bridge: HR {cp('hr', 'C vs B', 'Table 15')}, ERA {cp('era', 'C vs B', 'Table 15')}, WHIP {cp('whip', 'C vs B', 'Table 15')}", "Ties except WHIP, where direct wins"],
        [f"WAR is not fantasy value; defense matters only through playing time {c('fa:S30', 'fa:S31')}", "Exploratory linkage: WAR forecasts mostly carried playing time; no fielding signal (Section 8.5)", "Agrees"],
        [f"Playing time dominates fantasy value {c('fa:S32', 'lit:R28', 'lit:R30')}", "Not tested: every policy uses the same playing-time inputs; hitter selections barely changed (Section 10)", "Not tested"],
    ], columns=["Belief as published (sources)", "Closest test in this paper", "Reading"])
    b.table(audit, "Conventional-wisdom audit. Beliefs as stated in public fantasy analysis and documentation (full list with dates in the repository's practice "
            "audit), matched to the closest test here. Community comments are opinions used as hypotheses. ΔRMSE % with 95% player-cluster intervals, outcome seasons "
            "2021–2025.", widths=[1.85, 2.95, 1.7], font=15, keep_together=False)
    b.para(
        "The beliefs that hold up are category-matched: exit velocity for home runs, strikeout skill for ERA and WHIP, and, modestly, speed for steals. Where practice "
        "outruns the evidence is in assuming that more Statcast inputs always help (Barrel% added nothing beyond exit velocity; the in-house Stuff+ was admitted "
        "inconsistently), that a stable metric is a useful one (sprint speed is very stable and its steals gain is tiny), and that correlation is information: "
        "forecasts of wOBA and baserunning correlate strongly with home runs and steals, yet add only a little once category history is known.")
    b.h2("11.3 Target, baseline, model and era conditionality")
    b.para(
        "Every result is conditional on the target, the baseline, the population, the estimator and the seasons. The same metric changes role across targets, and "
        f"Question 2 shows that the size of a metric's gain also depends on the baseline: against a category-history baseline, the FIP forecast improved ERA forecasts "
        f"by {cp('era', 'B vs A', '11.3', brackets=False)}; against the earlier linkage's richer baseline, by {D.Fp(Pi, 'ERA', TF, 'fip', sec='11.3')}. Selection's advantage over an all-metric ridge model reflects estimation noise that a "
        "tuned elastic net already controls, and broad models won for aggregate targets and for ERA and WHIP. Admission was not re-run inside the non-linear models.")
    run_block("frontoffice", ns)
    b.h2("11.6 Alternative explanations")
    b.bullets([
        "**A weak baseline.** Question 1 uses a two-year history baseline; Table 7 separates what a third season adds. Question 2 uses a stronger Marcel-style baseline, "
        "and the simpler two-year version would have inflated counting-stat gains (Section 8.4).",
        "**Selection on the evaluation years.** Nested selection removes it in both questions; its effect on Question 1 was at most about half a percent of RMSE.",
        "**Re-expressed history.** Some admitted metrics share the target's counted events (ISO for home runs; target-history windows in Question 1). They are flagged, "
        "and the process-only HR model still beat the baseline.",
        "**Multiplicity.** Primary families are Holm-adjusted and secondary families BH-adjusted. The direct-target protocol was registered before fitting, but the "
        "seasons were not new, so the evidence is retrospective.",
        f"**Season effects and era changes.** Player-cluster intervals describe players within 2021–2025; season-level variation is larger {c('cameron')}. The 2020 "
        "season was 60 games, and the 2023 rule changes (pitch timer, pickoff limits, larger bases, shift restrictions) changed the steals environment.",
        "**Survivorship and attrition.** The original samples exclude players who lost their jobs; the direct counting targets keep them, but ERA and WHIP accuracy "
        "is conditional on pitching at least 20 innings, and those pitchers had better baseline forecasts. Rookies are outside every population.",
    ])

    # ============================================================================ 12 Limitations
    b.h1("12. Limitations and reproducibility")
    b.bullets([
        "**No prospective test.** The 2021–2025 evaluations are nested but retrospective, and the 2026 season had already been played. A prospective test would freeze "
        "2027 forecasts and the protocol before Opening Day 2027.",
        "**Four of ten categories.** R, RBI, AVG, W, SV and K, and points formats, were not studied directly.",
        "**Playing time is not modelled separately.** Every Question 2 model shares the same Marcel-style playing-time inputs, so claims about playing time are untested.",
        "**Ratios are conditional on pitching.** About a quarter of the pitcher pool falls out of the ERA and WHIP accuracy cohort each season.",
        "**No external projections, ADP or roster positions.** Gains are measured against a transparent Marcel-style baseline, not Steamer, ZiPS, ATC or THE BAT, and "
        "the selection exercise is illustrative.",
        "**Human-specified labels and screens.** Role flags, process flags, family definitions and the target-relevance screens are human choices.",
        "**Particular metric versions.** Stuff+ is this study's own model; WAR is Baseball-Reference's. xFIP, SIERA and maximum exit velocity could not be evaluated.",
        "**Data rights.** MLB Advanced Media and Sports Reference terms restrict redistribution; the repository ships code, checksums and aggregate results, not raw "
        "panels (Appendix C).",
    ])
    b.para(
        "**Reproducibility.** Every number in the text, tables and figures is written to a claims ledger with its source file and row. The direct-target pipeline is "
        "deterministic; a fresh-process rerun of one complete window reproduced its stored outputs exactly, and programmatic leakage checks (outcome alignment, history "
        "recomputation, window boundaries, the selection-honest bridge, training-only imputation) all passed (Appendix C).")
    b.para(
        "A metric's job depends on the forecast, and the forecast a fantasy manager cares about is the category itself. Asked directly, the public metrics that earned "
        "a place were the ones fantasy analysts already favor for each category, their gains were real but modest, and for steals they were close to nothing. The "
        "procedure's value lies as much in what it declines to promote, and in the failures it records, as in what it admits.")

    # ============================================================================ Appendices
    run_block("appA", ns)
    run_block("appB", ns)
    b.unnumbered("Appendix C. Reproducibility and data rights")
    if blind:
        repo_sentence = ("Code, the registered protocol and its amendments, aggregate results, figure data, checksums and the web application are in public "
                         f"repositories whose links are given in the submission form {c('repo')}. Commit identifiers are withheld here for review.")
    else:
        repo_sentence = (f"Code, the registered protocol (commit 91233dd) and its amendments, aggregate results, figure data, checksums and the web application are public "
                         f"{c('repo')}; the canonical study is commit 17da742. An earlier version is available as a preprint {c('preprint')}.")
    b.para(
        repo_sentence + " Question 1: the canonical study and the November 2026 reanalysis were re-run on 2026-11-13 (71 automated tests passed; 55 of 55 reproduction "
        "checks matched; all 873 baseline files byte-identical to their recorded SHA-256 values). Question 2: the protocol was committed before any direct-target model "
        "was fit; the pipeline (`two_question/experiments/tq01`–`tq09`) rebuilds cohorts, admission, models, inference, the selection exercise, player cases, audits and "
        "figures from the same inputs, whose SHA-256 hashes are recorded. Programmatic audits verified that outcomes match raw season totals (zeros for non-returners), "
        "that history features recompute from seasons up to t, that no outcome-year column entered any model, that every window uses only earlier seasons, and that "
        "the bridge is selection-honest; a fresh-process rerun of one full window matched the stored predictions exactly. Raw MLB Advanced Media and "
        "Baseball-Reference tables and player-season panels are not redistributed because their terms restrict redistribution; the repositories contain scripts that "
        f"rebuild them, with checksums that verify a rebuild {c('fa:S50')}. Innings are always computed from recorded outs; the original panels' innings column uses "
        "baseball's .1/.2 notation, which the direct-target code never parses as a decimal.", size=20)
    run_block("appD", ns)
    b.figure("fig6_fantasy_linkage.png",
             "Earlier exploratory linkage: change in out-of-time error for each fantasy category when one Question 1 forecast is added to that analysis's category-history "
             "baseline (outcome seasons 2021–2025 pooled; identical players). Marker: verdict after multiplicity adjustment. Bold outline: the eight linkages pre-specified "
             "as primary in that analysis. Superseded for HR, SB, ERA and WHIP by the registered direct study (Section 8).")
    run_block("appE", ns)
    b.unnumbered("Appendix F. Direct-target protocol details, eligibility and full comparisons")
    el = Q.elig.groupby(["target", "status"]).size().unstack(fill_value=0)
    lab = {"evaluated": "Evaluated", "excluded_baseline_member": "Baseline member", "excluded_target_alias": "Target history alias",
           "excluded_context_role": "Context role (not evaluated)", "excluded_family_screen": "Family screen", "excluded_infeasible": "Not evaluable (empty column)",
           "excluded_catalog_scope": "Outside the target's candidate catalog"}
    t19 = pd.DataFrame([[lab[s]] + [Q.logv(str(int(el.loc[t].get(s, 0))), Q.F_ELIG, "Table 19", f"elig:{t}:{s}") for t in Q.TARGETS] for s in lab],
                       columns=["Status", "HR", "SB", "ERA", "WHIP"])
    b.table(t19, "Candidate eligibility for the direct targets (programmatic rules, protocol §6). Every metric in the original study's catalogs for the relevant "
            "player type appears once per target; metrics from catalogs outside a target's candidate pool are listed as out of scope.",
            widths=[2.5, 0.9, 0.9, 0.9, 0.9], font=16)
    rows = []
    for _, r in Q.cmp[Q.cmp.family.isin(["primary", "secondary"]) & Q.cmp.variant.eq("main")].iterrows():
        rows.append([Q.TL[r.target], r.comparison, r.family, cp(r.target, r.comparison, "Table 20", nd=2),
                     Q.logv(m(f"{r.delta_mae:+.3f}"), Q.F_CMP, "Table 20", f"Q2:{r.target}:{r.comparison}:delta_mae"),
                     Q.logv(f"{r.p_two_sided:.3f}", Q.F_CMP, "Table 20", f"Q2:{r.target}:{r.comparison}:p"), pholm_txt(r), {"adds information (player level)": "adds information", "worse (player level)": "worse", "no detectable difference": "no difference"}[r.verdict],
                     f"{int(r.seasons_improved)}/5"])
    b.table(pd.DataFrame(rows, columns=["Target", "Comparison", "Family", "ΔRMSE %", "ΔMAE (units)", "Raw p", "Adjusted p", "Verdict", "Seasons improved"]),
            "All primary and secondary direct-target comparisons (outcome seasons 2021–2025). Primary: Holm over 12; secondary: Benjamini–Hochberg within target. "
            "The smallest attainable bootstrap p is about 0.001.", widths=[0.45, 1.15, 0.65, 1.15, 0.65, 0.5, 0.6, 1.2, 0.55], font=14, keep_together=False)
    b.para(
        "**Amendments.** Two analyses were added after the primary results were seen and are labelled post hoc wherever they appear: (1) the process-only HR model, "
        "which separates admitted metrics that re-express home runs from process metrics; (2) clipping negative count forecasts at zero. Neither changes a primary "
        "result. The registered protocol, the hypotheses table and the amendments log are in `two_question/protocol/`.", size=20)
    b.unnumbered("Appendix G. Supplementary detail for Question 1")
    b.para("This appendix holds Question 1 analyses that support the main text but are not needed to follow its argument.", size=20)
    run_block("methods_kbb", ns)
    run_block("res5_text", ns)
    b.para("**G.3 More named cases for the original targets.**", keep_next=True, space_after=4)
    run_block("stories_extra", ns)
    b.references(full_bibliography(blind))
    return b


def pholm_txt(r):
    s = "< 0.001" if r.p_adj < 0.001 else f"{r.p_adj:.3f}"
    return Q.logv(s, Q.F_CMP, "Table 20", f"Q2:{r.target}:{r.comparison}:p_adj")


def main():
    out_dir = HERE
    for blind in (True, False):
        b = build(blind)
        assert b.fig_n == len(FIG_ORDER), (b.fig_n, len(FIG_ORDER))
        assert b.tab_n == len(TAB_ORDER), (b.tab_n, len(TAB_ORDER), b.tables_seen)
        out = out_dir / ("sloan_2027_two_question_blind.docx" if blind else "sloan_2027_two_question_named.docx")
        b.save(out)
        claims = pd.DataFrame(CLAIMS)
        claims.insert(0, "claim_id", range(1, len(claims) + 1))
        if blind:
            claims.to_csv(TQ / "audits" / "claims_to_evidence_paper.csv", index=False)
            pd.DataFrame({"table": range(1, len(b.tables_seen) + 1), "planned": TAB_ORDER, "caption_start": b.tables_seen}).to_csv(TQ / "audits" / "table_order_check.csv", index=False)
        print(out.name, "figures", b.fig_n, "tables", b.tab_n, "equations", b.eq_n, "references", len(b.ref_order), "claims", len(claims))


if __name__ == "__main__":
    main()
