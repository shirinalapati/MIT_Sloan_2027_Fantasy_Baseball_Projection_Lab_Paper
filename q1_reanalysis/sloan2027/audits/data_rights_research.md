# Data rights and terms of use for the study's data sources

**Retrieved:** 2026-11-11 (all pages cited below were read on this date)
**Scope:** The terms that govern the data used in the MLB player projection study (2015–2025 seasons): Baseball Savant, the MLB Stats API, Baseball-Reference / Sports Reference, the Chadwick Bureau register, and pybaseball.

> **This is not legal advice.** It summarizes publicly posted terms to support the paper's reproducibility and data-rights section. It does not say how a court would read these terms, whether they can be enforced, or whether factual data is protected in any jurisdiction. Confirm any decision about redistribution with the competition organizers and, where needed, a qualified advisor or the data owners.

## How the quotes were collected

The pages were read with an automated page reader that returns verbatim excerpts of about 125 characters at most. Where a sentence was longer, consecutive excerpts of the same sentence were joined. `[...]` marks text that was left out. Before reproducing any quote in the manuscript, check it against the live page, because terms can change without notice.

---

## Competition requirement (context)

Source: https://www.sloansportsconference.com/research-paper-competition (retrieved 2026-11-11)

- Open-Source Requirement: "All papers will be required to submit a link to the team's GitHub repository, or another open-source repository, with the data used to conduct the research." / "This should include any publicly available data or private data used in the research." / "The code running the models is not required to be submitted, but is encouraged [...]"
- On private data, the page says only: "For any private / proprietary data, please use your best judgement to anonymize any personal information before sharing publicly."
- Rights and Permissions: "Authors are responsible for obtaining permission from third parties to reprint copyrighted information such as data, tables, or figures that may be protected by copyright."
- The page says nothing about what to do when a data license forbids redistribution. Its dates also conflict: the open-source section still says "SSAC 2025", while another section says "Submissions for SSAC27 are now closed." Confirm the current cycle's rules with the organizers.

---

## Summary

| # | Source | Governing text | (a) Raw data public in a GitHub repo? | (b) Derived/aggregated data (player-season tables, model outputs)? | (c) Attribution required? |
|---|---|---|---|---|---|
| 1 | Baseball Savant | MLB.com / MLB Advanced Media Terms of Use ("LAST UPDATED: MARCH 11, 2025") | **No.** The text requires MLB's written permission and allows only one personal, non-commercial copy. | **Unclear.** "Derivative works" need permission, but the text does not say whether aggregates or model outputs count as derivative works. | None stated |
| 2 | MLB Stats API | MLBAM copyright notice (gdx.mlb.com/components/copyright.txt), referenced in every response | **No.** Only "individual, non-commercial, non-bulk use" is permitted. Anything else needs MLBAM's prior written authorization. | **Unclear.** The notice does not address derived data. | None stated |
| 3 | Baseball-Reference (Sports Reference LLC, "SRL") | SR Terms of Use (Last Updated: May 19, 2023), "SR and Data Use" page, Bot Traffic page | **Unclear.** Sharing data is "welcomed" with credit, but the competing-database clause, third-party license limits, and the "no download" statement weigh against publishing the full WAR files. | **Unclear.** Generally welcomed with credit. However, the AI/machine-learning clause may cover training the projection models on this data at all. | **Yes.** Users "should explicitly credit SRL as the source of the data to the maximum extent possible". |
| 4 | Chadwick Bureau register | Open Data Commons Attribution License 1.0 (ODC-By), stated in the README. **There is no LICENSE file.** | **Yes**, under the ODC-By conditions | **Yes**, under the ODC-By conditions | **Yes.** An ODC-By notice is required. |
| 5 | pybaseball | MIT License, which covers the **software only** | Not applicable. The license covers the code, not the data it downloads. Sources 1–4 govern the data. | Not applicable | Keep the MIT copyright and permission notice if the code itself is redistributed |

---

## 1. Baseball Savant (baseballsavant.mlb.com)

**URLs checked:** https://baseballsavant.mlb.com/ (footer); https://baseballsavant.mlb.com/csv-docs; https://www.mlb.com/official-information/terms-of-use; https://www.mlb.com/official-information/legal-notices
**Retrieved:** 2026-11-11

