"""Final submission manuscript for Paper ID 18 (MIT Sloan SSAC 2027, Baseball track): two questions, one admission rule.

Question 1 (original six performance targets) reuses the verified text blocks of sloan2027_fantasy/paper/build_content.py, executed
unchanged except for cross-reference renumbering, table font sizes and stand-alone figure captions (see BLOCKS); Question 2 (direct
HR/SB/ERA/WHIP targets) and the framing are written here, with every number read from committed result files through the tq_content
getters and logged to the claims ledger.

Structure of the 2026-11-30 final revision (the 2026-11-25 builder is archived in archive_2026-11-25/):
  1 Introduction (Box 1)  2 Prior work  3 Question 1 design  4 Question 1 results  5 Question 2 design  6 Question 2 results
  7 Discussion  8 Limitations and reproducibility  9 Conclusion  Appendices A-H (secondary comparisons, sensitivity analyses,
  full case tables and Question 1 supplements moved here from the main text).

Run:  PSL_ROOT=... SSAC_TEMPLATE=... python sloan2027_fantasy/two_question/paper/build_two_question.py
Out:  two_question/paper/FINAL_SUBMISSION_BLIND.docx (+ FINAL_SUBMISSION_named.docx, git-ignored),
      two_question/audits/claims_to_evidence_paper.csv, two_question/audits/table_order_check.csv
Figures 6-7 come from paper/make_final_figures.py; the others from experiments/tq08_figures.py and sloan2027_fantasy/figures.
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
from docx.enum.table import WD_TABLE_ALIGNMENT  # noqa: E402
from docx.enum.text import WD_ALIGN_PARAGRAPH  # noqa: E402
from docx.oxml import OxmlElement, parse_xml  # noqa: E402
from docx.oxml.ns import nsdecls, qn  # noqa: E402
from docx.shared import Inches, Pt  # noqa: E402

import build_manuscript as BM  # noqa: E402
from build_manuscript import CLAIMS, Builder, ev, m, num, pct, r_, sub, frac, dl  # noqa: E402
import content_data as D  # noqa: E402

_T2_ORIG, _T3_ORIG = D.T2, D.T3


def _t2_no_double_rounding(sid, col, nd=2, sec=""):
    """Q1 Table 2 stores values already rounded to 2 decimals; printing them at 1 decimal would round twice (independent check
    2026-11-30: e.g. -4.748 printed as -4.8). Always print the stored 2 decimals."""
    return _T2_ORIG(sid, col, max(nd, 2), sec)


def _t3_no_double_rounding(h, col, nd=2, sec=""):
    return _T3_ORIG(h, col, max(nd, 2), sec)


D.T2, D.T3 = _t2_no_double_rounding, _t3_no_double_rounding
from bibliography import bibliography  # noqa: E402
import tq_content as Q  # noqa: E402
from tq_practice import formats_appendix, section_practice  # noqa: E402

TITLE = "One Metric, Different Jobs: Target-Specific Feature Admission for Major League Baseball Player Projection"
SUBTITLE = "With a Pre-Specified Extension to Four Fantasy Baseball Categories: Home Runs, Stolen Bases, ERA, and WHIP"
H, Pi = "hitter", "pitcher"
TF, AV, DM, JT = "target_forecast_added", "admitted_vs_history_target_forecast", "direct_metric_added", "joint_target_forecasts"
LIFT, KSR, KEN = "Selected vs baseline, % [95% CI]", "Kitchen-sink ridge vs selected, %", "Kitchen-sink elastic net vs selected, %"
L26, K26, E26 = "2026 selected vs baseline, %", "2026 kitchen-sink ridge vs selected, %", "2026 elastic net vs selected, %"

FIG_ORDER = ["fig_q_two_questions", "fig1_decision_flow", "fig2_classification_map", "fig3_model_comparisons",
             "fig_q_headline", "fig_q_typical_cases", "fig6_fantasy_linkage", "fig_q_direct_forest", "fig_q_per_season", "fig_q_decision",
             "fig4_year_by_year", "fig5_player_stories_stuff", "fig_q_cases"]
TAB_ORDER = ["six targets", "labels", "flagships", "q1 units", "four direct", "cohorts", "comparisons", "q2 main", "broad", "admitted",
             "decision", "claims", "unstable", "ablations", "families", "eligibility", "secondary", "q1 cases", "q2 cases", "audit"]
FN = {k: i + 1 for i, k in enumerate(FIG_ORDER)}
TN = {k: i + 1 for i, k in enumerate(TAB_ORDER)}
# Section numbers are produced by the template's automatic heading numbering; these must follow the h1/h2 order in build().
SEC = {"prior": "2", "projections": "2.1", "beliefs": "2.2", "novelty": "2.3",
       "q1design": "3", "six": "3.1", "data": "3.2", "baseline": "3.3", "labels": "3.4", "nested": "3.5",
       "q1res": "4", "flagships": "4.1", "nestedres": "4.2", "broadq1": "4.3",
       "q2design": "5", "formats": "5.1", "four": "5.2", "cohorts": "5.3", "models": "5.4",
       "q2res": "6", "primary": "6.1", "reality": "6.2", "admitted": "6.3", "players": "6.4", "decision": "6.5",
       "disc": "7", "answers": "7.1", "moreless": "7.2", "wisdom": "7.3", "small": "7.4", "conditional": "7.5", "frontoffice": "7.6",
       "compress": "7.7", "alt": "7.8", "limits": "8", "conclusion": "9"}
T, Fg, S_ = TN, FN, SEC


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
    """Builder that takes figures from either figure folder, checks figure order, and adds a subtitle and an unnumbered box."""

    def __init__(self, blind):
        super().__init__(blind)
        self.tables_seen: list[str] = []

    def title_block(self, title: str, subtitle: str | None = None):
        p = self._fresh(self.p_title); p.append(self._run(title, 36, bold=True)); self._append(p)
        if subtitle:
            p = self._fresh(self.p_track)
            head, sep, tail = subtitle.partition(": ")
            p.append(self._run(head + sep.rstrip() if sep else subtitle, 24, italic=True))
            if sep:  # break after the colon so the category list sits on its own line
                br = OxmlElement("w:r"); br.append(OxmlElement("w:br")); p.append(br)
                p.append(self._run(tail, 24, italic=True))
            self._append(p)
        p = self._fresh(self.p_track); p.append(self._run("Baseball", 28)); self._append(p)
        p = self._fresh(self.p_track); p.append(self._run("Paper ID: 18", 28)); self._append(p)
        if not self.blind:
            p = self._fresh(self.p_track); p.append(self._run("Shirin Alapati, San José State University", 22)); self._append(p)
        self._append(self._fresh(self.p_body))

    def figure(self, png, caption, width=6.5):
        self.fig_n += 1
        stem = png.replace(".png", "")
        assert FIG_ORDER[self.fig_n - 1] == stem, f"figure order: {stem} inserted as Figure {self.fig_n}"
        path = (TQFIGS if stem.startswith("fig_q") else OLDFIGS) / f"{stem}.png"
        self.doc.add_picture(str(path), width=Inches(width))
        alt = re.sub(r"\*+", "", caption).split(". ")[0].strip()
        self.doc.inline_shapes[-1]._inline.docPr.set("descr", f"Figure {self.fig_n}: {alt}"[:250])
        pic = self.doc.paragraphs[-1]
        pic.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pic.paragraph_format.keep_with_next = True
        p = self._fresh(self.p_body)
        p.append(self._run(f"Figure {self.fig_n}. ", 20, bold=True))
        self._rich(p, caption, 20)
        el = self._append(p)
        docx.text.paragraph.Paragraph(el, self.doc._body).paragraph_format.keep_together = True  # never split a caption across pages
        return self.fig_n

    def unnumbered(self, text, page_break=False):
        super().unnumbered(text, page_break=page_break)
        docx.text.paragraph.Paragraph(self.body[len(self.body) - 2], self.doc._body).paragraph_format.keep_with_next = True

    def table(self, df, caption, widths, font=16, note=None, keep_together=True):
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

    def box(self, title: str, rows: list[tuple[str, str]], widths=(1.25, 5.25), font=19):
        """An unnumbered, shaded two-column box (label | text) with a bold title line; it is not counted as a table."""
        cap = self._fresh(self.p_body)
        self._rich(cap, title, 20)
        el = self._append(cap)
        docx.text.paragraph.Paragraph(el, self.doc._body).paragraph_format.keep_with_next = True
        tbl = self.doc.add_table(rows=len(rows), cols=2)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        tbl.autofit = False
        tblPr = tbl._tbl.tblPr
        borders = parse_xml(f'<w:tblBorders {nsdecls("w")}><w:top w:val="single" w:sz="8" w:color="444444"/>'
                            f'<w:left w:val="single" w:sz="8" w:color="444444"/><w:bottom w:val="single" w:sz="8" w:color="444444"/>'
                            f'<w:right w:val="single" w:sz="8" w:color="444444"/><w:insideH w:val="single" w:sz="2" w:color="BBBBBB"/></w:tblBorders>')
        anchor = next((tblPr.find(qn(t)) for t in ("w:shd", "w:tblLayout", "w:tblCellMar", "w:tblLook", "w:tblCaption") if tblPr.find(qn(t)) is not None), None)
        if anchor is not None:
            anchor.addprevious(borders)  # keep CT_TblPr child order valid (autofit=False already wrote tblLayout)
        else:
            tblPr.append(borders)
        for gc, w in zip(tbl._tbl.tblGrid.findall(qn("w:gridCol")), widths):
            gc.set(qn("w:w"), str(int(w * 1440)))
        for i, (k, v) in enumerate(rows):
            for j, txt in enumerate((k, v)):
                cell = tbl.cell(i, j)
                cell.width = Inches(widths[j])
                cell._tc.get_or_add_tcPr().append(parse_xml(f'<w:shd {nsdecls("w")} w:val="clear" w:color="auto" w:fill="F4F3EE"/>'))
                cp = cell.paragraphs[0]
                cp.paragraph_format.space_after = Pt(2)
                if j == 0:
                    cp._p.append(self._run(txt, font, bold=True))
                else:
                    self._rich(cp._p, txt, font)
            tbl.rows[i]._tr.get_or_add_trPr().append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))
        self._append(self._fresh(self.p_body))


# ---------------------------------------------------------------------------- reuse of verified Question 1 blocks
SRC = (OLD / "build_content.py").read_text().splitlines()
REF = re.compile(r"\b(?:Section|Table|Figure) \d+(?:\.\d+)?[A-D]?")
Q1_TIER = "Evidence: historical, retrospective."
BLOCKS = {  # name: (first line, last line, reference map, extra literal replacements)
    "pre1": (30, 47, {}, []),
    "pre2": (332, 365, {}, []),
    "six_table": (116, 136, {"Section 8": "Appendix D and Section 6"}, [("font=14)", "font=18)")]),
    "six_tail": (159, 177, {"Section 3.3": "Section 2.2"}, [("Section 8 tests them", "the earlier exploratory linkage (Appendix D) tests them"),
                                                            ("**Box 1. Four summary statistics", "**Box 2. Four summary statistics")]),
    "data_a": (185, 200, {}, []),
    "data_b": (201, 211, {}, [("The fantasy analysis in Section 8 therefore uses **forecast-date pools**",
                               "The fantasy analyses in this paper (Question 2 and the earlier linkage in Appendix D) therefore use **forecast-date pools**")]),
    "data_c": (212, 217, {}, [('b.h2("4.3 Data rights")', 'b.para("**Data rights.**", keep_next=True, space_after=4, size=20)'),
                              ("player-season panels (Appendix C).\")", "player-season panels.\", size=20)")]),
    "methods_a1": (221, 243, {"Section 6.2": "Section 4.2"}, []),
    "methods_a2": (244, 259, {"Table 3": "Table 2"}, [("font=15)", "font=18)")]),
    "methods_a3": (260, 268, {"Section 5.3": "Appendix B.2"}, [('b.h2("5.3 Four different things called \\"unstable\\"")',
                                                               'b.para("**B.2 Four different things called \\"unstable\\".**", keep_next=True, space_after=4)'),
                                                              ("font=15)", "font=16)")]),
    "methods_kbb": (269, 283, {"Section 5.1": "Section 3.3"}, [('b.h2("5.4 Strikeout rate versus K-BB%")',
                                                               'b.para("**G.2 Strikeout rate versus K-BB% (FIP study).**", keep_next=True, space_after=4)')]),
    "methods_b": (284, 308, {}, []),
    "res1": (312, 330, {"Figure 2": "Figure 3"}, [('b.h2("6.1 The original computation reproduces; what that does and does not show")',
                                                   'b.para("**G.1 The original computation reproduces; what that does and does not show.**", keep_next=True, space_after=4)')]),
    "fig2": (367, 370, {}, [("Counts are target-specific verdicts.\")",
                             "Counts are target-specific verdicts from the canonical seven expanding folds (outcome seasons 2019–2025). Source: "
                             f"canonical reason-code table (208 rows). {Q1_TIER}\")")]),
    "res2": (373, 425, {"Figure 3A": "Figure 4A", "Table 5": "Table 4"},
             [("font=14)", "font=18)"),
              ("Intervals are 95% paired player-cluster bootstrap intervals.\")",
               f"Intervals are 95% paired player-cluster bootstrap intervals (2,000 draws). Source: nested and 2026 model-comparison tables. {Q1_TIER}\")")]),
    "res3": (427, 442, {"Figure 4": "Figure 11"}, [("Figure 4 shows the pattern over time.", "Figure 4 (Appendix G) shows the pattern over time.")]),
    "res4": (444, 463, {"Table 6": "Table 3", "Section 3.3": "Section 3.3"},
             [("widths=[0.3, 1.85, 1.0, 1.15, 1.15, 1.1], font=15)",
               "widths=[0.42, 1.8, 0.95, 1.13, 1.13, 1.07], font=18, note=\"Note: the \\\"as published\\\" column is a seven-fold mean in target "
               "units, while the other columns pool the paired errors, a slightly different estimand (Section 3.3). The outer 2021–25 intervals in this table use "
               "1,000 player-cluster draws, as do the gate ablations in Appendix E; the paper's other bootstrap intervals use 2,000.\")")]),
    "res5_text": (465, 483, {"Section 6.2": "Section 4.2"}, [('b.h2("6.5 Which gates change the answer")',
                                                             'b.para("**G.3 Which gates change the answer.**", keep_next=True, space_after=4)')]),
    "res5_fig": (484, 487, {}, [("so the selected and baseline models coincide in those seasons.\")",
                                 "so the selected and baseline models coincide in those seasons. Source: per-season nested and 2026 tables. "
                                 f"{Q1_TIER}\")")]),
    "stories_main": (491, 525, {"Figure 5": "Figure 12"}, []),
    "stories_extra": (526, 553, {"Table 7": "Table 18"}, [("widths=[1.25, 0.95, 1.15, 0.65, 1.05, 0.65, 0.8], font=14)",
                                                            "widths=[1.2, 0.9, 1.1, 0.8, 1.05, 0.65, 0.8], font=15)")]),
    "frontoffice": (745, 759, {}, []),
    "appA": (791, 815, {"Table 9": "Table 12", "Section 10.4": "Section 7.6", "Table 4": "Table 13", "Table 5": "Table 4", "Section 6.1": "Appendix G.1"},
             [('(Path(__file__).resolve().parents[2] / "app/content/study_notes.md")', '(REPO / "app/content/study_notes.md")'),
              ("font=14)", "font=15)")]),
    "appB": (816, 821, {}, [('b.unnumbered("Appendix B. Gate definitions and reason codes")',
                             'b.unnumbered("Appendix B. Gate definitions, reason codes and the six targets in brief")'),
                            ("b.para(\n    \"Projection requires", "b.para(\n    \"**B.1 Gates and reason codes.** Projection requires")]),
    "appD": (836, 843, {}, [('b.unnumbered("Appendix D. Full fantasy-linkage results")', 'b.unnumbered("Appendix D. The earlier exploratory fantasy linkage")'),
                            ("web application's \"\n", "web application's advanced research pages. \"\n"), ('f"Fantasy Linkage Explorer. Of the', 'f"Of the')]),
    "appE": (844, 851, {}, [("font=12, keep_together=False)", "font=15, keep_together=False)"),
                            ("positive = worse than the default.\"", "positive = worse than the default. Intervals: 1,000 player-cluster bootstrap draws.\"")]),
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
    # format definitions, verified 2026-11-30 (Section 5.1)
    "lit:F01": "ESPN Fan Support. (n.d.; updated 2026, November 9). *Scoring formats* [Fantasy baseball]. Retrieved November 30, 2026, from https://support.espn.com/hc/en-us/articles/360003913632-Scoring-Formats",
    "lit:F02": "Yahoo Help. (n.d.). *Head-to-Head scoring in Yahoo Fantasy*. Retrieved November 30, 2026, from https://help.yahoo.com/kb/head-to-head-scoring-yahoo-fantasy-sln6212.html",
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
def ev_row(t, Tw, feat):
    d = Q.evals[(Q.evals.target == t) & (Q.evals.window_T == Tw) & (Q.evals.feature == feat)]
    assert len(d) == 1, (t, Tw, feat)
    return d.iloc[0]


def evv(t, Tw, feat, field, fmt, sec):
    v = ev_row(t, Tw, feat)[field]
    return Q.logv(m(format(v, fmt)), Q.F_EVAL, sec, f"Q2eval:{t}:{Tw}:{feat}:{field}", estimate=float(v) if not isinstance(v, str) else v,
                  query=f"target=={t} & window_T=={Tw} & feature=={feat}; {field}", tier="4: nested historical (new direct target)")


def cohv(group, Tw, field, fmt, sec, scale=1.0):
    d = Q.coh[(Q.coh.player_group == group) & (Q.coh.outcome_season == Tw)].iloc[0]
    v = d[field] * scale
    return Q.logv(m(format(v, fmt)), Q.F_COH, sec, f"cohort:{group}:{Tw}:{field}", estimate=float(v), query=f"player_group=={group} & outcome_season=={Tw}; {field}")


def casev(t, idx, field, fmt, sec):
    d = Q.cases[Q.cases.target == t].reset_index(drop=True).iloc[idx]
    v = d[field]
    s = m(format(v, fmt)) if fmt else str(v)
    return Q.logv(s, Q.F_CASES, sec, f"case:{t}:{idx}:{field}", query=f"target=={t}, case row {idx}; {field}", tier="player case (declared rule)")


def case_idx(t, selection):
    g = Q.cases[Q.cases.target == t].reset_index(drop=True)
    hit = g.index[g.selection == selection].tolist()
    assert len(hit) == 1, (t, selection, hit)
    return hit[0]


MEDIAN_RULE = "median absolute forecast shift"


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
    final = set(Q.selected(t, 2026))
    parts = []
    for f, k in cnt.items():
        lab = nice.get(f, f) + ("†" if f in hd or (t == "hr" and f.startswith("ops_vs")) else "")
        parts.append(f"**{lab} ({k})**" if f in final else f"{lab} ({k})")
    return Q.logv(", ".join(parts), Q.F_SETS, f"Table {T['admitted']}", f"admitted:{t}", query=f"target=={t}; selected sets windows 2021-2026",
                  tier="4: nested historical (new direct target); window 2026 = retrospective")


# ---------------------------------------------------------------------------- independent check (final_review/independent_check, 2026-11-30)
IC = REPO / "final_review" / "independent_check" / "claims_check.csv"


def ic_row(cid: str) -> str:
    d = pd.read_csv(IC)
    r = d[d.claim_id == cid]
    assert len(r) == 1, cid
    return str(r.iloc[0].recomputed)


def mc_holm(label: str) -> tuple[float, float, int, float]:
    """(Holm p at seed 42, max over seeds 1-20, seeds with the opposite verdict, Holm p with 20,000 draws) for e.g. 'HR CvA'."""
    m_ = re.search(re.escape(label) + r" ([0-9.]+)/([0-9.]+)/([0-9]+)/([0-9.]+)", ic_row("P-MC"))
    assert m_, label
    return float(m_.group(1)), float(m_.group(2)), int(m_.group(3)), float(m_.group(4))


def icv(value: str, sec: str, rid: str, query: str) -> str:
    return Q.log(value, IC, sec, result_id=rid, query=query, tier="independent post hoc check (Monte Carlo / documentation)",
                 validation="re-derived by final_review/independent_check/independent_check.py")


def unscaled(label: str) -> str:
    m_ = re.search(re.escape(label) + r" C vs A with unscaled 2020 IP weights: ([-+0-9.]+) \[([-+0-9.]+), ([-+0-9.]+)\]", ic_row("K2b"))
    assert m_, label
    return m(f"{float(m_.group(1)):+.2f}% [{float(m_.group(2)):+.2f}, {float(m_.group(3)):+.2f}]")


# ---------------------------------------------------------------------------- registered follow-up (two_question/extension, 2026-11-30)
F_EXT = TQ / "extension" / "results" / "ex_comparisons.csv"


def ext(t: str, comparison: str, sec: str, field: str | None = None) -> str:
    d = pd.read_csv(F_EXT)
    r = d[(d.target == t) & (d.comparison == comparison) & (d.variant == "main")]
    assert len(r) == 1, (t, comparison, len(r))
    r = r.iloc[0]
    if field == "seasons":
        return Q.log(str(int(r.seasons_improved)), F_EXT, sec, result_id=f"EXT:{t}:{comparison}:seasons", query=f"target=={t} & comparison=={comparison}; seasons_improved",
                     tier="pre-specified follow-up (retrospective)", validation="computed from source at build time")
    s_ = m(f"{r.delta_pct:+.2f}% [{r.ci_low_pct:+.2f}, {r.ci_high_pct:+.2f}]")
    return Q.log(s_, F_EXT, sec, result_id=f"EXT:{t}:{comparison}", query=f"target=={t} & comparison=={comparison} & variant==main", estimate=float(r.delta_pct),
                 ci_definition="95% paired player-cluster bootstrap (2,000 draws), pooled 2021-2025", multiplicity="Holm across the 8 registered follow-up comparisons",
                 tier="pre-specified follow-up (retrospective)", validation="computed from source at build time")


def nfeat(sid: str) -> str:
    return ev(m(f"{D.t2.loc[D.TL[sid], 'Mean features added']:.1f}"), D.SRC["t2"], "7.2")


def nks(sid: str) -> str:
    return ev(m(f"{int(D.t2.loc[D.TL[sid], 'Kitchen-sink features'])}"), D.SRC["t2"], "7.2")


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
    sb_rmse = lambda sec: Q.cval("sb", "C vs A", "delta_rmse", ".3f", sec, scale=-1)  # noqa: E731
    pt = lambda t, cm, sec, nd=1: cp(t, cm, sec, nd=nd, brackets=False)  # noqa: E731

    b.title_block(TITLE, SUBTITLE)
    # ============================================================================ Abstract
    b.para(
        "**Abstract.** Baseball analysts have access to hundreds of statistics describing player performance, but not every useful-looking statistic makes "
        "future predictions more accurate. A statistic may simply repeat information already captured by a player's past performance. This study investigates "
        "two questions: **Which baseball statistics provide genuinely new predictive information, and can those findings improve fantasy baseball forecasting?**",
        size=21)
    b.para(
        "First, I developed a systematic framework for evaluating whether individual statistics improve next-season predictions beyond a model already "
        "accounting for a player's performance history. Using MLB data from 2015–2025, I evaluated 163 statistics across 208 combinations involving six "
        "outcomes: hitting (wOBA), pitching (FIP), baserunning, fielding, hitter WAR, and pitcher WAR. The framework assessed improvements on future seasons, "
        "consistency across years, and whether statistics provided overlapping information. Adding selected statistics improved historical forecasting accuracy "
        f"for five of the six outcomes, reducing prediction error by approximately {ev(m(f'{lo5:.0f}–{hi5:.1f}%'), S['t2'], 'abstract')}. However, the same "
        "statistic could be useful for one prediction and unnecessary for another. For example, sprint speed improved baserunning forecasts but provided "
        "virtually no additional information for predicting future hitting performance.", size=21)
    b.para(
        "Second, I tested whether this framework could improve predictions of four traditional fantasy baseball categories: home runs, stolen bases, ERA, and "
        f"WHIP. Across {Q.logv(str(nE), Q.F_ELIG, 'abstract', 'n_new_evaluations')} additional statistic–outcome evaluations, the selected statistics improved "
        "historical prediction accuracy in all four categories. We also compared predicting fantasy categories directly against a two-step approach that first "
        "forecasts an underlying baseball statistic (such as wOBA) and then uses that forecast, alongside past category performance, to predict a fantasy outcome "
        "(such as home runs). The practical benefits varied considerably. Home-run forecasting error decreased from "
        f"approximately {Q.cval('hr', 'C vs A', 'rmse_b', '.2f', 'abstract')} to {Q.cval('hr', 'C vs A', 'rmse_a', '.2f', 'abstract')} home runs, while the "
        f"improvement for stolen bases was only {sb_rmse('abstract')} steals. ERA and WHIP forecasting errors decreased by 4.6% and 5.4%, respectively. "
        "However, a conventional Elastic Net model outperformed the framework for ERA and WHIP, and the improvements were not conclusively replicated in a "
        "retrospective 2026 evaluation. A simplified fantasy player-selection experiment also found benefits for pitcher selection but not hitter selection.",
        size=21)
    b.para(
        "**The findings demonstrate that a statistic's predictive usefulness depends on what is being forecast, what information the model already contains, "
        "and how the forecasting method uses it.** The framework provides an interpretable way to evaluate those relationships, while the fantasy extension "
        "shows that improving prediction accuracy does not necessarily translate into a meaningful fantasy advantage.", size=21)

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
        "**Question 2 (new, registered).** Can the same framework improve predictions of next-season home runs, stolen bases, ERA and WHIP? I compare three "
        "approaches on the same players: predicting each category from the player's own past performance (the past-performance baseline); adding statistics "
        "selected by the framework directly to that baseline (the direct forecast); and first predicting an underlying performance measure, such as wOBA or "
        "FIP, then adding that prediction to the baseline (the two-step forecast; for example, home runs from a wOBA prediction). I also examine whether "
        "better predictions would have changed which players were selected in past seasons.",
    ])
    b.para(
        "The fantasy extension is a practical test of whether the admission framework generalizes beyond underlying performance measures. Rather than "
        "assume that statistics which improve wOBA, FIP or baserunning forecasts also improve fantasy outcomes, the paper applies the same framework directly "
        "to home runs, stolen bases, ERA and WHIP, and asks whether better accuracy translates into better historical player selection, including where the "
        "framework offers little or no practical advantage.")
    b.para(
        "The two questions need different designs. The six performance targets are rates that exclude playing time, and the original samples condition on players "
        "who played again. Fantasy categories are totals and ratios, and a manager drafting in March cannot condition on who stays healthy. Question 2 therefore uses "
        "draft-day pools in which a player who never returns scores zero home runs and steals, treats ERA and WHIP as undefined (never zero) for pitchers who did not "
        "pitch, and compares models on identical players. It was registered in the repository before any direct-target model was fit "
        f"({proto_ref}); the original study's 208 evaluations are reported unchanged and the {nE} new evaluations are counted separately.")
    b.para(
        "Neither question needs a new statistical algorithm. The admission rule combines standard tools: a target-specific ridge baseline, evaluation on later "
        "seasons than the model was trained on, materiality and consistency thresholds, and redundancy, sign-stability, coverage and subgroup checks. Its human "
        "choices are labelled. What is new is applying one such rule end to end to targets chosen to differ, and then directly to scored fantasy categories. The "
        "intended reader is a fantasy manager or public analyst, and the contributions are specific and checkable:")
    b.bullets([
        f"**An auditable admission rule with its human choices labelled** (Section {S_['q1design']}), applied to six performance targets chosen to differ and to four "
        f"scored categories chosen for baseball reasons and registered before any direct-target model was fit (Section {S_['four']}).",
        "**Stronger validation of the original six-target results**: nested chronological selection, identical-row comparisons with broad models, placebo metrics "
        f"and a retrospective 2026 check (Section {S_['q1res']}). Appendix A follows every claim of the accepted abstract.",
        "**A registered direct test on fantasy categories** with a Marcel-style baseline, genuine zeros and a two-step forecast built only from earlier seasons (Sections "
        f"{S_['q2design']}–{S_['q2res']}): is it better to predict the category directly or through an intermediate skill?",
        "**Player-level evidence in baseball units**, including adjustments that made forecasts worse, and an **illustrative selection exercise** that asks whether "
        f"better forecasts pick better players (Sections {S_['players']} and {S_['decision']}).",
        "**A companion web application** that explains both questions for fans and keeps every result available to researchers.",
    ])
    b.para(
        "The paper does not claim that its labels are universal baseball facts, that thinner models beat broad ones, or that public single-number metrics can replace "
        f"the tracking, medical and scouting information of professional organizations (Section {S_['frontoffice']}). It publishes no 2027 forecasts or draft advice.")
    b.box("**Box 1. What we tested, what we found, and what we cannot conclude.**", [
        ("What we tested",
         "**Question 1:** whether adding each of 163 public metrics to a strong, target-specific history baseline made next-season forecasts of six performance "
         "targets more accurate (208 metric–target evaluations), with selection repeated inside each training window and accuracy scored on later seasons "
         f"(2021–2025) that the model had not seen. **Question 2:** the same rule applied directly to home runs, stolen bases, ERA and WHIP ({nE} new evaluations), "
         "compared on identical players with a past-performance baseline, a two-step forecast through the Question 1 forecasts and broad all-candidate models; "
         "registered before any of its models was fit."),
        ("What we found",
         "The same metric does different jobs: sprint speed improved baserunning forecasts but not wOBA. Admitted metrics improved five of six performance targets. "
         f"Directly adding selected statistics lowered forecast error for all four categories: clearly for ERA ({pt('era', 'C vs A', 'Box 1')}) and WHIP "
         f"({pt('whip', 'C vs A', 'Box 1')}), modestly for home runs ({pt('hr', 'C vs A', 'Box 1')}) and negligibly for steals ({pt('sb', 'C vs A', 'Box 1', nd=2)}, "
         f"or {sb_rmse('Box 1')} steals). Going direct tied the two-step forecast except for WHIP, and a tuned elastic net on all candidates was more accurate than selection for "
         "ERA and WHIP."),
        ("What we cannot conclude",
         "That any gain holds prospectively: every season was retrospective, and the 2026 check was inconclusive. That the gains win fantasy leagues: the selection "
         "exercise has no draft position, roster positions or replacement level, and better hitter forecasts did not pick better hitters. That a label is a permanent "
         "property of a metric. Anything about the six categories not studied, rookies, or proprietary team data. No 2027 forecasts are made."),
    ])
    b.figure("fig_q_two_questions.png",
             "The two research questions (schematic; no data). Question 1 admits public metrics for six performance targets. Question 2 forecasts four fantasy "
             "categories directly (C), through a two-step forecast that turns a Question 1 forecast into an input (B), or both (D, hybrid); every Question 2 comparison uses the "
             f"past-performance baseline (A) as its reference. The dashed box is an illustrative selection exercise (Section {S_['decision']}), not a draft optimizer.")

    # ============================================================================ 2 Prior work and fantasy practice
    b.h1("2. Prior work and fantasy practice")
    section_practice(b, D)
    b.para(
        "**Community views and the gap this paper fills.** Dated reader discussions on FanGraphs and RotoGraphs echo these debates: skepticism that pulled fly-ball "
        f"gains persist {c('lit:R05')}, the view that speed matters less than a player's willingness and opportunity to run {c('lit:R14')}, and doubts about how much "
        f"pitch-quality models add {c('lit:R25')} or how good playing-time projections are {c('lit:R30')}. They are treated as hypotheses, not evidence. In a bounded "
        "search we found no public head-to-head test of forecasting a fantasy category directly against routing it through a skill forecast, and no out-of-time test "
        "of sprint speed for steals since the 2023 rule changes; Question 2 provides one version of each.")

    # ============================================================================ 3 Question 1 design
    b.h1("3. Question 1 design: six performance targets and one admission rule")
    b.h2("3.1 Why these six performance targets")
    b.para(
        "The six targets were chosen for general MLB projection before the fantasy framing existed, and they are kept unchanged. They cover four *components* of a "
        "player's contribution (hitting, the pitcher's own run prevention, baserunning, fielding) and two *aggregate* value rates that combine components (hitter and "
        "pitcher WAR). The design question was whether a metric's usefulness depends on what is being forecast. Answering it needs targets that overlap, such as wOBA "
        "and hitter WAR, and targets that should not respond to the same inputs, such as baserunning versus wOBA, or fielding versus anything a hitter does at the "
        "plate. All six are *rates*: they measure performance per opportunity and deliberately leave out playing time.")
    b.para(
        f"None of the six is a standard fantasy scoring category (Section {S_['formats']} lists the categories and explains how leagues score them). The six can "
        "matter to a fantasy manager only as *intermediate* indicators, which is why "
        "Question 2 tests them as inputs to the two-step forecast instead of assuming they help. Table 1 states, for each target, what it measures, why it was used, its hypothesized "
        "fantasy link, and what it does not establish; Box 2 defines the summary statistics involved. Appendix B.3 summarizes each target's results in brief.")
    run_block("six_table", ns)
    run_block("six_tail", ns)
    run_block("data_a", ns)
    run_block("methods_a1", ns)
    b.figure("fig1_decision_flow.png",
             "How a metric earns admission. Steps 1–4 and the gate box are statistical; the two dashed boxes are human-specified rules recorded in the metric catalog. "
             "The worked example uses the canonical seven-fold evaluation (outcome seasons 2019–2025): the same metric, sprint speed, is admitted for baserunning and labelled "
             "Diagnostic for wOBA. Feature-family definitions are also human-specified (Appendix E). "
             f"Source: canonical admission artifacts ({'commit withheld for review' if blind else 'commit 17da742'}). {Q1_TIER}")
    run_block("methods_a2", ns)
    run_block("methods_b", ns)

    # ============================================================================ 4 Question 1 results
    b.h1("4. Question 1 results: one metric, different jobs")
    b.para(
        "The clearest Question 1 result is that a metric's value depends on the job. Sprint speed improved next-season baserunning forecasts in every evidence "
        f"source (pooled 2019–2025 {D.T3('H5', '2019–25 pooled, % [cluster CI]', sec=S_['q1res'])}; nested 2021–2025 {D.T3('H5', 'Nested 2021–25, %', sec=S_['q1res'])}) "
        f"and added nothing to next-season wOBA ({D.T3('H7', '2019–25 pooled, % [cluster CI]', sec=S_['q1res'])}). Two headline claims of the accepted abstract did not "
        f"survive stronger tests: exit velocity's gain for hitter WAR disappeared under nested selection ({D.T3('H3', 'Nested 2021–25, %', sec=S_['q1res'])}), and the "
        f"in-house Stuff+ helped FIP only slightly ({D.T3('H4', '2019–25 pooled, % [cluster CI]', sec=S_['q1res'])}). Figure 3 summarizes the 208 verdicts; Sections "
        f"{S_['flagships']}–{S_['broadq1']} follow the headline contrasts, the selected models and the comparison with broad models. The original computation "
        "reproduces exactly; Appendix G.1 lists what that does and does not show.")
    run_block("res4", ns)
    run_block("fig2", ns)
    run_block("res2", ns)
    run_block("res3", ns)
    b.para("Gate ablations and placebo metrics are in Appendix G.3: the materiality threshold and the family step move forecast error; several other gates change "
           "only labels, and no placebo metric was ever admitted.")

    # ============================================================================ 5 Question 2 design
    b.h1("5. Question 2 design: four fantasy categories")
    b.h2("5.1 How fantasy leagues score players")
    b.para(f"Three season-long formats offered by both Yahoo and ESPN reward a forecast differently {c('fa:S01', 'lit:F01')}:", keep_next=True)
    b.bullets([
        f"**Rotisserie.** Teams accumulate season totals in a fixed set of categories. Yahoo's default 5×5 set is runs, home runs, RBI, stolen bases and batting "
        f"average for hitters, and wins, saves, strikeouts, ERA and WHIP for pitchers {c('fa:S01')}. Teams are ranked in each category and the rank points are "
        f"added up {c('lit:F01')}; in a 10-team league, first place in a category earns 10 points and last place 1 {c('fa:S07')}.",
        f"**Head-to-head categories.** The same categories are compared each week against one opponent. Each category counts as a separate win, loss or tie, so a "
        f"week can end 6–3–1 {c('lit:F01', 'lit:F02')}.",
        f"**Head-to-head points.** Every scored event earns a fixed number of points, and the team with more points that week wins {c('lit:F01', 'lit:F02')}. "
        f"Yahoo's defaults, for example, give 10.4 points for a home run, 4.2 for a stolen base and −3 for an earned run allowed {c('fa:S01')}. ERA and WHIP do not "
        "appear in the default points tables: earned runs, hits, walks and outs are scored one by one, so a pitcher's innings count directly.",
    ])
    b.para(
        f"Platform defaults differ. Yahoo made head-to-head points the default for newly created leagues in 2026 {c('fa:S02')}, while ESPN's help page calls "
        f"rotisserie and head-to-head each-category \"the most commonly used scoring formats\" {c('lit:F01')}. Neither reports how many leagues use each format, so "
        "this paper does not rank the formats by popularity.")
    b.para(
        f"Of the four categories this paper forecasts directly (Section {S_['four']}), home runs and stolen bases score in all three formats, while ERA and WHIP "
        "count in the category formats and enter points leagues only through their parts. Forecasting four categories is therefore not a complete projection or "
        "valuation system. A complete system would also forecast the other six categories (and variants such as OBP, quality starts or holds), forecast playing "
        "time separately, and turn the forecasts into one player value that reflects league size, positions, replacement level and draft prices. Points leagues would need every scored event under "
        f"their own weights, and weekly matchups add variation that season totals do not capture. This paper attempts none of these steps (Section {S_['limits']}).")
    b.h2("5.2 Why HR, SB, ERA and WHIP")
    b.para(
        "Question 2 tests whether the Question 1 admission framework generalizes to representative fantasy outcomes; it does not try to build or validate a "
        "complete ten-category forecasting system. Four of the ten standard 5×5 categories give a focused test, each connected to one of the original studies:",
        keep_next=True)
    b.bullets([
        "**Hitting power (HR):** does contact quality, which the wOBA study examined, carry over to a counted power outcome?",
        "**Speed and baserunning (SB):** does sprint speed's value for baserunning carry over to steal volume, which also depends on attempts and opportunity?",
        "**Pitching run prevention (ERA):** does FIP-type skill carry over to the runs a pitcher actually allows?",
        "**Pitching baserunner prevention (WHIP):** walks and hits allowed per inning, a distinct pitching outcome that also counts hits on balls in play, which "
        "FIP leaves out.",
    ])
    b.para(
        "The four cover two hitting and two pitching outcomes, and both counting (HR, SB) and rate (ERA, WHIP) statistics. They are not claimed to be "
        "statistically representative of all ten categories. Runs, RBI, batting average, wins, saves and strikeouts were outside the scope of the direct forecast "
        "extension; only the earlier exploratory linkage (Appendix D) relates them to the original targets' forecasts. The four targets were fixed in the "
        "registered protocol before any direct-target model was fit, and what was already known at that point is disclosed below. "
        f"Table {T['four direct']} defines each target; the ratio definitions follow MLB's glossary {c('lit:R31', 'lit:R32')}.")
    t2 = pd.DataFrame([
        ["**HR**", "Season total of home runs (count)", "Hitters with ≥150 PA in season t; a hitter with no MLB plate appearance in t+1 scores 0", "Contact quality (exit velocity, barrels, xwOBA) beyond HR history and projected PA; pairs with the two-step forecast through wOBA", "Injuries, lineup or park changes, swing changes"],
        ["**SB**", "Season total of stolen bases (count)", "Same hitter pool, zeros included", "Sprint speed and attempt behaviour beyond SB history and on-base opportunities; pairs with the two-step forecast through baserunning value (run value, not volume)", "Manager green light, lineup slot, the 2023–2024 rule environment (one announced-rule indicator)"],
        ["**ERA**", "9 × earned runs / IP, with IP = outs/3 (earned runs per 9 IP)", "Pitchers meeting the FIP study's innings rule in t; defined only if IP ≥ 20 in t+1; never set to 0", "FIP-type skill and pitch traits beyond ERA history; pairs with the two-step forecast through FIP", "Defense, sequencing, park, luck on balls in play"],
        ["**WHIP**", "(walks + hits) / IP; walks include intentional walks; hit-by-pitches excluded", "Same pitcher pool and IP ≥ 20 rule", "Walk and hit suppression, which FIP partly ignores; pairs with the two-step forecast through FIP", "Hits on balls in play, defense"],
    ], columns=["Target", "Definition and unit", "Cohort and missing outcomes", "Why it was chosen", "What a forecast cannot see"])
    b.table(t2, "The four direct fantasy targets of Question 2 (registered protocol §2). Season t is the feature season and t+1 the outcome season. Counting totals "
            "in the 60-game 2020 season are scaled by 162/60.", widths=[0.55, 1.45, 1.55, 1.75, 1.25], font=18)
    b.para(
        "Two design rules follow from fantasy use. First, **playing time is part of the outcome** for counting categories: "
        "the forecast must cover players who get hurt, demoted or released, so HR and SB use pools defined only by season t and score genuine zeros. Second, **ratios "
        "need innings**: ERA and WHIP are undefined for a pitcher who does not pitch, so their accuracy is scored on pitchers with at least 20 innings in t+1, and the "
        f"attrition this causes is measured rather than hidden (Section {S_['cohorts']}). The registered protocol records the four targets, cohorts, baselines, "
        "candidate rules, primary comparisons and multiplicity families. It also discloses what was known when it was written: the earlier exploratory linkage "
        "(Appendix D) and a narrower ERA check. All four targets were completed; two analyses added after the results were seen are labelled post hoc (Appendix F).")
    run_block("data_b", ns)
    hp = Q.coh_rows(H)
    pp = Q.coh_rows(Pi)
    b.para(
        "The direct targets use these forecast-date pools. In outcome seasons 2021–2025 the hitter pool holds "
        f"{Q.logv(f'{int(hp.pool_rows.sum()):,}', Q.F_COH, S_['cohorts'], 'pool:hitter:2021-2025')} player-seasons and the pitcher pool "
        f"{Q.logv(f'{int(pp.pool_rows.sum()):,}', Q.F_COH, S_['cohorts'], 'pool:pitcher:2021-2025')}. Table {T['cohorts']} shows how much of each pool produced nothing "
        f"the next season. Between {Q.logv(f'{100 * hp.zero_sb_share.min():.0f}%', Q.F_COH, S_['cohorts'], 'zero_sb:min')} and "
        f"{Q.logv(f'{100 * hp.zero_sb_share.max():.0f}%', Q.F_COH, S_['cohorts'], 'zero_sb:max')} of pool hitters stole no bases (some never returned), and "
        f"{Q.logv(m(f'{100 * pp.attrition_share_ip_lt_20.min():.0f}–{100 * pp.attrition_share_ip_lt_20.max():.0f}%'), Q.F_COH, S_['cohorts'], 'attrition:range')} "
        "of pool pitchers threw fewer than 20 innings, so their ERA and WHIP are undefined. The 2021 hitter pool is small because the 150-PA rule was not scaled for "
        "the 60-game 2020 season.")
    t3 = pd.DataFrame([[str(int(Tw)), cohv(H, Tw, "pool_rows", ",.0f", f"Table {T['cohorts']}"), cohv(H, Tw, "zero_hr_share", ".0f", f"Table {T['cohorts']}", 100) + "%",
                        cohv(H, Tw, "zero_sb_share", ".0f", f"Table {T['cohorts']}", 100) + "%", cohv(Pi, Tw, "pool_rows", ",.0f", f"Table {T['cohorts']}"),
                        cohv(Pi, Tw, "ratio_cohort_rows", ",.0f", f"Table {T['cohorts']}"),
                        cohv(Pi, Tw, "attrition_share_ip_lt_20", ".0f", f"Table {T['cohorts']}", 100) + "%"]
                       for Tw in range(2021, 2027)],
                      columns=["Outcome season", "Hitter pool", "0 HR next season", "0 SB next season", "Pitcher pool", "ERA/WHIP cohort (IP ≥ 20)", "Attrition (IP < 20)"])
    b.table(t3, "Direct-target cohorts by outcome season (2026 retrospective). Hitters: at least 150 PA in season t; pitchers: the FIP study's innings rule in t.",
            widths=[0.85, 0.8, 0.95, 0.95, 0.8, 1.15, 1.0], font=18)
    a21 = Q.att[Q.att.outcome_season == 2021].iloc[0]
    b.para(
        "Attrition is not random. Pitchers who fell below 20 innings had worse baseline ERA forecasts than those who stayed (2021: "
        f"{Q.logv(f'{a21.mean_A_forecast_era_attrited:.2f}', Q.F_ATT, S_['cohorts'], 'att:2021:era_attrited')} against "
        f"{Q.logv(f'{a21.mean_A_forecast_era_retained:.2f}', Q.F_ATT, S_['cohorts'], 'att:2021:era_retained')}) and were more often relievers, so ERA and WHIP "
        "accuracy describes a selected group of pitchers who kept their jobs. Rookies and players below the season-t thresholds are outside every pool.")
    b.h2("5.4 Three ways to forecast a category")
    b.para(
        "The experiment asks whether it is more accurate to predict a fantasy category directly or through a prediction of underlying performance. All three "
        "approaches use only information available at the end of season t, and all are scored on the same players in season t+1. **(A) The past-performance "
        "baseline** predicts next season's category from the player's own record in that category, playing time, age, role and park. **(B) The two-step "
        "forecast** first predicts the matching Question 1 measure (wOBA for home runs, baserunning value for steals, FIP for ERA and WHIP) using earlier seasons "
        "only, then adds that prediction to the baseline. **(C) The direct forecast** adds to the baseline the statistics the framework selected for that category, "
        "with no intermediate prediction. A comparison such as C vs A reports the change in typical prediction error (RMSE) when the first model replaces the "
        "second: a negative value means the first was more accurate. A predicted wOBA or FIP is itself a forecast; no approach sees any outcome from season t+1.")
    b.para(
        "**Past-performance baseline (A).** Each direct target has a baseline built only from the category's own history, opportunity, age, role and park. Its core "
        f"is a Marcel-style rate {c('marcel')} (Equation 5): a three-season, recency-weighted rate regressed toward the league rate λ, where X is the counted event, D "
        "its opportunity, w = (5, 4, 3) for hitters and (3, 2, 1) for pitchers, and R is fixed in advance (1,200 PA for HR, 400 times on first base for steals, 120 IP "
        "for ERA and WHIP).")
    b.equation("marcel")
    b.para(
        "Projected playing time uses the Marcel-style rule 0.5·PA_t + 0.1·PA_t−1 + 200 (innings: 0.5·IP_t + 0.1·IP_t−1 + 60 for starters, 25 for relievers). The baseline "
        "then adds the projected total, last season's total and opportunity, age and age squared, role and park, all fed to a ridge regression tuned on earlier seasons. "
        "It is inspired by Marcel but is not an exact reimplementation. FIP, wOBA, baserunning value and every process metric are *not* in the baseline: they enter only "
        "through the two-step forecast (B) or as candidates for the direct forecast (C). A simpler two-year baseline is kept as a sensitivity check. No public projection system could "
        f"serve as a benchmark, because archived, licensed pre-season snapshots were not available (Section {S_['projections']}).")
    t6 = pd.DataFrame([
        ["A", "Past-performance baseline (category history)", "nothing (reference)", "How far does category history alone go?"],
        ["B", "Two-step forecast (through a Question 1 prediction)", "the out-of-time Question 1 forecast: wOBA → HR, baserunning → SB, FIP → ERA and WHIP", "Does an intermediate skill forecast help?"],
        ["C", "Direct forecast (selected statistics added)", "metrics admitted for this category inside each training window", "Does predicting the scored category directly help?"],
        ["D", "Hybrid", "both the two-step prediction and the directly selected statistics", "Do the two routes complement each other?"],
        ["Broad", "All candidates", "every eligible candidate: ridge (α = 1 or tuned), tuned elastic net, tuned LightGBM", "Does selection beat a well-regularized broad model?"],
    ], columns=["Code", "Model", "Added to the baseline", "Question it answers"])
    b.table(t6, "Question 2 comparisons. Every model is scored on the same out-of-time players and seasons. The 12 primary comparisons (C vs A, B vs A and C vs B for "
            "each target) are Holm-adjusted as one family; the rest are secondary (Benjamini–Hochberg within target) or sensitivity analyses.",
            widths=[0.6, 1.3, 2.75, 1.9], font=18)
    b.para(
        "**Direct forecasts using selected statistics (C).** Direct admission (Model C) is the fantasy-category extension of the selected-model framework "
        "introduced in Question 1. Rather than selecting statistics to predict underlying baseball performance, it applies the same selection procedure "
        "directly to home runs, stolen bases, ERA, and WHIP. The third approach asks whether adding baseball statistics directly to a fantasy prediction "
        "improves its accuracy. For example, when predicting home runs, does incorporating a hitter's exit velocity or other batting statistics improve on a "
        "forecast already based on past performance? We applied the same statistical selection procedure used in Question 1, repeating the selection process "
        "separately for each fantasy category and historical training period.")
    b.para(
        f"We evaluated {nE} statistic–category combinations: {Q.logv(str(Q.n_evaluated('hr')), Q.F_ELIG, S_['models'], 'n_eval:hr')} for home runs, "
        f"{Q.logv(str(Q.n_evaluated('sb')), Q.F_ELIG, S_['models'], 'n_eval:sb')} for stolen bases, and "
        f"{Q.logv(str(Q.n_evaluated('era')), Q.F_ELIG, S_['models'], 'n_eval:era')} each for ERA and WHIP. Before testing, we excluded statistics already "
        "included in the baseline, duplicate representations of the target's history, and statistics without a plausible relationship to the outcome (such as "
        "speed statistics for home runs). Some statistics were retained as descriptive context rather than tested as predictors. Three others—xFIP, "
        "SIERA, and maximum exit velocity—could not be evaluated because their required data columns were empty. We also distinguished genuinely additional "
        "information from statistics that partly reflect the same events being predicted. For example, isolated power (ISO) and wOBA can help forecast home "
        "runs, but both already incorporate aspects of a hitter's past offensive production; improvements from these statistics should not be presented as "
        "discoveries of entirely new information about hitting ability.")
    b.para(
        "Three methodological choices were specified before the fantasy experiments: home runs and stolen bases were evaluated without playing-time weights; "
        "ERA and WHIP used innings-based weights; and the eligible player groups included those who did not return the following season. These choices affect "
        "which prediction errors the study emphasizes and which players its conclusions describe. Appendix F provides examples of how the selection framework "
        "classified individual fantasy statistics.")
    b.para(
        "**Predicting fantasy categories through another forecast (B).** Rather than adding statistics directly to a fantasy-category prediction, the second "
        "approach uses an intermediate forecast of an underlying baseball-performance measure. For example, to predict home runs, it first forecasts next "
        "season's wOBA and then uses that forecast, alongside historical category information, to estimate home runs. This allows us to test whether "
        "information useful for forecasting overall hitting or pitching performance also helps predict specific fantasy outcomes.")
    b.para(
        "An important safeguard is that the intermediate forecasts must themselves be genuine predictions—not values calculated using information from the "
        "season being predicted. For example, a forecast of 2021 performance must be based only on information available through 2020. We reconstructed these "
        "intermediate forecasts using the historical training windows from Question 1, ensuring that neither the selected statistics nor the fitted model could "
        "use the outcome it was intended to predict. For earlier years with insufficient data to perform the full selection process, we used forecasts based "
        "only on historical performance. An earlier exploratory version of this approach did not enforce the same strict historical separation and is retained "
        "only as a sensitivity analysis, not as the main comparison.")
    b.para(
        "**How the approaches were compared.** All four forecasting approaches (A–D) used ridge regression, with model settings chosen using earlier seasons "
        "rather than the season being evaluated. Models were trained on historical player-seasons beginning in 2017 and evaluated on the 2021–2025 seasons, "
        "allowing each approach to be compared on the same observations.")
    b.para(
        "We measured accuracy using root mean squared error (RMSE), which summarizes the size of forecasting errors while placing greater weight on large "
        "misses. Results are reported in familiar baseball units—for example, home runs, stolen bases, ERA, or WHIP—as well as percentage changes relative to "
        "the comparison model. To assess uncertainty, we repeatedly resampled players 2,000 times and calculated 95% confidence intervals and two-sided p-values "
        "from the resulting paired comparisons. Because the study makes multiple comparisons, we adjusted the p-values using Holm's method before declaring an "
        "improvement statistically supported (adjusted p below 0.05 and lower error). We also report how many of the five evaluation seasons showed "
        "improvement, alongside an interval based on the five yearly estimates, to distinguish consistent gains from results driven by particular seasons.")
    b.para(
        "Finally, we examined the 2026 season retrospectively as an additional descriptive check. Because those outcomes had already been examined during "
        "research development, we do not treat 2026 as an untouched independent validation season.")

    # ============================================================================ 6 Question 2 results
    mc = {k: mc_holm(k) for k in ("HR CvA", "HR BvA", "SB CvA")}
    mc20k = {k: icv(f"{v[3]:.3f}", S_['primary'], f"MC:{k}:20000", f"P-MC; {k} 20,000-draw Holm p") for k, v in mc.items()}
    b.h1("6. Question 2 results")
    b.h2("6.1 Adding selected statistics directly beat past performance alone for all four categories")
    rows = []
    for t in Q.TARGETS:
        star = lambda cm: "*" if Q.crow(t, cm).p_adj < 0.05 else ""  # noqa: E731
        rows.append([f"**{Q.TL[t]}** ({Q.UNIT[t]})", Q.cval(t, "C vs A", "n_rows", ",.0f", f"Table {T['q2 main']}"), Q.rmse_arrow(t, "C vs A", f"Table {T['q2 main']}"),
                     cp(t, "C vs A", f"Table {T['q2 main']}", nd=1 if t != "sb" else 2) + star("C vs A"),
                     cp(t, "B vs A", f"Table {T['q2 main']}", nd=1 if t != "sb" else 2) + star("B vs A"),
                     cp(t, "C vs B", f"Table {T['q2 main']}", nd=1 if t != "sb" else 2) + star("C vs B"),
                     Q.cval(t, "C vs A", "seasons_improved", ".0f", f"Table {T['q2 main']}") + "/5"])
    b.table(pd.DataFrame(rows, columns=["Target (unit)", "Player-seasons", "RMSE: baseline → direct", "Direct vs baseline (C vs A)", "Two-step vs baseline (B vs A)",
                                        "Direct vs two-step (C vs B)", "Seasons direct beat baseline"]),
            "Question 2 primary results, outcome seasons 2021–2025 pooled, identical players. ΔRMSE as % of the second model's RMSE with 95% paired player-cluster "
            f"intervals (2,000 draws); negative favors the first-named model. * Holm-adjusted p < 0.05 across the 12 primary comparisons (p-values in Table {T['secondary']}).",
            widths=[1.05, 0.75, 0.95, 1.05, 1.05, 1.05, 0.7], font=18)
    b.para(
        f"**Adding selected statistics directly beat the past-performance baseline for all four categories** (Table {T['q2 main']}; Figure {Fg['fig_q_headline']}). The largest gains "
        f"were for the ratios: the RMSE for ERA moved {Q.rmse_arrow('era', 'C vs A', S_['primary'])} earned runs per nine innings ({cp('era', 'C vs A', S_['primary'])}) "
        f"and for WHIP {Q.rmse_arrow('whip', 'C vs A', S_['primary'])} ({cp('whip', 'C vs A', S_['primary'])}), both improving in all five seasons. For home runs it moved "
        f"{Q.rmse_arrow('hr', 'C vs A', S_['primary'])} ({cp('hr', 'C vs A', S_['primary'])}), also in all five seasons. Steals improved least: "
        f"{Q.rmse_arrow('sb', 'C vs A', S_['primary'])} stolen bases ({cp('sb', 'C vs A', S_['primary'], nd=2)}). Nothing was admitted for steals in the 2021 and 2022 "
        "windows, so the direct and baseline forecasts coincide in those seasons, and the season-level interval for steals includes zero "
        f"({Q.cval('sb', 'C vs A', 'season_t_low_pct', '+.2f', S_['primary'])}% to {Q.cval('sb', 'C vs A', 'season_t_high_pct', '+.2f', S_['primary'])}%). "
        f"Three of the twelve primary verdicts sit close to the 0.05 line: home runs (direct and two-step) and steals (direct) have Holm-adjusted p = "
        f"{Q.pholm('hr', 'C vs A', S_['primary'])} at 2,000 bootstrap draws. An independent post hoc re-run with 20,000 draws gave "
        f"{mc20k['HR CvA']}, {mc20k['HR BvA']} and {mc20k['SB CvA']}, so the verdicts hold, "
        "but with other random seeds at 2,000 draws they occasionally cross 0.05 (Appendix F).")
    b.figure("fig_q_headline.png",
             "Question 2 at a glance. For each category, the change in forecast error (RMSE) when the past-performance baseline (A) is replaced by the two-step forecast "
             "(B, square), by the direct forecast (C, filled circle) or by a tuned elastic net on all eligible candidates (triangle; a descriptive comparison), with the "
             "retrospective 2026 direct-versus-baseline estimate (hollow circle; exploratory, no p-value). All rows share one percent axis, so the small stolen-base "
             "gain is not visually enlarged; left of zero is more accurate. Outcome seasons 2021–2025 pooled on identical player-seasons (hitters: at least 150 PA in "
             "season t, non-returners scored zero; ERA and WHIP: pitchers with at least 20 IP in the outcome season). Bars: 95% paired player-cluster bootstrap "
             f"intervals (2,000 draws); {Q.cval('hr', 'C vs A', 'n_rows', ',.0f', 'Figure 6')} hitter-seasons and {Q.cval('era', 'C vs A', 'n_rows', ',.0f', 'Figure 6')} "
             "pitcher-seasons. Each row label gives the native-unit RMSE of the baseline and of the direct forecast, and their difference. Source: "
             "results/nested_target_model_comparisons.csv and results/retrospective_2026.csv. Evidence: new retrospective direct-target evaluation.")
    b.para(
        "**In baseball units.** These are changes in forecast error, not extra home runs, steals or runs saved. The typical (median) direct forecast differed from the "
        f"baseline's by {Q.uval('era', 'C vs A', 'abs_shift_median', '.2f', S_['primary'])} earned runs per nine innings (90th percentile "
        f"{Q.uval('era', 'C vs A', 'abs_shift_p90', '.2f', S_['primary'])}), {Q.uval('whip', 'C vs A', 'abs_shift_median', '.3f', S_['primary'])} WHIP, "
        f"{Q.uval('hr', 'C vs A', 'abs_shift_median', '.1f', S_['primary'])} home runs (90th percentile {Q.uval('hr', 'C vs A', 'abs_shift_p90', '.1f', S_['primary'])}) "
        f"and {Q.uval('sb', 'C vs A', 'abs_shift_median', '.2f', S_['primary'])} steals. The direct forecast was closer to the outcome for "
        f"{Q.uval('era', 'C vs A', 'share_helped', '.0%', S_['primary'])} of pitcher-seasons for ERA ({Q.uval('era', 'C vs A', 'share_hurt', '.0%', S_['primary'])} farther), "
        f"{Q.uval('whip', 'C vs A', 'share_helped', '.0%', S_['primary'])} for WHIP and {Q.uval('hr', 'C vs A', 'share_helped', '.0%', S_['primary'])} of hitter-seasons "
        f"for home runs ({Q.uval('hr', 'C vs A', 'share_hurt', '.0%', S_['primary'])} farther). Mean absolute error moved from "
        f"{Q.mae_arrow('era', 'C vs A', S_['primary'])} for ERA and {Q.mae_arrow('hr', 'C vs A', S_['primary'])} for home runs.")
    b.para(
        f"**The two-step forecast helped too, almost as much.** Adding the Question 1 forecast to the baseline improved ERA ({cp('era', 'B vs A', S_['primary'])}), WHIP "
        f"({cp('whip', 'B vs A', S_['primary'])}), home runs ({cp('hr', 'B vs A', S_['primary'])}) and steals ({cp('sb', 'B vs A', S_['primary'], nd=2)}). Head to head, "
        f"the direct forecast and the two-step forecast showed no detectable difference for home runs ({cp('hr', 'C vs B', S_['primary'])}), steals "
        f"({cp('sb', 'C vs B', S_['primary'], nd=2)}) or ERA ({cp('era', 'C vs B', S_['primary'])}). The direct forecast was better only for WHIP "
        f"({cp('whip', 'C vs B', S_['primary'])}), in all five seasons. A plausible mechanism is that WHIP counts hits on balls in play, which FIP leaves out, while the "
        "WHIP-specific candidates (strike%, zone-contact rate, CSW%) carry information about walks and contact allowed. For the other three categories, the "
        "intermediate forecast already carried the relevant skill.")

    b.h2("6.2 Reality checks: a tuned broad model, the hybrid and the 2026 season")
    rows = []
    for t in Q.TARGETS:
        rows.append([f"**{Q.TL[t]}**", cp(t, "KS_enet vs C", f"Table {T['broad']}", nd=2), cp(t, "KS_lgbm vs C", f"Table {T['broad']}", nd=2),
                     cp(t, "KS_ridge_tuned vs C", f"Table {T['broad']}", nd=2), cp(t, "KS_ridge vs C", f"Table {T['broad']}", nd=2),
                     cp(t, "D vs C", f"Table {T['broad']}", nd=2)])
    b.table(pd.DataFrame(rows, columns=["Target", "Tuned elastic net, all candidates", "Tuned LightGBM, all candidates", "Tuned ridge, all candidates",
                                        "Ridge α = 1, all candidates", "Hybrid (D)"]),
            "Secondary comparisons against the direct forecast (outcome seasons 2021–2025, identical players). Each column is the named model minus the direct forecast, as % "
            "of the direct forecast's RMSE with 95% paired player-cluster intervals; negative favors the named model. Benjamini–Hochberg adjustment within target is "
            f"reported in Table {T['secondary']}.", widths=[0.6, 1.25, 1.2, 1.2, 1.2, 1.05], font=18)
    b.para(
        f"**Selection did not beat a well-regularized broad model.** A tuned elastic net on every eligible candidate was more accurate than the direct forecast for ERA "
        f"({cp('era', 'KS_enet vs C', S_['reality'], nd=2)}) and WHIP ({cp('whip', 'KS_enet vs C', S_['reality'], nd=2)}), and tied for home runs and steals; tuned "
        f"LightGBM tied everywhere. Only the lightly regularized all-candidate ridge model lost badly (for WHIP {cp('whip', 'KS_ridge vs C', S_['reality'], nd=1)}), the "
        f"same pattern as for the original targets (Section {S_['broadq1']}). The value of admission is therefore a short, auditable list of metrics with recorded reasons, "
        "not superior accuracy.")
    b.para(
        f"**The two routes barely complement each other.** The hybrid beat the direct forecast only for steals, by a negligible "
        f"{cp('sb', 'D vs C', S_['reality'], nd=2)}, was worse for home runs ({cp('hr', 'D vs C', S_['reality'], nd=2)}), and was indistinguishable for ERA and WHIP. "
        "Once the admitted metrics are in the model, the two-step prediction adds almost nothing.")
    b.para(
        f"**The 2026 season did not confirm.** Every primary interval included zero: direct versus baseline was ERA {Q.r26pct('era', 'C vs A', S_['reality'])}, WHIP "
        f"{Q.r26pct('whip', 'C vs A', S_['reality'])}, HR {Q.r26pct('hr', 'C vs A', S_['reality'])} and SB {Q.r26pct('sb', 'C vs A', S_['reality'], nd=2)}. The point "
        "estimates favored the direct forecast for all four, but one season of about 300–400 players, already played and partly inspected, has little power. It is a "
        "retrospective check, not a confirmation.")
    b.para(
        "**A stronger baseline matters, and so does re-expressed history.** A simpler two-year baseline was worse than the Marcel-style baseline for HR "
        f"({cp('hr', 'A2 vs A', S_['reality'])}) and SB ({cp('sb', 'A2 vs A', S_['reality'])}) but not for ERA ({cp('era', 'A2 vs A', S_['reality'])}): a weak baseline "
        "would have exaggerated counting-stat metric gains. Part of the home-run gain re-expresses home-run history (post hoc): a strictly process-only model (exit "
        f"velocity, two-year xwOBA or xISO, line-drive rate) still beat the baseline ({Q.postpct('hr', 'C_proc_strict vs A', S_['reality'])}), and the "
        f"history-derivative metrics added about {Q.postpct('hr', 'C vs C_proc', S_['reality'])} more. Pre-declared sensitivity analyses (a fixed ridge penalty, "
        "training from 2015, dropping 2020, innings-weighted errors, the older two-step forecast) left every primary conclusion unchanged (Appendix F).")

    b.h2("6.3 What the procedure admitted")
    b.para(
        f"Table {T['admitted']} lists every statistic selected in at least one window and marks those kept in the final model. Three patterns stand out. For home runs, the admitted process metrics were exit "
        "velocity and expected power (two-year xwOBA or xISO), alongside history-derivative metrics that re-express home runs (ISO, wOBA forms, wRC+ and OPS against "
        "right-handers). Barrel% and hard-hit rate helped alone but were redundant once exit velocity was kept. For steals, the only metric ever admitted was sprint "
        "speed, and only from the 2023 window onward, once the training data reached the seasons around the rule changes. For ERA and WHIP, strikeout rate and K-BB% "
        "windows were admitted in every window, joined by pitch traits (fastball velocity, spin, extension), CSW% and, in some windows, the in-house Stuff+; two- and "
        "three-year FIP were never admitted beyond them.")
    vc = Q.evals[Q.evals.window_T == 2026].groupby(["target", "verdict"]).size().unstack(fill_value=0)
    t9 = pd.DataFrame([[f"**{Q.TL[t]}**", Q.logv(str(Q.n_evaluated(t)), Q.F_ELIG, f"Table {T['admitted']}", f"n_eval:{t}"), sel_txt(t),
                        Q.logv(" / ".join(str(int(vc.loc[t].get(v, 0))) for v in ("Projection", "Diagnostic", "Exclude")), Q.F_EVAL, f"Table {T['admitted']}",
                               f"verdicts2026:{t}")]
                       for t in Q.TARGETS], columns=["Prediction target", "Statistics evaluated", "Statistics selected at least once (number of windows selected, out of 6; bold = in the final model)",
                               "Final classification: Projection / Diagnostic / Exclude"])
    b.table(t9, "Which statistics the framework selected for each fantasy category. The list shows every statistic selected in at least one of six yearly "
            "selection windows; the last column classifies all evaluated statistics in the final, full-history window. Windows 2021–2025 are nested historical "
            "evaluations; the 2026 window uses all outcomes through 2025 and is retrospective, not an independent prospective test.",
            widths=[1.0, 0.8, 3.3, 1.45], font=18,
            note="Numbers in parentheses count how many of the six windows (2021–2026) selected each statistic; they are selection frequencies, not "
                 "percentages, effect sizes or measures of improvement. For example, exit velocity (6) was selected in all six windows and line-drive rate (1) "
                 "in one. Bold statistics were selected in the final, full-history window; they are exactly the Projection statistics in the last column. The "
                 "two summaries therefore differ: home runs list nine statistics selected at least once, but only five qualified in the final window. "
                 "**Projection** (selected for forecasting): passed every requirement, adding repeatable out-of-time accuracy beyond the past-performance "
                 "baseline without redundancy, instability or harm to large player groups. **Diagnostic** (describes performance; not selected): a process "
                 "statistic, one measuring how a player performs, such as exit velocity or whiff rate, that failed a requirement or was redundant with a kept "
                 "statistic from the same family. **Exclude** (not selected): any other statistic that failed. Diagnostic and Exclude differ by the kind of "
                 "statistic, a human-specified label, not by how close it came. † History-derived: the statistic contains some of the same events used to "
                 "calculate the target (for home runs, ISO, OPS and wOBA all count home runs), so its gain is not a new source of information. Flags follow the "
                 "registered protocol; walk-based statistics such as K-BB% share walks with WHIP but were not flagged.")

    b.h2("6.4 What the gains look like for individual forecasts")
    ih, isb, ie, iw = (case_idx(t, MEDIAN_RULE) for t in ("hr", "sb", "era", "whip"))
    b.para(
        "Population averages hide what happens to a single forecast. For each category the registered protocol declared, before results were seen, five "
        "player-seasons to show: the largest improvement and the largest harm (extremes, chosen for illustration), two random draws, and the case at the median "
        f"absolute forecast shift. Figure {Fg['fig_q_typical_cases']} shows the four median cases, the ordinary ones. Adding the metrics admitted for steals moved "
        f"Xander Bogaerts's 2024 forecast from {casev('sb', isb, 'baseline_forecast', '.1f', S_['players'])} to {casev('sb', isb, 'direct_forecast', '.1f', S_['players'])}; "
        f"he stole {casev('sb', isb, 'realised', '.0f', S_['players'])}, so the absolute error fell from {casev('sb', isb, 'abs_error_baseline', '.1f', S_['players'])} "
        f"to {casev('sb', isb, 'abs_error_direct', '.1f', S_['players'])} steals. The WHIP metrics moved Nick Sandlin's 2024 forecast from "
        f"{casev('whip', iw, 'baseline_forecast', '.3f', S_['players'])} to {casev('whip', iw, 'direct_forecast', '.3f', S_['players'])} against a realized "
        f"{casev('whip', iw, 'realised', '.3f', S_['players'])}, cutting the error from {casev('whip', iw, 'abs_error_baseline', '.3f', S_['players'])} to "
        f"{casev('whip', iw, 'abs_error_direct', '.3f', S_['players'])}. The other two moved the wrong way: the home-run metrics lowered Jonah Heim's 2023 forecast "
        f"from {casev('hr', ih, 'baseline_forecast', '.1f', S_['players'])} to {casev('hr', ih, 'direct_forecast', '.1f', S_['players'])} when he hit "
        f"{casev('hr', ih, 'realised', '.0f', S_['players'])} (error {casev('hr', ih, 'abs_error_baseline', '.1f', S_['players'])} → "
        f"{casev('hr', ih, 'abs_error_direct', '.1f', S_['players'])}), and the ERA metrics raised Tony Watson's 2021 forecast from "
        f"{casev('era', ie, 'baseline_forecast', '.2f', S_['players'])} to {casev('era', ie, 'direct_forecast', '.2f', S_['players'])} against a realized "
        f"{casev('era', ie, 'realised', '.2f', S_['players'])} (error {casev('era', ie, 'abs_error_baseline', '.2f', S_['players'])} → "
        f"{casev('era', ie, 'abs_error_direct', '.2f', S_['players'])}). Each forecast moved because several admitted metrics changed together, so no single metric "
        f"deserves the credit or the blame. A typical adjustment helps only slightly more often than it hurts (Section {S_['primary']}). The extremes, such as Aaron Judge's 2024 "
        "home runs and Esteury Ruiz's 2024 steals, are in Appendix H; they show what the inputs cannot see, such as a change of role, and they are not typical.")
    b.figure("fig_q_typical_cases.png",
             "Four ordinary forecasts: the declared median-absolute-shift case in each category (registered protocol §12), showing the history-only forecast (A, open "
             "circle), the forecast after the metrics admitted in that window (C, filled circle) and the actual next-season value (diamond), in the category's own units. "
             "Each axis spans at least twice the category's baseline RMSE, so small shifts look small. Two adjustments helped and two hurt; single cases illustrate how "
             "forecasts move and are not evidence of average accuracy. Source: results/player_forecasts/direct_target_cases.csv.")

    b.h2("6.5 Did better forecasts pick better players? An illustrative exercise")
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
        for pol, plab in (("B", "Two-step"), ("C", "Direct"), ("D", "Hybrid")):
            tl = f"Table {T['decision']}"
            unit = (Q.dval(g, pol, "mean_diff_hr", "+.1f", tl) + " HR, " + Q.dval(g, pol, "mean_diff_sb", "+.1f", tl) + " SB") if g == H else \
                   (Q.dval(g, pol, "mean_diff_runs_saved", "+.0f", tl) + " ER saved, " + Q.dval(g, pol, "mean_diff_baserunners_saved", "+.0f", tl) + " fewer BB+H, "
                    + Q.dval(g, pol, "mean_diff_ip", "+.0f", tl) + " IP")
            rows.append([lab if pol == "B" else "", plab, Q.dval(g, pol, "mean_diff_realised_value", "+.1f", tl) + " [" + Q.dval(g, pol, "t_low", "+.1f", tl)
                         + ", " + Q.dval(g, pol, "t_high", "+.1f", tl) + "]", Q.dval(g, pol, "seasons_better", ".0f", tl) + "/5", unit,
                         Q.dval(g, pol, "mean_overlap_with_A", ".0f", tl)])
    b.table(pd.DataFrame(rows, columns=["Group", "Policy vs baseline", "Realized value difference [t-interval]", "Seasons better", "Per season, in units (all selected players)",
                                        "Picks shared with baseline"]),
            "Illustrative selection exercise, outcome seasons 2021–2025. Realized value = sum of season-pool category z-scores over the selected players; differences "
            "are policy minus the past-performance baseline, averaged over five seasons, with t-intervals over the five season differences (descriptive). Evidence: "
            f"illustrative; no draft position, roster positions or replacement level. Per-season values are in Figure {Fg['fig_q_decision']} (Appendix F).",
            widths=[1.2, 0.8, 1.3, 0.6, 1.85, 0.75], font=18)
    b.para(
        f"**Pitchers: yes, in every season.** Ranking by the direct ERA and WHIP forecasts selected pitchers who realized more ratio value than the baseline's picks in "
        f"all five seasons ({Q.dval(Pi, 'C', 'mean_diff_realised_value', '+.1f', S_['decision'])} summed z-units per season). In baseball terms, measuring each "
        f"pitcher's runs saved against the pool's reference ERA, the direct-model picks saved about {Q.dval(Pi, 'C', 'mean_diff_runs_saved', '.0f', S_['decision'])} "
        f"more earned runs per season than the baseline's picks, roughly ten per team in a 12-team league. Part of the gain came from volume: those pitchers also threw about "
        f"{Q.dval(Pi, 'C', 'mean_diff_ip', '.0f', S_['decision'])} more innings, because skill-based forecasts favored pitchers who kept their jobs. The two-step and the "
        "hybrid did about as well. The baseline here ranks pitchers by ERA and WHIP history alone, a deliberately simple reference; public projections already use "
        "strikeout skill, so this shows why skill matters, not an edge over consensus rankings.")
    b.para(
        f"**Hitters: no.** The direct-model top 150 realized slightly less home-run-plus-steals value than the baseline's "
        f"({Q.dval(H, 'C', 'mean_diff_realised_value', '+.1f', S_['decision'])}; better in {Q.dval(H, 'C', 'seasons_better', '.0f', S_['decision'])} of 5 seasons), and the "
        f"two rankings shared {Q.dval(H, 'C', 'mean_overlap_with_A', '.0f', S_['decision'])} of their 150 picks. Small accuracy gains for season totals barely reordered the top "
        "hitters. Every policy used the same playing-time inputs (past plate appearances and a projection built from them), so the exercise cannot show how much better playing-time forecasts would change the picks. The earlier exploratory backtest of full 5×5 "
        "value reached the same conclusion: rank agreement improved slightly but the players actually picked were not detectably better (Spearman ρ for hitters "
        f"{num(ns['rho_h_b'], '.3f', S['rv'], S_['decision'])} → {num(ns['rho_h_a'], '.3f', S['rv'], S_['decision'])}).")

    b.box("**Box 3. What this means for fantasy managers (historical evidence, not 2027 advice).**", [
        ("ERA and WHIP", f"Strikeout skill (K%, K-BB%) and pitch traits carry real forecasting information; ranking pitchers on those forecasts picked arms that saved "
                         f"about {Q.dval(Pi, 'C', 'mean_diff_runs_saved', '.0f', 'Box 3')} more earned runs per season across 100 picks, in "
                         f"{Q.dval(Pi, 'C', 'seasons_better', '.0f', 'Box 3')} of 5 seasons (illustrative; partly through innings)."),
        ("Home runs", f"Exit velocity and expected power help a little (typical error {Q.rmse_arrow('hr', 'C vs A', 'Box 3')} HR); Barrel% adds nothing once exit velocity is known."),
        ("Stolen bases", f"Sprint speed adds almost nothing beyond a player's own steal history ({sb_rmse('Box 3')} steals of typical error)."),
        ("Season totals (home runs and stolen bases)", "Home runs and stolen bases depend on both a player's ability and how often they play. The baseline models already "
         "account for past playing time (plate appearances in each of the last two seasons) and a projection built from it, while the additional statistics "
         f"mainly measure hitting and running ability. Although some improved prediction accuracy, they rarely changed which hitters ranked highest (about "
         f"{Q.dval(H, 'C', 'mean_overlap_with_A', '.0f', 'Box 3')} of the top 150 picks were the same)."),
    ])

    # ============================================================================ 7 Discussion
    b.h1("7. Discussion")
    b.h2("7.1 Answers to the two questions")
    b.para(
        "**Question 1.** Public metrics earned a place in next-season performance forecasts for five of six targets, with the clearest gains for FIP and baserunning, "
        "and the same metric did different jobs: sprint speed for baserunning but not for batting, strikeout and pitch-quality metrics for FIP. Several accepted-abstract "
        "claims narrowed under stronger validation (Appendix A), and a tuned elastic net was as accurate as selection or more so.")
    b.para(
        "**Question 2.** The same procedure, applied directly to fantasy categories, admitted sensible metrics (exit velocity and expected power for home runs, sprint "
        "speed for steals, strikeout and command metrics for ERA and WHIP) and beat a past-performance baseline for all four categories, with gains large enough to "
        "matter for ERA and WHIP and practically negligible for steals. Predicting the category directly was at least as good as routing it through a Question 1 forecast "
        "and better for WHIP, but the intermediate forecasts were not useless: for HR, SB and ERA they did about as well. For pitchers, better ratio forecasts changed "
        "who would be selected in every season; for hitters they did not.")
    b.h2("7.2 Why neither \"more metrics\" nor \"fewer metrics\" wins")
    b.para(
        "Two simple stories fail. *More inputs are better* fails against the lightly regularized all-candidate ridge model, which lost to the direct forecast for WHIP "
        f"({cp('whip', 'KS_ridge vs C', S_['moreless'], nd=1)}), ERA ({cp('era', 'KS_ridge vs C', S_['moreless'], nd=1)}) and home runs "
        f"({cp('hr', 'KS_ridge vs C', S_['moreless'], nd=1)}), and to the selected Question 1 models for wOBA and FIP (Section {S_['broadq1']}). *Fewer, carefully screened "
        f"inputs are better* fails against a tuned elastic net, which beat the direct forecast for ERA and WHIP, tied it for home runs and steals, and tied or beat "
        f"selection for every Question 1 target, winning for both WAR rates ({D.T2('overall_war', KEN, sec=S_['moreless'])} and "
        f"{D.T2('pitcher_war', KEN, sec=S_['moreless'])}, elastic net minus selected). What decides accuracy is how well a model controls estimation noise for a given "
        "target and amount of data, not the number of inputs. Admission's distinctive value is a short, auditable list of inputs with recorded reasons, including the "
        "metrics it declines; a tuned broad model is the right accuracy benchmark, as a registered follow-up also found (Appendix F). "
        "The main advantage of selecting statistics was model simplicity without sacrificing prediction accuracy. For wOBA, FIP, baserunning, and fielding, "
        "our selected models performed about as well as the Elastic Net models while using far fewer additional statistics. On average, the selected models "
        f"added just {nfeat('hitting_woba')}, {nfeat('pitching_fip')}, {nfeat('baserunning_rv')}, and {nfeat('defense_rv')} statistics, respectively, beyond "
        f"the baseline. In comparison, the Elastic Net models considered {nks('hitting_woba')}, {nks('pitching_fip')}, {nks('baserunning_rv')}, and "
        f"{nks('defense_rv')} candidate statistics for those same outcomes.")
    b.h2("7.3 Where fantasy conventional wisdom agrees and disagrees with the evidence")
    b.para(
        f"Appendix I (Table {T['audit']}) matches eleven beliefs from public fantasy analysis and documentation to the closest test in this paper.")
    b.para(
        "The beliefs that hold up are category-matched: exit velocity for home runs, strikeout skill for ERA and WHIP, and, modestly, speed for steals. Where practice "
        "outruns the evidence is in assuming that more Statcast inputs always help (Barrel% added nothing beyond exit velocity; the in-house Stuff+ was admitted "
        "inconsistently), that a stable metric is a useful one (sprint speed is very stable and its steals gain is tiny), and that correlation is information: "
        "forecasts of wOBA and baserunning correlate strongly with home runs and steals, yet add only a little once category history is known.")
    b.h2("7.4 What a small accuracy gain does and does not mean")
    b.para(
        "A lower RMSE describes the typical size of forecast errors across a cohort; it is not any player's projected total. For home runs the direct model cut that "
        f"typical error by {Q.cval('hr', 'C vs A', 'delta_rmse', '.2f', S_['small'], scale=-1)} home runs, while individual forecasts moved by a median of "
        f"{Q.uval('hr', 'C vs A', 'abs_shift_median', '.1f', S_['small'])} and became more accurate for "
        f"{Q.uval('hr', 'C vs A', 'share_helped', '.0%', S_['small'])} of hitter-seasons. For steals the gain was {sb_rmse(S_['small'])} steals of RMSE: detectable in pooled "
        "data, too small to change a draft. For ERA and WHIP the gains were larger, but they apply only to pitchers who threw at least 20 innings the next season, a "
        f"group that lost about a quarter of the pool each year and kept the pitchers with better baseline forecasts (Section {S_['cohorts']}). The selection exercise "
        "suggests where such gains can matter (pitcher ratios, where skill forecasts favored pitchers who kept their jobs) and where they do not (hitter season totals, "
        "where every policy shared the same playing-time inputs and the top picks barely changed). It omits draft position, roster positions, replacement level and in-season management, so it is not evidence that "
        "anyone wins a league. Finally, every result is retrospective. The 2026 check used forecasts frozen in the workflow before outcomes were downloaded, but the "
        "season had already been played; a genuine verification would freeze 2027 forecasts and the protocol before Opening Day 2027.")
    b.h2("7.5 Target, baseline, model and era conditionality")
    b.para(
        "Every result is conditional on the target, the baseline, the population, the estimator and the seasons. The same metric changes role across targets, and "
        "Question 2 shows that the size of a metric's gain also depends on the baseline: against a past-performance baseline, the FIP forecast improved ERA forecasts "
        f"by {cp('era', 'B vs A', S_['conditional'], brackets=False)}; against the earlier linkage's richer baseline, by {D.Fp(Pi, 'ERA', TF, 'fip', sec=S_['conditional'])}. "
        "The selected models sometimes outperformed models that included all available statistics, likely because using too many statistics can introduce "
        "unnecessary noise into predictions. However, a tuned Elastic Net model was already effective at limiting this problem, and models considering a broader "
        "set of statistics performed better for some outcomes, including ERA and WHIP. We also did not test our feature-selection procedure with more complex, "
        "non-linear models, so we cannot conclude that it would improve those models. Finally, some decisions about how to classify and group statistics relied "
        "on researcher judgment, meaning other analysts might make different choices and reach different classifications.")
    run_block("frontoffice", ns)
    b.h2("7.8 Alternative explanations")
    b.para("The improvements in forecasting accuracy may have explanations other than the additional statistics providing genuinely new information. "
           "We examined six possibilities:", keep_next=True)
    b.bullets([
        "**Models that were too simple to begin with.** If the original prediction model is weak, adding a useful statistic might appear to provide a larger "
        "improvement than it would against a stronger model. Question 1 already accounts for a player's previous two seasons, and "
        f"Table {T['q1 units']} separately examines the benefit of including a third season. Question 2 uses a stronger, Marcel-style baseline (modeled on "
        "the Marcel projection system), which considers historical performance and playing-time information. Using a simpler two-year baseline would have "
        f"made the improvements for home runs and stolen bases appear larger than they actually were (Section {S_['reality']}).",
        "**Choosing statistics based on the same seasons used to evaluate them.** A model may appear more accurate if it selects statistics using information "
        "from the seasons on which it is later evaluated. To avoid this, both questions repeat the selection process using only earlier seasons before "
        "evaluating predictions on later seasons. In Question 1, accounting for this issue changed forecasting error by at most approximately 0.5%.",
        "**Statistics that repeat information the model already knows.** Some selected statistics partly measure the same events as the outcome being "
        "predicted. For example, isolated power (ISO) is calculated using extra-base hits and therefore overlaps with home-run production. We identify these "
        "statistics rather than treating their predictive value as entirely new information. Importantly, a home-run model restricted to statistics describing "
        "underlying hitting processes still outperformed the baseline, suggesting that the improvements were not solely due to reusing historical outcomes.",
        "**Finding improvements by testing many statistics.** Evaluating many statistics increases the likelihood that some will appear useful purely by chance, "
        "even if they do not genuinely improve predictions. To address this, we use two statistical methods that account for multiple comparisons. **Holm's "
        "method**, used for the primary comparisons, controls the probability of incorrectly declaring at least one statistically significant result across "
        "the group of tests. **The Benjamini–Hochberg method**, used for secondary comparisons, controls the expected proportion of false positives among the "
        "results declared statistically significant. This approach applies stricter protection to the study's main conclusions while allowing a broader "
        "examination of secondary findings. Although the fantasy experiments were specified before their models were fitted, they used seasons already examined "
        "during the research. Their results should therefore be interpreted as retrospective evidence rather than independent confirmation.",
        "**Differences between baseball seasons.** Relationships between statistics can change over time. For example, the shortened 2020 season and MLB's 2023 "
        "rule changes—including larger bases and limits on pitcher disengagements—affected playing conditions and stolen-base opportunities. Our main confidence "
        "intervals account for variation across players from 2021–2025, but they do not fully capture uncertainty from differences between seasons. As "
        f"discussed in Reference {c('cameron')}, variation across seasons can be larger than variation estimated by resampling players alone.",
        "**Excluding players who receive fewer opportunities or leave MLB.** The original studies focus on players who remained eligible for evaluation, "
        "potentially making forecasting easier by excluding those who lost playing opportunities. The fantasy home-run and stolen-base analyses address this by "
        "retaining players who did not return the following season. However, ERA and WHIP can only be evaluated for pitchers who recorded at least 20 innings, "
        "because pitchers without sufficient innings do not have comparable season-level rate outcomes. The baseline forecast these pitchers to perform better "
        "than those who dropped out, so the reported results may not apply to pitchers with uncertain playing time. Rookies were excluded from all study "
        "populations.",
    ])
    b.para("**Overall, these checks suggest that some forecasting improvements reflect useful additional information, but their size and reliability depend on "
           "the baseline model, evaluation procedure, player population, and season being predicted.** The findings should not be interpreted as proof that the "
           "selected statistics will improve every future forecast.")

    # ============================================================================ 8 Limitations
    b.h1("8. Limitations and reproducibility")
    b.bullets([
        "**No prospective test.** The 2021–2025 evaluations are nested but retrospective, and the 2026 season had already been played. A prospective test would freeze "
        "2027 forecasts and the protocol before Opening Day 2027.",
        "**Four of ten categories.** R, RBI, AVG, W, SV and K, and points formats, were not studied directly.",
        "**Playing time is not modelled separately.** Every Question 2 model shares the same Marcel-style playing-time inputs, so claims about playing time are untested.",
        "**Ratios are conditional on pitching.** About a quarter of the pitcher pool falls out of the ERA and WHIP accuracy cohort each season.",
        "**No external projections, ADP or roster positions.** Gains are measured against a transparent Marcel-style baseline, not Steamer, ZiPS, ATC or THE BAT, and "
        "the selection exercise is illustrative.",
        "**Human-specified labels and screens.** Role flags, process flags, family definitions and the target-relevance screens are human choices.",
        "**Particular metric versions.** Stuff+ is this study's own model; WAR is Baseball-Reference's (bWAR, not FanGraphs' fWAR). xFIP, SIERA and maximum exit "
        "velocity could not be evaluated.",
        "**Data rights.** MLB Advanced Media and Sports Reference terms restrict redistribution; the repository ships code, checksums and aggregate results, not raw "
        "panels (Appendix C).",
    ])
    b.para(
        "**Reproducibility.** Every number in the text, tables and figures is written to a claims ledger with its source file and row. The direct-target pipeline is "
        "deterministic; a fresh-process rerun of one complete window reproduced its stored outputs exactly, and programmatic leakage checks (outcome alignment, history "
        "recomputation, window boundaries, the two-step forecast built from earlier seasons only, training-only imputation) all passed (Appendix C).")

    # ============================================================================ 9 Conclusion
    b.h1("9. Conclusion and Main Findings")
    b.para('This study examined whether individual baseball statistics improve predictions of future player performance and whether those improvements translate into more accurate fantasy baseball forecasts. Across six underlying performance targets and four fantasy categories, the results produced four main findings.')
    b.para("**First, the predictive value of a statistic depends on what is being predicted.** A statistic can describe a player's abilities without improving forecasts of every outcome. For example, sprint speed improved next-season baserunning predictions but provided no meaningful additional information for predicting wOBA. Similarly, strikeout and pitch-quality statistics helped predict FIP. These findings demonstrate why the same statistic should not automatically be included in every projection model.")
    b.para('**Second, carefully selecting statistics can produce accurate forecasts with fewer additional inputs, but it does not always outperform broader models.** For several original performance targets, models using a small set of selected statistics achieved accuracy comparable to Elastic Net models that considered substantially more candidates. However, broader models performed better for some outcomes, including ERA and WHIP in the fantasy extension. The value of feature selection therefore lies in identifying useful information efficiently, rather than guaranteeing the most accurate model in every setting.')
    b.para('**Third, improvements in predicting underlying baseball performance do not automatically translate into better fantasy baseball forecasts.** Applying the selection framework directly to home runs, stolen bases, ERA, and WHIP improved historical prediction accuracy across all four categories, but the practical size of those improvements varied. ERA and WHIP forecasting errors decreased by approximately 4.6% and 5.4%, respectively. Home-run prediction error decreased from 7.89 to 7.74 home runs, while stolen-base error improved by only 0.035 steals. These differences highlight why statistical improvements must also be evaluated in meaningful baseball units.')
    b.para('**Fourth, better forecasting accuracy does not necessarily lead to better player selections.** In a simplified historical fantasy selection exercise, the improved pitching forecasts consistently selected more productive groups of pitchers, while the improved hitting forecasts did not produce comparable benefits. Furthermore, the retrospective 2026 analysis did not establish statistically conclusive improvements, limiting what can be claimed about performance beyond the primary historical evaluation period.')
    b.para('**Overall, the central contribution is a systematic way to determine which statistics provide useful additional information for a particular prediction, rather than treating every commonly used baseball metric as universally predictive.** The framework is valuable not only for identifying statistics that improve forecasts, but also for recognizing redundant information, documenting unsuccessful approaches, and showing where conventional models remain stronger. Future research should examine whether these findings hold across additional seasons, more complete fantasy scoring systems, and other forecasting methods before drawing conclusions about real-world fantasy drafting or professional baseball decisions.')

    # ============================================================================ Appendices
    run_block("appA", ns)
    run_block("appB", ns)
    run_block("methods_a3", ns)
    b.para("**B.3 The six targets in brief: construct, role, and what the paper found.**", keep_next=True, space_after=4)
    b.bullets([
        f"**wOBA.** Weights each way of reaching base by its run value. Two-year xwOBA and exit velocity were admitted in every window, and the admitted set beat "
        f"the two-year baseline ({D.T2('hitting_woba', LIFT, sec='B.3')}), mostly beyond what a third season of wOBA adds ({D.HIST('hitting_woba', 'ADM vs B0+3yr', sec='B.3')}). "
        f"As an input to the two-step forecast, the wOBA forecast improved direct HR forecasts ({cp('hr', 'B vs A', 'B.3')}) about as much as the metrics admitted directly for HR "
        f"(Section {S_['primary']}).",
        f"**FIP.** The label uses Baseball Savant's FIP where available and otherwise FIP computed from MLB Stats API counts, with a same-season constant estimated "
        f"from unweighted pitcher means (noisier than the published constant). The admitted strikeout and pitch-quality metrics gave the largest lift "
        f"({D.T2('pitching_fip', LIFT, sec='B.3')}). As an input to the two-step forecast, the FIP forecast improved ERA ({cp('era', 'B vs A', 'B.3')}) and WHIP ({cp('whip', 'B vs A', 'B.3')}) "
        f"forecasts beyond category history (Section {S_['primary']}).",
        "**Baserunning rate.** Baseball-Reference baserunning runs (stolen-base and caught-stealing runs plus advancement, outs on the bases and pickoffs, not "
        f"double plays {c('bref_war_pos')}) per 100 times on base. Sprint speed and attempt rate were admitted ({D.T2('baserunning_rv', LIFT, sec='B.3')}). As an input to the "
        f"two-step forecast, it improved stolen-base forecasts by a detectable but tiny amount ({cp('sb', 'B vs A', 'B.3', nd=2)}); sprint speed admitted directly for SB "
        f"did no better (Section {S_['primary']}).",
        f"**Fielding rate.** Baseball-Reference fielding and catcher runs, which rest on Defensive Runs Saved {c('bref_war_pos')}. The only admitted input was a third "
        f"season of fielding history ({D.HIST('defense_rv', 'B0+3yr vs B0', sec='B.3')} for that history alone). In the earlier exploratory linkage the fielding "
        "forecast added nothing to fantasy value (Appendix D), as a boundary case should.",
        f"**Hitter bWAR/600 PA.** Combines batting, running, fielding, position and replacement level. Selection did not beat the baseline "
        f"({D.T2('overall_war', LIFT, sec='B.3')}); a third season of WAR history alone helped more ({D.HIST('overall_war', 'B0+3yr vs B0', sec='B.3')}). In the "
        "exploratory linkage its forecast mainly carried playing-time information (Appendix D).",
        f"**Pitcher bWAR/200 IP.** Runs-allowed based, with defense and park adjustments {c('bref_war_pitch')}, and no workload floor, so its pitchers overlap with but "
        f"differ from FIP's. Selection helped ({D.T2('pitcher_war', LIFT, sec='B.3')}) through two-year K-BB%; its forecast added little to fantasy value (Appendix D).",
    ], size=20)
    b.unnumbered("Appendix C. Reproducibility and data rights")
    run_block("data_c", ns)
    if blind:
        repo_sentence = ("Code, the registered protocol and its amendments, aggregate results, figure data, checksums and the web application are in public "
                         f"repositories whose links have been provided to the organizers separately and are withheld here for blind review {c('repo')}. Commit identifiers are withheld here for review.")
    else:
        repo_sentence = (f"Code, the registered protocol (commit 91233dd) and its amendments, aggregate results, figure data, checksums and the web application are public "
                         f"{c('repo')}; the canonical study is commit 17da742. An earlier version is available as a preprint {c('preprint')}.")
    b.para(
        repo_sentence + " Question 1: the canonical study and the November 2026 reanalysis were re-run on 2026-11-13 (71 automated tests passed; 55 of 55 reproduction "
        "checks matched; all 873 baseline files byte-identical to their recorded SHA-256 values). Question 2: the protocol was committed before any direct-target model "
        "was fit; the pipeline (`two_question/experiments/tq01`–`tq10`) rebuilds cohorts, admission, models, inference, the selection exercise, player cases, audits, "
        "figures and the application data from the same inputs, whose SHA-256 hashes are recorded. Programmatic audits verified that outcomes match raw season totals "
        "(zeros for non-returners), that history features recompute from seasons up to t, that no outcome-year column entered any model, that every window uses only "
        "earlier seasons, and that the two-step forecast uses earlier seasons only; a fresh-process rerun of one full window matched the stored predictions exactly. Raw MLB Advanced "
        "Media and Baseball-Reference tables and player-season panels are not redistributed because their terms restrict redistribution; the repositories contain "
        f"scripts that rebuild them, with checksums that verify a rebuild {c('fa:S50')}. Innings are always computed from recorded outs; the original panels' innings "
        "column uses baseball's .1/.2 notation, which the direct-target code never parses as a decimal.", size=20)
    run_block("appD", ns)
    b.para(
        "**How the linkage relates to the registered direct study.** The linkage's category baseline was richer: for pitchers it already contained strikeouts per "
        f"inning, walks and wins, so the FIP forecast added only about 1% for ERA ({D.Fp(Pi, 'ERA', TF, 'fip', sec='D')}) and WHIP ({D.Fp(Pi, 'WHIP', TF, 'fip', sec='D')}), "
        "and the wOBA → HR and baserunning → SB links did not survive adjustment. The registered direct study deliberately keeps its baseline to the category's own "
        "history, so its gains include what strikeout rate and contact quality contribute themselves. The two analyses are consistent once the baselines are compared: "
        "skill information helps forecast ERA and WHIP, and the size of the gain depends on how much skill information the reference model already holds. The "
        "linkage's other findings (raw sprint speed carried more steals information than the baserunning forecast; WAR forecasts mostly carry playing time; no fantasy "
        "signal from fielding) remain exploratory.", size=20)
    b.figure("fig6_fantasy_linkage.png",
             "Earlier exploratory linkage: change in out-of-time error for each fantasy category when one Question 1 forecast is added to that analysis's past-performance "
             "baseline (outcome seasons 2021–2025 pooled; identical players). Marker: verdict after multiplicity adjustment. Bold outline: the eight linkages pre-specified "
             f"as primary in that analysis. Superseded for HR, SB, ERA and WHIP by the registered direct study (Section {S_['q2res']}). Source: "
             "fantasy/results_by_target_category.csv. Evidence: exploratory.")
    run_block("appE", ns)
    b.unnumbered("Appendix F. Question 2 protocol details, sensitivity analyses and full comparisons")
    b.para(
        "**A worked example: Projection, Diagnostic and Exclude for fantasy categories.** In the 2025 window (training outcomes through 2024):", size=20)
    b.bullets([
        f"exit velocity lowered HR error by {evv('hr', 2025, 'ev', 'delta_pct_of_baseline', '.2f', 'F')}% in {evv('hr', 2025, 'ev', 'folds_improved', '.0%', 'F')} of inner "
        "windows and was admitted (**Projection**);",
        f"Barrel% helped on its own ({evv('hr', 2025, 'barrel_pct', 'delta_pct_of_baseline', '.2f', 'F')}%) but was redundant once exit velocity, from the same family, "
        "was kept; because it carries a process flag it is **Diagnostic**, not Exclude;",
        f"sprint speed lowered SB error by {evv('sb', 2025, 'sprint_speed', 'delta_pct_of_baseline', '.2f', 'F')}% and was admitted, while stolen-base attempt rate added "
        f"nothing beyond the stolen-base history already in the baseline ({evv('sb', 2025, 'attempt_rate', 'delta_pct_of_baseline', '+.2f', 'F')}%; **Diagnostic**);",
        f"two-year baserunning run value added nothing to SB ({evv('sb', 2025, 'br_rv_rate_w2', 'delta_pct_of_baseline', '+.2f', 'F')}%) and has no process flag, so it "
        "is **Exclude** for this target, which says nothing about its value for baserunning.",
    ], size=20)
    el = Q.elig.groupby(["target", "status"]).size().unstack(fill_value=0)
    lab = {"evaluated": "Evaluated", "excluded_baseline_member": "Baseline member", "excluded_target_alias": "Target history alias",
           "excluded_context_role": "Context role (not evaluated)", "excluded_family_screen": "Family screen", "excluded_infeasible": "Not evaluable (empty column)",
           "excluded_catalog_scope": "Outside the target's candidate catalog"}
    t19 = pd.DataFrame([[lab[s]] + [Q.logv(str(int(el.loc[t].get(s, 0))), Q.F_ELIG, f"Table {T['eligibility']}", f"elig:{t}:{s}") for t in Q.TARGETS] for s in lab],
                       columns=["Status", "HR", "SB", "ERA", "WHIP"])
    b.table(t19, "Candidate eligibility for the direct targets (programmatic rules, protocol §6). Every metric in the original study's catalogs for the relevant "
            "player type appears once per target; metrics from catalogs outside a target's candidate pool are listed as out of scope.",
            widths=[2.5, 0.9, 0.9, 0.9, 0.9], font=16)
    rows = []
    for _, r in Q.cmp[Q.cmp.family.isin(["primary", "secondary"]) & Q.cmp.variant.eq("main")].iterrows():
        rows.append([Q.TL[r.target], r.comparison, r.family, cp(r.target, r.comparison, f"Table {T['secondary']}", nd=2),
                     Q.logv(m(f"{r.delta_mae:+.3f}"), Q.F_CMP, f"Table {T['secondary']}", f"Q2:{r.target}:{r.comparison}:delta_mae"),
                     Q.logv(f"{r.p_two_sided:.3f}", Q.F_CMP, f"Table {T['secondary']}", f"Q2:{r.target}:{r.comparison}:p"), pholm_txt(r),
                     {"adds information (player level)": "adds information", "worse (player level)": "worse", "no detectable difference": "no difference"}[r.verdict],
                     f"{int(r.seasons_improved)}/5"])
    b.table(pd.DataFrame(rows, columns=["Target", "Comparison", "Family", "ΔRMSE %", "ΔMAE (units)", "Raw p", "Adjusted p", "Verdict", "Seasons improved"]),
            "All primary and secondary direct-target comparisons (outcome seasons 2021–2025). Primary: Holm over 12; secondary: Benjamini–Hochberg within target. "
            "The smallest attainable bootstrap p is about 0.001.", widths=[0.45, 1.15, 0.65, 1.15, 0.65, 0.5, 0.6, 1.2, 0.55], font=15, keep_together=False)
    mcmax = {k: icv(f"{v[1]:.3f}", "F", f"MC:{k}:max", f"P-MC; {k} max Holm p over seeds 1-20") for k, v in mc.items()}
    mcflip = {k: icv(str(v[2]), "F", f"MC:{k}:flips", f"P-MC; {k} seeds with the opposite verdict") for k, v in mc.items()}
    lo20k, hi20k = min(v[3] for v in mc.values()), max(v[3] for v in mc.values())
    mc20kF = icv(m(f"{lo20k:.3f}–{hi20k:.3f}"), "F", "MC:20000:range", "P-MC; range of the three 20,000-draw Holm p")
    b.para("**Sensitivity analyses (pre-declared unless marked post hoc).**", keep_next=True, space_after=4, size=20)
    b.bullets([
        f"A fixed ridge penalty left the primary conclusions unchanged (ERA C vs A {cp('era', 'C|alpha1 vs A|alpha1', 'F')}), as did training from 2015 (HR "
        f"{cp('hr', 'C|train2015 vs A|train2015', 'F')}), dropping 2020 outcomes (SB {cp('sb', 'C|no2020 vs A|no2020', 'F', nd=2)}) and the older, not selection-honest "
        f"two-step construction (ERA {cp('era', 'B_old vs A', 'F')}).",
        f"Weighting ratio errors by realized innings, which is how errors move team ERA and WHIP, made the gains larger: ERA "
        f"{cp('era', 'C vs A', 'F', variant='realised-IP weights')} and WHIP {cp('whip', 'C vs A', 'F', variant='realised-IP weights')}; restricting to pitchers with at "
        f"least 50 innings gave ERA {cp('era', 'C vs A', 'F', variant='IP >= 50 cohort')}.",
        f"Post hoc: clipping negative count forecasts at zero left every conclusion unchanged (HR {Q.postpct('hr', 'C_clip0 vs A_clip0', 'F')}).",
        "Post hoc (independent check): Monte Carlo error of the bootstrap p-values. Re-running the primary bootstrap with seeds 1–20 (2,000 draws each), the largest "
        f"Holm-adjusted p was {mcmax['HR CvA']} for home runs, direct ({mcflip['HR CvA']} of 20 seeds above 0.05), {mcmax['HR BvA']} for home runs, two-step "
        f"({mcflip['HR BvA']} above), and {mcmax['SB CvA']} for steals, direct ({mcflip['SB CvA']} above); every other primary verdict was the same under all "
        f"seeds. With 20,000 draws the three Holm-adjusted p-values were {mc20kF}. The bootstrap p has a floor of about 0.001 at 2,000 draws.",
        "The 2021 ERA and WHIP error weights use 2020 innings scaled by 162/60, like other 2020 counting totals. Without that scaling (post hoc), direct versus "
        f"baseline was ERA {icv(unscaled('ERA'), 'F', 'K2b:ERA', 'K2b; ERA C vs A unscaled 2020 IP weights')} and WHIP "
        f"{icv(unscaled('WHIP'), 'F', 'K2b:WHIP', 'K2b; WHIP C vs A unscaled 2020 IP weights')}, against {cp('era', 'C vs A', 'F', nd=2)} and "
        f"{cp('whip', 'C vs A', 'F', nd=2)} as reported.",
    ], size=20)
    b.para(
        "**Registered follow-up (after the main results).** After the main analysis, a short extension was registered before any new model was fit, on the same retrospective seasons "
        "(repository folder `two_question/extension`). Forecasting playing time and the per-plate-appearance rate separately did not help: against the direct forecast, "
        f"error changed by {ext('hr', 'E1b vs C', 'F')} for home runs and {ext('sb', 'E1b vs C', 'F')} for steals. An equal-weight average of the direct "
        f"forecast and the tuned elastic net beat the direct forecast for ERA ({ext('era', 'COMB2 vs C', 'F')}, better in "
        f"{ext('era', 'COMB2 vs C', 'F', field='seasons')} of 5 seasons) and WHIP ({ext('whip', 'COMB2 vs C', 'F')}), but it was less accurate than "
        f"the elastic net alone for ERA ({ext('era', 'COMB2 vs KS_enet', 'F')}) and no better for WHIP ({ext('whip', 'COMB2 vs KS_enet', 'F')}). "
        "The follow-up changes none of the conclusions above: the ERA and WHIP gains belong to the well-regularized broad model, not to combining it with the "
        "admitted set.", size=20)
    b.figure("fig_q_direct_forest.png",
             "All 12 Question 2 primary comparisons. Blue: outcome seasons 2021–2025 pooled (filled when Holm-adjusted p < 0.05 across the 12). Orange: the retrospective "
             "2026 season (exploratory; no p-values). ΔRMSE as % of the second-named model's RMSE; 95% paired player-cluster bootstrap intervals (2,000 draws); left of "
             "zero favors the first-named model. Source: results/nested_target_model_comparisons.csv and results/retrospective_2026.csv. Evidence: new retrospective "
             "direct-target evaluation; 2026 exploratory.")
    b.figure("fig_q_per_season.png",
             "Season-by-season change in error against the past-performance baseline: the direct forecast (blue) and the two-step forecast (violet), outcome seasons 2021–2025, with the "
             "retrospective 2026 season hollow. For steals, nothing was admitted in the 2021 and 2022 windows, so the direct model equals the baseline in those seasons. "
             "Per-season values are point estimates; five seasons give very coarse season-level inference. Source: results/uncertainty.csv.")
    b.figure("fig_q_decision.png",
             "Illustrative selection exercise: realized category value of each policy's picks minus the past-performance baseline's picks, per season. A: hitters ranked by "
             "HR + SB value (top 150). B: pitchers ranked by volume-weighted ERA + WHIP value (top 100; Equation 7). No ADP, positions or replacement level; descriptive. "
             "Source: results/decision_value.csv. Evidence: illustrative.")
    b.para(
        "**Amendments.** Two analyses were added after the primary results were seen and are labelled post hoc wherever they appear: (1) the process-only HR model, "
        "which separates admitted metrics that re-express home runs from process metrics; (2) clipping negative count forecasts at zero. Neither changes a primary "
        "result. The registered protocol, the hypotheses table and the amendments log are in `two_question/protocol/`.", size=20)
    b.unnumbered("Appendix G. Supplementary detail for Question 1", page_break=True)
    b.para("This appendix holds Question 1 analyses that support the main text but are not needed to follow its argument. "
           f"Figure {Fg['fig4_year_by_year']} shows the season-by-season comparisons discussed in Section {S_['broadq1']}.", size=20)
    run_block("res5_fig", ns)
    run_block("res1", ns)
    run_block("methods_kbb", ns)
    run_block("res5_text", ns)
    b.para("**G.4 Stuff+ and individual FIP forecasts.**", keep_next=True, space_after=4)
    run_block("stories_main", ns)
    b.para("**G.5 More named cases for the original targets.**", keep_next=True, space_after=4)
    run_block("stories_extra", ns)
    b.unnumbered("Appendix H. All declared Question 2 player cases", page_break=True)
    b.para(
        "For each category, the registered rule picked five player-seasons from the 2021–2025 test rows: the largest improvement and the largest harm in absolute error "
        "when the direct forecast replaced the baseline (extremes, chosen for illustration), two random draws among forecasts that moved, and the forecast at the median "
        f"shift (Table {T['q2 cases']}; Figure {Fg['fig_q_cases']}). Each player appears once.", size=20)
    rows = []
    for t in Q.TARGETS:
        g = Q.cases[Q.cases.target == t].reset_index(drop=True)
        for i, r in g.iterrows():
            f = Q.UFMT[t]
            tl = f"Table {T['q2 cases']}"
            rows.append([Q.TL[t], f"{r.player}", f"{int(r.feature_season)}→{int(r.outcome_season)}",
                         {"extreme (largest error reduction; chosen for illustration)": "Most helped", "extreme (largest error increase; chosen for illustration)": "Most hurt",
                          "random draw (seed 42) among rows whose forecast moved > 0.01": "Random", MEDIAN_RULE: "Median shift"}[r.selection],
                         casev(t, i, "lead_metric_pool_percentile", ".0f", tl),
                         casev(t, i, "baseline_forecast", f, tl) + " → " + casev(t, i, "direct_forecast", f, tl),
                         casev(t, i, "realised", f if t in ("era", "whip") else ".0f", tl), casev(t, i, "signed_change_abs_error", "+" + f, tl)])
    b.table(pd.DataFrame(rows, columns=["Target", "Player", "Seasons", "Rule", "Lead metric percentile", "Forecast: baseline → direct", "Realized", "Error change"]),
            "Direct-target player cases (declared rule, protocol §12). Lead metric fixed by mechanism before selection: exit velocity (HR), sprint speed (SB), strikeout "
            "rate (ERA, WHIP); percentile within the season-t pool. Error change = |realized − direct| − |realized − baseline| in the target's units; negative = helped. "
            "A linear model can forecast below zero for counts.", widths=[0.5, 1.35, 0.7, 0.85, 0.75, 1.15, 0.6, 0.65], font=15, keep_together=False)
    b.para(
        f"The extremes show both what the metrics see and what they miss. Aaron Judge's 2023 exit velocity ranked at the top of the pool, and the admitted metrics "
        f"raised his 2024 home-run forecast from {casev('hr', 0, 'baseline_forecast', '.1f', 'H')} to {casev('hr', 0, 'direct_forecast', '.1f', 'H')}. He hit "
        f"{casev('hr', 0, 'realised', '.0f', 'H')}, so the forecast moved the right way and was still far too low. Edwin Díaz's 2024 strikeout rate, also at the top of "
        f"the pool, came with a cut in his 2025 ERA forecast from {casev('era', 0, 'baseline_forecast', '.2f', 'H')} to {casev('era', 0, 'direct_forecast', '.2f', 'H')}; "
        f"his realized ERA was {casev('era', 0, 'realised', '.2f', 'H')}. The harms are just as instructive. Esteury Ruiz's top-tier sprint speed kept his 2024 steals "
        f"forecast high ({casev('sb', 0, 'direct_forecast', '.1f', 'H')}, slightly below the baseline's); he stole {casev('sb', 0, 'realised', '.0f', 'H')} in the majors "
        "that season, and no input here can see a change in role or playing time. For WHIP, Aroldis Chapman's elite strikeout rate came with a 2024 forecast of "
        f"{casev('whip', 1, 'direct_forecast', '.2f', 'H')}, but his realized WHIP was {casev('whip', 1, 'realised', '.2f', 'H')}, about the same as the baseline "
        f"forecast of {casev('whip', 1, 'baseline_forecast', '.2f', 'H')}. These four are extremes chosen for illustration; the median and random cases are the typical "
        f"ones (Section {S_['players']}).", size=20)
    b.figure("fig_q_cases.png",
             "All 20 declared direct-target player cases: baseline forecast (open circle), direct-admission forecast (blue) and realized outcome (orange diamond), in each "
             "category's units. The extremes are chosen for illustration and are not typical; the random draws and median shift show ordinary cases. Source: "
             "results/player_forecasts/direct_target_cases.csv.")
    b.unnumbered("Appendix I. Fantasy practice: formats and conventional wisdom")
    formats_appendix(b, D)
    b.para("**I.2 Conventional-wisdom audit.** The beliefs below are matched to the closest test in this paper; Section 7.3 summarizes the pattern.",
           keep_next=True, space_after=4)
    ta = f"Table {T['audit']}"
    audit = pd.DataFrame([
        [f"Barrel% and exit velocity flag power {c('fa:S17', 'lit:R05')}", f"Direct HR: exit velocity admitted in every window; Barrel% redundant once exit velocity is kept; process-only HR model {Q.postpct('hr', 'C_proc_strict vs A', ta)} (post hoc)", "Supported for exit velocity; Barrel% adds nothing beyond it"],
        [f"xwOBA above wOBA marks an unlucky hitter (buy low); below, regression (sell high) {c('mlb_xwoba', 'szym_xstats')}", f"xwOBA (two-year) → wOBA, outer 2021–25 {D.T3('H1', 'Nested 2021–25, %', sec=ta)}; two-year xwOBA also admitted for HR; \"sell high\" held up better than \"buy low\" (Appendix G.5)", "Supported for forecasting; asymmetric"],
        [f"FIP-type skill projects ERA better than ERA itself {c('fa:S19', 'lit:R19')}", f"Direct ERA: K% and K-BB% admitted in every window; FIP history never admitted beyond them; direct {cp('era', 'C vs A', ta)}, two-step {cp('era', 'B vs A', ta)}", "Supported for strikeout skill, less for FIP itself"],
        [f"The estimator signal carries over to WHIP {c('fa:S22')}", f"Direct WHIP {cp('whip', 'C vs A', ta)}; direct beat the two-step forecast through FIP {cp('whip', 'C vs B', ta)}", "Supported; WHIP needs its own inputs"],
        [f"K-BB% is the best quick indicator of pitching skill {c('fa:S21', 'fa:S16')}", "K% and K-BB% windows admitted for ERA and WHIP; BB% alone added nothing to WHIP; FIP study: K% carries the signal (Appendix G.2)", "Qualified: the strikeout part does the work"],
        [f"Stuff+ predicts future results {c('fg_stuff', 'lit:R25')}", f"In-house Stuff+ admitted for ERA in {Q.logv(str(int(Q.admitted_counts('era').get('stuff_plus', 0))), Q.F_SETS, ta, 'stuffplus:era:windows')} of 6 windows and for WHIP in {Q.logv(str(int(Q.admitted_counts('whip').get('stuff_plus', 0))), Q.F_SETS, ta, 'stuffplus:whip:windows')}; small for FIP (Section {S_['flagships']})", "Weak support; this is not FanGraphs' Stuff+"],
        [f"Fast runners are steals targets; attempts and opportunity matter most {c('fa:S27', 'fa:S28', 'lit:R14')}", f"Direct SB: sprint speed admitted only from the 2023 window; attempt rate added nothing beyond SB history; gain {cp('sb', 'C vs A', ta, nd=2)}", "Speed helps a little; history already holds the attempt signal"],
        [f"The 2023 rule changes turned speed into steals {c('lit:R15', 'lit:R16', 'lit:R13')}", f"Sprint speed entered once training reached 2023 outcomes; the largest steals gain was in 2023 (Figure {Fg['fig_q_per_season']})", "Consistent, but one rule era cannot separate cause"],
        [f"Two-stage skill forecasts are as good as direct category forecasts (implicit in projection practice) {c('fa:S39')}", f"Direct vs two-step: HR {cp('hr', 'C vs B', ta)}, ERA {cp('era', 'C vs B', ta)}, WHIP {cp('whip', 'C vs B', ta)}", "Ties except WHIP, where direct wins"],
        [f"WAR is not fantasy value; defense matters only through playing time {c('fa:S30', 'fa:S31')}", "Exploratory linkage: WAR forecasts mostly carried playing time; no fielding signal (Appendix D)", "Agrees"],
        [f"Playing time dominates fantasy value {c('fa:S32', 'lit:R28', 'lit:R30')}", f"Not tested: every policy uses the same playing-time inputs; hitter selections barely changed (Section {S_['decision']})", "Not tested"],
    ], columns=["Belief as published (sources)", "Closest test in this paper", "Reading"])
    b.table(audit, "Conventional-wisdom audit. Beliefs as stated in public fantasy analysis and documentation (full list with dates in the repository's practice "
            "audit), matched to the closest test here. Community comments are opinions used as hypotheses. ΔRMSE % with 95% player-cluster intervals, outcome seasons "
            "2021–2025.", widths=[1.85, 2.95, 1.7], font=16, keep_together=False)
    b.references(full_bibliography(blind))
    return b


def pholm_txt(r):
    s = "< 0.001" if r.p_adj < 0.001 else f"{r.p_adj:.3f}"
    return Q.logv(s, Q.F_CMP, f"Table {TN['secondary']}", f"Q2:{r.target}:{r.comparison}:p_adj")


def fix_template_logo_alt_text(path: Path) -> None:
    """The official SSAC template's footer logo has alt text that is a stray local screenshot path from the template's creator.
    Replace only that attribute with a plain description (appearance unchanged)."""
    import shutil
    import tempfile
    import zipfile
    tmp = Path(tempfile.mkstemp(suffix=".docx")[1])
    with zipfile.ZipFile(path) as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if re.match(r"word/(footer|header)\d*\.xml$", item.filename):
                data = re.sub(rb'descr="[^"]*[Ss]creen [Ss]hot[^"]*"', b'descr="42 Analytics logo"', data)
            zout.writestr(item, data)
    shutil.move(str(tmp), str(path))


def main():
    out_dir = HERE
    for blind in (True, False):
        b = build(blind)
        assert b.fig_n == len(FIG_ORDER), (b.fig_n, len(FIG_ORDER))
        assert b.tab_n == len(TAB_ORDER), (b.tab_n, len(TAB_ORDER), b.tables_seen)
        out = out_dir / ("FINAL_SUBMISSION_BLIND.docx" if blind else "FINAL_SUBMISSION_named.docx")
        b.save(out)
        fix_template_logo_alt_text(out)
        claims = pd.DataFrame(CLAIMS)
        claims.insert(0, "claim_id", range(1, len(claims) + 1))
        if blind:
            claims.to_csv(TQ / "audits" / "claims_to_evidence_paper.csv", index=False)
            pd.DataFrame({"table": range(1, len(b.tables_seen) + 1), "planned": TAB_ORDER, "caption_start": b.tables_seen}).to_csv(TQ / "audits" / "table_order_check.csv", index=False)
        print(out.name, "figures", b.fig_n, "tables", b.tab_n, "equations", b.eq_n, "references", len(b.ref_order), "claims", len(claims))


if __name__ == "__main__":
    main()
