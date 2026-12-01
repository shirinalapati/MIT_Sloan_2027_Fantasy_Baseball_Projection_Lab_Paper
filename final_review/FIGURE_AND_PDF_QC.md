# Figure and PDF quality control (2026-11-30)

Written for: the author and reviewers who need to know how the proof was checked and what still needs a Word check.

## How the proof was made and checked
- **Source.** `sloan2027_fantasy/two_question/paper/FINAL_SUBMISSION_BLIND.docx` is built by `build_two_question.py` on the official SSAC template (`SSAC_Paper_Template_official.docx`). The template is not redistributed.
- **Rendering.**
  - Tool: LibreOffice 26.8.2.2 (aarch64), run headless from a private profile.
  - Fonts: Caladea is installed in the profile. It is metric-compatible with the template's Cambria, and all fonts are embedded (`pdffonts`).
  - The proof was rendered from that exact DOCX: `FINAL_SUBMISSION_BLIND.pdf`, 48 pages.
- **Microsoft Word was not available.** The author must open the DOCX in Word before submitting (`paper/AUTHOR_READ_THROUGH_GUIDE.md` §5). Word's line breaking can move page breaks.
- **Visual inspection.**
  - Every page was rasterized and inspected, first in 3×2 and 4×2 contact sheets at 62 dpi, then at 80–110 dpi for the pages with new figures, tables or equations.
  - The final contact sheets are in `final_review/pdf_qc/proof_contact_sheet_0{1..6}.jpg`.
  - An automated blank-space scan flags any page whose longest empty band exceeds 28% of the text block. After the fixes below, the only flagged pages end the main text or an appendix before a deliberate page break: p. 27 (end of Section 9), p. 35 (end of Appendix F) and p. 40 (end of Appendix G).
- **Text checks.**
  - `pdftotext` scan for unrendered placeholders (`{…}`), replacement glyphs (�), "Error!" field text and `nan`: none, apart from the legitimate set braces in Equation 2.
  - Section numbering is continuous (1–9, 2.1–7.8).
  - Every cross-reference resolves to an existing section, figure or table, checked from the rendered text.
- **Package checks.**
  - All 34 DOCX parts parse as XML.
  - Every part has a content type, and the zip passes `testzip`.
  - python-docx reopens the file: 425 paragraphs, and 28 tables (20 numbered tables, Box 1 and 7 equation tables).
- **Anonymity and metadata.** See `final_review/anonymity_scan.csv`.
  - `docProps/core.xml`: author, lastModifiedBy, subject, keywords and description are empty; the title is "One Metric, Different Jobs".
  - `app.xml`: no company or manager.
  - No custom properties, comments, tracked changes, bookmarks or people.xml.
  - PDF Author is empty, and the PDF has no link annotations.
  - The only external relationship is the template's own YouTube tutorial link, which belongs to the template and does not identify the author.

## Page map (LibreOffice proof)
| Pages | Contents |
|---|---|
| 1–4 | Title, subtitle, abstract, Introduction, Box 1 (p. 3), Figure 1, Section 2 |
| 5–15 | Question 1: Section 3 (Table 1, Box 2, Equations 1–4, Figure 2, Table 2) and Section 4 (Table 3, Figure 3, Table 4, Figure 4) |
| 15–23 | Question 2: Section 5 (Tables 5–7, Equation 5) and Section 6 (Table 8, Figure 5, Table 9, Table 10, Figure 6, Equations 6–7, Table 11) |
| 24–26 | Section 7 Discussion, Section 8 Limitations and reproducibility, Section 9 Conclusion |
| 27–43 | Appendices A–I (Tables 12–20, Figures 7–13) |
| 44–48 | References [1]–[93] |

## Figures
All figures are 300-dpi PNGs inserted at 6.5 in wide. Every figure has alt text: "Figure n: <first sentence of the caption>".

| # | File | Placement | Scale at 6.5 in | Checks |
|---|---|---|---|---|
| 1 | `fig_q_two_questions` | p. 3 | 1.19× | Schematic; caption says "no data" |
| 2 | `fig1_decision_flow` | p. 9 | 1.24× | Worked example labelled as canonical seven-fold values |
| 3 | `fig2_classification_map` | p. 12 | 1.01× | Counts sum to 208; caption gives source and evidence tier |
| 4 | `fig3_model_comparisons` | p. 14 | 0.91× | Filled = nested 2021–25; open = 2026; axis directions explained |
| 5 | `fig_q_headline` (**new**) | p. 19 | 0.93× | One shared percent axis (no enlargement of stolen bases); 2026 hollow with no p-values; native-unit RMSEs in row labels; tick labels about 8 pt at print size |
| 6 | `fig_q_typical_cases` (**new**) | p. 22 | 1.02× | Axis ≥ 2 × baseline RMSE; error-change arithmetic asserted against the case file; two helped and two hurt |
| 7 | `fig6_fantasy_linkage` | p. 30 (App. D) | 0.87× | Labelled exploratory and superseded for HR/SB/ERA/WHIP |
| 8 | `fig_q_direct_forest` | p. 34 (App. F) | 0.99× | All 12 primary comparisons; Holm-filled markers |
| 9 | `fig_q_per_season` | p. 34 | 0.97× | Per-season point estimates; SB 2021–22 = baseline explained |
| 10 | `fig_q_decision` | p. 35 | 0.98× | "Illustrative; no ADP, positions or replacement level" in the figure and caption |
| 11 | `fig4_year_by_year` | p. 36 (App. G) | 1.00× | 2026 with 95% intervals; 2021–25 point estimates |
| 12 | `fig5_player_stories_stuff` | p. 39 | 1.15× | "Extremes, not typical"; FIP units, not runs |
| 13 | `fig_q_cases` | p. 42 (App. H) | 0.97× | All 20 declared cases; extremes labelled |