### Which terms apply
- The Savant footer reads "© MLB Advanced Media, LP. All rights reserved." and its "Terms of Use" link points to https://www.mlb.com/official-information/terms-of-use. The home page and the "Statcast Search CSV Documentation" page contain no Savant-specific terms of use, licensing, attribution, or download-limit language.
- The MLB Terms of Use do not name Baseball Savant. Their scope is broad: "Use of the Official Website of Major League Baseball, which encompasses MLB.com," [...] "all products and services provided and/or distributed (whether via this Website or elsewhere) by MLB Advanced Media, L.P. (“MLB”) are subject to this Agreement."
- Definition (§1): "References to this Website, Applications, Mobile Games, Social Games and all materials contained in this Website and/or otherwise accessible via other MLB-controlled products or services or MLB-operated interactive media locations" [...] "will be referred to herein collectively as the "MLB Digital Properties" [...]"
- Date: "LAST UPDATED: MARCH 11, 2025"

### Scraping and automated access
§1, "INTRODUCTION; GENERAL; OWNERSHIP; PROHIBITIONS":
- "You must not use the MLB Digital Properties, including but not limited to Community Features (defined below), to:" [...] "(xi) use automated scripts to collect information from or otherwise interact with the MLB Digital Properties; and"
- "(ii) transmit, store or otherwise make available material which disrupts any of the MLB Digital Properties, imposes an unreasonable or disproportionately large load on any MLB Digital Property infrastructure [...]"
- The words "scrape", "robot", "spider", "crawl", "harvest", "mining", "feed", and "API" do not appear in the Terms. Clause (xi) is the operative text.

### Non-commercial use
- §1: "Except for downloading one copy of the MLB Digital Properties on any single device for your personal, non-commercial home use" [...]
- §4, "SPECIAL TERMS AND CONDITIONS APPLICABLE TO SALES OF PRODUCTS AND SERVICES; [...]": "The Services and all other products offered via the MLB Digital Properties are provided for your private, non-commercial use and you may not distribute, modify, translate, rebroadcast, transmit, stream, perform or create derivative works of them." (This section is mainly about products and services that are sold.)
- There is no carve-out for academic or research use.

### Redistribution
- §1: [...] "you must not reproduce, prepare derivative works based upon, distribute, perform or display the MLB Digital Properties without first obtaining the written permission of MLB"
- Ownership (§1): "Except for Submitted Content (defined below), the MLB Digital Properties are either owned by or licensed to MLB." / "The applicable owners and licensors retain all rights to the MLB Digital Properties, including, but not limited to, all copyright, trademark and other proprietary rights, however denominated."
- Third-party materials (§1): "Third party text, photo, graphic, audio and/or video material, including that provided by Associated Press ("AP"), (collectively, the "Third Party Materials") contained on or incorporated in the MLB Digital Properties shall not be published, broadcast, rewritten for broadcast or publication or redistributed directly or indirectly in any medium."
- **Statistics and data are not specifically addressed.** No sentence in the Terms uses the words "statistics", "stats", "scores", or "data" outside the privacy context. The restrictions apply to "all materials" generally. The Legal Notices page covers only trademarks and a copyright line.

### Classification
- **(a) Raw data in a public repo: No, not without MLB's written permission.** The Terms allow one personal, non-commercial copy and bar distribution without written permission.
- **(b) Derived/aggregated data: Unclear.** Preparing "derivative works" requires permission, but the text does not say whether player-season aggregates or model outputs are derivative works of the "MLB Digital Properties".
- **(c) Attribution: None stated.** Crediting "Baseball Savant, MLB Advanced Media, L.P." is good practice. It does not replace permission.
- **Separate flag:** On its plain text, downloading Savant data with scripts, including pybaseball's Statcast functions, falls within §1(xi) ("use automated scripts to collect information").

---

## 2. MLB Stats API (statsapi.mlb.com)

**URLs checked:** https://statsapi.mlb.com/api/v1/sports (sample response); http://gdx.mlb.com/components/copyright.txt
**Retrieved:** 2026-11-11

### Notice in every response
The `copyright` field of the sample response reads: "Copyright 2026 MLB Advanced Media, L.P." / "Use of any content on this page acknowledges agreement to the terms posted here http://gdx.mlb.com/components/copyright.txt"

### Full notice text (three sentences, no date on the page)
1. "The accounts, descriptions, data and presentation in the referring page (the "Materials") are proprietary content of MLB Advanced Media, L.P ("MLBAM")."
2. "Only individual, non-commercial, non-bulk use of the Materials is permitted and any other use of the Materials is prohibited without prior written authorization from MLBAM."
3. "Authorized users of the Materials are prohibited from using the Materials in any commercial manner other than as expressly authorized by MLBAM."

