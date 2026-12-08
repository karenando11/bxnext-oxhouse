# Due-diligence data points by category

As of 2026-12-08. Source of truth for the working list: `data-fields-and-sources.xlsx` (same folder).

## Overview

The due-diligence layer collects 129 new data points in three categories: Science (43), Fundamental (72) and Market (14, stock market only). Each category also lists the screener fields that are already stored, and a final section lists the nine fields that are not available on the free-source budget.

| Category | New data points | API | Derived | LLM (document) | LLM (web search) | Best effort |
| --- | --- | --- | --- | --- | --- | --- |
| Science | 43 | 17 | 8 | 13 | 5 | 0 |
| Fundamental | 72 | 21 | 10 | 31 | 9 | 1 |
| Market | 14 | 7 | 2 | 2 | 3 | 0 |
| Total | 129 | 45 | 20 | 46 | 17 | 1 |

**Source types**

- **API:** a free structured API or bulk file. No LLM is involved.
- **Derived:** computed in code from data we already hold. No new fetch.
- **LLM (document):** code fetches a known document (filing, press release, deck, proxy) and an LLM extracts the field into a fixed schema.
- **LLM (web search):** an LLM searches the open web and returns a cited finding. Used only where no document or API exists.
- **Best effort:** collected only when the company publishes it.

**Rules for every data point**

- It is stored with its source, a quote, the retrieval time, the method and a confidence flag. "Not found" is a valid stored value.
- Storage is point-in-time and append-only, so we can show what we knew on any date. A human correction is a new version with the author and time.
- Raw documents are kept, so extraction can be re-run when a prompt or model changes.
- No scoring or ranking is done here. The later analysis layer reads this data.

## Science

Science holds 43 new data points: trial detail, mechanism and data quality, FDA and regulatory status, competition and the advisory network. The section numbers match the original 19-section list.

### Already collected by the screener

| Group | Fields | Source |
| --- | --- | --- |
| Trial registrations | NCT ID, sponsor, phases, highest phase, status, study type, title, conditions, interventions | ClinicalTrials.gov |
| Trial dates | Primary completion date, completion date, last update posted | ClinicalTrials.gov |
| Version history | Each observed change to a study, stored by date | ClinicalTrials.gov snapshots |
| Catalyst signal | Next clinical event date and phase, overdue flag, active Phase 2 and Phase 3 counts, total studies, latest trial and status | Derived from the above |

### 5. Clinical trials

| Data point | Source | Where from |
| --- | --- | --- |
| Enrollment: target, actual, type | API | ClinicalTrials.gov v2 API |
| Start date | API | ClinicalTrials.gov v2 API |
| Primary and secondary endpoints | API | ClinicalTrials.gov v2 API |
| Design: randomized, masking, arms | API | ClinicalTrials.gov v2 API. Feeds study design quality |
| Trial sites by country | API | ClinicalTrials.gov v2 API (locations) |
| Results posted, and date | API | ClinicalTrials.gov v2 API |
| Terminated, withdrawn or suspended, with reason | API | ClinicalTrials.gov v2 API |
| History of changes: status, dates, enrollment, site count | API | ClinicalTrials.gov history plus our stored snapshots |
| Readout slippage | Derived | From version history |
| Enrollment speed (patients per month) | Derived | Start date and enrollment history |
| Finished below enrollment target | Derived | Target vs actual |
| Delay between completion and results posting | Derived | Completion date vs results date |

### 6. Science and data quality

