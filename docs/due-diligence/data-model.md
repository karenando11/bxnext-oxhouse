# Due-diligence layer: data model proposal

As of 2026-12-08. A design proposal for review. Nothing here is built or migrated. It builds on the existing model described in `docs/architecture-and-data-model.md` and the code under `backend/apps/`, and on the requirements in `design-notes.md`.

## 1. The design in short

1. **One new Django app, `diligence`,** beside the existing apps. It adds 12 tables and a few columns on two existing tables. Nothing existing is renamed or removed.
2. **A catalog of data points** (`datapoint_def`), seeded from `scripts/due_diligence/fields_data.py`. Every data point has a stable key, a category (Science, Fundamental or Market), a value type, a cardinality and a storage rule that says where its values live.
3. **One fact table, `observation`,** holds every fact that needs provenance: all LLM-extracted values and the low-volume API facts. Rows are append-only. Each observation has an `evidence` row with a verbatim quote that code has verified, or an API record reference.
4. **High-volume series stay in typed tables** (13F holdings, short interest, news counts, prices, 8-K filings, trial detail). **Derived values are not stored;** they are computed when the dossier is built, from stored inputs, following the existing rule "store inputs, derive time-dependent values at read time".
5. **Two clocks on everything,** as in Phase 1: the date a fact describes, and when we learned it. "What we knew on date D" is a query, not a copy.
6. **A `dossier_snapshot` per company, category and date** merges the new facts with the screening data into the JSON the later analysis layer will read, one snapshot per category (Science, Fundamental, Market). Snapshots are frozen, so the analysis layer sees exactly what was known that day.
7. **Screening data is reused where it already exists** (Finviz snapshot, SEC facts, runway, Form 4, FINRA short volume, ClinicalTrials.gov). Each overlapping data point from the original list has its own catalog row, marked `origin = screening`, that points at the existing table and column. The analysis layer asks for a data point by key and does not need to know whether it was collected by the screen or by this layer (section 4.1). Screening scores and ranks are not part of any dossier.

## 2. What already exists and how it is reused

| Existing table or app | Used by the due-diligence layer as |
| --- | --- |
| `companies.Company`, `TickerHistory` | The company key for every new table. No change. |
| `screener.ScreenRun`, `ScreenMember` | Source of the daily top 50: members of the latest default screen run that passed, ordered by `rank`. |
| `platform.PipelineRun`, `SourceCall`, `DataQualityCheck`, `AlertState`, `Setting` | Run log, provenance of every external request, quality checks, alerts and editable settings. Extended, not replaced (section 6). |
| `platform.reasons` | The reason-code list. New codes are added (section 10). |
| `marketdata.FinvizSnapshot`, `ShortVolumeDaily` | Screening data used in the Market and Fundamental dossiers. Read, not copied. |
| `sec.SecFiling`, `SecFact`, `RunwayCalc`, `SecForm4Filing`, `SecForm4Transaction` | Screening data used in the dossiers, and `SecFiling` is also the trigger for new-document detection. |
| `trials.CtStudyVersion`, `CatalystSignal` | Screening data used in the Science dossier. `CtStudyVersion` is extended for enrollment, endpoints and sites. |
| `marketdata.storage.RawStorage` | The storage interface for downloaded documents. A new backend is needed for production (section 9). |
| `scoring.*` | Not used. Scores never enter a dossier. |

The daily batch already checks SEC submissions for every company, so a new 10-K, 10-Q, 8-K or proxy is already detected. The due-diligence layer reuses that signal to decide which packs are stale.

## 3. Principles carried over, and added

Carried over from the existing model (`architecture-and-data-model.md`, section 3):

- Two clocks everywhere: the date the data describes, and when we observed it.
- Append-only where history matters. Corrections add rows.
- Missing is NULL, and every NULL has a reason code.
- Typed columns where the shape is fixed, JSONB where it grows.
- Idempotent loads with natural unique keys.
- Store dates, never relative phrases. Ages are computed at read time.
- Config and versions are immutable once used (the `FormulaVersion` pattern, reused for prompt packs).

Added for this layer:

- **Every value has evidence.** No observation exists without an `evidence` row. If nothing can be shown, the observation is stored as `not_found` with a reason code.
- **The model extracts; code computes.** Differences, ages, proximity and arithmetic are done in code from stored facts.
- **Stable keys.** A data point's key never changes once the analysis layer reads it. Renames are new keys.

## 4. Where each data point lives

