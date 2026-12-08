# LLM extraction packs: how data points are grouped

As of 2026-12-08. Companion to `data-points-by-category.md`.

## Grouping principle

The 83 data points that involve an LLM are grouped into 20 packs. Each pack is one prompt and one output schema, run on one kind of source document or one kind of question.

- **82 data points** go through a pack. 56 are read from documents we fetch (15 document packs). 26 need web retrieval first (5 web packs).
- **1 data point** needs no LLM call: milestone execution history is computed in code from the point-in-time values we already store.
- **Change detection is done in code.** For example, a guidance change is the difference between two stored guidance values, not a model judgment.

**What goes in the same pack**

- Fields read from the same section of the same document.
- Fields about the same entity, such as an asset's mechanism, phase, indication and next catalyst.
- Fields that always change together, so one trigger re-runs them together.

**What stays in separate packs**

- Fields from different documents, or documents that arrive on different days.
- Fields where one is a lookup and the other needs judgment.
- Output that would get long enough to hurt accuracy, such as splitting a proxy into people and governance.

**Why this shape**

- Each document section is read once, not once per field.
- A new 8-K re-runs only its own packs, which matches the daily staleness check.
- A failure retries one pack, not the whole company.

## Pack overview

15 document packs cover 56 data points and 5 web packs cover 26. Tiers are a starting suggestion: Standard is a lower-cost model for well-structured text, Strong is a more capable model for long or ambiguous text. Both are to be confirmed by testing.

| Pack | Name | Input | Runs when | Fields | Tier |
| --- | --- | --- | --- | --- | --- |
| EVT | Event summary | One 8-K or press release | A new 8-K or press release | 3 | Standard |
| REG | Regulatory | Press releases, 8-Ks, 10-K regulatory section | A regulatory event is tagged, or a new 10-K | 9 | Strong |
| CLIN | Clinical results | Press releases, abstracts | A data release or abstract appears | 2 | Strong |
| PIPE | Pipeline and asset science | 10-K business section, investor deck, pipeline page | A new 10-K or deck, or the page changes | 7 | Strong |
| IR | Investor-relations page | IR and events page, deck list | The page changes | 4 | Standard |
| EARN | Earnings release | 8-K Item 2.02 and Ex. 99.1 | Each earnings 8-K | 2 | Standard |
| CALL | Earnings call | Transcript, where the company posts one | A new transcript | 3 | Strong |
| FIN | Finance text | 10-K and 10-Q liquidity, debt and equity notes | A new 10-K or 10-Q | 5 | Strong |
| FNCG | Financing events | Prospectus supplement, 8-K Items 1.01 and 3.02, press release | A new financing filing | 3 | Standard |
| RISK | Risk and legal | 10-K risk factors, IP section, legal proceedings | A new 10-K | 4 | Strong |
| COMM | Commercial | 10-K, press releases, careers page | A new 10-K or press release | 4 | Standard |
| CONT | Contracts | Partnership press release, Ex. 10 contract | A new 8-K Item 1.01 | 2 | Strong |
| PRXA | Proxy: people | DEF 14A board and officer biographies | A new proxy | 3 | Standard |
| PRXB | Proxy: governance and pay | DEF 14A ownership, governance and compensation tables | A new proxy | 3 | Standard |
| COMP | Competitor documents | Competitor trial records, drug labels, competitor 10-K revenue | The competitor set changes | 2 | Standard |
| WEB-SCI | Mechanism and competition | Fetched web pages | Refresh every 30 days, or manual run | 4 | Strong |
| WEB-DEAL | Deals and strategy | Fetched web pages | Refresh every 30 days, or manual run | 3 | Strong |
| WEB-LIT | Literature, conferences, disease burden | PubMed, abstract sites, public health sources | Refresh every 30 days, or manual run | 9 | Strong |
| WEB-PAY | Payers and pricing | Payer policy pages, CMS files, ICER | Refresh every 30 days, or manual run | 6 | Strong |
| WEB-MKT | Market voice | News, forum posts, 13F holder list | Refresh weekly, or manual run | 4 | Standard |

The refresh intervals for web packs are proposals.

## Document packs

Each of the 56 data points below is read from a document that code has already fetched and stored. Category is Science (S), Fundamental (F) or Market (M).