| Data point | Source | Where from |
| --- | --- | --- |
| Mechanism of action | LLM (document) | 10-K, investor deck |
| Mechanistic differentiation | LLM (web search) | Cited web research; a cited summary, not a grade |
| Known failure risk of the mechanism | LLM (web search) + API | Web research; ClinicalTrials.gov terminated trials on the same target |
| Preclinical data | LLM (document) | 10-K, deck, press releases |
| Translational evidence (human, animal, biomarker) | LLM (document) | 10-K, deck, press releases |
| Headline efficacy and safety data | LLM (document) | Press releases, abstracts |
| Study design quality (RCT vs single-arm, phase) | Derived | ClinicalTrials.gov design fields |
| Response magnitude and interim flag | LLM (document) | Press releases, abstracts |
| Reproducibility (number of consistent studies) | API + LLM (document) | PubMed for the study list; LLM for consistency |
| Peer-reviewed publications | API | PubMed E-utilities; Europe PMC |
| Conference presentations and posters | LLM (web search) | Abstract sites and company press releases (ASCO, ASH, AACR, AAO, ARVO) |

### 7. FDA and regulatory

| Data point | Source | Where from |
| --- | --- | --- |
| PDUFA action dates | LLM (document) + LLM (web search) | Press releases, 8-Ks, 10-K (no official feed) |
| AdCom dates | API | Federal Register API; FDA AdCom calendar |
| Complete Response Letters | API + LLM (document) | FDA published CRL data (openFDA, availability to be verified); 8-K |
| Designation: Orphan | API | FDA Orphan Drug Designations database |
| Designation: Breakthrough, Fast Track, RMAT | LLM (document) | 10-K, press releases (no public per-drug list) |
| Priority Review | LLM (document) + API | Press releases; Drugs@FDA for approved drugs |
| Accelerated Approval | LLM (document) + API | Press releases; Drugs@FDA for approved drugs |
| Regulatory strategy | LLM (document) | 10-K, press releases |
| Registrational clarity and pathway (Type B, BLA path) | LLM (document) | 10-K, press releases |
| Regulatory history: holds, FDA tone | LLM (document) | 8-Ks, 10-K |
| FDA inspection and warning-letter history | API | FDA Warning Letters and inspection datasets (data.fda.gov), matched to sponsor and contract manufacturers |

### 13. Competition

| Data point | Source | Where from |
| --- | --- | --- |
| Competitors by indication and mechanism, and their phase | API + LLM (document) | ClinicalTrials.gov, Drugs@FDA, DailyMed |
| Pipeline proximity (competitors ahead or behind) | Derived | Competitor phase |
| Competitive differentiation | LLM (web search) | Cited web research |
| Pull-through data (comparable drugs validating the space) | LLM (web search) | Cited web research |

### 17. Advisory network (machine-sourced only)

| Data point | Source | Where from |
| --- | --- | --- |
| Scientific advisory board members | LLM (document) | Company IR page |
| Advisory board and investigator publications | API | OpenAlex, PubMed |
| Trial investigators and engagement | API | ClinicalTrials.gov officials and locations |
| Investigator enthusiasm (site demand) | Derived | Site count and enrollment speed |
| Advisory credibility and indication coverage | Derived + LLM (document) | Publication and trial data |

## Fundamental

Fundamental holds 72 new data points about the company itself: news and disclosure behavior, pipeline, IP, financials, financings, management, partnerships, commercial plans, health economics and the inputs to market size. For market size we gather inputs only, and no TAM or peak-sales estimate is calculated.

### Already collected by the screener

| Group | Fields | Source |
| --- | --- | --- |
| Identity | Company name, sector, industry | Finviz |
| Valuation | P/E, forward P/E, P/S, P/B, P/cash | Finviz |
| Balance sheet and margins | Quick ratio, current ratio, long-term and total debt/equity, gross, operating and profit margin, ROA, ROE, cash per share | Finviz |
| Earnings | EPS growth this and next year, next earnings date | Finviz |
| Filings index | Accession, form, filed date, period end, amendment flag | SEC EDGAR |
| Financial facts | Tag, value, unit, period, form, fiscal period, filed date (cash, operating cash flow, R&D and others) | SEC XBRL |
| Runway | Cash, operating cash flow, operating, trial and total monthly burn, runway months, last financing date | Calculated from SEC data |

### 1. Company news and events