| Kind of data point | Stored in | Why |
| --- | --- | --- |
| LLM (document) and LLM (web search) fields | `observation` + `evidence` | Needs a quote, a document and a confidence flag. |
| Low-volume API facts (AdCom dates, orphan designations, patents, PTAB, litigation, CRLs) | `observation` + `evidence` (kind `api_record`) | Few rows per company, and they gain from one searchable library. |
| High-volume or time-series API data: 8-K and other filings, 13F holdings, short interest, news counts and tone, price history, trial detail | Typed tables (section 6) | Many rows, fixed shape, queried by date. |
| Derived data points | Not stored | Computed by the snapshot builder from stored inputs, with the formula version recorded in the snapshot. |
| Data points the screener already stores | Existing screening tables, read in place (section 4.1) | Already collected daily. Copying them would create a second version of the truth. |
| Fields with no free source | `observation` with status `not_available` and reason `source_not_available` | The library shows the gap instead of hiding it. |

The `storage` column on each `datapoint_def` row records which of these applies, so the catalog is also the map of where to look.

### 4.1 Overlap with the screening data

The original 19-section list overlaps with what the screener already stores. Those data points are not re-collected, but they are part of the same catalog, so the analysis layer finds all of them the same way.

**How they are made easy to reach**

1. **One catalog row per overlapping data point** (or small group, such as "valuation ratios"), with `origin = screening` and `storage = screening`. `storage_ref` holds the table, the columns, the key columns and the as-of rule, for example `{table: finviz_snapshot, columns: [short_float_pct], as_of: latest_on_or_before, date_col: as_of_date}`.
2. **One resolver,** `get_datapoint(company, key, as_of)`. For a diligence data point it reads `observation`. For a screening data point it reads the mapped table using the as-of rule. Both return the same item shape: key, value, effective date, observed date, age in days, confidence, source and an evidence link. For screening data the evidence is the `SourceCall` that loaded the row, confidence is `high` (a structured feed, no LLM) and carried-forward values keep their flag and age.
3. **The snapshot builder uses only the resolver.** A dossier item for "short interest % of float" looks the same whether it came from Finviz or from the new FINRA short interest table, and a data point that has a screening part and a diligence part appears under one key family.
4. **The library and API use the same resolver,** so a person looking at a company sees one list, with an origin label (screening or diligence).
5. **No copy is made** of screening data into `observation`. The existing tables stay the single source, and a change to a screening collector shows up in the next snapshot.

**Which original data points are covered**

| Original section | Already stored by the screener | Existing table | What this layer adds |
| --- | --- | --- | --- |
| 1 Company news and events | Company name, sector, industry (identity only) | `finviz_snapshot`, `companies` | News, press releases and 8-K events (LLM documents, 8-K index) |
| 2 Earnings and disclosure behavior | Next earnings date. Filing dates, so delayed reports can be spotted | `finviz_snapshot`, `sec_filing` | Beat or miss, guidance, call tone (LLM). 8-K item codes and acceptance time for the Friday 4:01pm and quiet-period flags (`sec_filing` columns) |
| 4 Pipeline and milestones | Milestone proximity and upcoming catalysts from registry dates: next clinical event date and phase, overdue flag, active Phase 2 and Phase 3 counts | `catalyst_signal` | Company-stated timing and regulatory milestones (LLM). Binary event risk is derived from the catalyst date, the runway and the financing facts |
| 5 Clinical trials | Registration, phase, status, conditions, interventions, sponsor, primary completion and completion dates, last update, and every observed change | `ct_study_version` | Enrollment, start date, endpoints, design, sites, results posted (new `detail` column). Slippage, enrollment speed, shortfall and results-posting delay are derived from the version history |
| 9 Financials and SEC filings | 10-K and 10-Q facts (cash, operating cash flow, R&D and others), form type (filer type), monthly burn split into operating and trial, runway months, last financing date | `sec_fact`, `sec_filing`, `runway_calc` | Going-concern, covenants and cash structure (LLM). Burn trajectory is derived from the `runway_calc` history |
| 10 Financings and dilution | Last financing date. Filing index, so S-3 and 424B filings can be found by form type | `runway_calc`, `sec_filing` | Financing events, terms, investors, overhangs (LLM). Runway contribution is derived |
| 18 Ownership, insiders and short positions | Institutional and insider ownership and transactions (percent). All Form 4 items: who traded, buys and sales in shares and dollars, 10b5-1 flag, grants and exercises. Short % of float and days to cover. Daily short-sale volume | `finviz_snapshot`, `sec_form4_*`, `short_volume_daily` | 13F holders, bimonthly short interest (trend), borrow cost, activist reports (new tables, API, web). Catalyst proximity of insider trades and short trend are derived |
| 19 Trading, options, analysts and sentiment | Price, volume, average and relative volume, market cap, float, performance, volatility, beta, ATR, moving averages, 52-week range, RSI | `finviz_snapshot` | Daily price history for XBI-relative momentum (new). Five-day exit test and position capacity are derived from price, volume and float. Options, analysts and sentiment are new |
| 3, 6, 7, 8, 11, 12, 13, 14, 15, 16, 17 | None | | All new |

