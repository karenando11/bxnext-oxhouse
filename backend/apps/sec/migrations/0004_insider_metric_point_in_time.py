"""The insider metrics as they stood on any past date.

Two fixes to ``insider_metric_at``:

* An original Form 4 is dropped only by an amendment that had been filed by the date asked for.
  Before, the original vanished from every date once its amendment existed, so a date between the
  two filings counted neither.
* The last successful submissions fetch is the last one on or before that date, in US Eastern
  time. Before, a fetch made later made an earlier date look fetched, and a fetch at 23:30 ET
  (already tomorrow in UTC) gave an age of -1.

* The days after which the metrics count as stale come from the setting
  ``max_age.insider_days`` (default 7), as the requirements say, not from a number in the SQL.

The view ``sec_form4_filing_effective`` is no longer read by anything and is dropped.
"""

import importlib

from django.db import migrations

FUNCTION = """
CREATE OR REPLACE FUNCTION insider_metric_at(as_of date)
RETURNS TABLE (
    company_id bigint,
    as_of_date date,
    window_days integer,
    filings_count integer,
    open_market_buys_count integer,
    open_market_sales_count integer,
    officers_directors_buying_count integer,
    officers_directors_selling_count integer,
    pct_10b5_1_dollars double precision,
    status text,
    reason_codes text[],
    age_days integer,
    is_stale boolean
)
LANGUAGE sql STABLE AS $$
WITH feed AS (
    SELECT c.id AS company_id,
           max((sc.completed_at AT TIME ZONE 'America/New_York')::date) AS last_ok
    FROM companies_company c
    LEFT JOIN platform_sourcecall sc
           ON sc.feed = 'sec_submissions' AND sc.scope_key = c.cik AND sc.status = 'ok'
              AND sc.completed_at IS NOT NULL
              AND (sc.completed_at AT TIME ZONE 'America/New_York')::date <= as_of
    WHERE c.status = 'active'
    GROUP BY c.id
),
live AS (
    SELECT f.id, f.company_id, f.is_10b5_1
    FROM sec_secform4filing f
    WHERE f.parse_status = 'ok'
      AND f.filed_at <= as_of AND f.filed_at >= as_of - 90
      AND NOT EXISTS (
          SELECT 1 FROM sec_secform4filing a
          WHERE a.amends_accession = f.accession AND a.parse_status = 'ok'
            AND a.filed_at <= as_of
      )
),
tx AS (
    SELECT l.company_id, l.id AS filing_id, l.is_10b5_1, t.transaction_code,
           t.reporting_owner_cik, t.is_officer, t.is_director, t.amount_usd
    FROM live l
    JOIN sec_secform4transaction t ON t.filing_id = l.id
),
per_company AS (
    SELECT l.company_id,
           count(DISTINCT l.id)::integer AS filings,
           count(*) FILTER (WHERE x.transaction_code = 'P')::integer AS buys,
           count(*) FILTER (WHERE x.transaction_code = 'S')::integer AS sales
    FROM live l
    LEFT JOIN tx x ON x.filing_id = l.id
    GROUP BY l.company_id
),
owners AS (
    SELECT x.company_id,
           count(DISTINCT x.reporting_owner_cik) FILTER (
               WHERE (x.is_officer OR x.is_director)
                 AND x.filing_id IN (SELECT filing_id FROM tx WHERE transaction_code = 'P')
           )::integer AS buying,
           count(DISTINCT x.reporting_owner_cik) FILTER (
               WHERE (x.is_officer OR x.is_director)
                 AND x.filing_id IN (SELECT filing_id FROM tx WHERE transaction_code = 'S')
           )::integer AS selling,
           sum(x.amount_usd) FILTER (WHERE x.transaction_code = 'S') AS sale_dollars,
           sum(x.amount_usd) FILTER (WHERE x.transaction_code = 'S' AND x.is_10b5_1)
               AS planned_sale_dollars
    FROM tx x
    GROUP BY x.company_id
)
SELECT f.company_id,
       as_of,
       90,
       CASE WHEN f.last_ok IS NULL THEN NULL ELSE coalesce(p.filings, 0) END,
       CASE WHEN f.last_ok IS NULL THEN NULL ELSE coalesce(p.buys, 0) END,
       CASE WHEN f.last_ok IS NULL THEN NULL ELSE coalesce(p.sales, 0) END,
       CASE WHEN f.last_ok IS NULL THEN NULL ELSE coalesce(o.buying, 0) END,
       CASE WHEN f.last_ok IS NULL THEN NULL ELSE coalesce(o.selling, 0) END,
       CASE WHEN o.sale_dollars > 0
            THEN (100 * coalesce(o.planned_sale_dollars, 0) / o.sale_dollars)::double precision
       END,
       CASE WHEN f.last_ok IS NULL THEN 'unavailable' ELSE 'ok' END,
       CASE WHEN f.last_ok IS NULL THEN ARRAY['fetch_error']::text[] ELSE ARRAY[]::text[] END,
       (as_of - f.last_ok)::integer,
       coalesce(
           (as_of - f.last_ok) > coalesce(
               (SELECT (s.value #>> '{}')::numeric FROM platform_setting s
                WHERE s.key = 'max_age.insider_days' AND jsonb_typeof(s.value) = 'number'),
               7
           ),
           true
       )
FROM feed f
LEFT JOIN per_company p ON p.company_id = f.company_id
LEFT JOIN owners o ON o.company_id = f.company_id
$$;
"""


def _before(name):
    return getattr(importlib.import_module("apps.sec.migrations.0002_insider_metric_view"), name)


class Migration(migrations.Migration):
    dependencies = [("sec", "0003_runwaycalc_notes"), ("platform", "0002_seed_settings")]

    operations = [
        migrations.RunSQL(
            FUNCTION,
            reverse_sql=_before("FUNCTION").replace(
                "CREATE FUNCTION", "CREATE OR REPLACE FUNCTION", 1
            ),
        ),
        migrations.RunSQL(
            "DROP VIEW IF EXISTS sec_form4_filing_effective",
            reverse_sql=_before("EFFECTIVE_FILINGS"),
        ),
    ]