| Data point | Source | Where from |
| --- | --- | --- |
| 8-K list: item codes, filed date, accepted time, exhibits | API | EDGAR submissions API |
| Press releases | API + LLM (document) | 8-K Ex. 99.1; company IR RSS feed |
| News headlines, dates, URLs | API | GDELT DOC API; Google News RSS |
| Summary and tag of each event | LLM (document) | Fetched 8-K and press release text; a cited summary |

### 2. Earnings and disclosure behavior

| Data point | Source | Where from |
| --- | --- | --- |
| Earnings release: revenue, EPS, cash, R&D | LLM (document) | 8-K Item 2.02 and Ex. 99.1 |
| Guidance changes | LLM (document) | Comparison of consecutive releases |
| Earnings call transcript | Best effort | Company IR page; many small caps post audio only |
| Tone shifts on the call | LLM (document) | Transcript, only where one exists |
| Pre-announcements | Derived | 8-Ks with Item 2.02 or 7.01 outside the normal earnings window |
| Delayed reports | API + Derived | EDGAR NT 10-K and NT 10-Q forms; filing date vs deadline |
| Friday 4:01pm 8-Ks | API + Derived | EDGAR accepted time, flagged in code |
| Longer quiet periods | Derived | Gaps between press releases and 8-Ks |

### 3. Company-published materials

| Data point | Source | Where from |
| --- | --- | --- |
| Investor decks | LLM (document) + API | IR page; 8-K Ex. 99 and Item 7.01 |
| Investor-relations and events page contents | LLM (document) | IR page |
| Presentation dates | LLM (document) + API | Events page; 8-K Item 7.01 |
| Pipeline page | LLM (document) | Company website |

### 4. Pipeline and milestones

| Data point | Source | Where from |
| --- | --- | --- |
| Pipeline by asset, indication and phase | LLM (document) + API | 10-K business section, deck, pipeline page; cross-checked to ClinicalTrials.gov. The core table the next fields build on |
| Indication breadth (count) | Derived | Count from the pipeline table |
| Upcoming catalysts and readout timing, as the company states them | LLM (document) | Latest press release, 10-Q, deck |
| Milestone proximity | Derived | Next stated milestone date vs today |
| Milestone clarity (FDA meetings and feedback) | LLM (document) | 10-K, press releases |
| Binary event risk: readout inside the runway window | Derived | Readout date vs calculated runway |
| Binary event risk: futility gate, going-concern | LLM (document) | 10-K, 10-Q, press releases |

### 8. IP and litigation

| Data point | Source | Where from |
| --- | --- | --- |
| Patent counts, families, expiry dates | API | USPTO PatentSearch API (free key) |
| Patent breadth narrative | LLM (document) | 10-K IP section |
| Freedom to operate, blocking IP | LLM (document) + LLM (web search) | 10-K risk factors |
| Exclusivity window (years after approval) | API + LLM (document) | Orange Book and Purple Book; else 10-K |
| IP challenge risk: IPR proceedings | API | USPTO PTAB API |
| Active litigation | API + LLM (document) | CourtListener; 10-K legal proceedings |

### 9. Financials and SEC filings (beyond what is stored)

| Data point | Source | Where from |
| --- | --- | --- |
| Going-concern warning | LLM (document) | 10-K and 10-Q text |
| Debt covenants | LLM (document) | Debt notes |
| Burn trajectory (declining, stable, increasing, accelerating) | Derived | Successive quarterly burn figures |
| Warrants and convertibles outstanding | API + LLM (document) | XBRL tags (partial); notes |
| S-3 shelf: existence and date | API | EDGAR form index |
| S-3 shelf size | LLM (document) | Shelf cover page |

### 10. Financings and dilution

