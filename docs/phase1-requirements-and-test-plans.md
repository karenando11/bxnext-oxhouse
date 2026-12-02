# OxHouse Research: Phase 1 Requirements and Test Plans

Status: living document. Steps 0 to 18 are built, and Step 19's deployment files are written but have not run on a server (each step carries its own status line). Step 20's comparison tooling is built, but the 14-day run has not started.

This document turns the 24 Phase 1 steps (0 to 20, plus 11A, 11B and 13A) into Gherkin requirements with acceptance criteria, open items and test plans. It builds on the Phase 1 architecture and data model v6. Since v4, every company-page field is collected for every company in the universe each day, which is why FINRA short volume (11A) and Form 4 insider activity (11B) are Phase 1 steps. v5 consolidates storage to 23 tables (24 with `alert_state`, added in Step 17) (two metric tables become views, four explanatory tables become JSONB on their parent rows, reason codes become a list in code) and adds a rule that the API reads only one read model, the `company_page` view. The pipeline is one daily batch that starts at 06:00 US Eastern, Monday to Friday, and is meant to finish by 07:00 (Step 16). It replaces the earlier two-stage design (a 16:30 market stage and a 23:30 filings stage), and the batch checks the read model as its last step.

---

## How to read this document

- **Requirement:** a Gherkin `Feature` with scenarios. Each scenario is written to be directly automatable.
- **Acceptance criteria:** numbered checks (`A<step>.<n>`) that must all hold for the step to be done.
- **Open items:** questions or data we still need, each with the **default assumption** the build will use if unanswered.
- **Test plan:** a table of tests (`T<step>.<n>`) with level, data, and pass condition.

Test levels: **Unit** (pure code, no database, no network), **Integration** (database, no network), **Contract** (recorded responses from external sources), **E2E** (the whole batch), **Manual**.

---

## Fixture catalogue

| ID | Fixture | Contents | Status |
|---|---|---|---|
| F1 | `golden_export_2026-10-12.csv` | 1,053 companies, 87 columns: Finviz fields, runway, trial summary, catalyst fields, and every stored score for the pass at 2026-10-12 16:30 ET | Available |
| F2 | `edgar_runway_export_2026-10-14.csv` | 1,103 rows: cash, monthly burn, burn source, reported and recomputed runway, notes | Available |
| F3 | Nine fixture tickers | KTTA, RZLT, XBIT, YDES, APLM, SMMT, PACS, INDV, ALPS with composite, Cash Health and Milestone (see below) | Available |
| F4 | Reference workbook calculator example | Eight-peer cluster plus EXAMPLE-TICKER: Outlier 10 (clamped), Divergence 22.418, Recency 1.0, Composite 7.835 with Cash 7.2 and Milestone 8.5 | Available |
| F5 | Cached ClinicalTrials.gov studies | Studies for 86 tickers pulled live on 2026-10-13. Not identical to the 10-12 state | Available (held by the analyst) |
| F6 | Raw Finviz Elite CSV (view 151, `f=sec_healthcare`) | One unprocessed download | **To obtain** |
| F7 | Recorded SEC responses | `company_tickers.json`, `submissions`, `companyfacts` for KTTA, PACS, an IFRS filer (for example BNTX), a non-USD filer, a ticker with no CIK, a 10-K/A filer | **Recorded 2026-11-20** from the developer machine (the SEC did not block it): `company_tickers.json`, and submissions and companyfacts for KTTA, RZLT, XBIT, YDES, APLM, SMMT, PACS, ALPS and BNTX; INDV has no CIK. Covers a US filer, an IFRS filer in USD (APLM), a euro filer (BNTX), a filer with no XBRL facts (ALPS), a ticker with no CIK and 10-K/A, 10-Q/A, 20-F/A and 6-K/A filers. The files were removed from the repository afterwards (raw files are not to be kept locally); re-record with `scripts/record_fixtures.py` |
| F8 | `company_info_fields.xlsx` | Field list, sources, derivations, display formats | Available |
| F9 | ABEO research report (PDF) | Tile values and the data points the company-page API must serve | Available |
| F10 | Finviz column map | Internal key to Finviz header mapping (reference workbook, sheet "Finviz Column Map") | Available |
| F11 | Recorded FINRA short-volume files | Three consecutive trading days, a weekend date (no file), and a day with a universe ticker missing | **Recorded 2026-11-20**: three consecutive trading days (17 to 19 November 2026) and a Sunday, which FINRA answers with 403. The files were removed afterwards; re-record with the script. The "universe ticker missing" case needs no recording |
| F12 | Recorded Form 4 XML documents | An officer purchase, a sale under a 10b5-1 plan, a sale not under a plan, a multi-owner filing, a gift (code G), an amendment (4/A), and one that fails to parse | **Recorded 2026-11-20, partly**: 246 documents from RZLT, SMMT, XBIT, PACS, KTTA and APLM cover a purchase, planned and unplanned sales, gifts, option exercises, derivative-only filings and eleven 4/A amendments. **Still missing**: a multi-owner filing (none of the 246 has two reporting owners) and an unparseable document (the synthetic ones stand in). The files were removed afterwards; re-record with the script |

F3 expected values:

| Ticker | Composite | Cash Health | Milestone | Outlier | Recency | Divergence |
|---|---|---|---|---|---|---|
| KTTA | 8.4927 | 10.0 | 8.0 | 10 | 1.0 | 14.3 |
| RZLT | 7.6032 | 8.2 | 8.1 | 7.5 | 1.0 | 17.3 |
| XBIT | 7.5059 | 10.0 | 7.2 | 5.2 | 1.0 | 8.0 |
| YDES | 4.2500 | 2.5 | 3.0 | 10 | 0.75 | 10.4 |
| APLM | 4.2480 | 1.3 | 8.6 | 2.4 | 0.5 | 0.3 |
| SMMT | 4.2460 | 4.9 | 5.2 | 4.2 | 0.3 | 0.8 |
| PACS | 1.9104 | 0.8 | 3.0 | 2.9 | 0.3 | -2.0 |
| INDV | 1.8683 | 1.0 | 3.0 | 1.3 | 0.3 | 0.6 |
| ALPS | 1.6595 | 0.4 | 3.0 | 2.3 | 0.3 | -3.1 |

## Global requirements (apply to every step)

```gherkin
Feature: Cross-cutting engineering rules

  Scenario: Determinism
    Given identical stored inputs and an identical configuration version
    When a computation is run twice
    Then the outputs are identical to the last stored digit

  Scenario: No network in unit tests
    Given the unit test suite is running
    When any code attempts an outbound network connection
    Then the test fails

  Scenario: Idempotent loads
    Given a load has completed for a given source, scope and date
    When the same load runs again with the same content
    Then no duplicate rows are created

  Scenario: Every null has a reason
    Given any derived value is null
    Then a reason code from the fixed reason-code list is stored beside it

  Scenario: Units are explicit
    Given any stored numeric column
    Then its unit is documented in the model (market cap in USD millions, shares in millions,
         average volume in thousands of shares, percentages as plain numbers, money in USD)

  Scenario: Time conventions
    Given any stored timestamp
    Then it is timestamptz in UTC
    And market dates use the US Eastern trading date

  Scenario: One daily batch
    Given the batch starts at 06:00 US Eastern on weekdays (setting schedule.batch_start_et)
    Then every source is collected, the universe is scored, the default screen is run and the
         read model is checked in that one run
    And the data describes the last completed US trading day
    And the people using the tool see one consistent day until the next batch finishes

  Scenario: Universe-wide daily coverage
    Given the 55 fields of the company page (Appendix B)
    When the daily pipeline completes
    Then every field is collected or derived for every company in the universe, not only the screened names
    And deep collection of other sources applies only to the coverage list of about 80 companies
    And any field that cannot be filled carries a reason code

  Scenario: No user interface in Phase 1
    Given the product is used through a React frontend that is built later
    Then Phase 1 delivers the JSON API and no browser pages
    And every value a screen will show is served by the API, formatted where the report formats it
    And every endpoint requires sign-in and answers JSON, including its errors

  Scenario: API reads only the read model
    Given the API serves the screener table, the company page and the CSV export
    Then each reads only from the company_page read model
    And no API endpoint joins base tables per request
    And each page field is defined in exactly one place
```

Global acceptance criteria: **G1** ruff and unit tests pass in CI on every change. **G2** coverage of the scoring package is at least 90%. **G3** no secret appears in the repository or logs. **G4** every external call is recorded in `source_call`. **G5** all 55 page fields are collected or derived for every universe company each day (Appendix B). **G6** the API reads only the `company_page` read model, never the base tables (the read-time trial lists also read `ct_study_version`). **G7** Phase 1 has no user interface; the deliverable is the API, documented in `docs/api.md`. The Django project lives in `backend/`; test paths below are relative to it.

---

## Step 0: Project skeleton and CI

**Status: done** (commit 0b9d14e, restructured into `backend/` in 38d0314).

**Depends on:** none. **Size:** S.

```gherkin
Feature: Project skeleton and CI

  Scenario: Clean checkout builds
    Given a clean checkout of the repository
    When a developer runs the documented bootstrap command
    Then the Django project starts against a local PostgreSQL container
    And all migrations apply to an empty database

  Scenario: Continuous integration
    Given a pull request is opened
    When the CI workflow runs
    Then lint, type checks and unit tests run
    And the pull request cannot merge if any fail

  Scenario: Health endpoint
    Given the application is running
    When a client requests /healthz
    Then the response is 200
    And the body reports database connectivity and the current schema version

  Scenario: Configuration from environment
    Given no secrets are committed
    When the application starts without required environment variables
    Then it fails fast with a message naming the missing variable
```

**Acceptance criteria**
- A0.1 Bootstrap on a clean machine takes one documented command and under 10 minutes.
- A0.2 CI runs on every pull request and reports status.
- A0.3 `/healthz` returns 200 only when the database is reachable.
- A0.4 Settings are read from environment variables with a documented list.
- A0.5 The apps listed in the architecture exist as empty modules.

**Open items**
| Item | Default |
|---|---|
| Python minor version and dependency tool | Python 3.12, `uv` |
| Repository host and branch protection rules | GitHub, protected default branch |

**Test plan**
| ID | Level | Test | Pass condition |
|---|---|---|---|
| T0.1 | E2E | Fresh clone, bootstrap, `pytest` | Exit code 0 |
| T0.2 | Integration | Apply all migrations to empty DB, then `makemigrations --check` | No pending changes |
| T0.3 | Integration | GET `/healthz` with DB up, then with DB stopped | 200, then 503 |
| T0.4 | Unit | Start settings with each required variable removed | Named failure each time |
| T0.5 | Manual | Open a PR with a failing lint | Merge blocked |

---

## Step 1: Scoring, Outlier, Divergence and Recency

**Status: done** (commit 5cc1522; 70 new tests, 107 in total; code in `backend/scoring_engine/`, tests in `backend/tests/scoring_engine/`). **Depends on:** none. **Size:** M. Pure Python, no database.

```gherkin
Feature: Peer-relative scores (Outlier, Divergence, Recency)

  Background:
    Given the universe is the Finviz Elite export filtered to the Healthcare sector only (f=sec_healthcare)
    And peer groups are formed only from companies in that universe
    And the dimensions perf_ytd, perf_m, perf_w, rsi, inst_own, short_float and vol_m
    And the peer group key is "<industry>|<market cap bucket>"
    And buckets are Nano below 25, Micro below 100, Small below 500, otherwise Mid (market cap in USD millions)

  Scenario Outline: Market cap bucket
    Given a company with market cap <mcap>
    Then its bucket is <bucket>
    Examples:
      | mcap | bucket |
      | 14.95 | Nano |
      | 99.9 | Micro |
      | 307.94 | Small |
      | 1500 | Mid |
      | (missing) | ? |

  Scenario: Robust z-score
    Given a peer group of at least 10 companies with at least 5 values in a dimension
    When z is computed for a company
    Then z equals (value minus the group median) divided by the unscaled median absolute deviation
    And z is 0 when the deviation is 0

  Scenario: Sparse peer group
    Given a peer group with fewer than 10 companies
    Then Outlier is 7
    And Divergence is 0
    And Recency is 1.0

  Scenario: No usable dimensions
    Given a company in a non-sparse group with no usable dimension values
    Then Outlier is 5

  Scenario: Outlier
    Given z-scores for the available dimensions
    Then Outlier equals the square root of the mean of z squared, times 2.5, clamped to 0..10

  Scenario: Divergence
    Then Divergence equals the sum of z for perf_ytd, perf_m, perf_w, rsi and inst_own
    And plus 0.3 times the absolute z for short_float and vol_m, each only when its absolute z exceeds 1

  Scenario Outline: Recency
    Given |z_week| = <w>, |z_month| = <m>, |z_ytd| = <y>
    Then Recency is <recency>
    Examples:
      | w | m | y | recency |
      | 2.0 | 1.0 | 0.5 | 1.0 |
      | 0.5 | 2.0 | 1.0 | 0.75 |
      | 0.5 | 0.4 | 1.5 | 0.5 |
      | 0.5 | 0.4 | 0.3 | 0.3 |

  Scenario: Reference calculator example
    Given the eight-peer cluster and EXAMPLE-TICKER from the reference workbook
    Then Outlier is 10 (clamped), Divergence is 22.418 and Recency is 1.0

  Scenario: Peers come only from the healthcare universe
    Given the golden universe of 1,053 healthcare companies in 11 industries
    Then a company's peers are only the companies sharing its industry and market cap bucket
    And no non-healthcare company is ever a peer

  Scenario: Golden universe
    Given the 1,053 companies in the golden export
    When scores are computed over the whole universe
    Then every Outlier, Divergence and Recency matches the stored value
```

**Acceptance criteria**
- A1.1 1,053 of 1,053 rows match for all three scores (Outlier and Divergence to one decimal, Recency exactly).
- A1.2 The calculator example reproduces to three decimals.
- A1.3 The module imports no database or network code.
- A1.4 Full-universe computation takes under 2 seconds.
- A1.5 Round-half-up on the exact binary value: 1.25 displays as 1.3, 4.55 as 4.5; Recency 0.75 is not rounded.

**Open items**
| Item | Default |
|---|---|
| Recency value when a non-sparse company has no usable dimension | 0.3 (not exercised by the golden data) |
| Behaviour when industry is missing | Group key uses "Unknown" |
| Rules the golden data does not pin: `min_values` of 5, whether a group of exactly 10 is sparse, the no-data Outlier of 5 and Recency of 0.3 | Documentation values kept; recorded in the `TopologyConfig` docstring |
| The healthcare-only universe includes all 11 Finviz healthcare industries, not only biotech (594 of 1,053 are biotech; 114 of the 139 default-screen names are biotech) | No industry filter in the default screen. An industry filter is available as an optional screener control (to confirm) |

**Test plan**
| ID | Level | Test | Data | Pass condition |
|---|---|---|---|---|
| T1.1 | Unit | Bucket boundaries and missing market cap | table above | Exact |
| T1.2 | Unit | z-score with MAD 0, with fewer than 5 values | synthetic | z 0, dimension skipped |
| T1.3 | Unit | Sparse group defaults | synthetic group of 9 | 7, 0, 1.0 |
| T1.4 | Unit | Recency decision table | table above | Exact |
| T1.5 | Unit | Calculator example | F4 | Three-decimal match |
| T1.6 | Unit | Full golden regression | F1 | 1,053 of 1,053 |
| T1.7 | Unit | Rounding utility cases | 1.25, 4.55, 0.75, -0.05 | As specified |
| T1.8 | Unit | Import guard | module source | No DB or network imports |

---

## Step 2: Scoring, Cash Health

**Status: done** (code in `backend/scoring_engine/cash_health.py`, tests in `backend/tests/scoring_engine/`). **Depends on:** none. **Size:** M. Pure Python.