This mapping is a starting point. When the catalog is seeded, each screening field is checked against the real columns.

## 5. New tables

```mermaid
erDiagram
    COMPANY ||--o{ OBSERVATION : has
    COMPANY ||--o{ ASSET : owns
    COMPANY ||--o{ DOCUMENT : "filed or published"
    COMPANY ||--o{ COLLECTION_RUN : "runs for"
    COMPANY ||--o{ COVERAGE_MEMBERSHIP : "covered by"
    COMPANY ||--o{ DOSSIER_SNAPSHOT : "snapshots"
    DATAPOINT_DEF ||--o{ OBSERVATION : defines
    ASSET ||--o{ OBSERVATION : "subject of"
    OBSERVATION ||--|{ EVIDENCE : "backed by"
    OBSERVATION ||--o{ OBSERVATION_REVIEW : "reviewed in"
    DOCUMENT ||--o{ DOCUMENT_SECTION : "split into"
    DOCUMENT ||--o{ EVIDENCE : "quoted in"
    SOURCE_CALL ||--o{ DOCUMENT : "fetched by"
    SOURCE_CALL ||--o{ EVIDENCE : "api record"
    COLLECTION_RUN ||--o{ OBSERVATION : wrote
    COLLECTION_RUN ||--o{ LLM_CALL : made
    PACK_VERSION ||--o{ COLLECTION_RUN : used
    PIPELINE_RUN ||--o{ COLLECTION_RUN : contains
    SCREEN_RUN ||--o{ COVERAGE_MEMBERSHIP : "selected"
```

### 5.1 `datapoint_def` (catalog)

| Column | Notes |
| --- | --- |
| `key` | Unique and stable, for example `sci.reg.pdufa_date`. |
| `origin` | `diligence` (collected by this layer) or `screening` (already stored by the screener, section 4.1). |
| `category` | `science`, `fundamental` or `market`. |
| `section_no`, `section`, `name`, `definition` | From the field list. `definition` is the text given to the model. |
| `value_type` | `text`, `number`, `date`, `bool`, `enum` or `json`. |
| `unit`, `enum_values` | Units and closed vocabularies. |
| `cardinality` | `single`, `per_asset`, `per_asset_indication`, `per_event` or `list`. |
| `source_type` | `api`, `derived`, `llm_document`, `llm_web`, `best_effort` or `not_available`. |
| `storage` and `storage_ref` | `observation`, `table` (with the table name), `screening` (table, columns, key columns and as-of rule), `derived` (with the inputs and formula), or `not_available`. |
| `pack_key` | The extraction pack that fills it, when there is one. |
| `phase`, `active` | Build phase and whether it is currently collected. |

Seeded from the field list (the 129 new data points) and from the existing screener fields (one row per field or small group), by a data migration or fixture. Changed only by adding rows or deactivating them.

### 5.2 `pack_version` (immutable prompt packs)

`pack_key`, `version`, `prompt` (text), `schema` (JSONB), `prompt_hash`, `schema_hash`, `model_tier`, `created_at`. Once a `collection_run` uses a version it cannot be changed, enforced the same way as `scoring.FormulaVersion`. Every observation traces to the exact prompt and schema that produced it.

### 5.3 `asset`

A drug or program of a company: `company`, `name`, `key` (normalized, unique per company), `aliases` (array), `first_seen_on`, `last_seen_on`, `status`. The pipeline is the core table other fields attach to, and analysts think per asset, so it is a real table. Other subjects (trials, events, people, competitors) use a `subject_key` on the observation and do not need their own tables.

### 5.4 `document` and `document_section`

`document`:
- `company` (nullable, so competitor documents can be stored), `doc_type` (`10-K`, `10-Q`, `8-K`, `press_release`, `deck`, `proxy`, `prospectus`, `ir_page`, `transcript`, `web_page`, `abstract`, and so on).
- `title`, `url`, `accession` (SEC documents), `published_at`, `period_of_report`.
- `source_call` (the existing provenance row), `fetched_at`.
- `content_hash` (SHA-256, unique), `storage_uri` (the original bytes), and `text` plus `text_hash` (extracted plain text, which the quote check runs against).