(Each sentence was rebuilt from an excerpt of its opening and an excerpt of its ending. The two excerpts agree at the join point.)

This pass did not look for separate developer terms for the Stats API. Because the API is an MLBAM service, the MLB.com Terms of Use in Section 1 may also apply: they cover "all products and services provided and/or distributed [...] by MLB Advanced Media, L.P."

### Classification
- **(a) Raw data in a public repo: No, not without MLBAM's prior written authorization.** Only "individual, non-commercial, non-bulk use" is permitted, and "any other use [...] is prohibited". A public repository is not individual use, and season-scale data would be bulk.
- **(b) Derived/aggregated data: Unclear.** The notice covers "the Materials" (accounts, descriptions, data and presentation). It does not address aggregates or model outputs.
- **(c) Attribution: None stated.**
- **Separate flag:** "Non-bulk" is not defined. Whether pulling several seasons for research is "non-bulk" use is open.

---

## 3. Baseball-Reference / Sports Reference

**URLs checked:**
- Terms of Use: https://www.sports-reference.com/termsofuse.html ("Effective Date: October 1, 2004"; "Last Updated: May 19, 2023")
- Data use policy: https://www.sports-reference.com/data_use.html (page title "SR and Data Use"; no policy date shown)
- Bot policy: https://www.sports-reference.com/bot-traffic.html ("October 26, 2022"; "Update: May 29, 2024")
- WAR pages: https://www.baseball-reference.com/about/war_explained.shtml; https://www.baseball-reference.com/about/war_explained_glossary.shtml; https://www.baseball-reference.com/data/
- WAR files: https://www.baseball-reference.com/data/war_daily_bat.txt; https://www.baseball-reference.com/data/war_daily_pitch.txt

**Retrieved:** 2026-11-11

### Ownership (Terms §2, Proprietary Rights)
- "Except as indicated, this Site and its Content are owned or licensed by SRL, and are protected by copyrights, trademarks, and/or other intellectual property owned or controlled by SRL and/or third-party licensors."
- "SRL owns or licenses the data, statistics, text, graphics, images, forms, artwork, sound recordings, audio, video, software, and other material for this Site (the "Content"), as well as the selection, coordination, arrangement, and organization and enhancement of the Content (also, the "Content") for this Site."

### License, sharing, and credit (Terms §5, Permitted Use)
- "Subject to the terms of this Agreement, you are granted a limited, personal, non-exclusive, non-sublicensable, non-assignable, non-transferable, and revocable license to access and use the Site and Content."
- "In addition to the terms below, please see our data use and licensing guidelines"
- "Moreover, we encourage the sharing and reuse of data and statistics our users find on our Site as a general matter, but our business obviously would be harmed if a bad apple were to abuse that privilege to create a competing statistical database or to copy a materially significant portion of our data."
- "Our guiding principles are that (1) sharing, using, modifying, repackaging, or publishing data found on individual SRL webpages is welcomed, whether for commercial or non-commercial purposes, but (2) any such sharing, use, modification, repackaging, or publication should explicitly credit SRL as the source of the data to the maximum extent possible and (3) any such sharing, use, modification, repackaging, or publication must not violate any express restrictions set forth in this Section 5, especially the restrictions set forth in subparts 5(i) and 5(j) below."

### Prohibited uses (Terms §5 list, introduced by "except as expressly permitted by this Agreement, in connection with the use of the Site, you may not:")
- Automated access, subpart 5(i): "without our express written permission, use any automated means to access or use the Site, including scripts, bots, scrapers, data miners, or similar software, in a manner that adversely impacts site performance or access;"
- Competing databases, subpart 5(j): "use any material or Content from the Site, including without limitation any statistics or data, (i) to create any database, archive, or other data store that competes with or constitutes a material substitute for the services or data stores offered on the Site or by the Site's Data Providers or (ii) to provide any service that competes with or constitutes a material substitute for the services or data stores offered on the Site or by the Site's Data Providers; or"
- **AI/ML training, the item after 5(j):** "copy or use any material or Content from the Site, including without limitation any statistics, data, text, graphics, or images, for purposes of training, fine-tuning, prompting, or instructing artificial intelligence models or technologies in any manner, including without limitation for purposes of (i) generating answers, text, scores, statistics, notes, graphics, images, or any other output; or (ii) supporting machine learning methods used to predict, classify, label, or score inputs into the models; or"
- Search engines (§6): "Search engines are expected to follow the guidelines set forth in the robots.txt file that we provide."

