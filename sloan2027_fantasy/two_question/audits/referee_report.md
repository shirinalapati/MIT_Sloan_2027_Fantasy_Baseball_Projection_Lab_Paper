# Referee-style review of the two-question manuscript (internal, 2026-11-25)

> **Historical note (2026-12-01):** instructions below to place the repository link in the submission form or to await organizer clarification are superseded. Current requirements are in the README section "Submission requirements (current)".

Reviewed: `paper/sloan_2027_two_question_blind.docx` (proof `paper/sloan_2027_two_question_proof.pdf`, 44 pages: main text 1–32, appendices 33–39, references 40–44), the registered protocol and amendments, the result files and the audits. This is a self-review written to the competition's four criteria; it is not an independent external review.

## Scores (1–5)
| Criterion | Score | Basis |
|---|---|---|
| Novelty | 3 | No methodological firstness is claimed. What is new and checkable: one admission rule applied to six performance targets *and*, under a registered protocol, directly to four scored fantasy categories, with a head-to-head test of direct forecasting against a selection-honest two-stage bridge (the literature audit found no public test of that contrast, in a bounded search). |
| Academic rigor / validity | 3.5 | Strengths: protocol committed before fitting (`91233dd`); nested selection inside each window; identical rows for every comparison; Marcel-style, non-strawman baseline; genuine zeros for counting categories; selection-honest bridge; Holm/BH families fixed in advance; programmatic leakage audits all pass; post hoc work labelled. Weaknesses: retrospective seasons only; five outer seasons; ERA/WHIP accuracy conditional on pitching again (~25% attrition, non-random); HR admits history-derivative metrics (process-only model still helps); selection loses to a tuned elastic net for ERA/WHIP; SB gain negligible in units; no external projection benchmark; playing time not modelled separately. |
| Reproducibility | 4 | Deterministic pipeline (`tq01`–`tq10`), fresh-process rerun matched exactly, SHA-256 of every input, claims ledger of 779 rows (135 Q2 values re-derived, 0 mismatches). Limits: raw MLBAM/Sports Reference panels cannot be redistributed, so replication requires rebuilding the panels from source; Word layout not checked (LibreOffice proof). |
| Application | 3 | The fantasy reading is concrete (exit velocity for HR, strikeout skill for ERA/WHIP, speed only marginally for SB; WHIP needs its own inputs) and the selection exercise shows a consistent pitcher-ranking gain. But the exercise is illustrative (no ADP, positions or replacement level) and the baseline ranking is deliberately simple. |

## Disposition: **READY WITH DECLARED LIMITATIONS**
The science, manuscript and audits are complete and internally consistent. The paper can be submitted once the author completes the items marked **must** below. Nothing has been submitted, emailed, pushed or deployed.

## Priority actions before the deadline (Tuesday 1 December 2026, 11:59 p.m. ET = 8:59 p.m. PT)
1. **Must — open the blind DOCX in Microsoft Word** and check equations (7, OMML), table widths, figure placement and page count; Word was not available here, and the proof was rendered with LibreOffice and a Cambria-metric font.
2. **Must — read the paper end to end** (main text 32 pages) and confirm the framing, title (unchanged accepted title) and claims are ones the author is willing to sign.
3. **Must — decide anonymity handling**: the manuscript is blind; the repository link (which names the account) goes only in the submission form. Optionally send `paper/organizer_questions_unsent.md`.
4. **Must — decide on data rights**: raw panels are not redistributed; confirm the rebuild-scripts-plus-checksums approach is acceptable, and whether named player cases may stay in the public repo/app.
5. **Should — publish the work branch** (`research/sloan27-two-question-fantasy`) to the public repository so the link in the submission form shows this work (requires the author's go-ahead).
6. **Optional — deploy the app** (requires authorization and a Vercel login); see the app deployment checklist in `app_test_log.md`.
7. **Optional — shorten** Sections 2 and 5 if a shorter main text is preferred; supplementary Question 1 detail is already in Appendix G.

## Issues found and fixed during this review
| Issue | Fix |
|---|---|
| Equation for pitcher value clipped at the right margin | Split into Equation 6 (team ratios) and Equation 7 (pitcher value) |
| Table column widths ignored by LibreOffice (equal columns) | Grid widths and fixed layout written into every table |
| Player-case figure axis labels frozen before autoscale (mislabelled HR axis) | Tick relabelling removed; matplotlib's own minus signs used |
| Text said the hybrid never beat direct admission; for SB it did, negligibly (−0.11% [−0.19, −0.03]) — flagged by the app build | Section 8.3, negative findings and reports corrected |
| Eligibility table lacked rows for metrics outside each category's candidate catalogs | Explicit out-of-scope status added (complete metric × target matrix); samples unchanged |
| Appendix F heading orphaned at a page foot | Unnumbered headings keep with next |
| Three stale/incorrect bibliography entries (titles of S25 and S32; unverified author name in S30) | Corrected from the 2026-11-25 source re-verification |
| Old Equation 5 omitted the WHIP component; old Table 8 at ~6.5 pt | Old bridge section condensed; main tables now ≥ 8 pt |

## Remaining limitations (declared in the paper)
Retrospective evidence only; four of ten categories; playing time not modelled; ratio cohort conditional on pitching; no external projections, ADP or positions; human-specified labels and screens; in-house Stuff+; data-rights constraints; xFIP/SIERA/max EV not evaluable.
