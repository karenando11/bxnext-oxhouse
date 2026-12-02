"""One row per company in ``company_page``, even if a company has two open ticker rows.

The only database rule is one open row per *ticker*, so a ticker change whose old row was never
closed leaves a company with two open tickers. The join to ``companies_tickerhistory`` then
returned the company twice under the same key: the screener listed it twice and the company page
picked one at random. The join now takes the most recently opened ticker.
"""

import importlib

from django.db import migrations

_BEFORE = importlib.import_module("apps.web.migrations.0005_company_page_full_detail").NEW_VIEW
_JOIN = "LEFT JOIN companies_tickerhistory th ON th.company_id = c.id AND th.valid_to IS NULL"
_LATEST = """LEFT JOIN LATERAL (
    SELECT t.ticker
    FROM companies_tickerhistory t
    WHERE t.company_id = c.id AND t.valid_to IS NULL
    ORDER BY t.valid_from DESC, t.id DESC
    LIMIT 1
) th ON true"""

assert _JOIN in _BEFORE
NEW_VIEW = _BEFORE.replace(_JOIN, _LATEST)


def _replace(view: str) -> str:
    return "CREATE OR REPLACE VIEW company_page AS" + view.split("CREATE VIEW company_page AS", 1)[1]


class Migration(migrations.Migration):
    dependencies = [("web", "0005_company_page_full_detail")]

    operations = [migrations.RunSQL(_replace(NEW_VIEW), reverse_sql=_replace(_BEFORE))]
