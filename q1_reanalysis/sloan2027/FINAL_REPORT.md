# FINAL REPORT — Sloan 2027 full paper (Paper ID 18, Baseball track)

> **Historical note (2026-12-01):** instructions below to place the repository link in the submission form or to await organizer clarification are superseded. Current requirements are in the README section "Submission requirements (current)".

Prepared 2026-11-12 on branch `research/sloan-2027`. Every number below comes from a committed artifact (see `results/experiment_ledger.csv` and `paper/claims_to_evidence.csv`). Percentages are ΔRMSE as a share of the reference model's RMSE; intervals are 95% paired player-cluster bootstrap intervals; negative favors the first-named model.

## 1. Bottom line
- **The original computation is exactly reproducible** (55/55 checks; 0 verdict or gate-metric differences across all 208 evaluations).
- **The admission rule survives nested validation as a baseline improver** for wOBA, FIP, baserunning, fielding, and pitcher WAR (not hitter WAR), with very stable selections. Selecting on the evaluation years had inflated accuracy by at most 0.53% of RMSE.
- **"Selective beats kitchen-sink" survives only in a narrower form.** It holds against an all-feature ridge model for wOBA and FIP historically, but a tuned elastic net ties it for component targets, broad models win for both WAR targets, and in the frozen 2026 holdout the broad models were better for FIP.
- **Target dependence replicates in every evidence source, including 2026** (sprint speed: baserunning yes, wOBA no).
- **Only two of six gates do any work** (materiality threshold + family-redundancy step). Placebos were never admitted (0/900).

## 2. Old vs new results
| Claim (accepted abstract) | Original | New evidence | Verdict |
|---|---|---|---|
| 402 fields / 208 evaluations / 163 metrics | as stated | reproduced exactly | unchanged |
| 2-yr xwOBA → wOBA | ΔRMSE −0.00093, 7/7 folds | pooled 2019–25 −2.44% [−3.60, −1.35], Holm p 0.003; 2021–25 −2.26% [−3.59, −0.85]; 2026 −2.59% [−5.43, +0.19] | supported (2026 directional) |
| Exit velocity → wOBA and hitter WAR | "improved" | wOBA 2021–25 −1.28% [−2.51, −0.03]; hitter WAR 2021–25 −0.57% [−1.19, +0.05], 2026 +0.72% [−0.49, +1.82] | wOBA supported; hitter WAR weakened |
| Stuff+ → FIP | −0.00730, 5/7 folds | fold mean reproduced; pooled −0.48% [−0.92, −0.03] (BH q 0.062; Holm p 0.018); 2021–25 −0.76%; 2026 −0.90% [−2.35, +0.54]; not selected in the 2021 nested window | weakened: small, consistent direction |
| Sprint speed r≈0.92; no wOBA value; BR −0.0599, 7/7 | as stated | BR 2021–25 −4.75% [−6.16, −3.30], 2026 −3.30% [−6.68, +0.09]; wOBA ≈ 0 everywhere (2026 −0.16% [−0.48, +0.16]) | supported |
| Selective beat kitchen-sink for wOBA, FIP | 0.03427 vs 0.03524; 0.90763 vs 0.94441 | nested vs ridge KS: +2.61% [+1.04, +4.07] (wOBA), +5.19% [+2.91, +7.57] (FIP); vs tuned elastic net: −0.36%, +0.20% (ties); 2026 KS−selected: −1.11% (wOBA), −3.78% [−7.26, −0.10] (FIP) | holds only narrowly; reversed for FIP in 2026 |
| Broader model better for hitter WAR | 2.07007 vs 2.05883 | nested KS −2.04% [−3.30, −0.79]; also pitcher WAR −0.68% [−0.97, −0.42] (originally "inconclusive") | supported; extends to pitcher WAR |

Nested selection lift over the history baseline (outer years 2021–2025): wOBA −2.60% [−4.39, −0.88]; FIP −7.50% [−9.38, −5.48]; baserunning −5.79% [−7.54, −4.05]; fielding −0.99% [−1.63, −0.33]; hitter WAR −0.29% [−0.86, +0.25]; pitcher WAR −1.70% [−2.35, −1.02]. 2026: wOBA −2.14%, FIP −2.14%, baserunning −2.89%, pitcher WAR −1.71% (only pitcher WAR excludes zero); fielding +0.17%, hitter WAR +0.72%.

## 3. Experiments: executed, skipped, blocked
Executed (32 ledger rows): Phase 0 audit; E1 nested admission + inner-2017 sensitivity; E2 frozen 2026 holdout (protocol `342fb53`, predictions `f8023bf`, sha256 `af61b2b8…`, labels validated 2,081/2,081 on 2025); E3 leakage audit (all checks pass) + 4 regression tests; E4 question A; E5 comparators and gate ablations; E6 thresholds and admission-ridge α; E7 multiplicity (23/27 Projection rows BH q<0.05; 6/6 flagships Holm ≤ 0.018); E8 eligibility, prospective cohort, strata (0/91 strata significantly harmful); E9 alternative targets; E10 placebo (0/900) and per-year regime view; E11/E12 player cohorts, cases, unit translation; E13 figures; E14 site audit; manuscript.