`document_section`: `document`, `label` (for example `item_1`, `item_1a`, `item_7`), `char_start`, `char_end`. Offsets into `text`, so sections cost no extra storage and are what the packs receive.

### 5.5 `collection_run` (the work ledger)

One row per execution of a collector for a company on a date, for packs and for API collectors alike.

| Column | Notes |
| --- | --- |
| `collector_key` | `pack.FIN`, `pack.WEB-PAY`, `api.edgar_8k`, and so on. |
| `company` | Null for universe-wide collectors such as 13F bulk files. |
| `as_of_date`, `trigger` | The run date, and `schedule`, `manual` or `retry`. |
| `pipeline_run` | Links to the existing run log (new stage `diligence`). |
| `pack_version` | For pack runs. |
| `status`, `reason_code`, `attempts` | `ok`, `partial`, `failed` or `skipped`. |
| `input_fingerprint` | Hash of the input document hashes, the pack version and the settings. |
| `rows_written`, `tokens_in`, `tokens_out`, `cost_usd` | Volume and cost, rolled up from `llm_call`. |
| `started_at`, `finished_at`, `error_text` | |

This table is also the staleness ledger (section 7).

### 5.6 `llm_call`

One row per model call, so the monthly LLM budget is visible: `collection_run`, `attempt`, `provider`, `model` (pinned id), `input_tokens`, `output_tokens`, `cost_usd`, `latency_ms`, `status`, `request_hash`, `output` (the raw model response), `error_text`, `called_at`. Keeping the raw response lets a quote check or schema check be re-run without calling the model again.

### 5.7 `observation` (the fact table)

| Column | Notes |
| --- | --- |
| `company`, `datapoint` | The fact's owner and definition. |
| `subject_type`, `subject_key`, `asset` | What the fact is about when a company has many (an asset, an asset and indication, a trial, an event, a person, a competitor, one web claim). Defaults to the company. |
| `status` | `found`, `not_found`, `ambiguous` or `not_available`. |
| `reason_code` | From the shared reason list. Required unless `found`. |
| `value` (JSONB) | The canonical value, validated against the data point's definition. |
| `value_text`, `value_num`, `value_date` | Shadow columns for display, search, sorting and filtering. |
| `raw_text` | The value as written, such as "second half of 2027". |
| `effective_date` | The date or period the fact describes (period end, press release date, event date). |
| `observed_at`, `observed_on` | When we learned it (UTC), and the US Eastern run date. |
| `method` | `api`, `llm_document`, `llm_web` or `human`. |
| `confidence` | `high`, `medium` or `low`, computed from the code checks. Never the model's self-report. |
| `checks` (JSONB) | The check results: quote match, value-in-quote, schema valid. |
| `value_hash` | Hash of status and normalized value, used to avoid storing an unchanged value twice. |
| `collection_run`, `supersedes` | The producing run, and the earlier observation this replaces. |
| `search_vector` | Full-text index over `value_text` and the evidence quotes. |

Append-only. Before inserting, the writer compares `value_hash` with the latest observation for the same key. If it is unchanged nothing is written, and the `collection_run` records that the value was re-checked.

### 5.8 `evidence`

Every observation has at least one evidence row.

| Column | Notes |
| --- | --- |
| `observation` | |
| `kind` | `quote`, `api_record` or `derivation`. |
| `document`, `locator` | For quotes: the document and section. For API records: the `source_call` and a path into the response. |
| `quote`, `char_start`, `char_end` | The verbatim text and its position in `document.text`. |
| `quote_verified` | Set by code, not the model. |
| `derivation` (JSONB) | For derived inputs: the input ids, the formula and its version. |

Web claims have one evidence row per claim, with the page URL in `locator`.

### 5.9 `observation_review`

Reviewer actions as events, so observations stay immutable: `observation`, `action` (`flag`, `confirm`, `correct`, `dismiss`), `reviewer` (a username, as in the existing `created_by` fields), `reviewed_at`, `note`, `new_observation` (set for `correct`). A correction creates a new observation with method `human` and links to it here. This supports the later "flag for review" button and the edit action without any schema change.

### 5.10 `coverage_membership`

