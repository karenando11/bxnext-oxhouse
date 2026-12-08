# Due-diligence layer: requirements and design notes

As of 2026-12-08. These notes record the decisions made and the design reasoning so far. Nothing here is built yet. The data-point lists are in `data-points-by-category.md` and `data-fields-and-sources.xlsx`; the LLM pack design is in `llm-extraction-packs.md`.

## 1. What this layer is

- It runs a due-diligence research pass on the top 50 companies from the day's screen. The screener's ranking only decides which tickers get researched; the two are otherwise separate.
- It gathers and stores facts. It does no scoring, ranking or red-flagging. A later analysis layer, not yet scheduled, will read this layer's data together with the screening data.
- Users are internal (5 to 10 people), all see everything, and the tool is read-only for them. Deployment is local for now; Render comes later.
- First delivery target: 2 months.

## 2. Requirements decided

| Topic | Decision |
| --- | --- |
| Unit of work | A daily batch over the day's top 50 tickers, plus a manual run for any of the ~1,000 healthcare tickers in the universe. |
| Manual trigger | An API call at this stage. A UI button is later work. |
| First run for a ticker | Reads the current documents (latest 10-K, 10-Qs, proxy, recent 8-Ks and press releases) and builds history forward. No historical backfill. |
| Tickers that drop out of the top 50 | Their data is kept, but they are no longer run automatically. |
| Freshness | The daily run checks what changed and re-runs only stale or previously failed items. Partial results are stored with gaps marked, and failures are retried on the next run. |
| Point-in-time | Required. The store must show what was known on any given date, so storage is append-only with history. |
| Evidence | Every value stores source, verbatim quote, retrieval time, method and confidence. "Not found" is preferred to a wrong value, with a confidence flag. |
| Review | Humans review manually. No validation workflow. A reviewer correction is stored as a new version with author, time and a reviewed mark. |
| Raw documents | Kept, so extraction can be re-run when a prompt or model changes. |
| Deliverable | Data stored in the database in a form the later analysis layer can read, and that a UI "library" can later search. |
| Categories | Every data point is tagged Science, Fundamental or Market (Market means the stock market). |
| Estimates | Market size, peak sales and TAM: gather inputs only. |
| Position size | Not stored. Only stock-side liquidity inputs (price, average volume, float), which the screener already holds. |
| Expert network | No stored notes. Only machine-sourced advisory-board data remains. |
| Scope | US-listed public companies only. |
| Runtime | A run for 50 companies may take several hours. |
| Budgets | About $30 per month for data sources, about $200 per month for LLM calls. |
| Licensing, legal | Internal use only. No compliance or legal review needed. |

**Deferred to later UI work, but keep in mind**
- A "flag for review" action on any data point in the library.
- A small edit action that records the author and time.
- A "Run now" button that calls the same trigger API.
- Roles and access control are not needed (everyone sees everything).

## 3. Where the data comes from

The approach is a hybrid. Use structured free APIs wherever one exists, because the result is exact and reproducible. Use an LLM to read documents, and only for values that are inside a filing, deck or press release. Use LLM web search only where no document or API exists.

The decision rule:
1. If a free API provides the value, use the API.
2. If the value is inside a document, fetch the document with code and have the LLM extract specific fields, with a quote and URL.
3. If the field is a judgment call, return cited claims and let the later layer judge. Do not use open-ended search for numeric facts.

Free sources by area, from the recommendation made earlier:
- EDGAR: 8-K list and item codes, filing times, NT forms, XBRL company facts, S-3 and 424B filings, 13F bulk data, proxy statements.
- ClinicalTrials.gov v2 API and history, for enrollment, endpoints, sites, results posting and change history.
- FDA data: Orphan Drug database, Drugs@FDA, Federal Register (AdCom), warning-letter and inspection datasets, openFDA (CRLs, to be verified).
- IP: USPTO PatentSearch, PTAB, Orange Book and Purple Book, CourtListener.
- Literature and people: PubMed and Europe PMC, OpenAlex.
- Market: FINRA short interest, GDELT news volume and tone, StockTwits and Reddit, free daily price history for XBI.
- Health economics and market size: CMS (coverage, fee schedules, Part B and Part D files), SEER, CDC WONDER, IHME GBD, Orphanet.