```gherkin
Feature: Cash Health score

  Background:
    Given the evaluation time "now"

  Scenario: Weighted blend of balance-sheet terms
    Given quick_ratio, cash_sh, price and td_eq are present
    Then each term is bucketed and averaged using weights 1.5, 1.0 and 0.8
    And quick ratio buckets are >=5:10, >=3:8, >=1.5:6, >=1:4, >=0.5:2, else 0
    And cash per share divided by price buckets are >=0.8:10, >=0.5:8, >=0.3:6, >=0.1:4, else 2
    And total debt to equity buckets are <=0.1:10, <=0.3:8, <=0.5:6, <=1:4, <=2:2, else 0

  Scenario: P/Cash fallback
    Given the total weight of available terms is below 1.5
    And pcash is present
    Then a P/Cash term with weight 1.0 is added
    And P/Cash buckets are <=2:9, <=5:7, <=10:5, <=20:3, else 1

  Scenario: No usable inputs
    Given no balance-sheet term is available
    Then the base score is 5

  Scenario Outline: Runway ceiling
    Given runway_months is <runway>
    Then the base score is capped at <cap>
    Examples:
      | runway | cap |
      | 3.06 | 3 |
      | 10.9 | 5 |
      | 15 | 7 |
      | 20 | none |

  Scenario Outline: Catalyst dampener with a clinical date
    Given a clinical catalyst date <months> months from now (30-day months, overdue counts as 0)
    Then the score is multiplied by <factor>
    Examples:
      | months | factor |
      | 0 | 1.0 |
      | 12 | 1.0 |
      | 12.1 | 0.8 |
      | 18.1 | 0.65 |
      | 24.1 | 0.5 |

  Scenario: Trial completion fallback date
    Given no clinical catalyst date
    And a next or latest trial completion date (month-only dates mean the 1st)
    And that date is not more than 90 days in the past
    Then the same month bands apply to that date

  Scenario: Lapsed fallback date with an active late-stage trial
    Given the fallback date is more than 90 days in the past or absent
    And at least one Phase 2 or Phase 3 trial is active
    Then the dampener factor is 1.0

  Scenario: No catalyst of any kind
    Given no usable date and no active Phase 2 or Phase 3 trial
    Then the dampener factor is 0.5

  Scenario Outline: Fixture tickers
    Given the stored inputs for <ticker>
    Then Cash Health displays as <score>
    Examples:
      | ticker | score | why |
      | KTTA | 10.0 | Phase 1 trial completes 2027-09, so the fallback date applies and factor is 1.0 |
      | SMMT | 4.9 | clinical date 2028-04-15 is 18.1 months out, factor 0.65 |
      | APLM | 1.3 | base 2.5, runway cap 3 does not bind, no catalyst date, factor 0.5, rounds half up |
      | YDES | 2.5 | runway 10.9 caps at 5, then factor 0.5 |
      | PACS | 0.8 | base about 1.5, no catalyst, factor 0.5 |

  Scenario: Golden universe
    Given the 1,053 companies in the golden export
    Then every Cash Health value matches the stored value
```