`company`, `reason` (`top_n_screen` or `pinned`), `from_date`, `to_date` (open while active), `screen_run`. The daily run covers companies with an open membership. A company that drops out of the top 50 keeps its data, and its membership is closed. A manual run does not open a membership, so it does not turn on automatic runs.

### 5.11 `dossier_snapshot`

| Column | Notes |
| --- | --- |
| `company`, `category`, `as_of_date` | One row per company, category and date. |
| `builder_version` | The version of the code that assembled the snapshot. |
| `payload` (JSONB) | The items for that category (section 8). |
| `missing` (JSONB) | Data points with no value, with their reason codes. |
| `content_hash`, `item_count`, `built_at` | |

Unique on company, category, date and builder version. A rebuild for the same day replaces the row only if the content hash differs.

## 6. Changes to existing tables

| Table | Change |
| --- | --- |
| `platform.PipelineRun.Stage` | Add `diligence`. |
| `platform.SourceCall.Feed` | Add feeds: `sec_documents`, `sec_13f`, `finra_short_interest`, `gdelt`, `pubmed`, `openalex`, `fda_data`, `uspto`, `courtlistener`, `cms`, `price_history`, `ir_page`, `web_search`, `web_page`, `social`. |
| `platform.reasons.REASON_CODES` | Add the codes in section 10. A migration regenerates the check constraints, as today. |
| `sec.SecFiling` | Add `items` (array of 8-K item codes), `accepted_at` (timestamp), `primary_document`. This gives the Friday 4:01pm, delayed-report and quiet-period flags, and lets 8-K, NT, S-3, 424B and proxy filings be found by type. |
| `trials.CtStudyVersion` | Add a `detail` JSONB column for enrollment (target, actual, type), start date, endpoints, design, sites by country and results-posted date. The content hash will change once for each study when these fields are added, which creates one new version per study. The existing columns stay as they are. |
| `marketdata.storage` | Add a persistent backend and relax the production guard for documents only (section 9). |

New typed tables, all with `company`, `source_call` and the two clocks:

| Table | Holds |
| --- | --- |
| `sec_13f_holding` | Filer, period, shares and value per company, from the 13F bulk files. |
| `short_interest` | FINRA bimonthly settlement-date short interest, so a trend can be computed. |
| `news_daily` | GDELT daily article count and average tone per company. |
| `price_daily` | Daily closes for covered tickers and for XBI. |

## 7. How a run decides what to do

```mermaid
flowchart TD
    A[Daily diligence stage starts<br/>after the screen is published] --> B[Covered companies:<br/>open coverage_membership]
    B --> C[For each company and collector:<br/>compute input_fingerprint]
    C --> D{Same fingerprint as the<br/>last ok collection_run?}
    D -- yes --> S[Skip. Record skipped]
    D -- no --> E{Last run failed<br/>or never ran?}
    E -- yes --> R[Run it]
    D -- no --> R
    R --> F[Write observations and evidence<br/>or fail with a reason code]
    F --> G[Rebuild dossier_snapshot<br/>if anything changed]
```

- **Fingerprint** = hash of the input documents' content hashes, the pack version and the relevant settings. For document packs, a new 10-K, 8-K, press release or proxy changes the fingerprint, and the existing SEC submissions check already detects them. For web packs the fingerprint includes a refresh window (proposed 30 days).
- **Failures are retried** by the same rule: a failed run is not "same as last ok", so the next daily run picks it up. Partial results from other collectors are kept.
- **Manual run** (API call) creates `collection_run` rows with trigger `manual` for any company, covered or not, using the same fingerprint logic. It does not change coverage.
- **Budget visibility:** `llm_call.cost_usd` sums by month and by pack, so the $200 limit can be tracked.

## 8. What the analysis layer reads

### 8.1 Point-in-time rules

Every screening table already carries a usable date, so "as of date D" is a simple, consistent rule for each source. These rules are stored in each screening catalog row (section 4.1), so the resolver applies them:

| Source | As-of rule for date D |
| --- | --- |
| `observation` | Latest row per key with `observed_on` <= D, after the correction rule in section 8.4 |
| `finviz_snapshot` | Latest with `as_of_date` <= D |
| `sec_fact`, `sec_filing`, Form 4 | `filed_at` <= D (this is true point-in-time for restatements) |
| `runway_calc` | Latest `calc_date` <= D, with its carried-forward flag |
| `catalyst_signal` | Latest `as_of_date` <= D |
| `ct_study_version` | Latest version per trial with `observed_on` <= D |
| `short_volume_daily` | `trade_date` <= D |
| `short_interest`, `sec_13f_holding`, `news_daily`, `price_daily` | Latest period or date <= D |