| Data point | Source | Where from |
| --- | --- | --- |
| Financings after the last balance sheet (ATM, PIPE, 424B) | API | EDGAR 8-K Items 1.01 and 3.02, 424B, S-1 |
| Amount, price, premium or discount, instrument, warrants | LLM (document) | Prospectus and press release; the prospectus states the last sale price |
| ATM draws | LLM (document) | 10-Q text |
| Lead investor | LLM (document) | Press release text; investor type from the filing |
| Runway contribution (months added) | Derived | Proceeds divided by monthly burn |
| Float and dilution overhang | Derived | Shares outstanding (XBRL), float (Finviz), warrants and convertibles |

### 11. Management and board

| Data point | Source | Where from |
| --- | --- | --- |
| Key hires, departures, employment amendments | API + LLM (document) | 8-K Item 5.02 |
| Proxy: board, officers, bios, committees | LLM (document) | DEF 14A |
| Prior drug approvals | LLM (web search) + API | Executive bios; cross-checked to Drugs@FDA |
| Milestone execution history | Derived + LLM (document) | Past guided dates vs actual |
| Team stability (turnover counts) | Derived | Item 5.02 filings |
| Board domain expertise | LLM (document) | Proxy bios |
| Governance facts (independence, chair/CEO split, classified board) | LLM (document) | Proxy |
| Director equity alignment | LLM (document) + API | Proxy ownership table; Form 4 holdings |

### 12. Partnerships and licensing

| Data point | Source | Where from |
| --- | --- | --- |
| Partnership announcements | API | 8-K Item 1.01, press releases |
| Partner, upfront, milestones, royalties | LLM (document) | Press release, Ex. 10 contract |
| M&A signal (option to acquire) | LLM (document) | Contract terms |

### 13. Strategy and M&A

| Data point | Source | Where from |
| --- | --- | --- |
| M&A precedents in the same indication or mechanism | LLM (web search) | Cited web research |
| Buyers facing patent cliffs | API + LLM (web search) | Orange Book expiries of big-pharma products |
| Fit with large pharma pipelines | LLM (web search) | Cited web research |

### 14. Commercial operations

| Data point | Source | Where from |
| --- | --- | --- |
| Launch plans | LLM (document) | 10-K, press releases |
| Sales team buildout | LLM (document) + LLM (web search) | 10-K, careers page |
| Go-to-market timeline | LLM (document) | 10-K, press releases |

### 15. Health economics and payers

| Data point | Source | Where from |
| --- | --- | --- |
| Cost-effectiveness studies | API + LLM (document) | PubMed |
| Number needed to screen | LLM (web search) | Published literature |
| NICU cost avoidance | LLM (web search) | Published literature |
| Payer coverage decisions | API + LLM (web search) | CMS Coverage Database; commercial payers by web search |
| CPT code status | API + LLM (web search) | CMS fee-schedule files; AMA PLA status by web search |
| Medicaid reimbursement | LLM (web search) | State fee schedules |
| Commercial insurance reimbursement | LLM (web search) | Payer policies |
| ICER assessments | LLM (web search) | ICER website |
| Disease burden statistics | API + LLM (web search) | CDC WONDER, SEER, IHME GBD |

### 16. Market size (inputs only)

| Data point | Source | Where from |
| --- | --- | --- |
| Disease prevalence and incidence | API + LLM (web search) | SEER, CDC, GBD, Orphanet |
| Treatable patient population | LLM (web search) | Cited estimate |
| Net annual price per patient | API + LLM (web search) | Medicare Part B ASP and Part D spending files for comparable drugs |
| Company TAM and pricing guidance | LLM (document) | 10-K, investor decks |
| Sales of comparable approved drugs | LLM (document) + API | Competitor 10-Ks; Medicare spending data |

## Market

Market means the stock market. Most of it is already collected by the screener, and 14 new data points extend ownership, shorts, insiders and sentiment. Position-size tests that need your fund size are left to the analysis layer; we store only the stock-side liquidity inputs (price, average volume, float), which the screener already holds.

### Already collected by the screener