| Pack | Data point | Cat. | Note |
| --- | --- | --- | --- |
| EVT | Press releases | F | Headline, date and topic for each release |
| EVT | Summary and tag of each event | F | The tag routes the document to REG, CLIN, FNCG or CONT |
| EVT | Key hires, departures, employment amendments | F | Read from 8-K Item 5.02 |
| REG | PDUFA action dates | S | Date kept as written; the 10-K and web search act as cross-checks |
| REG | Complete Response Letters | S | From the 8-K; FDA data checked by code |
| REG | Designation: Breakthrough, Fast Track, RMAT | S | One record per asset and designation |
| REG | Priority Review | S | |
| REG | Accelerated Approval | S | |
| REG | Regulatory history: holds, FDA tone | S | Holds are stated facts; tone is quoted wording, not a grade |
| REG | Regulatory strategy | S | |
| REG | Registrational clarity and pathway (Type B, BLA path) | S | |
| REG | Milestone clarity (FDA meetings and feedback) | F | |
| CLIN | Headline efficacy and safety data | S | Numbers and population as stated |
| CLIN | Response magnitude and interim flag | S | Interim or final is an enum |
| PIPE | Pipeline by asset, indication and phase | F | The core table the other fields attach to |
| PIPE | Pipeline page | F | Same schema, read from the company page |
| PIPE | Mechanism of action | S | Per asset |
| PIPE | Preclinical data | S | Per asset |
| PIPE | Translational evidence (human, animal, biomarker) | S | Per asset; type is an enum |
| PIPE | Upcoming catalysts and readout timing, as the company states them | F | Timing kept as written, such as "second half of 2027" |
| PIPE | Binary event risk: futility gate | F | Only the stated futility or interim gate; going-concern comes from FIN and readout-in-window is computed in code |
| IR | Investor decks | F | List of decks with title and date |
| IR | Investor-relations and events page contents | F | |
| IR | Presentation dates | F | |
| IR | SAB members | S | Names and affiliations |
| EARN | Earnings release: revenue, EPS, cash, R&D | F | |
| EARN | Guidance changes | F | The pack extracts guidance as stated; the change is computed in code from successive values |
| CALL | Earnings call transcript | F | Best effort, only where the company posts one |
| CALL | Tone shifts on the call | F | Each call is described with quotes; the shift is a separate comparison over two stored descriptions |
| CALL | Earnings call Q&A sentiment | M | Described with quotes, not scored |
| FIN | Going-concern warning | F | Also feeds the binary-event view |
| FIN | Debt covenants | F | |
| FIN | Warrants and convertibles outstanding | F | XBRL tags checked by code |
| FIN | ATM draws | F | |
| FIN | Convertible-note arbitrage | M | The pack extracts terms; the comparison to the stock price is computed in code |
| FNCG | Amount, price, premium or discount, instrument, warrants | F | The prospectus states the last sale price |
| FNCG | Lead investor | F | Investor type read from the filing |
| FNCG | S-3 shelf size | F | From the shelf cover page |
| RISK | Patent breadth narrative | F | |
| RISK | Freedom to operate, blocking IP | F | |
| RISK | Exclusivity window (years after approval) | F | The pack extracts stated expiry dates; years after approval are computed in code |
| RISK | Active litigation | F | |
| COMM | Launch plans | F | |
| COMM | Sales team buildout | F | Includes the careers page |
| COMM | Go-to-market timeline | F | |
| COMM | Company TAM and pricing guidance | F | As the company states it |
| CONT | Partner, upfront, milestones, royalties | F | |
| CONT | M&A signal (option to acquire) | F | |
| PRXA | Proxy: board, officers, bios, committees | F | |
| PRXA | Board domain expertise | F | Stated background, not a rating |
| PRXA | Prior drug approvals | F | Claims from bios, cross-checked against Drugs@FDA by code |
| PRXB | Governance facts (independence, chair/CEO split, classified board) | F | |
| PRXB | Director equity alignment | F | From the beneficial ownership table |
| PRXB | Insider buy size vs compensation | M | The pack reads the compensation table; the comparison is computed in code |
| COMP | Competitors by indication and mechanism, and their phase | S | Summarizes structured trial and label records |
| COMP | Sales of comparable approved drugs | F | Product revenue from competitor 10-Ks |

**Routing and dependencies**

- EVT runs first on every new 8-K or press release. Its tag decides which other packs run on that document.
- Code splits each 10-K by its standard Item headings and sends each section only to the packs that need it.
- FIN's going-concern output is reused by the readout-risk view, so it is extracted once.

## Web-search packs

Twenty-six data points have no document to fetch, so code retrieves the pages first and the model reads only what was retrieved. The model never answers from its own memory.

1. Code turns each data point's question template into search queries for the company, asset and indication.
2. A search source returns candidate pages. Code ranks them, prefers primary sources, then fetches and stores the full text.
3. The model reads the stored text and returns a list of claims, each with a verbatim quote and its URL.
4. Code checks every quote against the stored page, as it does for document packs.

The output is a set of cited claims, not a verdict. For example, mechanistic differentiation returns what sources say about how the asset compares, and the later analysis layer decides what that means.

