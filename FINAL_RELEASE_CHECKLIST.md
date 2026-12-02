# Final release checklist (author-approved steps only)

Written for: the author, releasing and submitting Paper ID 18. Deadline: **Tuesday 1 December 2026, 11:59 p.m. Eastern / 8:59 p.m. Pacific.**

Everything up to step 0 has been done locally. **Steps 2–6 are public actions.** Claude Code does none of them unless you explicitly say so for that step.

## 0. Where things stand (local, verified 2026-11-30)
- **Branch:** `final/sloan27-submission` holds the final manuscript, audits, documentation and the merged app redesign.
  - Its history contains **no** Co-Authored-By trailers.
  - `main` (`6299e9f`) is its ancestor, so publishing is a fast-forward.
- **Never push `backup-before-trailer-removal`.** It still contains the old trailers.
- **Checks passed on the final code:**
  - Python tests 16/16.
  - Claims ledger: 0 mismatches.
  - Independent check: 0 mismatches.
  - App: validate-data OK, typecheck clean, Vitest 183/183, build OK, Playwright 24/24 (after the beginner pass, 2026-11-30 night).
- **Data release** (commit `7264f20`):
  - It publishes `data/` (32.5 MB: forecasts, feature-admission statistics, derived inputs), `q1_reanalysis/` and `reproduce/`.
  - It is documented in `DATA.md`, `data/DATA_DICTIONARY.csv`, `REPRODUCING.md` §7 and `final_review/DATA_AVAILABILITY_AND_REPRODUCIBILITY_REPORT.md`.
  - **Checked in a fresh clone** (no `local/`, no Projection-Signal-Lab checkout):
    - Question 2 outcomes rebuilt from the MLB Stats API with an identical checksum;
    - `verify_q2.py` ALL MATCH;
    - manuscript text and all 809 printed numbers identical;
    - tests 10 passed, 6 skipped (16/16 with your panels).

## 1. Read the paper in Microsoft Word (required)
- [ ] Follow `sloan2027_fantasy/two_question/paper/AUTHOR_READ_THROUGH_GUIDE.md`: title and subtitle, abstract, Box 1, the results pages, equations, page breaks.
- [ ] Before the final save, remove personal information:
  - **Windows:** File → Info → Inspect Document → Document Properties and Personal Information.
  - **Mac:** Review → Protect Document → tick "Remove personal information from this file on save".
- [ ] For a wording change, either edit in Word (fine for prose) or ask Claude to change the builder, so the claims ledger stays in sync. **Change numbers only through the builder.**

## 2. Decide the compliance questions and add a licence (P0; see `final_review/REMAINING_BLOCKERS.md`)
- [ ] **Data rights (P0-1, P0-1c).** Choose one:
  - accept the current approach (every dataset the study created is published; third-party source data are rebuilt by script);
  - take a fallback from "P0-1 details";
  - or ask first.
- [ ] **Licence (P0-4).** Run the one-line command in "P0-4 command", locally, **before step 3**. Adding the file on github.com instead would make the push in step 3 fail.
- [x] **Anonymity (updated 2026-12-01 per organizer guidance).** The blind manuscript contains no GitHub link. *Superseded:* the earlier advice to put the repository link in the submission form. Organizer guidance (Nikhil Chaturvedi, MIT Sloan research paper competition): do not include the GitHub link in the full-paper submission, to preserve anonymity for the judges; if the repository differs from the one submitted with the abstract, email the new link to him; and give instructions for obtaining external datasets in the README.
- [ ] **Optional:** send `sloan2027_fantasy/two_question/paper/organizer_questions_unsent.md` from your own address to researchpapers@sloansportsconference.com. First add the sentence given in P0-1, because the draft predates the data release.

## 3. Publish the repository (public; needs your go-ahead)
```bash
cd ~/MIT_Sloan_2027_Fantasy_Baseball_Projection_Lab_Paper
git switch main
git merge --ff-only final/sloan27-submission
git push origin main          # push main only; never `git push --all`
```
- [ ] On github.com, check:
  - README renders, and the manuscript links open.
  - `final_review/` is present.
  - `DATA.md` renders, and `data/` and `q1_reanalysis/` are present.
  - `LICENSE` is present, if you added one.
  - Commits show no co-author.
- [ ] **Fresh-clone check from GitHub** (about 1 minute). Use a Python 3.13 environment with `pip install -r requirements.txt`.
  ```bash
  git clone https://github.com/shirinalapati/MIT_Sloan_2027_Fantasy_Baseball_Projection_Lab_Paper.git /tmp/sloan-check && cd /tmp/sloan-check
  python reproduce/q2_outcomes.py                                            # expect: MATCH
  python reproduce/verify_q2.py                                              # expect: ALL MATCH
  PSL_ROOT=$(pwd)/q1_reanalysis python -m pytest sloan2027_fantasy/tests -q  # expect: 10 passed, 6 skipped
  ```

## 4. Deploy the web app: done (2026-12-01)
Live at **https://app-fj9c.vercel.app** (Vercel project `app-fj9c`, deployed from `main`). `vercel.json` at the repository root, and `app/vercel.json` when the project's root directory is `app`, build the app with `npm install` and `npm run build`; the output is `app/dist`.
- [x] Create a **new** Vercel project for this repository, for example `fantasy-projection-lab`. **Do not** link the existing future-predictor project or touch future-predictor-green.vercel.app.
  - **Dashboard:** Add New → Project → import this repository → Deploy.
  - **CLI from the repository root:** `npx vercel login`, then `npx vercel link` (choose "create a new project"), then `npx vercel --prod`.
- [ ] In a private window, open each route and refresh:
  - `/#/`, `/#/explore`, `/#/fantasy-results?category=sb`, `/#/players`, `/#/how-it-works`, `/#/how-it-works/fantasy-baseball`;
  - an old link, `/#/targets?target=whip`, which should redirect to Fantasy Results.
- [ ] Optional: add the app URL to the README and the app footer, then push again.

## 5. Submit (only you can do this)
- [ ] Form for Paper ID 18: https://forms.gle/nVY938fRkfgMJ2tb9 (sign in as yourself).
- [ ] Upload the anonymous manuscript `sloan2027_fantasy/two_question/paper/SSAC2027_Paper18_Blind_Manuscript.docx` (plus its PDF only if the form asks). The submission is the manuscript, not a repository ZIP.
- [ ] Do **not** put the GitHub link in the manuscript or the form. **Email** the repository link (https://github.com/shirinalapati/MIT_Sloan_2027_Fantasy_Baseball_Projection_Lab_Paper) directly to Nikhil Chaturvedi, because it differs from the one submitted with the abstract. *Outstanding manual action.*
- [ ] Keep the confirmation e-mail or screenshot.

## 6. After submitting (optional)
```bash
git tag -a sloan2027-submission -m "Version submitted for SSAC 2027 Paper ID 18"
git push origin sloan2027-submission
```
- [ ] GitHub "Contributors" box still shows "claude": see `final_review/GITHUB_CONTRIBUTOR_FIX.md`. For this repository, file a GitHub Support request (draft text included).