| Group | Fields | Source |
| --- | --- | --- |
| Price and size | Price, market cap, shares outstanding, float, average volume, relative volume | Finviz |
| Performance | Week, month, quarter, half-year, year-to-date and year | Finviz |
| Volatility and technicals | Weekly and monthly volatility, beta, ATR, 20, 50 and 200-day moving averages, 52-week high and low, RSI | Finviz |
| Ownership | Institutional ownership, institutional transactions, insider ownership, insider transactions | Finviz |
| Short interest | Short % of float, short ratio (days to cover) | Finviz |
| Daily short volume | Short volume, short-exempt volume, total volume, market, by date | FINRA |
| Insider transactions | Owner, officer or director role, date, transaction code, shares, price, dollars, acquired or disposed, 10b5-1 flag | SEC Form 4 |

### 1. News volume

| Data point | Source | Where from |
| --- | --- | --- |
| News volume: 7-day and 30-day article counts | API + Derived | GDELT, counted in code |

### 18. Ownership, insiders, short positions

| Data point | Source | Where from |
| --- | --- | --- |
| 13F holders and position changes by quarter | API | EDGAR 13F bulk data sets; needs a CUSIP-to-ticker map |
| Smart-money classification | LLM (web search) | Top 13F holders classified as biotech specialist, generalist or other |
| Insider buy size vs compensation | API + LLM (document) | Proxy pay data (XBRL), else proxy text |
| Insider catalyst proximity | Derived | Form 4 dates vs catalyst dates |
| Bimonthly short interest and short trend | API | FINRA short interest, same access as the daily volume feed |
| Activist short reports | LLM (web search) | News search |
| Squeeze and unwind mechanics | Derived | Short interest, float, days to cover |
| Convertible-note arbitrage | LLM (document) + Derived | Convertible terms; conversion price vs stock price |

### 19. Trading and sentiment

| Data point | Source | Where from |
| --- | --- | --- |
| Price momentum vs XBI | API | Free daily price history (Stooq or similar) |
| Bull and bear theses | LLM (web search) | Cited web research |
| Earnings call Q&A sentiment | LLM (document) | Transcript, only where one exists |
| Social and forum discussion | API + LLM (document) | StockTwits public stream, Reddit API |
| News flow tone | API | GDELT tone |

## Not collected at this stage

Nine fields have no free source that fits the roughly $30/month data budget, so they are stored as "not available" until that changes. Four more were dropped by decision.

### Not available on free sources

| Data point | Category | Why | If the budget changes |
| --- | --- | --- | --- |
| Beat or miss, and its size | Fundamental | Needs earnings consensus estimates | Paid estimates feed |
| Analyst peak-sales estimates | Fundamental | Mostly paywalled | Paid research data |
| Conference momentum (investor demand) | Science | No clean source | None identified |
| Analyst initiations, rating changes, price targets, consensus, coverage count | Market | No reliable free source | Paid analyst feed |
| Tier-1 US analyst presence | Market | Depends on the analyst data | Same paid feed |
| Options depth, flow, put/call, open interest, implied volatility | Market | Free options sources are fragile | Paid options data |
| Options max pain | Market | Depends on the options chain | Same paid feed |
| Borrow cost | Market | No free source; Interactive Brokers' shortable-stock file may give a partial proxy (to be verified) | Paid short-data vendor |
| 13F short disclosures | Market | 13F filings do not report shorts; SEC Form SHO data is new (to be verified) | Check availability |

The earnings call transcript is best effort: we collect it only where the company posts one. Tone shifts and call Q&A sentiment depend on it.

### Dropped by decision

| Data point | Reason |
| --- | --- |
| KOL quality and views, proprietary signal | The tool is read-only and the team stores no notes |
| Five-day exit test, position capacity | Needs fund size; only the stock-side liquidity inputs are stored |
| Peak penetration, peak sales, TAM | Inputs only; no estimate is calculated at this stage |
| Scores, rankings, red flags | Out of scope; the later analysis layer reads this data |

Source endpoints named in this document have not been tested live. The least certain are openFDA Complete Response Letter data, FINRA short interest access and SEC Form SHO data.