| Pack | Data point | Cat. | Retrieval source |
| --- | --- | --- | --- |
| WEB-SCI | Mechanistic differentiation | S | Web search |
| WEB-SCI | Known failure risk of the mechanism | S | Web search; ClinicalTrials.gov terminated trials on the same target |
| WEB-SCI | Competitive differentiation | S | Web search |
| WEB-SCI | Pull-through data | S | Web search |
| WEB-DEAL | M&A precedents in the same indication or mechanism | F | Web search |
| WEB-DEAL | Buyers facing patent cliffs | F | Web search; Orange Book expiries by API |
| WEB-DEAL | Fit with large pharma pipelines | F | Web search |
| WEB-LIT | Reproducibility (number of consistent studies) | S | PubMed abstracts |
| WEB-LIT | Conference presentations and posters | S | Conference abstract sites, company press releases |
| WEB-LIT | Advisory credibility and indication coverage | S | OpenAlex publication records |
| WEB-LIT | Cost-effectiveness studies | F | PubMed abstracts |
| WEB-LIT | Number needed to screen | F | Published literature |
| WEB-LIT | NICU cost avoidance | F | Published literature |
| WEB-LIT | Disease burden statistics | F | CDC WONDER, SEER, IHME GBD |
| WEB-LIT | Disease prevalence and incidence | F | SEER, CDC, GBD, Orphanet |
| WEB-LIT | Treatable patient population | F | Published literature |
| WEB-PAY | Payer coverage decisions | F | CMS Coverage Database; payer policy pages |
| WEB-PAY | CPT code status | F | CMS fee-schedule files; AMA PLA code pages |
| WEB-PAY | Medicaid reimbursement | F | State fee schedules |
| WEB-PAY | Commercial insurance reimbursement | F | Payer policy pages |
| WEB-PAY | ICER assessments | F | ICER website |
| WEB-PAY | Net annual price per patient | F | Medicare Part B ASP and Part D spending files for comparable drugs |
| WEB-MKT | Smart-money classification | M | Top 13F holders, classified as biotech specialist, generalist or other |
| WEB-MKT | Activist short reports | M | News search |
| WEB-MKT | Bull and bear theses | M | News and public analysis |
| WEB-MKT | Social and forum discussion | M | StockTwits public stream, Reddit API |

## Shared record and checks

Every pack returns the same shape for each field, and the same code-side checks run on every pack. This is what keeps results consistent across models.

**Output record for each field**

```json
{
  "field": "pdufa_date",
  "status": "found | not_found | ambiguous",
  "quote": "verbatim text from the document",
  "location": "section or page",
  "value": "the extracted value",
  "raw_text": "as written, e.g. second half of 2027"
}
```

The quote comes before the value in the schema, so the model finds evidence first. Code adds the model, prompt version, pack, document id and retrieval time when it stores the record.

**Checks run in code**

| Check | What it does | If it fails |
| --- | --- | --- |
| Quote match | The quote must appear word for word in the stored text, ignoring whitespace | Status becomes not_found and the record is flagged |
| Value in quote | Numbers and dates in the value must appear in the quote | Confidence is lowered |
| Schema validation | The output must match the pack's schema and enums | One automatic repair retry, then the pack is marked failed |
| Date parsing | Dates are normalized by code and the raw text is kept | The raw text is stored without a normalized date |
| Duplicate check | An unchanged value is not stored again | Nothing new is written |

Confidence is high, medium or low, computed from these checks. The model's own confidence is not used.

**Prompt skeleton shared by all packs**

1. Numbered rules: use only the provided text, never outside knowledge; a missing answer is not_found; copy quotes exactly; do not guess or calculate.
2. Context: company, ticker, document type, filing date and today's date.
3. The schema, with each field's definition in its description.
4. One or two short examples, including a not_found case.
5. The document text, clearly delimited.

**Keeping packs model-agnostic**

- The same prompt and schema run on any model; only a thin adapter changes, for structured-output support, token limits and caching.
- Temperature is 0 and model versions are pinned.
- Prompts live in versioned files and schemas are defined once in code, so a stored value can be traced to the exact prompt and model that produced it.

## Open points

Six decisions are needed before building. Each has a default I would use if you have no preference.

| Decision | Default |
| --- | --- |
| Which search source feeds the web packs, and what it costs against the budgets | Price two options on a few companies before choosing |
| Investor decks are often image-heavy PDFs, and text extraction misses charts | Text only at first; measure the gap before adding a vision model |
| Which models fill the Standard and Strong tiers | Test two candidates per tier on a few real companies and compare cost and accuracy |
| Whether the high, medium and low confidence flag, computed from the code checks, is the meaning you want | Use it as described |
| Whether to keep a small test set of about five documents per pack with expected answers, for model swaps | Keep it, though you review manually |
| Whether 20 packs is too many to maintain | Merge PRXA with PRXB, and EVT with CLIN, if testing shows no accuracy loss |

The web-pack refresh intervals (30 days, and weekly for market voice) are also proposals, and transcripts will be missing for many companies, so CALL will often return not_found.