### "SR and Data Use" page
- "In addition to the discussion below, please see our Site Terms of Use specifically clause 5 for permitted uses of our data."
- "This means that you should not create websites or tools based on data you scrape from Sports Reference or any of our sites or use our data to train generative artificial intelligence models without our permission." (This summary says "generative" AI. The Terms clause quoted above is broader.)
- "There are a couple of additional mitigating factors. For some of our datasets, our licenses completely preclude any redistribution of the data. And, in some cases, we cannot even give you explicit permission to reuse en masse what you find on the site."
- "As an aside, copyright law is clear that facts cannot be copyrighted, so you are free to reuse facts found on this site in accordance with copyright laws."
- "We will not fulfill any requests for data for custom downloads, unless you are prepared to pay a minimum of $5,000 for any such request."
- "Please do not attempt to aggressively spider data from our web sites, as spidering violates the terms and conditions that govern your use of our web sites [...]"
- "If we notice excessive activity from a particular IP address we will be forced to take appropriate measures, which will include, but not be limited to, blocking that IP address."
- The page states no attribution requirement and does not mention WAR, the war_daily files, or the /data/ archive.

### Bot traffic and rate limits
- "Currently we will block users sending requests to:" / "FBref and Stathead sites more often than ten requests in a minute." / "our other sites more often than twenty requests in a minute." / "This is regardless of bot type and construction and pages accessed."
- "If you violate this rule your session will be in jail for up to a day."
- "Most of our data comes from third parties who sell the data to us." / "As part of our agreements with them we can not provide the data available as a download on our site."

### The downloadable WAR files
- The WAR Explained page has a section headed "Download Our WAR Numbers Daily" with links titled "Daily Updated Batting WAR data (in CSV)" (/data/war_daily_bat.txt), "Daily Updated Pitching WAR data (in CSV)" (/data/war_daily_pitch.txt), and "Column Headings".
- **No terms, license, attribution, or download-limit text specific to the WAR files** appears on the WAR Explained page, the "WAR Download Glossary and Column Headings" page, or the /data/ directory listing. The listing shows daily archives named `war_archive-YYYY-MM-DD.zip`; the newest visible one is `war_archive-2026-09-27.zip`. Footers link to "Conditions & Terms of Service" and "Use of Data", meaning the general terms above.
- Both .txt URLs returned more than 10 MB, which exceeds the reader's limit. The files appear to be live, but their contents, including any embedded notice, could not be inspected.
- Third-party credits in the Baseball-Reference footers may matter for WAR components:
  - "Some defensive statistics Copyright © Sports Info Solutions, 2010-2026."
  - "Much of the play-by-play, game results, and transaction information both shown and used to create certain data sets was obtained free of charge from and is copyrighted by RetroSheet."
  - "Data Provided By [Sportradar logo] the official stats partner of the NBA, NHL and MLB."
- Retrosheet's own required notice (https://www.retrosheet.org/notice.txt, retrieved 2026-11-11): "The information used here was obtained free of charge from and is copyrighted by Retrosheet." / "Interested parties may contact Retrosheet at "www.retrosheet.org"."

### Classification
- **(a) Raw data (the full WAR files) in a public repo: Unclear, with the text leaning against it.**
  - For: the Terms say publishing "data found on individual SRL webpages is welcomed".
  - Against: the WAR files are bulk downloads, not individual webpages. Subpart 5(j) bars using data to create a "data store that competes with or constitutes a material substitute" for SR's data stores. The data use page says "For some of our datasets, our licenses completely preclude any redistribution of the data" and that SR cannot always permit reuse "en masse". The bot page says "we can not provide the data available as a download on our site."
