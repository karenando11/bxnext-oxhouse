"""The short-volume staleness limit comes from the setting, not from a number in the SQL.

``short_volume_metric_at`` calls the data stale after more than ``max_age.short_volume_trading_days``
weekdays (default 5) since the latest trading day with data. The setting was seeded but never read.
"""

import importlib

from django.db import migrations

FUNCTION = """
CREATE OR REPLACE FUNCTION short_volume_metric_at(as_of date)
RETURNS TABLE (
    company_id bigint,
    as_of_date date,
    latest_trade_date date,
    latest_ratio numeric,
    avg_ratio_5d double precision,
    avg_ratio_30d double precision,
    delta_pts double precision,
    trend text,
    days_in_5d integer,
    days_in_30d integer,
    status text,
    reason_codes text[],
    age_days integer,
    is_stale boolean
)
LANGUAGE sql STABLE AS $$
WITH daily AS (
    SELECT s.company_id,
           s.trade_date,
           sum(s.short_volume)::numeric / sum(s.total_volume) AS ratio
    FROM marketdata_shortvolumedaily s
    WHERE s.company_id IS NOT NULL AND s.trade_date <= as_of
    GROUP BY s.company_id, s.trade_date
    HAVING sum(s.total_volume) > 0
),
ranked AS (
    SELECT d.*, row_number() OVER (PARTITION BY d.company_id ORDER BY d.trade_date DESC) AS rn
    FROM daily d
),
agg AS (
    SELECT r.company_id,
           max(r.trade_date) FILTER (WHERE r.rn = 1) AS latest_trade_date,
           max(r.ratio) FILTER (WHERE r.rn = 1) AS latest_ratio,
           avg(r.ratio) FILTER (WHERE r.rn <= 5) AS avg5,
           avg(r.ratio) AS avg30,
           count(*) FILTER (WHERE r.rn <= 5)::integer AS n5,
           count(*)::integer AS n30
    FROM ranked r
    WHERE r.rn <= 30
    GROUP BY r.company_id
)
SELECT a.company_id,
       as_of,
       a.latest_trade_date,
       CASE WHEN a.n5 >= 5 THEN round(a.latest_ratio, 4) END,
       CASE WHEN a.n5 >= 5 THEN a.avg5::double precision END,
       CASE WHEN a.n5 >= 5 THEN a.avg30::double precision END,
       CASE WHEN a.n5 >= 5 THEN ((a.avg5 - a.avg30) * 100)::double precision END,
       CASE WHEN a.n5 < 5 THEN NULL
            WHEN a.avg5 > a.avg30 THEN 'rising'
            WHEN a.avg5 < a.avg30 THEN 'falling'
            ELSE 'flat' END,
       a.n5,
       a.n30,
       CASE WHEN a.n5 >= 5 THEN 'ok' ELSE 'insufficient_history' END,
       CASE WHEN a.n5 >= 5 THEN ARRAY[]::text[] ELSE ARRAY['insufficient_history']::text[] END,
       (as_of - a.latest_trade_date)::integer,
       (SELECT count(*) FROM generate_series(
            a.latest_trade_date + 1, as_of, interval '1 day') AS g(d)
         WHERE extract(isodow FROM g.d) < 6) > coalesce(
            (SELECT (s.value #>> '{}')::numeric FROM platform_setting s
             WHERE s.key = 'max_age.short_volume_trading_days' AND jsonb_typeof(s.value) = 'number'),
            5
       )
FROM agg a
$$;
"""


def _before(name):
    return getattr(importlib.import_module("apps.marketdata.migrations.0002_short_volume_metric_view"), name)


class Migration(migrations.Migration):
    dependencies = [
        ("marketdata", "0002_short_volume_metric_view"),
        ("platform", "0002_seed_settings"),
    ]

    operations = [
        migrations.RunSQL(
            FUNCTION,
            reverse_sql=_before("FUNCTION").replace(
                "CREATE FUNCTION", "CREATE OR REPLACE FUNCTION", 1
            ),
        )
    ]