Because collection starts without a backfill, nothing exists for dates before a company's first run, and the snapshot says so in `missing`.

### 8.2 Snapshots by category

The builder assembles three JSON payloads per company and date. Each item carries the data point key, value, effective date, observation age in days, confidence, the evidence quotes with links to the document, and the source.

| Category | New facts from | Screening data included |
| --- | --- | --- |
| Science | Observations tagged `science` | `ct_study_version` trial list and the catalyst signal |
| Fundamental | Observations tagged `fundamental` | Finviz identity, valuation, balance sheet, margins, EPS growth and next earnings date; `sec_filing` index; `sec_fact` financial facts; `runway_calc` |
| Market | Observations tagged `market`, plus 13F, short interest, news and price tables | Finviz price, size, performance, volatility, technicals, ownership percentages, short float and short ratio; FINRA daily short volume; Form 4 transactions |

Screening data and diligence data are returned through the same resolver (section 4.1), so a snapshot lists the overlapping data points (trial history, runway, Form 4, short volume, technicals and so on) under their catalog keys, next to the new ones, with an origin label.

**Derived items** (slippage, enrollment speed, milestone proximity, burn trajectory, runway contribution, squeeze mechanics and the like) are computed here from the stored inputs, and the snapshot records the builder version. Time-dependent values use the snapshot's date, not the wall clock.

### 8.3 What is excluded

Screening scores and ranks (`score_run`, `score_result`, `screen_member.rank`, the composite and its components, excluded reasons) are not in any snapshot. The existing architecture states that screening scores are never shown to AI layers, and the analysis layer's database role should be granted the `diligence` tables and the screening data tables but not the scoring or screening tables. This needs your confirmation (section 11).

### 8.4 Corrections and the current value

The current value for a key is the latest observation, except that a human correction is kept over a later machine observation made from the same documents. A machine observation made from a newer document replaces the correction and is marked as conflicting, so a reviewer can look at it. This rule is a proposal.

## 9. Documents and retention

The existing storage policy keeps no raw files in production, and the settings reject local-disk storage outside development. This layer needs the documents kept: the quote check runs against stored text, extraction must be re-runnable, and the library links to the source. So:

- Add a persistent `RawStorage` backend (S3-compatible object storage, which the architecture already plans for backups) and select it for documents only. Other feeds keep today's behavior.
- Local disk is fine for this stage, since the system runs locally for now.
- Size is small. Rough estimate: tens of megabytes of filings and press releases per company per year, so a few gigabytes in total for 50 companies. This should be measured on a few real companies.

## 10. Reason codes to add

`not_in_document`, `doc_not_found`, `doc_unparseable`, `quote_unverified`, `schema_invalid`, `llm_error`, `llm_refused`, `source_not_available`, `no_search_results`, `source_blocked`, `human_corrected`. The existing codes (for example `fetch_error`, `timeout`, `stale_expired`) are reused.

## 11. Decisions needed

1. **Screening data in analysis. Settled:** the overlapping data points from the original list are part of the dossier, reached through the catalog and one resolver (section 4.1). Scores and ranks stay out. `catalyst_signal` is treated as data (a date and a count that serves the original "upcoming catalysts" and "milestone proximity" points). Still to check when seeding: each overlap row against the real columns.
2. **Stored snapshots.** I recommend storing `dossier_snapshot` rows, so the analysis layer reads a frozen, reproducible input for each date. The alternative is to build on demand, which is simpler but gives no record of what the analysis saw.
3. **Document retention.** Is it acceptable to change the production policy to keep documents, using object storage later?
4. **Correction rule** in section 8.4.
5. **An `asset` table** is proposed because pipeline data is per asset. The alternative is a `subject_key` only.
6. **Extending `ct_study_version`** with a `detail` column, rather than a new trial-detail table. This creates one extra version per study when it first runs.

## 12. Suggested build order (not started)

1. Catalog (`datapoint_def`) seeded from the field list, plus `pack_version`, `document`, `document_section`, `collection_run` and `llm_call`.
2. `observation`, `evidence` and the writer with the code-side checks, tested on one pack end to end (for example financing events).
3. Extensions to `sec_filing` and `ct_study_version`, and the API-only collectors (section 4).
4. `coverage_membership`, the daily diligence stage and the manual-run API.
5. `dossier_snapshot` builder and the three category payloads.
6. `observation_review` (needed when the UI arrives) and the library search view.