- **(b) Derived/aggregated data: Unclear.** Derived tables and model outputs fit the "welcomed" sharing and repackaging, with credit, as long as they do not substitute for SR's data stores. **However, the AI/ML clause is broad.** It bars using Site statistics or data "for purposes of training [...] artificial intelligence models or technologies in any manner", including "supporting machine learning methods used to predict, classify, label, or score inputs into the models". It may cover training the projection models on Baseball-Reference WAR at all, separately from any question of redistribution. The data use page's shorter summary mentions only "generative" AI.
- **(c) Attribution: Yes.** Users "should explicitly credit SRL as the source of the data to the maximum extent possible". If WAR-derived values are redistributed, consider also carrying the Sports Info Solutions and Retrosheet credits that Baseball-Reference shows.
- **Automated access:** limited to 20 requests per minute on Baseball-Reference, and to use that does not "adversely impact site performance or access" unless SR gives express written permission.

---

## 4. Chadwick Bureau register (github.com/chadwickbureau/register)

**URLs checked:** https://github.com/chadwickbureau/register; https://raw.githubusercontent.com/chadwickbureau/register/master/README.md; https://api.github.com/repos/chadwickbureau/register; https://api.github.com/repos/chadwickbureau/register/contents/; https://opendatacommons.org/licenses/by/1-0/
**Retrieved:** 2026-11-11

### License location
- **The repository has no LICENSE file.** The GitHub contents API shows only `README.md` and `data/` at the root, and the repository API reports `"license": null` (GitHub detects no license). The license is declared only in the README.
- README: "This dataset is made available under the Open Data Commons Attribution License:" / "http://opendatacommons.org/licenses/by/1.0/"
- README also says: "This public version of the Register is an extract of the full Chadwick register:" / "This public verison is updated only periodically." (the typo "verison" is in the original)

### Key ODC-By 1.0 terms
- §3.1: [...] "the Licensor grants to You a worldwide, royalty-free, non-exclusive" [...] license. "These rights explicitly include commercial use, and do not exclude any field of endeavour." The rights include "Creation of Derivative Databases;" (3.1(b)) and "Distribution, communication, display, lending, making available, or performance to the public" (3.1(e)).
- §4.2: "If You Publicly Convey this Database, any Derivative Database, or the Database as part of a Collective Database, then You must:" / "a. Do so only under the terms of this License;" / "b. Include a copy of this License or its Uniform Resource Identifier (URI) with the Database or Derivative Database," / "c. Keep intact any copyright or Database Right notices and notices that refer to this License;"
- §4.3, Produced Works such as tables or figures in a paper: "Creating and Using a Produced Work does not require the notice in Section 4.2." Public use of a Produced Work requires a notice "reasonably calculated to make any Person that uses, views, accesses, interacts with, or is otherwise exposed to the Produced Work aware that Content was obtained from the Database, Derivative Database, or the Database and that it is available under this License." The license's example notice is "Contains information from DATABASE NAME which is made available under the ODC Attribution License.", where the database name should be hyperlinked to the database.

### Classification
- **(a) Raw data in a public repo: Yes**, if the §4.2 conditions are met: convey it under ODC-By, include the license or its URI, and keep the notices intact.
- **(b) Derived data: Yes.** Derivative databases are expressly permitted, and §4.2 applies when they are publicly conveyed. Produced Works need the §4.3 notice.
- **(c) Attribution: Required.** Example, following the license's template: "Contains information from the Chadwick Register (https://github.com/chadwickbureau/register), which is made available under the ODC Attribution License."

---

## 5. pybaseball (github.com/jldbc/pybaseball)

**URLs checked:** https://github.com/jldbc/pybaseball; https://raw.githubusercontent.com/jldbc/pybaseball/master/LICENSE; https://api.github.com/repos/jldbc/pybaseball
**Retrieved:** 2026-11-11

- License file: "MIT License" / "Copyright (c) 2017 James LeDoux" / "The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software." The GitHub API reports license key `mit`, SPDX `MIT`.
- README: "This package scrapes Baseball Reference, Baseball Savant, and FanGraphs so you don't have to." / "The Lahman data comes from Sean Lahman's baseball database." / "All other data comes from FanGraphs, Baseball Reference, the Chadwick Bureau, Retrosheet, and Baseball Savant." / "Statcast data is subject to change (even for prior seasons):"
- The README says nothing about the underlying sites' terms or who owns the data.

### Classification
- **(a) and (b): Not applicable.** The MIT License covers "the Software" and grants no rights in data downloaded from third-party sites. That data stays governed by the terms in Sections 1–4. Any other source reached through pybaseball, such as FanGraphs, Lahman, or Retrosheet, would need its own review if it was used.
- **(c) Attribution:** If pybaseball code is copied or vendored into the repository, include the copyright and permission notice. Otherwise, citing the package and its version is good practice but not a license requirement.
- **Note:** Using pybaseball is automated access to the source sites. See MLB Terms §1(xi) and the Sports Reference rate limits above.