Colour is never the only carrier of meaning: markers differ in shape and fill, and legends and captions spell out each series.

## Tables
| Tables | Font (min) | Notes |
|---|---|---|
| Box 1 | 9.5 pt | Shaded two-column box, not numbered as a table |
| 1–11 (main text) | **9 pt** | Fixed column widths written into the grid, so the layout holds in Word and LibreOffice; header row repeats; rows do not split |
| 12–20 (appendices) | 7.5–8 pt | Dense reference tables (claim status, ablations, feature families, eligibility, all 44 comparisons, case lists, audit). Long tables may break across pages, with the header repeated. |

## Issues found during QC and fixed
| Issue | Fix |
|---|---|
| Unrendered placeholders printed as "(Section {S_['primary']})" and "Figure {Fg[…]}" in two builds | Missing f-string prefixes fixed; a scan was added to the QC routine and to the independent check |
| Subtitle wrapped one word onto its own line | Subtitle shortened |
| Figure 5 legend overlapped the plot; native-unit labels clipped at the right margin | Figure redesigned: legend above, units moved into the row labels |
| Figure 6 labels collided when markers were close | Values moved into a subtitle line for each panel |
| Hyphens rendered as minus signs in figure text ("history−only") | Minus conversion limited to numbers |
| Figure 5 caption split across pages, then a two-thirds-empty page | Captions kept together; figure height reduced; figure placed after the first results paragraph |
| Half-empty page before Section 4 (long Table 3 caption) | Estimand and draw-count detail moved from the caption into a table note |
| Appendix G started at the foot of a page | Page break before Appendix G |
| Table 18 "Seasons" column wrapped ("2024–202 / 5") | Column widened |
| Main-text tables at 8–8.5 pt | Raised to 9 pt |
| Template footer logo alt text was a stray local file path ("/Users/ben/Desktop/Screen Shot 2015-…") | Replaced with "42 Analytics logo" (appearance unchanged) |
| Figures had no alt text | Alt text added to all 13 figures |

## Still needs the author's Word check
1. **Pagination.** In this proof, Table 3's note sits at the top of p. 12, below the table on p. 11. Word may keep them together. Small page-break differences are expected.
2. **Equations.** Check that Equations 1–7 render. They are OMML and numbered with fields; update fields when Word asks.
3. **Fonts.** Check the Cambria rendering. The proof used metric-compatible Caladea.
4. **Personal information.** Remove it on save with the Document Inspector or the Mac privacy option, then confirm Author is empty in any PDF exported from Word.

## Re-check after the registered follow-up (2026-11-30, evening)
- **What changed.** One clause was added in Section 7.2, and one paragraph in Appendix F (p. 34, above Figure 8).
- **A first attempt spilled.** It put a full paragraph in Section 7.2, which pushed two lines of the Conclusion onto a new page (49 pages). It was replaced by a short in-paragraph pointer, which restored 48 pages with the main text on pp. 1–26.
- **Checks.**
  - No placeholders or error glyphs (text scan).
  - Blank-space scan: only the deliberate section-end pages (p. 27 Appendix A, p. 34, p. 40).
  - The Appendix F page was inspected by eye.

## Update 2026-12-01: proof rebuilt after the new Section 5.1
- **Proof:** `FINAL_SUBMISSION_BLIND.pdf`, 50 pages, rendered from the committed DOCX with LibreOffice 26.8.2 and Caladea in a private profile. Main text pp. 1–28, appendices pp. 29–45, references pp. 46–50.
- **Section 5.1 (p. 15)** was inspected by eye: the heading, lead sentence, three bullets, two paragraphs and citations [2, 3, 72, 73, 74] render cleanly.
- **Blank-space scan:** against the 49-page proof, every sparse page after p. 15 is the same page one page later (p. 9 is a full-page figure; the others are deliberate section or appendix ends). There are no new gaps. The Conclusion sits alone on p. 28, as it sat alone on p. 27 before.
- **Placeholder and error-glyph scan:** no placeholders, field errors or replacement glyphs. The only hits are the word "None" opening two sentences and the set braces in Equation 2.
- **Equations:** (1)–(3) are on p. 8, (4) on p. 10, (5) on p. 17 and (6)–(7) on p. 24.

- **After `582310b` (Section 5.2 justification):** still 50 pages with the same page breaks, and the same sparse pages as before. Section 5.2 is on p. 16 (bullets and Table 5 inspected by eye). No placeholders, and the DOCX metadata has no author identifiers.