NOT RUN: **E4 question B** (re-running admission inside non-linear estimators; skipped for time — no estimator-general selection claim is made). **Local site preview** (not needed; public site untouched).

Discovered problems (documented, not "fixed" in canonical artifacts): selection on evaluation years (R1); non-identical rows behind published selective/kitchen RMSE (R2; FIP 1,699 vs 1,866); results-locking assertions (R6); reliability never gates and redundancy acts only via the family step (R7); point estimates vs CIs estimate different quantities (7/208 outside own CI); conditional-on-future-participation populations (24% of hitters and 34% of pitchers eligible in 2025 failed the 2026 rule); `tests/test_public_figures.py` rewrites `research/` (R20); canonical `build_defense_panel` needs play files; `REPRODUCING.md` external-file count (fixed on this branch).

## 4. Claims to keep, qualify, or remove
- **Keep:** target dependence (sprint speed); xwOBA → wOBA; K% → FIP; nested selection lift for five targets; selection stability; small optimism; only two gates bind; placebo control; reproducibility.
- **Qualify:** "selective beats kitchen-sink" → "beats an all-feature ridge model for wOBA/FIP historically; ties a tuned elastic net; loses for WAR; did not hold in 2026 for FIP." Stuff+ → "small, consistent improvement" with pooled numbers. Describe "Diagnostic" with reason codes (78 non-predictive vs 32 predictive-but-family-redundant).
- **Remove:** any implication that a bootstrap interval excluding zero is multiplicity-adjusted significance; exit velocity → hitter WAR as a confirmed effect; any suggestion that thinner models generally win.

## 5. Remaining priorities before Dec 1 (in order)
1. ~~Word render check~~ Done without Word: both files were rendered with LibreOffice using Caladea (same character widths as Cambria) and inspected page by page (`paper/sloan_2027_manuscript_proof.pdf`, 17 pages). Equation numbers are stored in the file, so no field refresh is needed. Table 1 was set to stay on one page.
2. Send `paper/organizer_email_draft.md` (drafted; email cannot be sent from this machine): anonymity expectations, and whether code + rebuild scripts + checksums satisfy the open-data rule.
3. ~~Decide about player-level files~~ Done: untracked on the private branch; `public/sloan-2027` prepared without them (never push `research/sloan-2027`). Push `public/sloan-2027` only after the organizers answer.
4. Optional science if time allows: E4 question B; a season-block bootstrap as an additional uncertainty view.
5. Optional: fix the companion site's presentational issues (units, provenance, count mismatches) — only with approval, no deploy.

## 6. Compute and cost
Wall time ≈ 40 minutes of model fitting on an 11-core Apple M3 Pro (largest: gate variants ≈ 6 min, nested predictions ≈ 3 min each, placebo + robustness ≈ 6 min). About 20 web requests fetched the 2026 tables (18 s). Two background research agents (data rights + reference verification; companion-site audit). New packages in the worktree environment only: lightgbm 4.7.0, python-docx 1.2.0, narwhals, defusedxml.

## 7. Submission checklist
- [x] Manuscript in the official SSAC Word template: Cambria; title 18 pt bold; track "Baseball" 14 pt; "Paper ID: 18"; Letter; margins 1/1/1.1/1.2 in; body 11 pt with 11 pt after; footer logo; equations in numbered tables; schema-valid.
- [x] Blind copy has no author name, institution, links, or document metadata; named archival copy kept separately.
- [x] Accepted abstract preserved unchanged as history (prompt §A3); departures disclosed in Appendix A of the paper.
- [x] Every manuscript number traced to an artifact (`paper/claims_to_evidence.csv`, 146 entries).
- [x] Clean-environment rerun (tests, harness equivalence, manuscript rebuild) — see `audits/final_gate.md`.
- [x] Canonical artifacts, preprint, and public site unchanged (873/873 hashes verified).
- [x] Layout proof with Cambria-metric font (LibreOffice + Caladea; Word itself not installed).
- [ ] Organizer questions sent and answered (email drafted in `paper/organizer_email_draft.md`).
- [ ] Push `public/sloan-2027` after the organizers answer (branch prepared; never push `research/sloan-2027`).
- [x] Holm (1979) verified: 6(2), 65–70, JSTOR 4615733 (two sources); the DOI one aggregator lists does not resolve and was not used.
- [ ] Submit via the form (Google sign-in required) with ID 18 before **Tuesday, December 1, 2026, 8:59 p.m. Pacific** — see `paper/SUBMISSION_PACKET.md`.
- [x] Pages closed without saving (it held only the temporary imports).