---

## What the posted texts appear to allow in the public repository

This section describes what the texts say on their face. It is not a conclusion about legality.

- **Appear permitted:** the authors' own code and documentation; Chadwick register data or derivatives, with the ODC-By notice; pybaseball code, if vendored, with its MIT notice; and a data manifest giving source URLs, query parameters, retrieval dates, row counts, and file hashes, plus scripts to re-download from the original sources. Running those scripts is still automated access under each site's terms.
- **Not permitted on the texts without permission:** raw Baseball Savant / Statcast extracts and MLB Stats API responses.
- **Unclear:** full or filtered Baseball-Reference WAR files; player-season tables derived from MLBAM or Sports Reference data; and model outputs such as predictions, coefficients, and feature importances.

---

## Unresolved questions

**For the competition organizers**
1. The rules ask for a repository "with the data used to conduct the research", but authors may not redistribute data in breach of its license. Where third-party terms restrict redistribution, will the organizers accept (i) download scripts plus a manifest with hashes, (ii) derived tables only, or (iii) private sharing of the data with judges?
2. Do the organizers have guidance, a precedent, or any data arrangement covering MLBAM data (Baseball Savant, Stats API) or Sports Reference data in past open-source submissions?
3. Does the "permission from third parties to reprint copyrighted information such as data, tables, or figures" rule also apply to statistical tables in the paper itself?

**For a qualified advisor or the data owners**
4. MLBAM: Is publishing player-season aggregates or model outputs computed from Statcast or Stats API data "distributing" the MLB Digital Properties or preparing "derivative works" of them? If MLB's written permission is needed, how should it be requested?
5. MLBAM: Was multi-season, script-based retrieval consistent with "non-bulk" use (copyright.txt) and with Terms §1(xi) ("use automated scripts to collect information")? Does the answer affect what can be published?
6. Sports Reference: Does the §5 AI/ML clause ("supporting machine learning methods used to predict, classify, label, or score inputs into the models") cover non-generative statistical or ML models such as ridge, elastic net, or LightGBM trained on WAR data? Would SR give written permission?
7. Sports Reference: May the war_daily files be redistributed, in full or filtered to 2015–2025, or would that create a "data store that [...] constitutes a material substitute"? Do any WAR components, for example defensive statistics marked "Copyright © Sports Info Solutions", come from licenses that "completely preclude any redistribution"?
8. Can factual statistics be protected in the relevant jurisdictions (for example, US copyright compared with EU database rights)? Are these website terms binding given how the data was actually accessed?
9. Chadwick Bureau: The ODC-By statement appears only in the README, and GitHub detects no license. Can it be confirmed that ODC-By covers every file in `data/`?

---

## Sources (all retrieved 2026-11-11)

- https://www.mlb.com/official-information/terms-of-use
- https://www.mlb.com/official-information/legal-notices
- https://baseballsavant.mlb.com/
- https://baseballsavant.mlb.com/csv-docs
- https://statsapi.mlb.com/api/v1/sports
- http://gdx.mlb.com/components/copyright.txt
- https://www.sports-reference.com/termsofuse.html
- https://www.sports-reference.com/data_use.html
- https://www.sports-reference.com/bot-traffic.html
- https://www.baseball-reference.com/about/war_explained.shtml
- https://www.baseball-reference.com/about/war_explained_glossary.shtml
- https://www.baseball-reference.com/data/
- https://www.baseball-reference.com/data/war_daily_bat.txt and https://www.baseball-reference.com/data/war_daily_pitch.txt (responded; contents larger than 10 MB, not inspected)
- https://www.retrosheet.org/notice.txt
- https://github.com/chadwickbureau/register, https://raw.githubusercontent.com/chadwickbureau/register/master/README.md, https://api.github.com/repos/chadwickbureau/register, https://api.github.com/repos/chadwickbureau/register/contents/
- https://opendatacommons.org/licenses/by/1-0/
- https://github.com/jldbc/pybaseball, https://raw.githubusercontent.com/jldbc/pybaseball/master/LICENSE, https://api.github.com/repos/jldbc/pybaseball
- https://www.sloansportsconference.com/research-paper-competition

*Not legal advice. Prepared from publicly posted terms as read on 2026-11-11.*