Fields with no good free source (stored as "not available"): earnings consensus (beat or miss size), analyst peak-sales estimates, conference momentum, analyst ratings and targets, options data, borrow cost, and 13F short disclosures. A cheap paid tier might fit the $30 budget for one of these, which would need price-checking.

## 4. Overlap with the screener

The screener already stores: the Finviz snapshot (price, size, performance, technicals, valuation, balance sheet and margins, ownership percentages, short float and ratio, next earnings date); SEC filings index and XBRL facts; runway and burn; Form 4 transactions; FINRA daily short volume; ClinicalTrials.gov study versions and the catalyst signal. The due-diligence layer reads these tables and does not re-fetch them. It extends the existing collectors where more depth is needed (richer trial fields, 8-K item codes and timestamps, bimonthly short interest). The screener's scoring code and rubric are not an input or a constraint here.

## 5. LLM design summary

Full detail is in `llm-extraction-packs.md`. In short:

- **Group by source document section and field family.** One prompt per data point would re-read the same document dozens of times and make related fields inconsistent. One prompt for everything dilutes accuracy, makes failures hard to isolate and ignores the staleness model. A pack (one prompt template plus one schema) is the unit.
- **20 packs:** 15 document packs and 5 web packs, about 22 prompt templates counting the tone-comparison helper and the generic repair prompt. Of 83 data points that involve an LLM, 82 go through a pack and 1 (milestone execution history) is computed in code.
- **Change detection and arithmetic are done in code,** not by the model.
- **Anti-hallucination, mostly in code:** every value carries a verbatim quote that code checks against the stored text; numbers and dates must appear in the quote; enums are closed with a not-stated option; schema validation with one repair retry; temperature 0 and pinned model versions; confidence (high, medium, low) computed from these checks, not from the model's self-report.
- **Model-agnostic:** one prompt and schema for every model, with a thin adapter for structured-output support, token limits and caching. Prompts live in versioned files; schemas are defined once in code.
- **Web packs:** code retrieves and stores the pages, the model reads only that text and returns cited claims (claim, quote, URL), never a verdict.

## 6. Mixing LLM providers (OpenRouter)

Mixing providers through OpenRouter is mostly a configuration change: one interface, with a table mapping task type to a pinned model. The costs are in consistency, not code:

- Different models make different mistakes, which adds noise to manual review. Limit to two tiers (Standard and Strong).
- Pin exact model versions and avoid automatic routers that pick the model, so every stored value records what produced it.
- Structured-output support varies by model, so shortlist models that follow a JSON schema reliably.
- Prompt caching and context limits differ by provider and matter for cost (10-Ks are long).
- OpenRouter adds a small fee on credits (believed to be around 5%; check the current rate).
- A fallback provider helps when one times out or rate-limits.
- Requests pass through a third party. Acceptable here because the inputs are public filings and the tool is internal.

## 7. Volume and cost (rough, not measured)

| Situation | Estimated LLM calls |
| --- | --- |
| First run for one company | about 30 to 40 |
| First run for the top 50 | about 1,500 to 2,000 |
| Daily upkeep, top 50 | about 100 to 250 per day |
| Web packs, refreshed roughly monthly | about 8 to 10 pack runs per day |
| Manual run on a new ticker | about 30 to 40 |

These should be replaced by measured numbers after running two or three real companies through the packs.

## 8. Open items

1. How far back a first run reads 8-Ks and press releases. Suggested: the last 90 days.
2. The search source for the web packs, and its price against the budgets.
3. Investor decks are often image-heavy PDFs. Start with text only and measure the gap.
4. Which models fill the Standard and Strong tiers, decided by testing on real companies.
5. Confirmation that the high, medium and low confidence flag, computed from code checks, is the meaning wanted.
6. Whether to keep a small test set (about five documents per pack with expected answers) for model swaps.
7. Whether 20 packs is too many to maintain. Candidates to merge: PRXA with PRXB, and EVT with CLIN.
8. Web-pack refresh intervals (30 days, weekly for market voice) are proposals.
9. Endpoints named in these documents were not tested live. Least certain: openFDA CRL data, FINRA short interest access and SEC Form SHO data.
10. Next step when approved: draft the schema and architecture for review (evidence record, point-in-time storage, staleness and retry logic, LLM gateway, trigger API), then a two-month plan with a thin first slice (mostly free APIs, then the LLM document pipeline).
