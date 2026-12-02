# Author read-through guide (one page)

Written for: you, the author, doing the final read before submitting. Deadline: **Tuesday 1 December 2026, 8:59 p.m. Pacific** (11:59 p.m. Eastern).

**Files**
- Submit `FINAL_SUBMISSION_BLIND.docx` (official SSAC template).
- `FINAL_SUBMISSION_BLIND.pdf` is a LibreOffice proof, 50 pages: main text pp. 1–28, appendices pp. 29–45, references pp. 46–50 (rebuilt 2026-12-01).
- A named copy (`FINAL_SUBMISSION_named.docx`) is git-ignored and stays on your machine.

## 1. Read these first (about 15 minutes)
| Page | What to check |
|---|---|
| p. 1 | **Title** (accepted, unchanged) and the **new subtitle**. Delete the subtitle if you prefer the bare accepted title. Read the **abstract** (328 words); it is the main new text. |
| p. 3 | **Box 1** (tested / found / cannot conclude). Is every sentence one you are willing to sign? |
| p. 15 | **Section 5.1** (new, 1 December): how rotisserie, head-to-head category and head-to-head points leagues score players, why HR, SB, ERA and WHIP, and why four categories are not a complete projection or valuation system. Check that you are comfortable with the two newly cited help pages [72, 74]. |
| p. 16 | **Section 5.2** (revised 1 December): why these four categories (a focused test across power, speed, run prevention and baserunner prevention), what is out of scope, and registration timing worded exactly as the protocol documents it. |
| pp. 19–20 | **Table 8 and Figure 5**, the Question 2 headline results. |
| p. 23 | **Figure 6**: four real, ordinary player forecasts (two helped, two hurt). |
| p. 24 | **Box 3**: what this means for fantasy managers (historical evidence, not 2027 advice). |
| pp. 25–26 | **Sections 7.2 and 7.4**, the two new discussion sections. |
| p. 28 | **Conclusion** (new). In the proof it sits alone on p. 28. |

## 2. Where things are
- **Question 1** (six performance targets, 208 evaluations): Section 3 (design) and Section 4 (results), pp. 5–15.
- **Question 2** (HR, SB, ERA, WHIP; 201 evaluations): Section 5 (design, opening with how fantasy formats score players) and Section 6 (results), pp. 15–24.
- **Accepted abstract, verbatim**: Appendix A, with Table 12 showing what changed.
- **Registered follow-up** (added 2026-11-30, evening): one clause in Section 7.2 and one paragraph in Appendix F (p. 34). It is a null result, and it leaves the established findings unchanged.
- **Post hoc analyses**, all labelled as post hoc in the text:
  - the process-only HR model and the zero-clipping check (Section 6.2, Appendix F);
  - Monte Carlo stability of three p-values (Section 6.1, Appendix F);
  - the 2020 innings scaling (Appendix F).

## 3. Where the crucial limitations live
- **No prospective evidence; 2026 inconclusive.** Abstract, Box 1, Section 6.2 ("The 2026 season did not confirm"), Section 7.4, Section 8.
- **Selection does not beat a tuned broad model.** A tuned elastic net was better for ERA and WHIP: Section 6.2 and Section 7.2.
- **Steals.** The stolen-base gain is negligible (0.035 steals): Section 6.1 and Section 7.4.
- **ERA/WHIP cohort.** It only covers pitchers who threw at least 20 innings the next season (about 25% attrition): Section 5.3 and Section 7.4.
- **Selection exercise.** No ADP, positions or replacement level, and hitters were not better: Section 6.5.
- **Coverage.** Four of ten categories, no points formats, and not a complete projection or valuation system: Section 5.1. No external projections; human-specified labels; in-house Stuff+: Section 8.

## 4. Decisions only you can make
1. **Data rights** (P0). Sloan's rules ask for a repository "with the data used". The raw MLBAM and Sports Reference panels are not redistributable, so the repository has code, checksums, aggregates and rebuild scripts instead. Decide whether to send `organizer_questions_unsent.md` (a draft; nothing has been sent).
2. **Anonymity** (P0). The manuscript is blind, but the repository link names your GitHub account. Resolved 2026-12-01: per organizer guidance the manuscript contains no GitHub link, and the link is emailed to Nikhil Chaturvedi instead (the earlier "submission form" advice is superseded).
3. **Publishing** (P0 for the link to show this work). Done 2026-12-01: the final work is on GitHub `main`, and the app is live at https://app-fj9c.vercel.app. See `FINAL_RELEASE_CHECKLIST.md` at the repository root.
4. **Named player cases.** Should the 20 Question 2 cases and the Question 1 casebook stay in the public repository and app?

## 5. Microsoft Word checks (Word was not available here, so you must do these)
1. Open the DOCX in Word. If asked to update fields, choose **Yes**. Equation numbers 1–7 are fields.
2. Check that the 7 equations render. They are OMML: Equations 1–3 are on p. 8, Equation 4 on p. 10, Equation 5 on p. 17, and Equations 6–7 on p. 24.
3. Check that all 13 figures and 20 tables sit next to their captions, with no blank pages.
   - In the LibreOffice proof, **Table 3's note falls at the top of p. 12**. In Word it may sit with the table; either is acceptable.
   - Expect small pagination differences from the proof.
4. Check that fonts are Cambria. The proof used Caladea, which has the same metrics.
5. **Before saving, remove personal information**, because Word stamps your name into the file when you save:
   - **Windows:** File → Info → Check for Issues → Inspect Document → Document Properties and Personal Information → Remove All.
   - **Mac:** Review → Protect Document → tick "Remove personal information from this file on save".
6. If the form asks for a PDF, export it from Word after these checks, and check File → Properties → Author is empty.

## 6. What not to worry about
Every printed number is in `audits/claims_to_evidence_paper.csv`. An independent re-derivation found 0 mismatches on this build (`final_review/independent_check/`). The leakage audits pass, and the Python tests pass (16 of 16).