**Acceptance criteria**
- A2.1 1,053 of 1,053 golden rows match; the nine fixtures match.
- A2.2 Null inputs are skipped, never treated as zero.
- A2.3 The function takes plain inputs and a `now` value, with no hidden clock access.
- A2.4 The components (each term's score and weight, the cap, the factor and why) are returned alongside the score.

**Open items**
| Item | Default |
|---|---|
| Behaviour when price is missing or zero | Skip the cash-per-share term |
| Negative debt-to-equity or negative cash per share | Bucket by value (negative debt-to-equity lands in the best bucket); flag for review |
| Runway ceiling uses runway as filed (known quirk) | Kept for parity, switchable in Step 4 |

**Test plan**
| ID | Level | Test | Data | Pass condition |
|---|---|---|---|---|
| T2.1 | Unit | Each bucket boundary for the three terms | synthetic | Exact |
| T2.2 | Unit | P/Cash fallback trigger at weight 1.5 | synthetic | Added only below 1.5 |
| T2.3 | Unit | Runway ceiling table | table above | Exact |
| T2.4 | Unit | Dampener bands including boundaries 12, 18, 24 | table above | Exact |
| T2.5 | Unit | Lapsed fallback date and active-trial exemption | synthetic | Factor 1.0 vs 0.5 |
| T2.6 | Unit | Nine fixtures | F3 | Exact display values |
| T2.7 | Unit | Full golden regression | F1 | 1,053 of 1,053 |
| T2.8 | Unit | Missing price, negative equity | synthetic | As defaults, no exception |

---

## Step 3: Scoring, Milestone and Composite

**Status: done** (code in `backend/scoring_engine/milestone.py` and `composite.py`, tests in `backend/tests/scoring_engine/`). **Depends on:** Steps 1 and 2. **Size:** M. Pure Python.

```gherkin
Feature: Milestone and Composite

  Scenario: Floor when nothing qualifies
    Given no clinical date, no usable trial completion date and no active Phase 2 or Phase 3 trial
    Then Milestone is 3

  Scenario: Dated clinical readout
    Given a clinical catalyst date and phase
    Then a Phase 3 date scores time_decay(peak 10) at weight 3.0
    And any other phase scores time_decay(peak 9) at weight 2.0
    And time_decay is: <=0 days max(2, peak-5); <=30 max(3, peak-2); <=90 max(5, peak-1);
        <=180 max(7, peak-0.5); <=365 peak; <=540 max(4, peak-5); <=730 2; else 1

  Scenario: Overdue clinical date
    Given the clinical overdue flag is true
    Then the readout is treated as 1 day out regardless of how old the date is

  Scenario: Lapsed readout window
    Given a readout date in the past by less than 90 days and not flagged overdue
    Then it is treated as 1 day out
    But given it is more than 90 days in the past and not flagged overdue
    Then it still scores at the lowest decay value but does not count as an identified catalyst

  Scenario: Active trial counts
    Given active Phase 3 trials n3 and active Phase 2 trials n2
    Then Phase 3 contributes min(4*n3, 10) at weight 1.5 when n3 > 0
    And Phase 2 contributes min(3*n2, 9) at weight 1.0 when n2 > 0

  Scenario: Trial completion fallback
    Given no clinical date was scored
    And the next (else latest) trial completion date is in the future, or lapsed by less than 90 days
    Then it contributes time_decay(peak 9) at weight 1.0

  Scenario: Recruiting bonus
    Given the latest trial status is RECRUITING and at least one Phase 3 trial is active
    Then 7 at weight 0.5 is added

  Scenario Outline: Earnings proximity
    Given an earnings date <days> days from now (past dates count as 0 days)
    And a clinical date <was or was not> scored
    Then the score is <score> at weight <weight>
    Examples:
      | days | clinical date | score | weight |
      | 0 | scored | 10 | 1.0 |
      | -75 | scored | 10 | 1.0 |
      | 20 | not scored | 8 | 2.0 |
      | 100 | not scored | 2 | 2.0 |

  Scenario: Growth and volume terms
    Then eps_next buckets are >50:8, >20:6, >0:4, else 2 at weight 0.8
    And rel_vol buckets are >5:10, >3:8, >2:6, >1.5:4, else 2 at weight 0.5
    And eps_this buckets are >50:7, >20:5, >0:3, else 1 at weight 0.5
    And a null input is skipped

  Scenario Outline: Financing-needed boost
    Given runway_months and months to the next milestone date
    When runway is shorter than months to milestone
    Then the gap selects the boost
    Examples:
      | gap months | boost |
      | 12 or more | 3 |
      | 6 to under 12 | 2 |
      | 3 to under 6 | 1.5 |
      | under 3 | 1 |

  Scenario: Final blend
    Then Milestone equals the weighted average of all included terms plus the boost, clamped to 0..10

  Scenario: Composite
    Then Composite equals clamp(0.30*Cash + 0.35*Milestone + 0.15*Outlier
                               + 0.10*(Recency*10) + 0.10*clamp(Divergence*0.5, -2, 2), 0, 10)
    And it is computed from unrounded component values

  Scenario: APLM stress case
    Given APLM has no clinical date, an earnings date in the past, relative volume 0.08 and runway 3.06 months
    Then Milestone displays as 8.6 because the earnings term scores 10 at weight 2.0 and the boost is 3

  Scenario: Golden universe
    Given the 1,053 golden rows
    Then Milestone matches for the 621 rows that need no eps_this value
    And every remaining row is explained by some eps_this bucket, since the golden export has that column blank
    And Composite matches within rounding for all 1,053
```

**Acceptance criteria**
- A3.1 All 515 floor rows match; all 93 rows without an earnings date match.
- A3.2 621 rows match with `eps_this` absent; each of the 432 others is explained by some `eps_this` bucket (the export has the column blank).
- A3.3 Composite matches within 0.045 on all 1,053 rows (rounding tolerance).
- A3.4 The nine fixtures match.
- A3.5 Components are returned with the scores.

**Open items**
| Item | Default |
|---|---|
| Real `eps_this` values | Resolved: Finviz returns a percent string (for example `10.95%`); the parser stores the number, a blank is stored as null, and the EPS bands (>50, >20, >0) apply. Spot-checked against 15 real values, all matching the stored Milestone. Ingestion always reads the column |
| `now` definition | The batch's scheduled scoring time: 06:00 US Eastern on the run's day (a setting), not the wall-clock time, so a re-run later the same day gives identical scores |
| Stale earnings dates score 10 | Parity quirk, switchable in Step 4 |

**Test plan**
| ID | Level | Test | Data | Pass condition |
|---|---|---|---|---|
| T3.1 | Unit | Floor cases | synthetic and F1 | 515 of 515 |
| T3.2 | Unit | time_decay boundaries | days 0, 30, 90, 180, 365, 540, 730 | Exact |
| T3.3 | Unit | Overdue and lapsed windows | synthetic | As scenarios |
| T3.4 | Unit | Earnings table and clamp | table above | Exact |
| T3.5 | Unit | Boost table, including runway not shorter | synthetic | Exact |
| T3.6 | Unit | Rows without earnings date | F1 (93 rows) | 93 of 93 |
| T3.7 | Unit | Rows needing no `eps_this` | F1 | 621 of 621 |
| T3.8 | Unit | Remaining rows against `eps_this` buckets | F1 | Every row explained by some bucket |
| T3.9 | Unit | Composite formula | F1 | Within 0.045 on 1,053 |
| T3.10 | Unit | Nine fixtures | F3 | Exact |

---

## Step 4: Formula configuration and quirk switches

**Status: done for the pure-Python part** (code in `backend/scoring_engine/formula.py`, `effective_runway.py` and `score.py`, tests in `backend/tests/scoring_engine/`). The database table and its immutability trigger arrive with Step 5. **Depends on:** Steps 1 to 3. **Size:** S.

```gherkin
Feature: Versioned scoring configuration

  Scenario: Parity version
    Given the parity formula version
    When the golden suite runs
    Then every golden test passes unchanged

  Scenario: Configuration drives scoring
    Given a copy of the configuration with the Composite weight for Cash changed from 0.30 to 0.25
    When scores are recomputed
    Then Composite changes accordingly and component scores do not

  Scenario: Published versions are immutable
    Given a formula version has been used by a score run
    When someone edits it
    Then the edit is rejected and a new version is required

  Scenario: Invalid configuration
    Given a configuration with an unknown key or weights that are not numbers
    Then validation fails with a message naming the key

  Scenario Outline: Quirk switches
    Given the switch <switch> is turned off
    Then the behaviour becomes <behaviour>
    Examples:
      | switch | behaviour |
      | earnings_past_is_imminent | past earnings dates are skipped instead of scoring 10 |
      | runway_as_filed | runway used in the ceiling and boost is runway_months minus months since the balance-sheet date, floored at 0 |
      | ocf_ytd_naive_sum | year-to-date cash-flow facts are de-cumulated before burn is computed |
      | trial_burn_on_profitable | trial burn is ignored when operating cash flow is positive |
      | carry_forward | failed fetches null the input instead of carrying the last good value |
```

**Acceptance criteria**
- A4.1 Parity version reproduces the whole golden suite.
- A4.2 Every constant in Steps 1 to 3 is read from configuration.
- A4.3 Each switch has a test showing both behaviours. `earnings_past_is_imminent` and `runway_as_filed` are tested in Step 4; `ocf_ytd_naive_sum` and `trial_burn_on_profitable` are tested in Step 12 and `carry_forward` in Step 15, where those behaviours are implemented. Step 4 stores and validates all five.
- A4.4 A formula version used by a run cannot be modified (enforced by a database trigger, tested in `test_data_model.py` and `test_score_run.py`).

**Open items**
| Item | Default |
|---|---|
| Which switches are on in the first production version | Parity on for scoring quirks, carry-forward on |
| Who approves moving from parity to a fixed version | The product owner |
| Semantic validation (for example weights summing to 1) | Not enforced; only keys and types are validated |

**Test plan**
| ID | Level | Test | Pass condition |
|---|---|---|---|
| T4.1 | Unit | Golden suite under parity configuration | All pass |
| T4.2 | Unit | Alter each constant, confirm the right output moves | Only the expected output changes |
| T4.3 | Unit | Each switch both ways | As table |
| T4.4 | Unit | Schema validation with bad keys and types | Named errors |
| T4.5 | Integration | Edit a used version | Rejected by the database trigger |

---

## Step 5: Data model and migrations

**Status: done** (models in `backend/apps/*/models.py`, migrations beside them, tests in `backend/tests/test_data_model.py` and `test_read_views.py`). **Depends on:** Step 0. **Size:** M.

```gherkin
Feature: Phase 1 data model

  Scenario: Tables exist
    Given migrations are applied
    Then the 23 Phase 1 tables in the data model document exist with the specified columns
    And the views short_volume_metric, insider_metric_daily and company_page exist
    And no table exists for reason codes, pipeline steps, trial burn lines, catalyst candidates or peer group statistics

  Scenario: Natural keys are unique
    Then finviz_snapshot is unique on (company_id, as_of_date)
    And runway_calc is unique on (company_id, calc_date)
    And catalyst_signal is unique on (company_id, as_of_date)
    And sec_filing is unique on accession
    And ct_study_version is unique on (nct_id, content_hash)
    And score_result is unique on (score_run_id, company_id)
    And short_volume_daily is unique on (ticker_raw, trade_date, market)
    And sec_form4_filing is unique on accession

  Scenario: Only one current ticker
    Then ticker_history allows at most one open-ended row per ticker

  Scenario: Seed data
    Then default settings, the default screen definition and the parity formula version
         are present after migration
    And the reason codes are a fixed list in code, and a null stored with an unknown reason code is rejected

  Scenario: Explanatory detail lives on the parent row
    Then pipeline steps are stored in pipeline_run.steps
    And trial burn lines in runway_calc.trial_burn_lines
    And catalyst candidates in catalyst_signal.candidates
    And peer group statistics in score_run.peer_group_stats

  Scenario: Metric views
    Given short-volume days and Form 4 rows are loaded
    Then short_volume_metric and insider_metric_daily return the same values as the stored-metric formulas
    And a missed day yields the earlier data with age_days and is_stale set

  Scenario: Query performance
    Given a loaded golden day
    When the screener query runs with default filters
    Then it returns in under 100 milliseconds
```

**Acceptance criteria**
- A5.1 Migrations apply and reverse cleanly on an empty database.
- A5.2 Every unique constraint and foreign key is enforced by the database.
- A5.3 Seeds load idempotently.
- A5.4 Units are documented in model docstrings or field help text.
- A5.5 Indexes exist for the screener and company page queries.
- A5.6 The three views exist and return correct results on the golden day and on loaded fixtures.

**Open items**
| Item | Default |
|---|---|
| One schema with app-prefixed tables (versus several schemas) | One schema; a separate restricted schema only when positions arrive |
| Array columns versus child tables for reason codes | PostgreSQL arrays; codes themselves are a list in code |
| `company_page` as a view or a materialised table | **Decided: a plain view (O25).** It reads the latest completed score run, so nothing needs refreshing; the batch checks inside its transaction that the view serves every scored company. A materialised view stays an option if request speed ever needs it (the live page took 129 ms) |
| Per-field reasons on `company_page` | `field_meta` carries as-of dates, ages and reason codes per source group; per-field reasons are filled in as the collectors (Steps 10 to 14) populate each field |
| "Stale" for short volume | More than 5 weekdays since the latest trading day with data; market holidays are not modelled |
| Amendments of Form 4 filings | A nullable `amends_accession` column on `sec_form4_filing` links a 4/A to the filing it replaces; the insider view drops the original only when the amendment parsed |
| Adding a reason code | Needs a migration, because the database check constraints are generated from the list in code |

**Test plan**
| ID | Level | Test | Pass condition |
|---|---|---|---|
| T5.1 | Integration | Migrate up, down, up | Clean |
| T5.2 | Integration | Insert a duplicate for each unique key | Database error each time |
| T5.3 | Integration | Insert a second open ticker | Database error |
| T5.4 | Integration | Seed counts and idempotent re-run | As expected, no duplicates |
| T5.5 | Integration | Explain plan on the screener query over 1,053 rows | Uses indexes, under 100 ms |
| T5.6 | Unit | Factories create valid objects for every model | No errors |
| T5.7 | Integration | Metric views against a hand calculation on synthetic rows | Equal to the stored-metric formulas |
| T5.8 | Integration | Unknown reason code on a null | Rejected |

---

## Step 6: Golden-data loader

**Status: done** (`backend/apps/platform/golden.py` and the `load_golden` command; tests in `backend/tests/test_golden_loader.py`). **Depends on:** Step 5. **Size:** S.

```gherkin
Feature: Load a golden day into the database

  Scenario: Load the golden export
    Given the golden export file
    When the loader runs
    Then companies and ticker history exist for all 1,053 rows
    And a finviz_snapshot exists per company for 2026-10-12
    And a runway_calc and catalyst_signal exist per company where the file has values
    And a source_call row with feed "fixture" records the origin

  Scenario: Runway export overlay
    Given the runway export
    When the overlay loader runs
    Then runway_calc rows gain cash, monthly burn, burn source and notes

  Scenario: Idempotent
    When the loader runs twice
    Then row counts are unchanged

  Scenario: Fixture data is never mistaken for production
    Then every loaded row is traceable to the fixture source_call
    And the API marks its responses as fixture data (`is_fixture`) when the latest run is a fixture run

  Scenario: Missing values
    Given a blank value in the export
    Then the stored value is NULL, never zero

  Scenario: Fields the golden export does not contain
    Given the golden export has no FINRA short volume, Form 4 or trial-list data
    When the loader runs
    Then those page fields are stored as NULL with the reason "fixture_not_available"
```

**Acceptance criteria**
- A6.1 1,053 companies and snapshots load.
- A6.2 Reading back the loaded values equals the file for every mapped column.
- A6.3 Re-running changes nothing.
- A6.4 Fixture rows are marked and the API says so: `/healthz` reports `data_source` as `fixture`, `live` or `none`, and the `company_page` view carries `is_fixture`, which the screener and company-page responses return.
- A6.5 Every page field the export cannot supply is NULL with reason `fixture_not_available`.

**Open items**
| Item | Default |
|---|---|
| Page fields 15 to 17 (short volume), 34 to 39 (insider) and 52 to 55 (trial lists) are absent from the golden file | NULL with reason `fixture_not_available`; recorded fixtures F11 and F12 fill them in Steps 11A and 11B |
| The golden file lacks per-study lists and balance-sheet dates | Those columns stay NULL; the company page trial list is empty for fixtures |
| Whether the fixture files may be committed (they contain licensed Finviz-derived data) | Kept out of the repository; fetched from private storage in CI |
| The runway export is dated 2026-10-14, two days after the golden day | Its cash, burn, source and notes are overlaid on the golden day's runway rows; the stored `runway_months` stays the golden day's value, so cash divided by burn can differ slightly from it. The arithmetic check against the export itself is Step 12 |
| The export has no balance-sheet dates | `cash_end_date` stays NULL; `calc_date` is the export's runway as-of date |
| The export has no sector column | Sector is stored as "Healthcare", since the export is the `sec_healthcare` universe |
| Two securities of one issuer share a CIK (for example MMED and MMEDV) | CIK is no longer unique on `company`; each listed security is its own company |

**Test plan**
| ID | Level | Test | Pass condition |
|---|---|---|---|
| T6.1 | Integration | Load, count rows | 1,053 in each table |
| T6.2 | Integration | Round-trip every column against the file | Equal |
| T6.3 | Integration | Load twice | No change |
| T6.4 | Integration | Blank cells | NULL |
| T6.5 | Integration | Overlay runway export | 995 rows with cash and burn: the export has 1,040 such rows, but 45 are tickers outside the 1,053-company universe |
| T6.6 | Integration | Page fields absent from the export | NULL with reason `fixture_not_available` for all 1,053 companies |

---

## Step 7: Score run service

**Status: done** (`backend/apps/scoring/service.py` and the `score_day` command; tests in `backend/tests/test_score_run.py`). **Depends on:** Steps 4, 5, 6. **Size:** M.

```gherkin
Feature: Scoring a day from stored data

  Scenario: Reproduce the golden day
    Given the golden day is loaded
    When a score run is executed for 2026-10-12 with the parity formula
    Then score_result holds 1,053 rows matching the stored scores

  Scenario: Records what it used
    Then each score_result stores the exact inputs dictionary, the components, and links to the
         runway_calc and catalyst_signal rows used
    And score_run.peer_group_stats holds the median, deviation and count for every group and dimension

  Scenario: Deterministic
    When the run is executed twice
    Then both runs produce identical score_result values

  Scenario: Atomic
    Given an error occurs mid-run
    Then no partial score_result rows are visible
    And the run is recorded as failed with the error

  Scenario: History is kept
    When a second run is executed for the same day
    Then the first run is kept and marked superseded
    And readers use the latest completed run
```

**Acceptance criteria**
- A7.1 Cash Health, Outlier, Divergence and Recency match the golden file for all 1,053 rows. Milestone and Composite match for the rows that do not depend on `eps_this` (at least 621), because the export has that column blank; the other rows are covered by the Step 3 bucket test.
- A7.2 Two runs give identical results.
- A7.3 A forced failure leaves no visible partial run.
- A7.4 A full-universe run completes in under 10 seconds.
- A7.5 `inputs` and `components` JSON are stored and non-empty for every row.

**Open items**
| Item | Default |
|---|---|
| Keep superseded runs forever | Yes, with optional pruning of non-candidate JSON after a retention window |
| Which runway and catalyst rows a run uses | The latest rows dated on or before the day, with no staleness check; Step 15 adds the fresh, carried-forward and expired resolution and fills `carried_inputs` |
| The scorer's "now" | The batch passes its scheduled start (06:00 US Eastern on the run date, setting `schedule.batch_start_et`). When a caller gives none (for example `score_day`), a day that was scored before is scored again at the same time, so a manual re-run reproduces the batch's numbers; a day never scored gets 06:00 on the next trading day. The golden-day tests pass 16:30 US Eastern explicitly, the old system's snapshot time |
| Run statuses | `running`, `complete`, `superseded` (a later complete run for the same day exists) and `failed` (with `error_text`); readers use the latest `complete` run |

**Test plan**
| ID | Level | Test | Pass condition |
|---|---|---|---|
| T7.1 | Integration | Full golden regression through the database | 1,053 of 1,053 for the four scores that do not depend on `eps_this`; Milestone and Composite for at least 621 |
| T7.2 | Integration | Run twice and diff | Identical |
| T7.3 | Integration | Inject an exception at row 500 | No partial rows, failed status |
| T7.4 | Integration | Peer stats equal Step 1 intermediate values | Equal |
| T7.5 | Integration | Second run supersedes first | Reader returns latest |
| T7.6 | Integration | Timing | Under 10 seconds |

---

## Step 8: Screener service

**Status: done** (`backend/apps/screener/filters.py`, `service.py` and the `screen_day` command; tests in `backend/tests/test_screener_filters.py` and `test_screener_service.py`). **Depends on:** Step 7. **Size:** M.

```gherkin
Feature: Screening and the funnel

  Background:
    Given the default filters: market cap 75 to 1,000 (USD millions), price at least 1.00,
          average volume at least 50 (thousands of shares), shares outstanding at most 500 (millions),
          composite at least 5, outlier floor 0, include sparse groups true

  Scenario: Default screen on the golden day
    When the default screen runs
    Then the composite filter alone passes 339 companies
    And all filters together pass 139 companies

  Scenario Outline: Composite floor sensitivity
    Given all other default filters
    When the composite floor is <floor>
    Then <count> companies pass
    Examples:
      | floor | count |
      | 5.0 | 139 |
      | 5.5 | 88 |
      | 5.75 | 62 |
      | 6.0 | 46 |

  Scenario: Every failing filter is reported
    Given a company fails both the price and volume filters
    Then its excluded reasons list both

  Scenario: Missing values
    Given a company has no market cap
    Then it is excluded with reason "mcap_missing"

  Scenario: Ranking
    Then passing companies are ordered by composite descending, ties by ticker

  Scenario: Sparse groups excluded
    Given include sparse is false
    Then companies in sparse peer groups are excluded with reason "sparse_group"

  Scenario: Near the line
    Then a near-the-line list shows companies that fail exactly one filter,
         or pass all others and sit within 0.5 below the composite floor

  Scenario: Funnel events
    Given yesterday's and today's default screens
    Then funnel_event records each company that entered or left with the reason
```

**Acceptance criteria**
- A8.1 339 composite-only and 139 all-filters on the golden day.
- A8.2 The sensitivity table holds.
- A8.3 Every excluded company lists all failed filters.
- A8.4 Ad-hoc filters are computed from stored scores without recomputing scores.
- A8.5 Funnel events are correct for two synthetic consecutive days.

**Open items**
| Item | Default |
|---|---|
| Null handling for filter fields | Excluded, with `<field>_missing` (to confirm). A filter set to null is switched off and raises no reason |
| Reason codes of failed filters | `mcap_min`, `mcap_max`, `price_min`, `avg_vol_min`, `shares_outstanding_max`, `composite_floor`, `outlier_floor`, `sparse_group`; missing values give `mcap_missing`, `price_missing`, `avg_vol_missing`, `shares_outstanding_missing`. A missing market cap gives one reason, not two |
| Golden-day counts | The counts 339, 139, 88, 62 and 46 are reproduced from the stored composite. Scored without `eps_this` (blank in the export), our own composite passes 145 names on the default screen instead of 139, so the golden tests put the stored composite back before screening |
| Funnel events | Recorded only when a company enters or leaves the passed list (including joining or leaving the universe); states are `passed`, `excluded` and `absent`; the first day has no events |
| Near-the-line | Companies failing exactly one filter. A company failing only the composite floor counts only when it is within 0.5 below it; any other single failure always counts |
| Near-the-line definition | As in the scenario, configurable |
| Composite floor default: 5 gives about 139; about 5.6 gives about 80 | 5, adjustable |
| Average volume unit confirmed as thousands | Assumed |

**Test plan**
| ID | Level | Test | Data | Pass condition |
|---|---|---|---|---|
| T8.1 | Integration | Default screen counts | golden day | 339 and 139 |
| T8.2 | Integration | Floor sensitivity | golden day | 139, 88, 62, 46 |
| T8.3 | Unit | Multi-failure reasons | synthetic | Both listed |
| T8.4 | Unit | Null field handling | synthetic | Reason codes as specified |
| T8.5 | Integration | Ordering and ties | golden day | Stable, deterministic |
| T8.6 | Integration | Funnel diff of two synthetic days | synthetic | Correct entered and left sets |
| T8.7 | Integration | Near-the-line list | golden day | Matches hand-computed sample |

---

## Step 9: Screener API

**Status: done** (code in `backend/apps/web/`, documented in `docs/api.md`; tests in `backend/tests/test_screener_api.py`). Phase 1 has no user interface: this step delivers the JSON endpoints a React frontend, built later, will call. **Depends on:** Step 8. **Size:** M.

```gherkin
Feature: Screener API

  Scenario: Default response
    Given a signed-in client
    When it requests the screener
    Then the default filters are applied
    And the response lists the passing companies ranked by composite with ticker, company,
        industry, market cap, price, composite, Cash Health, Milestone, Outlier, peer group, next catalyst and runway
    And it carries the filters used, the counts and the freshness of the data

  Scenario: Filters as parameters
    When the client sends any filter as a query parameter
    Then the response is recomputed from the read model in memory within 500 milliseconds
    And an invalid value is rejected with an error naming the parameter

  Scenario: Why excluded
    Given the client asks about an excluded ticker
    Then the response lists every filter it failed with the actual value and the threshold

  Scenario: Saved screens
    When the client saves the current filters under a name
    Then it can list and load the screen later

  Scenario: Funnel and near the line
    Then the client can request a funnel log showing who entered and left, and a near-the-line list

  Scenario: CSV export
    Then the same rows can be downloaded as CSV

  Scenario: Data freshness
    Given the latest score run is more than 3 days old
    Then the response marks the data stale and carries a message stating the age

  Scenario: Authentication
    Given an anonymous client
    Then every endpoint answers 401 with the sign-in URL
```

**Acceptance criteria**
- A9.1 On the golden day the default response lists 139 companies.
- A9.2 A filter change returns in under 500 ms on the golden day.
- A9.3 Why-excluded works for any ticker in the universe.
- A9.4 Saved screens persist.
- A9.5 All endpoints require sign-in.
- A9.6 The CSV export is available.
- A9.7 The table and the CSV export read only the `company_page` read model.

**Open items**
| Item | Default |
|---|---|
| Anonymous requests | The API answers 401 with the sign-in URL; the frontend sends the user to its sign-in screen |
| Sign-in | Session cookie with CSRF protection; no rate limit on login attempts yet |
| Freshness | The message comes from the API (`stale_banner`), using the `stale.snapshot_days` setting (default 3) |
| Golden-day count | 139 rows needs the stored composite, because the golden export has `eps_this` blank (see Step 8) |
| Saved screens per user or shared | Shared, with owner recorded |
| CSV export | Include |

**Test plan**
| ID | Level | Test | Pass condition |
|---|---|---|---|
| T9.1 | Integration | Client request with default filters | 139 rows |
| T9.2 | Integration | Request for each filter change | Correct counts, under 500 ms |
| T9.3 | Integration | Why-excluded for 5 sample tickers | Reasons and values correct |
| T9.4 | Integration | Save and reload a screen | Equal filters |
| T9.5 | Integration | Anonymous access | 401 with the sign-in URL on every endpoint |

---

## Step 10: Finviz ingestion

**Status: built, and checked against one real download on 2026-11-18** (1,054 companies loaded into a local database with every data-quality check passing; the real file is kept out of the repository). Code is in `backend/apps/marketdata/finviz/` (column map, parser, download client, ingestion service) and `backend/apps/marketdata/storage.py`; the commands are `ingest_finviz` and `finviz_contract_check`; tests are `backend/tests/test_finviz_parser.py`, `test_finviz_client.py` and `test_finviz_ingest.py`. The tests in `test_finviz_real_export.py` read the saved real file and are skipped when it is absent. **Depends on:** Step 5. **Size:** M.

```gherkin
Feature: Daily Finviz snapshot

  Scenario: Download and store
    Given a valid Finviz Elite token
    And the export URL uses view 151 and the filter f=sec_healthcare, both read from settings
    When the daily batch runs
    Then the CSV is downloaded, stored unchanged in object storage with its hash,
         and a source_call row records the result and the filter used

  Scenario: Universe definition changes are visible
    Given the sector filter or view number in settings is changed
    Then the change is recorded and the next data-quality check compares the row count to the previous run

  Scenario Outline: Parsing
    Given a cell <raw>
    Then it is stored as <stored>
    Examples:
      | raw | stored |
      | "12.4%" | 12.4 |
      | "-" | NULL |
      | "$1,234.5M" | 1234.5 |
      | "" | NULL |

  Scenario: Column mapping
    Then each CSV header maps to its internal key per the Finviz column map
    And company, sector, industry and earnings date are kept as text
    And the earnings date is also parsed into a date when it matches M/D/YYYY

  Scenario: All requested columns are stored
    Given the export requests the 50 columns listed in the Finviz column map
    Then every column is stored on finviz_snapshot, including those the scores do not use

  Scenario: Duplicate headers
    Given the 52-week high and low columns each appear twice under the same header
    Then the columns are read by position, not by header name

  Scenario: Companies and tickers
    Given a ticker not seen before
    Then a company and an open ticker_history row are created
    And given a known company whose industry changed, the change is recorded
    And given a company absent from today's file, its last_seen_date is not advanced

  Scenario: Whole-universe blank column
    Given a column is blank for every company
    Then a data_quality_check fails for that column
    And an alert is raised

  Scenario: Row count anomaly
    Given today's row count differs from the previous run by more than 20 percent
    Then a data_quality_check fails

  Scenario: Re-download of identical content
    Given the file hash equals a stored hash for the same date
    Then no duplicate snapshot rows are created

  Scenario: Download failure
    Given the download fails after three attempts
    Then the download step fails, the failure is recorded, and an alert is raised
    And the batch skips scoring and carries on collecting the other sources (Step 16)
```

**Acceptance criteria**
- A10.1 A raw sample file parses to the expected rows with correct units.
- A10.2 `-` and blanks become NULL, never zero.
- A10.3 A blank column across the universe fails a check (the `eps_this` case).
- A10.4 Identical re-downloads are idempotent.
- A10.5 A failed download fails the batch's Finviz step, skips scoring and alerts.
- A10.6 The token is read from a secret and never logged.
- A10.7 All 50 columns are stored for every row; the duplicate headers are resolved by position. Of the repeated headers, the occurrence whose values carry percent signs is used for percent columns, and the others are kept under `extras`. Proven on synthetic files; to be proven on the real file.

**Open items**
| Item | Default |
|---|---|
| A raw Finviz CSV sample (F6) | Still needed. `python manage.py finviz_contract_check --save backend/tests/fixtures/private/finviz_raw.csv` downloads one with `FINVIZ_AUTH_TOKEN`, writes nothing to the database, and prints how every header lined up |
| The column map (header texts per field, 50 columns) | Confirmed on the real download: all 50 fields matched. One correction was needed (the price-to-cash header is `P/Cash`; `P/C` stays as an alias). Still to compare with the reference workbook's "Finviz Column Map" sheet (F10) |
| The `c=` column parameter of the export URL | Not set. The account's saved view 151 returns 151 columns (101 not in the map), so the unused ones are not stored (`finviz.store_extras`, default off). Setting `finviz.columns` to the 50 column ids would make the request smaller and self-contained |
| Units of cells without a K, M, B or T suffix | Confirmed on the real download: market cap and shares arrive in millions and average volume in thousands, with no suffix; percent columns carry a % sign, and the 52-week columns are percent distances. The export has no repeated headers (those came from the old system's own request), though the parser still handles them |
| Alerts | A failed step or a failed check is stored (a failed `data_quality_check`, a failed `source_call`) and logged as an error. Sending the email is Step 17 |
| A failed data-quality check | The load stands and the run is marked `partial`; the download and format failures fail the step. Step 16 decides: a failed row-count check or a blank column among the scoring inputs stops scoring; any other failed check lets scoring proceed with the run marked `partial` |
| Row-count comparison | Against the latest earlier day that has snapshots (which can be the fixture day), more than the `finviz.row_count_change_alert_pct` setting (20) fails |
| Industry changes | The company's industry is updated and the change is stored in the `industry_changes` check detail; there is no history table, but every day's snapshot keeps its `industry_raw` |
| Raw file storage | **Development**: local disk under `RAW_STORAGE_DIR` (default `backend/var/raw`, git-ignored), keyed by day and content hash. **Production: no raw files are kept** (decided 2026-11-20, replacing the earlier object-store plan): `RAW_STORAGE_BACKEND` defaults to `none` when `DJANGO_DEBUG` is off, `source_call` keeps the hash, size and status with an empty `storage_uri`, and `local` is refused in production. Consequence: a parsing bug is repaired by downloading again from the source, and the SEC ticker file is fetched on every run |
| The two Finviz columns both headed "52-Week High" and "52-Week Low" | `w52h` and `w52l` store percent distance |
| Finviz terms on storing daily history and on AI processing | To be checked before Phase 4; storage proceeds |
| How ADRs and foreign listings are identified | Name patterns plus country field when present |

**Test plan**
| ID | Level | Test | Data | Pass condition |
|---|---|---|---|---|
| T10.1 | Unit | Cell parsing table | synthetic | Exact |
| T10.2 | Contract | Full parse of the raw CSV | F6 | Row and column counts match; spot-check 10 tickers. Pending the real file; passes on a synthetic export of all 50 columns |
| T10.3 | Integration | Blank column check | F6 with a column blanked | Check fails, alert queued |
| T10.4 | Integration | Row count anomaly | synthetic | Fails at 21 percent change |
| T10.5 | Integration | Same file twice | F6 | No duplicate rows |
| T10.6 | Integration | Forced HTTP failure | mocked | Three attempts, step fails, scoring skipped |
| T10.7 | Unit | Log scan | CI | Token never appears |
| T10.8 | Contract | All 50 columns stored | F6 | 50 of 50 columns present for every row |
| T10.9 | Unit | Duplicate headers | synthetic header row | Values land in the correct positional columns |

---

## Step 11: SEC collectors

**Depends on:** Step 5. **Size:** L.

```gherkin
Feature: SEC EDGAR collection

  Scenario: Declared user agent
    Then every SEC request sends the configured User-Agent

  Scenario: Throttling
    When many requests are made across companyfacts, submissions and Form 4 documents
    Then one shared limiter keeps consecutive requests at least 110 milliseconds apart
    And no collector has a limiter of its own

  Scenario: Retries
    Given a 429 or 5xx response
    Then the request is retried up to three times with exponential backoff
    And the final outcome is recorded in source_call

  Scenario: Ticker to CIK
    Given company_tickers.json
    Then each ticker resolves to a ten-digit CIK, cached for the day
    And a ticker with no CIK is recorded as skipped with reason "no_cik"

  Scenario: Filing discovery
    Given the submissions feed for a CIK
    Then 10-K, 10-Q, 20-F, 6-K and their amendments are stored in sec_filing
    And a new filing since the last run marks the company for a facts refresh
    And new Form 4 entries are handed to the Form 4 collector (Step 11B)

  Scenario: Facts refresh
    Given a company with a new filing or no stored facts
    When companyfacts is fetched
    Then only allow-listed tags are stored in sec_fact with accession, filed date and period
    And us-gaap is read first and ifrs-full only if us-gaap has nothing
    And only USD values are stored, otherwise the reason is "non_usd_only"

  Scenario: Unchanged payload
    Given the response hash equals the stored hash
    Then nothing is reloaded

  Scenario: Failure isolation
    Given one company's fetch fails
    Then other companies continue and the failure is recorded with a reason
```

**Acceptance criteria**
- A11.1 Recorded responses for the six sample cases load as specified.
- A11.2 Throttle and retry behaviour are covered by tests with a fake clock.
- A11.3 Amended filings are detected.
- A11.4 Reloading the same payload creates no duplicate facts.
- A11.5 No company failure stops the run.
- A11.6 Facts, submissions and Form 4 requests share one limiter; a test interleaves all three and still sees gaps of at least 110 ms.

**Open items**
| Item | Default |
|---|---|
| Contact details for the User-Agent | A shared team address supplied through configuration |
| SEC nightly bulk archives instead of per-ticker calls | Per-ticker with change detection first; evaluate bulk if volume requires |
| Final allow-list of tags (cash, short-term investments, operating cash flow, R&D, revenue) | Tags from the other system's documented lists |
| Run from the production IP; the analyst's shared IP was blocked | Fixtures were recorded from the developer machine without a block. The production host's IP is still to be confirmed on its first run |
| Built (Step 11) | `apps/sec/client.py` (one client, one shared limiter, retries), `parsing.py`, `collector.py`, command `collect_sec`. Tested on **synthetic** responses shaped like the six F7 cases; replace them with the recordings when F7 exists |
| Where the User-Agent comes from | Environment variable `SEC_USER_AGENT`, read at call time; a missing value stops the stage and is recorded as a failed check |
| When companyfacts is fetched | A new stored filing, no history for the CIK, or the last attempt failed. A filer whose last result was `no_companyfacts` (404) or `non_usd_only` is not asked again until it files something |
| Older filings | Only the submissions feed's `recent` block is read; the older `files` pages are not |
| Form 4 hand-off | New 4 and 4/A accessions are returned on the result and passed to an optional `form4_handler`; nothing is stored for them until Step 11B |
| Tag allow-list | Cash, short-term investments, operating cash flow, R&D and revenue tags for `us-gaap`, and the matching `ifrs-full` tags, in `apps/sec/parsing.py`; still to be confirmed against the other system's lists |

**Test plan**
| ID | Level | Test | Data | Pass condition |
|---|---|---|---|---|
| T11.1 | Unit | Throttle with fake clock | synthetic | Gap at least 110 ms |
| T11.2 | Unit | Retry and backoff | mocked 429, 503 | Three attempts then failure recorded |
| T11.3 | Contract | Six sample companies | F7 | Filings and facts as expected |
| T11.4 | Contract | IFRS filer uses ifrs-full tags | F7 | Facts stored under ifrs-full |
| T11.5 | Contract | Non-USD filer | F7 | No facts, reason `non_usd_only` |
| T11.6 | Contract | 10-K/A detection | F7 | `is_amendment` true |
| T11.7 | Integration | Reload same payload | F7 | No new rows |
| T11.8 | Integration | One failing company | mocked | Others complete |
| T11.9 | Unit | Shared limiter across three request types | fake clock | Gap at least 110 ms between any two requests |

---

## Step 11A: FINRA short-volume collector and metrics

**Depends on:** Step 5. **Size:** S. Part of the universe-wide daily batch.

```gherkin
Feature: FINRA Reg SHO daily short volume

  Scenario: Daily file
    Given the FINRA consolidated short-volume file for a trading date
    When the daily batch runs
    Then the file is downloaded once, stored unchanged in object storage with its hash,
         and a source_call row records the result

  Scenario: First-run backfill
    Given no short-volume history exists
    Then the files for the previous 45 calendar days are fetched

  Scenario: Non-trading days
    Given FINRA has no file for a date (weekend or market holiday)
    Then the date is recorded as "no_file_for_date" and is not treated as a failure

  Scenario: Universe filter
    Then only rows for universe tickers are stored in short_volume_daily
    And a universe ticker missing from a day's file gets reason "not_in_finra_file"

  Scenario: Latest ratio
    Given 600 short volume and 1,000 total volume on the latest trading day with data
    Then latest_ratio is 0.6000 (stored as 0 to 1 at four decimals)

  Scenario Outline: Trend and change
    Given the mean daily ratio over the last 5 trading days is <avg5>
    And the mean daily ratio over the last 30 trading days is <avg30>
    Then delta_pts is <delta> and the trend is <trend>
    Examples:
      | avg5 | avg30 | delta | trend |
      | 0.55 | 0.50 | 5.0 | rising |
      | 0.48 | 0.50 | -2.0 | falling |
      | 0.50 | 0.50 | 0.0 | flat |

  Scenario: The 30-day window includes the 5 recent days
    Then the 30-day mean is taken over the last 30 trading days, including the latest 5

  Scenario: Insufficient history
    Given fewer than 5 trading days of data
    Then the metrics are null with reason "insufficient_history"

  Scenario: Failure and carry-forward
    Given the download fails after three attempts
    Then the failure is recorded
    And the short_volume_metric view uses the latest stored trading days
    And age_days reports how old they are and is_stale is true after the maximum age

  Scenario: Metrics are a view
    Then short_volume_metric is a database view over short_volume_daily, not a stored table
    And the same SQL runs as a function of as_of_date for past dates

  Scenario: Idempotent
    When the same date is loaded twice
    Then no duplicate rows are created
```

**Acceptance criteria**
- A11A.1 Recorded files for three consecutive trading days produce the expected rows and metrics.
- A11A.2 Weekend and holiday dates are recorded without raising a failure.
- A11A.3 Ratio, delta and trend match the formulas (delta to 1e-9).
- A11A.4 Reloading a date creates no duplicates.
- A11A.5 A failure here never blocks scoring.
- A11A.6 The first run fetches 45 calendar days of files.
- A11A.7 The API's short-selling block carries the label "short volume, not short interest".
- A11A.8 The metric view returns the same results as the formulas for any past date.

**Open items**
| Item | Default |
|---|---|
| When FINRA publishes each day's file | Fetched in the 06:00 batch, when the previous trading day's file is expected to exist (to confirm on the first real run); a missing file is retried on the next batch |
| Ticker format differences between FINRA and Finviz (share classes, punctuation) | Normalise both sides; unmatched tickers get `not_in_finra_file` |
| Maximum carry-forward age | 5 trading days |
| Whether to store the short-exempt volume | Stored, not displayed |
| Built (Step 11A) | `apps/marketdata/finra/` (client, parser, ingest) and the command `collect_short_volume`. The metric view and function already existed from Step 5. Tested on **synthetic** files; replace them with the F11 recordings when they exist |
| Which dates are fetched | The previous 45 calendar days on the first run (no short-volume rows and no loaded FINRA call); afterwards the previous 7 days that are not loaded. The run's own date is never fetched. A weekend is recorded once without a request |
| How FINRA signals "no file" | **Confirmed**: a Sunday answered 403. 404 is treated the same, and both become `no_file_for_date`. Risk: a real block would look the same |
| Fractional volumes | **Found in the real files**: 96% of rows carry fractions (`637633.605702`). Volumes are rounded half up to whole shares on load (the columns are integers); the effect on a ratio is far below four decimals. Storing the exact values would need a column change and a migration |
| Case-sensitive symbols | **Found in the real files**: `BCpC` and `BCPC` are different securities. Symbols are kept as written and a symbol with a lowercase letter only matches an identical ticker, never the punctuation-stripped one |
| Where `not_in_finra_file` is recorded | Per loaded date, in the `finra_universe_coverage` check's detail (status `warn`; `fail` if none of the universe is in the file). A company with no stored days has no metric row, and the company page already reports `not_in_finra_file` for it |
| Ticker matching | Exact symbol first, then with punctuation removed (`BRK.B` matches `BRK-B`). Two universe tickers that become the same after removing punctuation are only matched exactly |
| Bad rows and bad files | A row that cannot be read is skipped and counted (`finra_malformed_rows`, `warn`); a wrong header or no readable row fails that date with `parse_error` (`finra_format`, `fail`). Download failures after three attempts give a `warn` check, because Step 16 decides what blocks |

**Test plan**
| ID | Level | Test | Data | Pass condition |
|---|---|---|---|---|
| T11A.1 | Contract | Parse three consecutive daily files | F11 | Rows and totals match the files |
| T11A.2 | Contract | Weekend date has no file | F11 | `no_file_for_date`, no failure |
| T11A.3 | Unit | Ratio, delta and trend table | table above | Exact (delta approx 1e-9) |
| T11A.4 | Unit | Window includes the latest 5 days | synthetic 30-day series | Matches hand calculation |
| T11A.5 | Integration | Load the same date twice | F11 | No duplicate rows |
| T11A.6 | Integration | Insufficient history | 4 days of data | Nulls with reason |
| T11A.7 | Integration | Download failure then recovery | mocked | Carried with age, then fresh |
| T11A.8 | Integration | Ticker missing from a day's file | F11 | `not_in_finra_file` |
| T11A.9 | Integration | View as of a past date versus the formulas | synthetic 30-day series | Equal |

---

## Step 11B: Form 4 insider-activity collector and metrics

**Depends on:** Steps 5 and 11 (SEC client, shared rate limiter, submissions). **Size:** L. Part of the universe-wide daily batch.

```gherkin
Feature: SEC Form 4 insider activity

  Scenario: Discover filings
    Given the submissions feed for a company
    Then every Form 4 filed in the last 90 days that is not yet stored is queued for fetching

  Scenario: Fetch and parse
    When a Form 4 XML document is fetched
    Then the filing is stored with its date and its 10b5-1 flag
    And each non-derivative transaction is stored with reporting owner, officer and director flags,
        date, code, shares, price per share and acquired or disposed
    And amount_usd is shares times price, or null when either is missing

  Scenario: Parse failure
    Given a document that cannot be parsed
    Then the filing is stored with parse_status "failed" and its reason
    And it is excluded from every count
    And a data-quality check reports the number of failures

  Scenario: One shared rate limiter
    Given requests to submissions, company facts and Form 4 documents are interleaved
    Then any two SEC requests are at least 110 milliseconds apart

  Scenario: Worked example of the metrics
    Given these Form 4 filings in the last 90 days for one company:
      | accession | owner | role | code | shares | price | under 10b5-1 |
      | A1 | CEO | officer | P | 1000 | 5.00 | no |
      | A2 | CFO | officer | S | 2000 | 6.00 | yes |
      | A3 | Dir1 | director | S | 1000 | 6.00 | no |
      | A4 | Dir1 | director | S | 500 | 7.00 | no |
    Then filings_count is 4
    And open_market_buys_count is 1 and open_market_sales_count is 3
    And officers_directors_buying_count is 1 and officers_directors_selling_count is 2
    And pct_10b5_1_dollars is 55.81 (12,000 of 21,500 sale dollars)

  Scenario: Other transaction codes
    Given a transaction with code G (gift)
    Then it is stored but counted as neither a buy nor a sale

  Scenario: Rolling window
    Given a filing dated 90 days ago and another dated 91 days ago
    Then only the first is counted

  Scenario: No insider filings
    Given a company with no Form 4 in 90 days
    Then the counts are 0 and pct_10b5_1_dollars is null, with no error

  Scenario: No open-market sales
    Given only purchases in the window
    Then pct_10b5_1_dollars is null

  Scenario: First-run backfill
    Given no Form 4 history exists
    Then filings from the last 90 days are fetched for every company in the universe

  Scenario: Incremental runs
    Given a filing is already stored
    Then it is not fetched again

  Scenario: Failure and carry-forward
    Given the SEC feed fails for a company
    Then other companies continue
    And the insider_metric_daily view uses the stored filings, with age_days and is_stale set after the maximum age

  Scenario: Metrics are a view
    Then insider_metric_daily is a database view over sec_form4_filing and sec_form4_transaction, not a stored table
    And the same SQL runs as a function of as_of_date for past dates
```

**Acceptance criteria**
- A11B.1 The worked example gives exactly the stated metrics.
- A11B.2 Recorded filings (purchase, planned sale, unplanned sale, multi-owner, gift, amendment, unparseable) parse as specified.
- A11B.3 The window includes day 90 and excludes day 91.
- A11B.4 Re-running fetches only new accession numbers and creates no duplicates.
- A11B.5 One shared limiter covers all SEC calls.
- A11B.6 A parse failure never breaks a run and is visible.
- A11B.7 A failure here never blocks scoring.
- A11B.11 The metric view returns the stated results for the worked example at any as_of_date.

**Open items**
| Item | Default |
|---|---|
| Whether a 4/A replaces its original | Yes: the amendment replaces the original |
| Whether derivative-table transactions count | No: non-derivative only |
| Which filings belong to a company (issuer versus reporting owner) | Filings where the company is the issuer |
| 10b5-1 checkbox on filings made before it existed | Treated as not 10b5-1 |
| Volume and first-run backfill time for about 1,053 companies | To be measured on the first run |
| Maximum carry-forward age | 7 days |
| Built (Step 11B) | `apps/sec/form4.py` (parser), `apps/sec/form4_collector.py` (fetch, store, amendments, checks) and `collect_sec`, which hands new entries to it unless `--skip-form4`. The metric views and functions already existed from Step 5. Tested on **synthetic** documents shaped like the seven F12 cases; replace them with the recordings when F12 exists |
| What is queued | Only Form 4 and 4/A entries filed in the last 90 days (found in the end-to-end test: queuing every entry in the feed meant about 5,000 entries for 20 companies, 99% discarded) |
| Which document is fetched | The raw XML: the submissions feed names the styled view (`xslF345X05/name.xml`), so the folder prefix is dropped. Under the issuer's CIK |
| How a 4/A finds its original | The XML does not name it, so it is matched: same company, same period of report, a shared reporting owner, filed on or before the amendment, preferring the filing date in `dateOfOriginalSubmission`; the latest match wins. An amendment with no stored match counts on its own, as does one with no non-derivative lines (no owner to match on) |
| Multi-owner filings | One filing, each transaction line stored once and attributed to the first reporting owner listed (with that owner's officer and director flags). The other owners are not stored |
| Filings where the company is only a reporting owner | The document's issuer is not the company, but the filing sits in this company's feed too. **Nothing is stored** (found in the end-to-end test: a placeholder row under the shared accession number blocked the real issuer's filing). The call is recorded as skipped with `not_the_issuer` in its error text and the document is fetched again on later runs until it is 90 days old (about 3 per day for the whole universe). A filing already stored by another company is also skipped |
| Fetch failure versus parse failure | A document that cannot be fetched after three attempts stores nothing and is offered again on the next run; a document that is fetched but unreadable is stored as `failed` and not fetched again. Both are on `source_call`; parse failures also raise the `form4_parse_failures` check (`warn`) |
| Unsafe XML | A document declaring a DOCTYPE or an ENTITY is refused as a parse failure (no XML library is added) |

**Test plan**
| ID | Level | Test | Data | Pass condition |
|---|---|---|---|---|
| T11B.1 | Contract | Parse each recorded document type | F12 | Fields as expected |
| T11B.2 | Unit | Worked example of the metrics | table above | Exact (pct to 1e-2) |
| T11B.3 | Unit | Window boundary at 90 and 91 days | synthetic dates | 90 counted, 91 not |
| T11B.4 | Unit | Codes other than P and S | synthetic | Stored, not counted |
| T11B.5 | Unit | No filings and no sales | synthetic | Zeros and null percentage |
| T11B.6 | Integration | Re-run with stored filings | F12 | No refetch, no duplicates |
| T11B.7 | Unit | Shared rate limiter across facts, submissions and Form 4 | fake clock | Gap at least 110 ms |
| T11B.8 | Integration | Unparseable document | F12 | Failed status, excluded, check raised |
| T11B.9 | Integration | One failing company | mocked | Others complete |
| T11B.10 | Integration | Amendment replaces original | F12 | Single effective filing |
| T11B.11 | Integration | View as of a past date versus the worked example | synthetic | Equal |

---

## Step 12: Runway calculator

**Status: done** (code in `backend/apps/sec/runway.py`, `runway_service.py` and the `calculate_runway` command; tests in `backend/tests/test_runway.py`). Trial burn is empty until Step 13 stores studies. **Depends on:** Step 11 for the integration tests only. **Size:** M.

```gherkin
Feature: Runway

  Scenario: Basic runway
    Given cash of 100 million USD and monthly burn of 5 million USD
    Then runway is 20 months

  Scenario Outline: Cap at 360 months
    Given cash <cash> and monthly burn <burn>
    Then runway is <runway> and capped is <capped> with reason <reason>
    Examples:
      | cash | burn | runway | capped | reason |
      | 100 | 0 | 360 | true | zero_burn |
      | 100 | 0.2 | 360 | true | tiny_burn |
      | 100 | 5 | 20 | false | none |

  Scenario: Operating burn from the annual figure
    Given an annual operating cash flow outflow of 60 million and no other burn
    Then operating burn is 5 million per month

  Scenario: Positive operating cash flow
    Given operating cash flow is positive
    Then operating burn is 0 and the note "company_cash_positive" is stored

  Scenario: Trial burn
    Given active recruiting trials of 2 Phase 1, 3 Phase 2 and 1 Phase 3
    Then trial burn per month is 2*150K + 3*800K + 1*2.5M
    And runway_calc.trial_burn_lines holds one entry per phase with the count, rate and amount

  Scenario: Total burn
    Then total burn equals operating burn plus trial burn

  Scenario: KRYS example
    Given cash of 845.6 million, zero operating burn and 11 matched trials giving 6.45 million per month
    Then runway is 131.1 months and is not capped

  Scenario: R&D fallback
    Given operating cash flow is missing and R&D expense is available
    Then burn comes from R&D expense and the reason "fallback_rd_expense" is stored

  Scenario: Foreign filer without usable data
    Given no XBRL data is available but trials are active
    Then trial burn is stored, cash is null, runway is null,
         and the reasons include "phase_burn_only_no_xbrl"

  Scenario: Cash and short-term investments
    Given cash and short-term investments have the same balance-sheet date
    Then liquidity is their sum
    But given the dates differ
    Then liquidity is cash only

  Scenario: Year-to-date cash flow
    Given a company with no annual filing and the switch ocf_ytd_naive_sum on
    Then the old naive quarterly sum is used
    And with the switch off, year-to-date facts are de-cumulated first

  Scenario: Financing date
    Then financing_date equals the balance-sheet date plus runway months times 30.44 days

  Scenario Outline: Derived display values
    Given runway of <months> months
    Then runway in quarters is <quarters> and the rating is <rating>
    Examples:
      | months | quarters | rating |
      | 5.0 | 1.7 | Critical |
      | 11.9 | 4.0 | Short |
      | 20.0 | 6.7 | Moderate |
      | 131.1 | 43.7 | Long |

  Scenario: Cash-flow-positive display
    Given a company that is cash-flow positive
    Then runway displays blank with the label "cash-flow positive"

  Scenario: Reproduce the runway export
    Given the runway export
    Then cash divided by burn, capped at 360, equals the reported runway for all 1,040 rows with both values
```

**Acceptance criteria**
- A12.1 The arithmetic equals the export for 1,040 rows.
- A12.2 Every input (cash, tags, periods, burns, source, flags) is stored on `runway_calc`.
- A12.3 Every null has a reason code.
- A12.4 Rates are read from configuration.
- A12.5 With the YTD switch off, a synthetic cumulative series yields the correct discrete burn.
- A12.6 Quarters equal round(months/3, 1); the rating is Critical below 6, Short below 12, Moderate below 24, otherwise Long; both are derived at read time and never stored.

**Open items**
| Item | Default |
|---|---|
| Which trial statuses count as active for trial burn | RECRUITING only |
| How multi-phase studies are rated | Highest phase |
| Exact R&D fallback rule (period and conversion) | Annual R&D expense divided by 12 |
| Annual versus latest operating cash flow | Annual when an annual filing exists |
| What revenue and R&D tags feed beyond the fallback | Stored, not used in scoring |
| Display of a capped runway (360 months) | Shown as "360+ months" with the cap flag (to confirm) |
| Burn breakdown samples for KTTA, SMMT, RZLT, APLM, PACS, ABBV, APMD, ABVX | Requested from the other system's owner |
| No annual cash-flow figure (recent IPOs) | Latest year-to-date figure over its months; the `ocf_ytd_naive_sum` switch (on) sums every quarterly fact of the year instead. See the finding below |

**Findings from the real data (2026-11-24, facts as filed on or before 2026-10-14, against the export of 2026-10-14)**
- Cash matches the export within 1 percent for 873 of 982 companies. The rest differ in the export's favour or against it with no pattern in the allow-listed tags (ALMS: 63.7M here against 502.3M, which looks like investments under tags that are not on the allow-list; ABT: the export equals the 2026-03-31 balance, not the later 2026-06-30 one). To raise with the other system's owner.
- Among the 688 companies the export marks as having no active trials, monthly burn matches for 667 (97 percent). The 21 others have no annual cash-flow fact (ALMR, COAG, CNXU, BMGL and similar) and the export's figure cannot be derived from the facts (ALMR: 90.0M a year in the export; the 10-Q year-to-date values are 20.3M, 31.7M, 46.4M). Seven others show the export using R&D where operating cash flow exists.
- Every other burn difference is trial burn (round multiples of the placeholder rates), which exists only after Step 13.
- Runway with the default parity switches: 986 of 1,055 companies on 2026-11-24, 57 unavailable (41 non-USD only, 13 no companyfacts, 1 no CIK, the rest cash missing).

**Test plan**
| ID | Level | Test | Data | Pass condition |
|---|---|---|---|---|
| T12.1 | Unit | Basic runway and caps | table above | Exact |
| T12.2 | Unit | Trial burn lines | synthetic counts | Exact amounts |
| T12.3 | Unit | KRYS example | given values | 131.1 months |
| T12.4 | Unit | Fallback paths and reason codes | synthetic | As scenarios |
| T12.5 | Unit | YTD de-cumulation, switch on and off | synthetic cumulative facts | Distinct, correct results |
| T12.6 | Integration | Arithmetic on the export | F2 | 1,040 of 1,040 |
| T12.7 | Contract | Facts for about 10 tickers vs the export | F7 and F2 | Within 1 percent where the formula is known |
| T12.8 | Unit | Quarters and rating boundaries (5.99, 6, 11.99, 12, 23.99, 24) | table | Exact |
| T12.9 | Unit | Cash-flow-positive display | synthetic | Blank with label |

---

## Step 13: ClinicalTrials.gov collector

**Status: done** (code in `backend/apps/trials/ctgov.py` and `collector.py`, command `collect_trials`, tests in `backend/tests/test_trials.py`). **Depends on:** Step 5. **Size:** M.

```gherkin
Feature: ClinicalTrials.gov collection

  Scenario: Query by sponsor aliases
    Given a company with sponsor aliases
    When studies are fetched
    Then the v2 API is queried with each active alias and all pages are read

  Scenario: Matching
    Given the returned studies
    Then a study is attached to a company when its lead sponsor matches an alias
         with similarity at or above the configured threshold
    And manual overrides always win
    And the match score is stored

  Scenario: Filters
    Then observational studies are excluded
    And completed studies whose completion date is more than 730 days ago are excluded
    And studies in any other status are kept, including terminated, withdrawn and suspended

  Scenario: Date precision
    Given a month-only completion date
    Then the raw text is kept, the date is stored as the 1st, and precision is "month"

  Scenario: Change-only versions
    Given a study's content is unchanged since the last run
    Then no new ct_study_version row is written
    But given its status or dates changed
    Then a new version row is written

  Scenario: Politeness and retries
    Then requests are spaced by a configured delay and retried up to three times

  Scenario: Failure isolation
    Given one sponsor query fails
    Then other sponsors continue and the failure is recorded
```

**Acceptance criteria**
- A13.1 Recorded responses for FDMT, DFTX, KTTA, APLM and SMMT produce the expected study sets.
- A13.2 Alias thresholds and overrides behave as specified.
- A13.3 Month-only parsing matches the rules.
- A13.4 Unchanged content writes no rows.
- A13.5 No sponsor failure stops the run.

**Open items**
| Item | Default |
|---|---|
| Similarity metric and threshold | A standard token-based ratio, threshold 0.6, SEC former names as extra aliases |
| Which statuses to request (the live export includes terminated, withdrawn and suspended) | Request all statuses |
| 730-day completed rule | As documented in the fields file, to verify |
| Retention of conditions and interventions | Stored |
| Short aliases | The similarity is a strict token ratio (company suffixes ignored, word order ignored, difflib), so "Apellis" scores 0.48 against "Apellis Pharmaceuticals, Inc." and does not match. Use the full name or a manual override |
| Aliases when a company has none | One is derived from the company name (suffix removed). SEC former names are not collected yet |
| A study shared by two companies | `ct_study_version` is unique on (study, content), so one row exists per content; the second company is counted as `shared_skipped` |
| Completion precision | Added `completion_precision` to the study version (migration trials 0002); the primary date already had one |

**Test plan**
| ID | Level | Test | Data | Pass condition |
|---|---|---|---|---|
| T13.1 | Contract | Five sample companies | F5 or recorded | Study sets match |
| T13.2 | Unit | Alias match scores and overrides | synthetic names | As specified |
| T13.3 | Unit | Date parsing | table | Exact |
| T13.4 | Integration | Same payload twice, then a changed status | synthetic | 0 new rows, then 1 |
| T13.5 | Unit | Retry and delay | fake clock | As specified |
| T13.6 | Integration | One failing sponsor | mocked | Others complete |

---

## Step 13A: Trial display derivations (served by the API)

**Status: done** (code in `backend/apps/trials/display.py`, tests in `backend/tests/test_trial_display.py`; served by the company-page API of Step 18). **Depends on:** Step 13 (stored study versions). **Size:** S. Pure read-time functions; nothing is stored.

```gherkin
Feature: Trial panel values derived from stored studies

  Scenario: Next-milestone ordering
    Given a company's studies with completion dates
    Then the next-milestone card shows the Phase 3 study first, otherwise the study with the soonest completion
    And past completion dates are not filtered out

  Scenario Outline: Quarters out
    Given a completion date <days> days from today
    Then the card shows <display>
    Examples:
      | days | display |
      | 182 | 2 quarters out |
      | 20 | 1 quarter out |
      | 0 | Past due |
      | -40 | Past due |

  Scenario: Drug name
    Given a study whose first intervention is "DRUG: Zimura"
    Then the drug is "Zimura" with the type prefix removed

  Scenario: Pipeline total and phase chips
    Given 7 studies across Phase 1, Phase 2 and Phase 3
    Then the pipeline shows 7 and one chip for each distinct phase

  Scenario: Indications
    Given studies list the same condition more than once
    Then the condition is not de-duplicated, matching the current page

  Scenario: Upcoming completions
    Given studies with primary or study completion dates
    Then those with a completion date on or after today are listed using the primary date, else the study date
    And a month-only date counts as the first of the month
```

**Acceptance criteria**
- A13A.1 Ordering, quarters, drug name, chips, indications and upcoming completions equal the specified results for the recorded studies of FDMT, DFTX, KTTA, APLM and SMMT.
- A13A.2 The functions take stored studies and a `today` value, with no hidden clock.
- A13A.3 A company with no studies yields empty values with reason `no_trials`.

**Open items**
| Item | Default |
|---|---|
| Where a combined "Phase 2/3" study falls in the Phase 3 first ordering | Treated as Phase 3 (to confirm) |
| Indications are not de-duplicated | Parity with the current page; de-duplicate later if the product owner wants it |
| Rounding of "quarters out" | Days divided by 91.31, rounded up (182 days gives 2, 20 gives 1, 0 and below is "Past due") |
| Date used to order and show a study | Primary completion date, else study completion date |
| Drug shown for the chosen study | Its first intervention, as specified, even when that is "Placebo" (seen for DFTX on 2026-11-24) |
| Long-overdue Phase 3 studies lead the card | As specified (past dates are not filtered). On 2026-11-24 SMMT led with a study due 2021 and APLM with one due 2024 |

**Test plan**
| ID | Level | Test | Data | Pass condition |
|---|---|---|---|---|
| T13A.1 | Unit | Ordering with and without a Phase 3 study | synthetic | Phase 3 first, then soonest |
| T13A.2 | Unit | Quarters out boundaries (0, 1, 45, 46, 91 days) | table | Exact, minimum 1 |
| T13A.3 | Unit | Drug prefix stripping | synthetic interventions | Exact |
| T13A.4 | Unit | Chips and total | synthetic | Distinct phases only |
| T13A.5 | Unit | Upcoming completions with month-only dates | synthetic | First of month, filtered by today |
| T13A.6 | Contract | Five sample companies | F5 | Match the specified results |

---

## Step 14: Catalyst derivation

**Status: done** (code in `backend/apps/trials/catalyst.py`, `catalyst_service.py`, command `derive_catalyst`; tests in `backend/tests/test_catalyst.py`). **Depends on:** Step 13 for the integration test. **Size:** M.

```gherkin
Feature: Clinical catalyst date

  Background:
    Given studies as of the run date

  Scenario: Eligible studies
    Then a study is eligible when it is interventional, lists Phase 2 or Phase 3
         (Phase 1/2 counts as Phase 2), and has status recruiting, not yet recruiting,
         enrolling by invitation or active not recruiting

  Scenario: Date selection
    Given each eligible study's primary completion date (else study completion date)
    And month-only dates become the 15th
    And dates more than 180 days in the past are ignored
    Then the catalyst is the earliest remaining date, with the study's highest phase

  Scenario: Overdue
    Given the chosen date is in the past
    Then the overdue flag is true

  Scenario: No candidate
    Then the clinical date is empty and next_event_source is "financing" if a runway-based date exists, else "none"

  Scenario: Candidates are explained
    Then every considered study is stored in catalyst_signal.candidates with eligible, reject reason and chosen

  Scenario: Active counts
    Then active Phase 2 and Phase 3 counts follow the documented status set

  Scenario: Sample reproduction
    Given the 79 sampled tickers with cached studies
    Then at least 71 reproduce the golden clinical date and phase
```

**Acceptance criteria**
- A14.1 At least 71 of 79 sampled tickers match; the target is all 79 once the rule is finalised.
- A14.2 Every decision is traceable through `catalyst_signal.candidates`.
- A14.3 The rule version is stored with each signal.

**Open items**
| Item | Default |
|---|---|
| The 8 differing tickers (GPCR, DFTX, REGN, MLTX, BMY, EYPT, KRYS, MBOT) and the true rule | Rule v0 above |
| Tie-break between studies with the same date | Phase 3 first |
| "Active" definition conflict: the fields file counts NOT_YET_RECRUITING; the XBIT data does not | Excluded, matching the data |
| Whether the 180-day window applies to all statuses | All statuses |
| Phase labels stored | `phase_2` and `phase_3`, as the scorer and the golden export use them. A Phase 1/2 study is Phase 2 and a Phase 2/3 study Phase 3 (the collector stores the highest phase) |
| Active counts | RECRUITING, ACTIVE_NOT_RECRUITING and ENROLLING_BY_INVITATION; NOT_YET_RECRUITING is eligible for the catalyst but not counted as active. Matches the golden export for about 9 in 10 companies |
| `total_studies`, latest trial, fallback completion | Every stored study; the highest NCT number; the earliest future completion of an active study, else the latest trial's completion. These do not reproduce the golden export (it counts a smaller set of studies: for example ABBV 293 against 423 here) |

**Findings against the golden export (2026-10-12), measured on 2026-11-24 with the studies collected that day**
- Clinical date and phase match for 889 of 1,040 companies (85.5 percent) across the whole universe. The 79-ticker sample list is not available, so the A14.1 count of 71 of 79 could not be run as such. The 151 differences: 88 with a different date, 26 where no study was found here, 24 where this rule gives a date and the golden none, 12 the other way round, 1 with the same date and a different phase. Study statuses and dates moved in the six weeks between the two days, so some differences are time, not rule.
- Sponsor matching: after Finviz names ending in "ADR", "ADS" and "SE" were stripped from the derived alias and names with and without a space were treated as equal (Argen X and argenx), 54 of the 608 companies that the golden export has studies for still have none here (91 before).

**Test plan**
| ID | Level | Test | Data | Pass condition |
|---|---|---|---|---|
| T14.1 | Unit | Eligibility table | synthetic studies | As specified |
| T14.2 | Unit | Month-only and window boundaries (179, 180, 181 days) | synthetic | Exact |
| T14.3 | Unit | Tie-break and no-candidate cases | synthetic | As specified |
| T14.4 | Contract | 79-ticker reproduction | F5 and F1 | At least 71 |
| T14.5 | Integration | Candidate rows stored | sample | One row per study |

---

## Step 15: Effective-input resolver and carry-forward

**Status: done** (code in `backend/apps/scoring/resolver.py`, used by `service.py`; tests in `backend/tests/test_resolver.py`). **Depends on:** Steps 5, 11A, 11B, 12, 14. **Size:** S.

```gherkin
Feature: Choosing the inputs the scorer sees

  Scenario Outline: Resolution
    Given the latest runway or catalyst value for a company
    Then the scorer receives <result>
    Examples:
      | situation | result |
      | fetched this cycle | the fresh value, age 0 |
      | fetch failed, last good value within max age | the last good value, carried_forward true, age in days |
      | fetch failed, last good value older than max age | NULL with reason "stale_expired" |
      | never obtained | NULL with its original reason |

  Scenario: Maximum ages
    Then the defaults are 120 days for SEC-derived runway and 7 days for ClinicalTrials.gov-derived data
    And 5 trading days for FINRA short-volume metrics and 7 days for Form 4 insider metrics
    And they are editable settings

  Scenario: Finviz is never carried forward
    Given Finviz fields for a company are missing today
    Then they stay NULL

  Scenario: Visibility
    Then score_result lists every carried and missing input with its age and reason

  Scenario: Parity switch
    Given carry_forward is off
    Then a failed fetch yields NULL, as in the original system
```

**Acceptance criteria**
- A15.1 Every row of the resolution table is covered by a test.
- A15.2 Ages are exact day counts.
- A15.3 The parity switch reproduces the original behaviour.

**Open items**
| Item | Default |
|---|---|
| Final max ages | 120 days, 7 days, 5 trading days and 7 days |
| Whether a carried value older than half its max age triggers a warning | Yes, on the health page (built: `inputs.carried_past_half_max_age` on the health API) |
| Where carry-forward is switched on | The `carry_forward` quirk of the formula in use. Parity keeps it off. A new formula `production` v1 (migration scoring 0006) is parity with it on; run `score_day --formula production` |
| Without carry-forward | The latest good row is used as it was delivered, whatever its date (the golden runway rows are 2 to 5 days old and must still be used); a bad latest row gives NULL with its own reason |
| What a failed catalyst fetch is | `derive_catalyst` marks a company's signal `failed` (first reason the failed call's code, else `fetch_error`) when it has had ClinicalTrials.gov calls before but none of its aliases was fetched successfully by the run of that day. Companies that never had a call (fixtures) are not judged |
| What a failed runway is | A row with no runway (`runway_months` null) |
| Editable maximum ages | The settings `max_age_runway_days` (120) and `max_age_catalyst_days` (7) drive the resolver. The short-volume (5 trading days) and insider (7 days) limits are applied inside the database views and are fixed there; the settings keys exist but nothing reads them yet |
| Stored result | `score_result.input_resolution` holds, for runway and catalyst, the state (fresh, carried, expired, missing), age in days, reason and source date; `carried_inputs` lists `runway` and `catalyst` when carried |

**Test plan**
| ID | Level | Test | Pass condition |
|---|---|---|---|
| T15.1 | Unit | Table-driven resolution | Exact |
| T15.2 | Unit | Boundary at max age and max age plus 1 | Carried, then expired |
| T15.3 | Integration | Score result lists carried inputs | Present with ages |
| T15.4 | Integration | Parity switch on a failure day | Null input |
| T15.5 | Unit | Short-volume (5 trading days) and insider (7 days) boundaries | Carried, then expired |

---

## Step 16: Pipeline orchestration

**Status: done** (code in `backend/apps/platform/batch.py`, `calendar.py`, `alerts.py`, command `run_batch`; tests in `backend/tests/test_batch.py` and `test_calendar.py`). **Depends on:** Steps 10 to 15, 11A and 11B. **Size:** L.

```gherkin
Feature: The daily batch

  Background:
    Given the batch is started by a timer at 06:00 US Eastern, Monday to Friday
          (setting schedule.batch_start_et)
    And it is meant to be finished by 07:00

  Scenario: One batch, ordered steps
    When "run_batch" executes
    Then it runs these steps in order, each recorded on the pipeline run:
         1 download Finviz, parse, store and run the quality checks
         2 resolve CIKs
         3 check SEC submissions for filings and Form 4
         4 refresh company facts where needed
         5 fetch and parse new Form 4 documents
         6 fetch new FINRA short-volume files
         7 query ClinicalTrials.gov
         8 compute runway, insider and short-volume metrics and derive catalyst signals
         9 resolve the effective inputs
         10 score the universe
         11 run the default screen and write funnel events
         12 check the read model (a plain view; nothing to refresh)

  Scenario: The day the data describes
    Then the run's market date is the last completed US trading day before the run date
    And the Finviz snapshot, the score run and the screen are stored under that market date

  Scenario: Scored at the scheduled time
    Then the scorer's "now" is the scheduled start (06:00 US Eastern on the run date),
         not the wall-clock time
    And re-running the batch later the same day gives identical scores

  Scenario: Weekends and market holidays
    Given there is no timer on Saturday or Sunday
    And the market was closed on the previous weekday
    Then the batch still collects filings, trials, insider and short-volume data
    But it records "no new market day", skips scoring, the screen and the read-model refresh,
         and sends no alert
    And the next trading day's batch catches up on everything published meanwhile

  Scenario: Read model is refreshed last and only after a good score run
    Given the score run completed
    Then the read model is checked as the final step, in the same transaction as the score and the screen
    And API clients see either the previous day's complete data or the new one, never a mix
    But given scoring was skipped or failed
    Then the read model keeps the previous day's data, and the API reports its age

  Scenario: Finviz failure
    Given the Finviz download fails after its retries
    Then the batch continues collecting filings, trials, insider and short volume
    And it skips scoring, the screen and the read-model refresh
    And the run is marked failed and an alert is sent

  Scenario: Quality checks decide whether scoring runs
    Given the Finviz load completed with a failed data-quality check
    Then a failed row-count check, or a blank column among the scoring inputs, stops scoring
    And any other failed check lets scoring proceed with the run marked partial

  Scenario: Failure isolation
    Given the SEC feed is down
    Then the batch continues with trials and FINRA and records the SEC failures
    And scoring still runs using carried-forward inputs

  Scenario: Insider and short-volume failures never block scoring
    Given the FINRA download or Form 4 collection fails
    Then the batch continues and records the failure
    And scoring runs normally

  Scenario: No overlap
    Given a batch is running
    Then a second start exits without work

  Scenario: Resumable and idempotent
    Given a batch failed at a step
    When it is re-run for the same date
    Then completed steps are not duplicated and the batch resumes at the failed step

  Scenario: Ready by 07:00
    Given the batch is still running at 07:00
    Then an alert is sent once, naming the step it is on

  Scenario: Dry run
    When the batch runs in dry-run mode against recorded fixtures
    Then no external call is made and the full flow completes

  Scenario: Run record
    Then pipeline_run (with its steps) and source_call rows describe every execution
```

**Acceptance criteria**
- A16.1 The batch completes against fixtures in dry-run mode.
- A16.2 Injected failures follow the rules above.
- A16.3 Re-running a day produces no duplicates.
- A16.4 A lock prevents overlapping runs.
- A16.5 The batch finishes within its time budget for 1,053 companies, including Form 4 and FINRA.
- A16.6 Insider and short-volume failures never block scoring.
- A16.7 The read model is refreshed only as the last step, and only after a completed score run.
- A16.8 A re-run on the same day reproduces the first run's scores exactly.
- A16.9 On a day with no new market date, no score run is created and no alert is sent.
- A16.10 A batch that is still running at 07:00 raises one alert.

**Open items**
| Item | Default |
|---|---|
| Start time | 06:00 US Eastern, Monday to Friday; the finish target is 07:00 |
| Time budget | 60 minutes for a normal day, to confirm after measuring. The first run and any backfill (45 days of FINRA, 90 days of Form 4) are exempt. **Measured once, live, on a development machine (24 November, 1,054 companies, incremental data):** about 16 minutes in all: ClinicalTrials.gov 744 s (one query per sponsor alias, 0.5 s apart, plus pages: the longest step), SEC with Form 4 165 s, FINRA 0.3 s, Finviz 1 s, runway 2 s, scoring, screen and read model under 1 s together. Well inside the budget; the trials step is the one that grows with the universe |
| How the batch knows the market was closed | A market-holiday list in settings (default: the NYSE calendar, kept up to date by the engineer). Without it the batch compares the market date with the latest scored one |
| What Finviz returns at 06:00 | Assumed to be the previous close, so the same prices as the old system's 16:30 snapshot. To verify with the first real download (Step 10) |
| Finviz fails | Collect the other sources, skip scoring, alert, and leave yesterday's page up with its age |
| Weekend runs | None; Monday's batch catches up. Sources are fetched incrementally, so nothing is lost |
| Which Finviz columns count as scoring inputs for the blank-column rule | All the inputs of the scores (quick ratio, cash per share, price, debt to equity, P/Cash, `eps_next`, relative volume, earnings date, market cap and the seven peer dimensions). `eps_this` is included once real data has it |
| Refresh method for the read model | `company_page` is a plain view over the latest completed score run, so it needs no refresh. The batch scores, runs the default screen and checks that the view serves every scored company inside one transaction; readers see the previous page or the new one, never a mix. A failure rolls the transaction back |
| First live run | Found a bug the fake-source tests could not: the read-model check expected the new score run to be the page's latest, but a run for a later market date was already served. The check now verifies whichever run the view serves and records `serves_new_run`. The same run also showed the resume path on live data (SEC had failed for a missing contact address; the re-run skipped every finished step, ran SEC, then published) |
| The twelve steps | Recorded as `finviz`, `sec` (CIKs, submissions, facts and Form 4 documents, one collector with its own sub-steps listed in the step detail), `finra`, `trials`, `runway`, `catalyst`, `metrics` (insider and short-volume views, read as of the market date), `resolve_inputs`, `score`, `screen`, `read_model` |
| Alerts | The batch sends through `AlertSink`, wrapped by `DedupAlerts` (Step 17: email when `ALERT_EMAIL_TO` is set, otherwise the error log). Sent: Finviz failed, scoring failed, publish rolled back, still running at the deadline |
| Scheduling | The timer is outside the code: a crontab line `CRON_TZ=America/New_York` and `0 6 * * 1-5 python manage.py run_batch --schedule`. Settings `schedule.batch_start_et` (06:00), `schedule.batch_deadline_et` (07:00), `batch.formula` (production) and `market_holidays` (extra closed dates) |
| Which batch resumes | The latest batch for the same run date that is failed, partial or still marked running; steps recorded ok are not repeated. A run that finished ok is followed by a fresh full run (the same scores) |
| No new market day | An earlier run date's batch already scored that market date (a Monday holiday followed by Tuesday). The batch collects, records `market` skipped, scores nothing and sends no alert |
| Overrun alert | A thread in the batch process waits for the deadline and sends once, naming the current step. A batch started after the deadline does not alert |
| Blank-column rule | Only the Finviz scoring inputs stop scoring (price, market cap, quick ratio, cash per share, debt to equity, P/Cash, `eps_next`, relative volume, earnings date and the seven peer dimensions). A failed row-count check stops it too. Any other failed check marks the run partial |

**Test plan**
| ID | Level | Test | Pass condition |
|---|---|---|---|
| T16.1 | E2E | Dry-run the whole batch | Complete, correct row counts |
| T16.2 | E2E | Fault injection per source, including Finviz | Behaviour as scenarios |
| T16.3 | Integration | Re-run after a mid-batch failure | Resumes, no duplicates |
| T16.4 | Integration | Concurrent start | Second exits |
| T16.5 | Manual | Timed run in staging | Within budget |
| T16.6 | Integration | A day with no new market date | No score run, no alert, other sources collected |
| T16.7 | Integration | Run twice on the same day | Identical scores |
| T16.8 | Integration | Score failure | Read model unchanged |
| T16.9 | Unit | The scorer's "now" is the scheduled time | 06:00 US Eastern, including across daylight saving |
| T16.10 | Integration | Batch still running at 07:00 | One alert naming the step |
| T16.11 | Integration | A failed row-count check, and a blank scoring column | Scoring stops; other failed checks proceed as partial |

---

## Step 17: Pipeline health API and alerts

**Status: done** (`GET /api/health`; code in `backend/apps/platform/health.py`, `alerts.py`, `alert_rules.py` and `backend/apps/web/health_api.py`; documented in `docs/api.md`; tests in `backend/tests/test_alerts.py`). **Depends on:** Step 16. **Size:** S.

```gherkin
Feature: Pipeline health

  Scenario: Health endpoint
    Given a signed-in client
    When it requests the pipeline health
    Then the response gives the last batch run with its steps, the last success per source,
         the quality-check results, counts of carried and null inputs, and the run history

  Scenario Outline: Alerts
    Given <condition>
    Then an email is sent once
    Examples:
      | condition |
      | the daily batch fails |
      | the daily batch is still running at 07:00 |
      | a source fails on two consecutive batch days |
      | a column is blank across the whole universe |
      | the Finviz row count changes by more than 20 percent |
      | Form 4 parse failures exceed the configured threshold for a run |
      | FINRA is missing a file for a trading day |

  Scenario: De-duplication
    Given the same condition persists
    Then no further email is sent until it clears and recurs
```

**Acceptance criteria**
- A17.1 Seeded failures appear in the health response.
- A17.2 Each alert condition sends exactly one email.
- A17.3 Recovery clears the alert state.
- A17.4 The health endpoint requires sign-in.

**Open items**
| Item | Default |
|---|---|
| Alert channel and recipients | Email to the team |
| Mail provider | A low-cost transactional mail service |
| Alert delivery | The batch already sends through an alert sink that writes to the error log (Step 16); this step plugs email in (`EmailAlerts`, chosen when `ALERT_EMAIL_TO` is set) |
| De-duplication | A new table, `alert_state` (the 24th), holds each condition's state. A condition is raised and emailed once; it stays raised until a batch finds it clear, and a recurrence emails again. An email that cannot be delivered is not recorded, so the next batch tries again |
| Source failing two days | A feed has at least one failed call and no good call on each of the last two batch days (any collector, by time window). The Finviz outage therefore raises `finviz_failed` on day one and `source_failing` on day two |
| Form 4 threshold | More than 5 parse failures in a run (setting `alerts.form4_parse_failures_max`) |
| FINRA missing file | A trading day in the last ten days, up to the market date, with a "no file" answer and no loaded file. Weekends and market holidays are not alerted. Each date is its own alert |
| Carried value past half its maximum age | Shown on the health response (`inputs.carried_past_half_max_age`); no email |
| Where the rules run | At the end of every batch, after its status is saved; a rule that fails is logged and never undoes the batch |

**Test plan**
| ID | Level | Test | Pass condition |
|---|---|---|---|
| T17.1 | Integration | Seeded failures in the health response | Shown |
| T17.2 | Integration | Each alert condition | One email |
| T17.3 | Integration | Persisting condition | No repeat |
| T17.4 | Integration | Recovery then recurrence | Email again |
| T17.5 | Integration | Form 4 failure threshold and a missing FINRA trading-day file | One email each |
| T17.6 | Integration | Anonymous request to the health endpoint | 401 |

---

## Step 18: Company page API

**Status: done** (`GET /api/company/<ticker>`; code in `backend/apps/web/company_api.py`, `company_page.py`, `format.py`; documented in `docs/api.md`; tests in `backend/tests/test_company_api.py`). Phase 1 has no user interface: the endpoint returns every data point the company page needs, so a React frontend built later only has to draw it. **Depends on:** Step 7, and Steps 11A and 11B for the short-volume and insider blocks (fixtures suffice). **Size:** M.

```gherkin
Feature: Company page API

  Scenario: Header and chart
    When a signed-in client requests /api/company/ABEO
    Then the response gives the ticker, company, industry, peer group and data date
    And a chart descriptor naming the TradingView symbol, for the frontend to embed

  Scenario Outline: Metric tiles
    Given the latest snapshot
    Then the tile <tile> carries the value and the display string <display>
    Examples:
      | tile | display |
      | Price | $5.39 |
      | Market cap | $308M |
      | 52-wk from high | -29.61% |
      | Short float | 29.92% |
      | Inst. ownership | 69.11% |
      | Cash/share | $2.57 |
      | Earnings date | 8/13/2026 8:30:00 AM |

  Scenario: Unavailable tiles
    Then the fair value, bear/bull and upside tiles are returned as "not yet available"

  Scenario Outline: Display formats
    Given a stored value <value> for <field>
    Then its display string is <display>
    Examples:
      | field | value | display |
      | Market cap | 307.94 | $308M |
      | Market cap | 1250 | $1.3B |
      | Price | 5.386 | $5.39 |
      | Week, Month, Quarter, YTD, vs 52W high, vs 200D MA | -29.612 | -29.61% |
      | RSI (14) | 61.04 | 61.0 |
      | Rel vol | 1.2345 | 1.235 |
      | Avg vol | 842.3 | 842K |

  Scenario: Scores
    Then the response gives the composite and its five components, each with the components behind it

  Scenario: Runway
    Then it gives cash, operating burn, trial burn, burn source, balance-sheet date, runway,
         quarters, rating and the cap flag
    And a capped runway is labelled "360+" and a cash-flow-positive company is labelled "cash-flow positive"

  Scenario: Catalyst
    Then it gives the chosen date, phase, overdue flag and the list of considered studies

  Scenario: Short selling
    Then it gives the latest short-volume ratio, the trend, and the change in percentage points
    And it carries the label "short volume, not short interest"

  Scenario: Insider activity
    Then it gives Form 4 filings in 90 days, open-market buys and sales,
         officers and directors buying and selling, and the share of sale dollars under 10b5-1

  Scenario: Trials
    Then it gives total studies, active Phase 2 and Phase 3, the latest trial and its status,
         the next-milestone card, the pipeline with phase chips, indications and upcoming completions

  Scenario: Read model only
    Given the company page is requested
    Then the data comes from one read of the company_page view plus the read-time trial derivations
    And no base table is queried

  Scenario: Every field is populated or explained
    Given any company in the universe
    Then each of the 55 fields has a value or a reason for its absence

  Scenario Outline: Stale-data banners
    Given <condition>
    Then the response lists a banner with the message "<message>"
    Examples:
      | condition | message |
      | earnings date earlier than today | Earnings date has passed |
      | catalyst date earlier than today | Catalyst date has passed |
      | balance-sheet date older than 120 days | Cash data is stale |
      | a carried-forward input | Using data from N days ago |
      | snapshot older than 3 days | Market data is stale |
      | latest short-volume date older than 5 trading days | Short-volume data is stale |
      | insider metrics older than 7 days | Insider data is stale |

  Scenario: Vintage
    Then each block lists its as-of date and source

  Scenario: Unknown ticker
    Then the endpoint answers 404

  Scenario: Authentication
    Given an anonymous client
    Then the endpoint answers 401 with the sign-in URL
```

**Acceptance criteria**
- A18.1 Tile values and display strings equal the specified displays for the ABEO fixture.
- A18.2 Every stale condition produces its banner.
- A18.3 Each block carries a vintage.
- A18.4 The response is returned in under 500 ms on the golden day.
- A18.5 Sign-in is required.
- A18.6 For every company in the golden universe, each of the 55 fields has a value or a reason.
- A18.7 The endpoint issues no query against a base table; its data comes from `company_page` and `ct_study_version` only.

**Open items**
| Item | Default |
|---|---|
| ABEO fixture values come from the report (price as of 2026-09-16) | Used as a display-format fixture only |
| The ABEO report shows market cap unrounded ($307.94M); the display rule is "$xM / $x.xB" | The display rule wins; confirm |
| Signed percentages: two decimals assumed | Confirm |
| Average volume is stored in thousands; its display string has a K suffix | Confirm |
| Fair value tiles | Placeholders until the valuation phase |
| Response assembly | A pure function of one `company_page` row, the stored studies and a `today` value (`build_page`). The read model gained columns (migration web 0005): institutional ownership, runway detail, catalyst candidates, score components and the input resolution |
| Banner ages | Market data counts trading days (a long weekend or holiday is not stale); the cash limit (120 days) counts calendar days; short-volume and insider staleness are the view's own flags. The Step 9 screener message still counts calendar days |
| Extra reasons | Three reason strings the API adds for values no collector stores: `not_reported`, `no_open_market_sales`, `not_available` |
| Institutional ownership | The tile in the report is institutional *ownership*; field 31 of the list is institutional *transactions*. Both are served |
| Trial list size | `pipeline.studies` lists every stored study (a large company has several hundred), so a response can be about 100 KB |
| Check on live data | 1,054 of 1,054 companies have all 55 fields valued or explained; first response 129 ms (below the 500 ms target) |

**Test plan**
| ID | Level | Test | Data | Pass condition |
|---|---|---|---|---|
| T18.1 | Unit | Banner assembly for each stale trigger | synthetic dates | Banner present or absent |
| T18.2 | Unit | Display-string formatting | tables above | Exact strings |
| T18.3 | Integration | Response for a fixture company | golden day | All blocks present, each with a vintage |
| T18.4 | Integration | 404 and 401 | none | As specified |
| T18.5 | Integration | ABEO fixture values against the report | F9 | Tile values and strings equal the report's |
| T18.6 | Integration | Field coverage: for each company, every one of the 55 fields has a value or a reason | golden day and fixtures | 55 of 55 for every company |
| T18.7 | Integration | Count queries per request and which relations they touch | golden day | Only `company_page` and `ct_study_version` |

---

## Step 19: Deployment and operations

**Status: files built and checked locally; no server exists yet** (everything is in `deploy/`: compose file, Caddyfile, deploy, backup and restore scripts, systemd timers, `deploy/README.md`; `.github/workflows/deploy.yml`; `check_disk` and Sentry in the backend; tests in `backend/tests/test_deploy.py`). A19.1 to A19.3 and T19.1 to T19.4 need a real server and are still to do. **Depends on:** Step 0. **Size:** S.

```gherkin
Feature: Production operations

  Scenario: Deployment
    When the deploy workflow runs
    Then the application, database, reverse proxy and timers are running on the server over HTTPS

  Scenario: Scheduled batch
    Then the daily batch is started by a timer at 06:00 US Eastern, Monday to Friday
    And the start time and the market-holiday list are settings

  Scenario: Backups
    Then a nightly database dump is written to object storage and kept for 30 days

  Scenario: Restore
    Given a backup
    When the restore procedure is followed on a clean host
    Then the application starts with the same data

  Scenario: Access protection
    Then the site is reachable only by signed-in users from allowed networks

  Scenario: Monitoring
    Then errors are reported to the error tracker and disk usage above 80 percent raises an alert
```

**Acceptance criteria**
- A19.1 A deploy from CI succeeds on a clean server.
- A19.2 A restore drill succeeds and is documented.
- A19.3 The timer runs the batch in staging on three consecutive trading days.
- A19.4 Secrets live outside the repository.

**Open items**
| Item | Default |
|---|---|
| Hosting provider, domain and bucket | A single low-cost VPS, to be chosen by the engineer |
| Retention of backups | 30 days |
| Stack | Caddy (automatic HTTPS), the production image under gunicorn, PostgreSQL 16 on a private network. Only Caddy publishes ports. Checked: the production image builds with Sentry included, the compose file resolves and the Caddyfile validates |
| Access protection | Two layers: the Caddy allow-list (`ALLOWED_NETWORKS`, others get 403) and the API sign-in. Nothing is checked from a real disallowed network yet (T19.4) |
| Timers | systemd timers on the host with the zone in the expression (`Mon..Fri 06:00:00 America/New_York`), so daylight saving needs no handling. Backup 02:00 Eastern, disk check hourly |
| Backups | `pg_dump -Fc` uploaded to any S3-compatible bucket (aws CLI); dumps older than 30 days removed by the script, and a bucket lifecycle rule should do the same. Restore: `deploy/restore.sh`, which refuses to overwrite a database that has tables |
| Errors and disk | Sentry when `SENTRY_DSN` is set. `check_disk` alerts through the Step 17 mechanism (one email above 80 percent, cleared below) |
| Deploy | The workflow runs after CI passes on `main` (or by hand), over SSH, and calls `deploy/deploy.sh`. It needs the secrets `DEPLOY_HOST`, `DEPLOY_USER`, `DEPLOY_SSH_KEY`, `DEPLOY_KNOWN_HOSTS` and a GitHub environment named `production`. It has never run |
| Secrets | `deploy/.env` on the server, git-ignored; the repository holds only `env.production.example` with empty values (tested) |

**Test plan**
| ID | Level | Test | Pass condition |
|---|---|---|---|
| T19.1 | E2E | Deploy to staging | Healthy |
| T19.2 | Manual | Restore drill on a clean host | Data matches |
| T19.3 | E2E | Three days of timers in staging | Runs recorded |
| T19.4 | Manual | Access check from a disallowed network | Blocked |

---

## Step 20: Parallel run and acceptance

**Status: the tooling is built and tried on the golden day; the 14-day run itself has not started** (it needs the daily exports of the current system and a running batch). Code: `backend/apps/platform/parallel.py`, commands `compare_day` and `parallel_status`; table `parallel_diff`; tests in `backend/tests/test_parallel.py` and `test_parallel_golden.py`. **Depends on:** all previous steps. **Size:** M.

```gherkin
Feature: Acceptance against the current system

  Scenario: Daily comparison
    Given both systems produce scores for the same day
    When the daily diff report runs
    Then it lists each company whose composite or any component differs by more than 0.05

  Scenario: Page fields
    Given both systems show the 55 company-page fields for the same day
    Then counts match exactly and ratios match within display rounding
    And every difference is classified

  Scenario: Explained differences
    Then each difference is classified as one of: carried-forward input, known quirk fix,
         source data timing, or unexplained

  Scenario: Pass condition
    Given 14 consecutive days
    Then at least 99 percent of companies are within tolerance on at least 12 of the days
    And no difference is unexplained for more than 2 days

  Scenario: Sign-off
    Then the product owner and the engineer sign the checklist
```

**Acceptance criteria**
- A20.1 Diff report runs daily for 14 days.
- A20.2 The pass condition holds.
- A20.3 Every remaining difference is classified.
- A20.4 The checklist is signed.

**Open items**
| Item | Default |
|---|---|
| How daily current-system outputs are obtained (the analyst has no direct access) | A daily export from the person with access |
| Tolerance | 0.05 on scores |
| How a day is compared | `compare_day --export FILE --date D` reads the current system's CSV (the golden export's format) and the `company_page` rows of date D (the view serves the latest score run, so it is run on the day it was scored). It stores one report per day in `parallel_diff`. `parallel_status` applies the pass rule over the 14 trading days ending at the latest report; `--checklist` prints the sign-off checklist |
| What is compared | 5 scores (composite unrounded, the others as displayed, recency exactly) and 31 page fields that the export carries: price, market cap, 52-week and 200-day distances, RSI, volumes, performance, cash per share, ratios, short float, institutional ownership, industry, earnings date, peer group and count, runway (months, quarters, rating), trial counts, latest trial and status, catalyst date and overdue flag. Short volume, insider activity, margins and the trial lists are not in the export and are checked by hand |
| Tolerances | Scores 0.05. Counts and text exactly. Ratios within half a unit of the displayed last digit (price 0.005, market cap 0.5 million, RSI 0.05, relative volume 0.0005, runway months 0.05) |
| Classification rules | `carried_forward_input` when our runway or catalyst input was carried or expired and the field or score depends on it. `known_quirk_fix` when listed in the setting `parallel.known_quirk_fixes` (`"TICKER:field"` or `"*:field"`). `source_data_timing` for catalyst, trial and earnings fields, a milestone gap of at most 0.5 (setting `parallel.timing_milestone_max_delta`), and runway fields where the two systems used runway rows of different dates. Everything else is `unexplained`. The 0.5 limit is a guess from the golden day; check it against the first real days |
| Within tolerance | A company is within tolerance when its composite and each component are within 0.05 (explained or not); the share is taken over the companies in the export. A company missing on one side is out of tolerance and listed |
| Pass rule as built | 14 trading days each with a report; at least 12 of them with 99 percent of companies within tolerance; no (company, field) unexplained on more than 2 of the days; every difference classified |
| Golden day against its own export | 1,053 of 1,053 companies on both sides. 621 within tolerance on scores. Counts, ratios, runway and peer groups all agree. The differences left are milestone (432: the export has `eps_this` blank, as the old system had it when it scored; 34 of them above the 0.5 limit, so unexplained), latest trial and its status (441, the golden loader does not carry them), earnings date (93) and one overdue flag. A real day, with real `eps_this`, should not show the milestone gap |
| Found while building: runway quarters and rating | The export's `runway_quarters` is the integer floor of months divided by 3 (995 of 995 rows) and its rating is a number 1 to 5 (below 6, 6 to 12, 12 to 18, 18 to 24, 24 and over). Step 12 specifies quarters to one decimal and four names. The report compares in the old terms (floor of our months divided by 3; 3 and 4 both read as Moderate), so they agree. **Decision for the product owner: should the page show the old integer quarters and five levels, or the new one-decimal quarters and four names?** |
| What counts as an explained difference | The four classes above |
| The old system snapshots at 16:30 and the new batch at 06:00 | Prices and market data should match, because 16:30 is after the close and 06:00 the next morning still shows that close. Expected differences are the time-based terms (days to earnings and catalysts shift by about 13.5 hours and can cross a band) and sources updated overnight. These fall under the "source data timing" class |

**Test plan**
| ID | Level | Test | Pass condition |
|---|---|---|---|
| T20.1 | E2E | Diff report on two known days | Correct classification |
| T20.2 | Manual | Fourteen-day review | Pass condition met |
| T20.3 | Manual | Sign-off checklist | Signed |
| T20.4 | Integration | Compare all 55 fields for the same day | Counts exact, ratios within rounding |

---

## Consolidated open items

| # | Open item | Blocks | Default | Owner |
|---|---|---|---|---|
| O1 | Real `eps_this` values | Step 3 (432 rows) | Resolved: percent string stored as a number; spot-checked on 15 real values | Product owner |
| O2 | Raw Finviz CSV sample | Step 10 | Engineer downloads one | Engineer |
| O3 | Recorded SEC responses for six sample cases | Steps 11, 12 | Engineer records from production host | Engineer |
| O4 | Trial-burn details: active statuses, multi-phase, R&D fallback, annual vs latest operating cash flow | Step 12 | Defaults in Step 12 | Product owner |
| O5 | Remaining catalyst rule (8 of 79 sampled dates) and the "active" definition conflict | Step 14 | Rule v0 | Product owner |
| O6 | Composite floor default (5 gives about 139 names, about 5.6 gives about 80) | Step 8 | 5, adjustable | Product owner |
| O7 | Null handling and near-the-line definition for the screener | Step 8 | As specified, to confirm | Product owner |
| O8 | Finviz terms on stored history and on AI processing; duplicate 52-week headers | Step 10, Phase 4 | Storage proceeds; percent distance | Product owner |
| O9 | Sponsor-matching metric and threshold | Step 13 | 0.6 token ratio with overrides | Engineer |
| O10 | Alert channel and mail provider | Step 17 | Email | Product owner |
| O11 | Hosting, domain, bucket | Step 19 | Single VPS | Engineer |
| O12 | Daily outputs from the current system for the parallel run | Step 20 | Export from its owner | Product owner |
| O13 | Whether the first production version keeps all parity quirks | Step 4, 20 | Keep, with carry-forward on | Product owner |
| O14 | Fixture files and licensing (kept out of the repository) | Step 6 | Private storage | Engineer |
| O15 | When FINRA publishes each day's file | Step 11A | Fetched in the 06:00 batch; a missing file is retried on the next batch | Engineer |
| O16 | Ticker format differences between FINRA and Finviz | Step 11A | Normalise both sides | Engineer |
| O17 | Form 4 rules: amendments, derivative transactions, issuer filter, 10b5-1 checkbox history | Step 11B | Amendment replaces original; non-derivative only; issuer filings; earlier filings count as not 10b5-1 | Product owner and engineer |
| O18 | Form 4 volume and first-run backfill time | Step 11B, 16 | Measure on first run | Engineer |
| O19 | Maximum carry-forward age for short-volume and insider metrics | Steps 11A, 11B, 15 | 5 trading days and 7 days | Product owner |
| O20 | Recorded FINRA files and Form 4 documents (F11, F12) | Steps 11A, 11B | Engineer records them | Engineer |
| O21 | Signed-percent decimals and the average-volume suffix on the page | Step 18 | Two decimals; K suffix | Product owner |
| O22 | Market cap rounding ($308M) versus the ABEO report ($307.94M) | Step 18 | Page rule wins | Product owner |
| O23 | Display of a capped runway | Steps 12, 18 | "360+ months" | Product owner |
| O24 | "Phase 2/3" in next-milestone ordering; indications de-duplication parity | Step 13A | Phase 3; no de-duplication | Product owner |
| O25 | `company_page` as a view or a materialised table | Steps 5, 9, 16, 18 | Decided: a plain view over the latest completed score run; the batch checks it as its last step | Engineer |
| O27 | Batch start and finish: start 06:00 US Eastern Monday to Friday, ready by 07:00 | Steps 16, 19 | 06:00 start, 07:00 alert | Product owner |
| O28 | What Finviz returns at 06:00 (assumed the previous close) | Steps 10, 16 | Verify with the first real download | Engineer |
| O29 | How the batch knows the market was closed | Step 16 | Market-holiday list in settings | Engineer |
| O30 | Stale banner measured in trading days instead of calendar days | Steps 9, 18 | Trading days | Product owner |
| O26 | Carry-forward through the metric views (age from the latest source row) instead of stored carried flags | Steps 11A, 11B, 15 | View semantics as written | Engineer |

## Step dependency summary

```
0 ─┬─ 5 ─┬─ 6 ─┐
   │     │     ├─ 7 ─ 8 ─ 9
   │     ├─ 10 │
   │     ├─ 11 ─┬─ 12 ─┐
   │     │      └─ 11B ┤
   │     ├─ 11A ───────┤
   │     ├─ 13 ─ 13A ─ 14 ─┼─ 15 ─ 16 ─ 17
   │     │           │
1,2,3 ─ 4 ───────────┘ (4 feeds 7)
   └─ 19
7 ─ 18
all ─ 20
```

Steps 1 to 4 (scoring core) can start on day one in parallel with Steps 0 and 5. After Step 5, Steps 10, 11, 11A and 13 are independent of each other. Step 11B needs Step 11 (the SEC client and the shared rate limiter).
Step 13A needs only stored studies from Step 13 and feeds the trials block of the company-page API in Step 18.

---

## Appendix B: traceability of the 55 company-page fields

Each field is collected or derived for every company in the universe (G5) and is read through the `company_page` view (G6). The short-volume and insider fields are views over the raw tables (v5). Test IDs ending in `.x` refer to the step's own tests; T18.6 checks that every field has a value or a reason.

| # | Page field | Collected or derived in step | Tests |
|---|---|---|---|
| 1 | Ticker | 10, 18 | T10.x, T18.2, T18.6 |
| 2 | Company | 10, 18 | T10.x, T18.2, T18.6 |
| 3 | Market cap | 10, 18 | T10.x, T18.2, T18.6 |
| 4 | Price chart | 18 | T18.3 |
| 5 | Cash + Cat. Score | 7, 18 | T7.x, T18.6 |
| 6 | Spring | 7, 18 | T7.x, T18.6 |
| 7 | Setup | 7, 18 | T7.x, T18.6 |
| 8 | Timing | 7, 18 | T7.x, T18.6 |
| 9 | Outlier | 7, 18 | T7.x, T18.6 |
| 10 | Recency (feeds composite, not shown) | 7, 18 | T7.x, T18.6 |
| 11 | Price | 10, 18 | T10.x, T18.2, T18.6 |
| 12 | Market cap | 10, 18 | T10.x, T18.2, T18.6 |
| 13 | vs 52W high | 10, 18 | T10.x, T18.2, T18.6 |
| 14 | vs 200D MA | 10, 18 | T10.x, T18.2, T18.6 |
| 15 | Latest short ratio | 11A, 18 | T11A.x, T18.6 |
| 16 | Trend | 11A, 18 | T11A.x, T18.6 |
| 17 | Δ vs 30d baseline | 11A, 18 | T11A.x, T18.6 |
| 18 | RSI (14) | 10, 18 | T10.x, T18.2, T18.6 |
| 19 | Avg vol | 10, 18 | T10.x, T18.2, T18.6 |
| 20 | Rel vol | 10, 18 | T10.x, T18.2, T18.6 |
| 21 | Week | 10, 18 | T10.x, T18.2, T18.6 |
| 22 | Month | 10, 18 | T10.x, T18.2, T18.6 |
| 23 | Quarter | 10, 18 | T10.x, T18.2, T18.6 |
| 24 | YTD | 10, 18 | T10.x, T18.2, T18.6 |
| 25 | Runway (quarters) | 12, 18 | T12.x, T18.6 |
| 26 | Runway months | 12, 18 | T12.x, T18.6 |
| 27 | Runway rating | 12, 18 | T12.x, T18.6 |
| 28 | Cash/share | 10, 18 | T10.x, T18.2, T18.6 |
| 29 | Quick ratio | 10, 18 | T10.x, T18.2, T18.6 |
| 30 | Debt/equity | 10, 18 | T10.x, T18.2, T18.6 |
| 31 | Inst. transactions | 10, 18 | T10.x, T18.2, T18.6 |
| 32 | Short float | 10, 18 | T10.x, T18.2, T18.6 |
| 33 | Insider own | 10, 18 | T10.x, T18.2, T18.6 |
| 34 | Filings (90d) | 11B, 18 | T11B.x, T18.6 |
| 35 | Open-market BUYS | 11B, 18 | T11B.x, T18.6 |
| 36 | Open-market SALES | 11B, 18 | T11B.x, T18.6 |
| 37 | Officers/dirs BUYING | 11B, 18 | T11B.x, T18.6 |
| 38 | Officers/dirs SELLING | 11B, 18 | T11B.x, T18.6 |
| 39 | % under 10b5-1 | 11B, 18 | T11B.x, T18.6 |
| 40 | Gross margin | 10, 18 | T10.x, T18.2, T18.6 |
| 41 | Op margin | 10, 18 | T10.x, T18.2, T18.6 |
| 42 | Industry | 10, 18 | T10.x, T18.2, T18.6 |
| 43 | MCap bucket | 7, 18 | T7.x, T18.6 |
| 44 | Peer group | 7, 18 | T7.x, T18.6 |
| 45 | Peer count | 7, 18 | T7.x, T18.6 |
| 46 | Earnings date | 10, 18 | T10.x, T18.2, T18.6 |
| 47 | Total studies | 13, 14, 18 | T13.x, T18.6 |
| 48 | Active Phase 3 | 13, 14, 18 | T13.x, T18.6 |
| 49 | Active Phase 2 | 13, 14, 18 | T13.x, T18.6 |
| 50 | Latest trial | 13, 14, 18 | T13.x, T18.6 |
| 51 | Latest status | 13, 14, 18 | T13.x, T18.6 |
| 52 | Next Milestone card | 13, 13A, 18 | T13A.x, T18.6 |
| 53 | Trial Pipeline total / phase chips | 13, 13A, 18 | T13A.x, T18.6 |
| 54 | Indications | 13, 13A, 18 | T13A.x, T18.6 |
| 55 | Upcoming completions list | 13, 13A, 18 | T13A.x, T18.6 |
