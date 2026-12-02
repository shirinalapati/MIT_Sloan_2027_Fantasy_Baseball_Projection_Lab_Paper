# Questions for the SSAC Research Papers team: DRAFT, NOT SENT

> **Historical note (2026-12-01):** instructions below to place the repository link in the submission form or to await organizer clarification are superseded. Current requirements are in the README section "Submission requirements (current)".

**Status:** draft only; nothing has been emailed. Only the author can decide whether to send it, and from which address.
**To (if sent):** researchpapers@sloansportsconference.com · **Re:** Paper ID 18, Baseball track
**Why it matters:** questions 2 and 3 are the two unresolved compliance items (P0) in `final_review/REMAINING_BLOCKERS.md`.

## The rules as published (quoted verbatim from https://www.sloansportsconference.com/research-paper-competition, read 2026-11-30)
- "All papers will be required to submit a link to the team's GitHub repository, or another open-source repository, with the data used to conduct the research. This should include any publicly available data or private data used in the research. For any private / proprietary data, please use your best judgement to anonymize any personal information before sharing publicly. The code running the models is not required to be submitted, but is encouraged …"
- "Authors are responsible for obtaining permission from third parties to reprint copyrighted information such as data, tables, or figures that may be protected by copyright."
- "Final reviews will occur without knowledge of the names of the authors."
- Timeline: "Full paper submission due (if selected): Dec. 1, 2026 11:59 p.m."

The page says nothing about full-paper length or format. The template says "There is no page limit (papers are typically less than 8 pages)."

---

Hello SSAC Research Papers team,

Thank you for inviting a full paper for Paper ID 18 ("One Metric, Different Jobs: Target-Specific Feature Admission for Major League Baseball Player Projection"). Before the December 1 deadline I have three short questions.

1. **Scope of the full paper.** The full paper keeps the accepted study (six next-season performance targets, 208 metric–target evaluations) and the accepted title. It adds a second, clearly separated question that applies the same framework directly to four fantasy categories (home runs, stolen bases, ERA, WHIP), labelled as new work with a short explanatory subtitle. The accepted abstract is reproduced verbatim in an appendix. Is it acceptable for the full paper to extend the accepted framework in this way?

2. **Anonymity and the repository link.** I have prepared an anonymous manuscript: no name, affiliation, links, commit identifiers or identifying metadata. The required repository link, however, necessarily identifies the account owner. Should the repository link go only in the submission form and not in the manuscript, and is that sufficient? If not, would an anonymized mirror of the repository for the review period be acceptable?

3. **Data in the repository.** Some of the underlying data come from MLB Advanced Media (MLB Stats API, Baseball Savant) and Sports Reference (Baseball-Reference). Their terms restrict redistribution, and Sports Reference also restricts automated collection without permission.
   - **What the repository contains:** all code, the protocol registered before model fitting and its amendments, SHA-256 checksums of every input file, scripts that rebuild every dataset from the original sources, aggregate results, and the data behind every figure.
   - **What it does not contain:** the raw tables or the player-season panels.
   - Does this satisfy the requirement for "the data used to conduct the research"? If not, what would you like included, given the providers' terms?

Thank you for your time.

[author name and signature added by the author if sent]
