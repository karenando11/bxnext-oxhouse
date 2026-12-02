"""The OpenAPI description of the JSON API, kept beside the views it describes.

``SPEC`` is the source. It is served at ``/api/openapi.json`` for the Swagger page at ``/api/docs``,
and exported to ``docs/openapi.json`` (``python manage.py export_openapi``) so it can be imported
into a REST client. A test fails when a route has no entry here, when an entry has no route, or when
the exported file is out of date, so the description cannot drift unnoticed.

The company page and the health report are large and still growing; their top-level keys are
described and their nested blocks are free-form objects. ``docs/api.md`` describes every key.
"""

from __future__ import annotations

from typing import Any

JSON = "application/json"
Schema = dict[str, Any]


def ref(name: str) -> Schema:
    return {"$ref": f"#/components/schemas/{name}"}


def obj(properties: dict[str, Schema], required: list[str] | None = None, **extra: Any) -> Schema:
    schema: Schema = {"type": "object", "properties": properties}
    if required:
        schema["required"] = required
    return {**schema, **extra}


def arr(items: Schema) -> Schema:
    return {"type": "array", "items": items}


def nullable(schema: Schema) -> Schema:
    return {**schema, "nullable": True}


STRING: Schema = {"type": "string"}
NUMBER: Schema = {"type": "number"}
INTEGER: Schema = {"type": "integer"}
BOOLEAN: Schema = {"type": "boolean"}
DATE: Schema = {"type": "string", "format": "date"}
FREE: Schema = {"type": "object", "additionalProperties": True}


def response(description: str, schema: Schema | str | None = None) -> Schema:
    out: Schema = {"description": description}
    if schema is not None:
        body = ref(schema) if isinstance(schema, str) else schema
        out["content"] = {JSON: {"schema": body}}
    return out


def error_response(description: str) -> Schema:
    return response(description, "Error")


UNAUTHENTICATED = error_response("Not signed in (`authentication_required`).")
BAD_FILTERS = error_response("A filter is not valid (`invalid_filters`); the message names it.")

# --------------------------------------------------------------------------------- parameters

FILTER_NOTE = (
    "A number, or `off`, `null`, `none` or an empty value to switch the filter off. "
    "A filter that is left out takes its value from the default screen (or from `screen`)."
)


def filter_param(name: str, description: str, example: str) -> Schema:
    return {
        "name": name,
        "in": "query",
        "required": False,
        "description": f"{description} {FILTER_NOTE}",
        "schema": STRING,
        "example": example,
    }


FILTER_PARAM_DEFS: dict[str, Schema] = {
    "mcap_min_musd": filter_param("mcap_min_musd", "Minimum market cap, USD millions.", "75"),
    "mcap_max_musd": filter_param("mcap_max_musd", "Maximum market cap, USD millions.", "1000"),
    "price_min": filter_param("price_min", "Minimum price, USD.", "1"),
    "avg_vol_min_k": filter_param(
        "avg_vol_min_k", "Minimum average volume, thousands of shares.", "50"
    ),
    "shares_outstanding_max_m": filter_param(
        "shares_outstanding_max_m", "Maximum shares outstanding, millions.", "500"
    ),
    "composite_floor": filter_param("composite_floor", "Minimum composite score.", "5.5"),
    "outlier_floor": filter_param("outlier_floor", "Minimum outlier score.", "0"),
    "include_sparse": {
        "name": "include_sparse",
        "in": "query",
        "required": False,
        "description": "Include companies in peer groups that are too small to score properly.",
        "schema": {"type": "string", "enum": ["true", "false"]},
    },
    "screen": {
        "name": "screen",
        "in": "query",
        "required": False,
        "description": "Id of a saved screen to start from. Other filters override it.",
        "schema": INTEGER,
    },
}
# Every operation that filters lists these by reference, so the file stays short.
FILTER_PARAMETERS: list[Schema] = [
    {"$ref": f"#/components/parameters/{name}"} for name in FILTER_PARAM_DEFS
]

TICKER_PATH = {
    "name": "ticker",
    "in": "path",
    "required": True,
    "description": "The ticker, in any case.",
    "schema": STRING,
    "example": "ABEO",
}

# ------------------------------------------------------------------------------------ schemas

NEXT_CATALYST = obj(
    {
        "date": nullable(DATE),
        "phase": nullable(STRING),
        "overdue": nullable(BOOLEAN),
        "source": nullable({"type": "string", "enum": ["clinical", "financing", "none"]}),
        "financing_date": nullable(DATE),
    }
)

DISPLAY_SCORES = obj(
    {k: NUMBER for k in ("composite", "cash_health", "milestone", "outlier")},
    description="The four scores rounded half up to one decimal, as they are shown.",
)

SCREENER_ROW = obj(
    {
        "rank": INTEGER,
        "company_id": INTEGER,
        "ticker": STRING,
        "company": STRING,
        "industry": STRING,
        "mcap_musd": nullable(NUMBER),
        "price": nullable(NUMBER),
        "composite": NUMBER,
        "cash_health": NUMBER,
        "milestone": NUMBER,
        "outlier": NUMBER,
        "display": DISPLAY_SCORES,
        "peer_group": STRING,
        "next_catalyst": NEXT_CATALYST,
        "runway_months": nullable(NUMBER),
    },
    description="Scores are unrounded; `display` has them as shown.",
)

FRESHNESS = {
    "as_of_date": DATE,
    "age_days": {**INTEGER, "description": "Calendar days since the score run's market date."},
    "stale": {
        **BOOLEAN,
        "description": "True after more than `stale.snapshot_days` trading days (default 3).",
    },
    "stale_banner": nullable(STRING),
    "is_fixture": {**BOOLEAN, "description": "True when the data is a fixture load."},
}

FILTERS = obj(
    {
        "mcap_min_musd": nullable(NUMBER),
        "mcap_max_musd": nullable(NUMBER),
        "price_min": nullable(NUMBER),
        "avg_vol_min_k": nullable(NUMBER),
        "shares_outstanding_max_m": nullable(NUMBER),
        "composite_floor": nullable(NUMBER),
        "outlier_floor": nullable(NUMBER),
        "include_sparse": BOOLEAN,
    },
    description="Every filter; a null switches that filter off.",
)

FAILURE = obj(
    {
        "reason": {**STRING, "example": "price_min"},
        "filter": {
            "type": "string",
            "enum": [
                "market_cap",
                "price",
                "avg_volume",
                "shares_outstanding",
                "composite",
                "outlier",
                "peer_group",
            ],
        },
        "actual": {
            "description": "The company's value; null when it is missing.",
            "nullable": True,
        },
        "threshold": {"description": "The limit it missed.", "nullable": True},
        "comparison": {
            "type": "string",
            "enum": ["at_least", "at_most", "present", "not_sparse"],
        },
    }
)

SAVED_SCREEN = obj(
    {
        "id": INTEGER,
        "name": STRING,
        "owner": STRING,
        "is_default": BOOLEAN,
        "filters": ref("Filters"),
        "updated_at": {"type": "string", "format": "date-time"},
    }
)

FUNNEL_ITEM = obj(
    {
        "ticker": STRING,
        "company": STRING,
        "from": {"type": "string", "enum": ["passed", "excluded", "absent"]},
        "to": {"type": "string", "enum": ["passed", "excluded", "absent"]},
        "reason": {
            **STRING,
            "description": "The failed filters, `passed_all_filters`, `new_to_universe` or "
            "`left_universe`.",
        },
    }
)

COMPANY_PAGE = obj(
    {
        "ticker": STRING,
        "company": STRING,
        "as_of_date": DATE,
        "today": DATE,
        "is_fixture": BOOLEAN,
        "header": {**FREE, "description": "Ticker, company, industry, peer group, data dates."},
        "chart": {**FREE, "description": "`{provider: tradingview, symbol}`; nothing is stored."},
        "banners": {
            **arr(obj({"code": STRING, "message": STRING, "block": STRING})),
            "description": "The stale-data banners that apply.",
        },
        "tiles": {**FREE, "description": "Price, market cap, distances, ownership and so on."},
        "momentum": {**FREE, "description": "RSI, volume and performance."},
        "balance_sheet": {**FREE, "description": "Cash per share, ratios and margins."},
        "ownership": {**FREE, "description": "Short float, institutional and insider ownership."},
        "scores": {**FREE, "description": "The five scores with their components."},
        "runway": {**FREE, "description": "Cash, burn, months, quarters, rating and the cap."},
        "catalyst": {**FREE, "description": "The chosen date, phase and every candidate."},
        "trials": {**FREE, "description": "Counts, next milestone, pipeline and indications."},
        "short_selling": {**FREE, "description": "Short volume (not short interest)."},
        "insider": {**FREE, "description": "Form 4 activity over 90 days."},
        "vintage": {**arr(FREE), "description": "Each block's as-of date and source."},
        "fields": {
            "type": "object",
            "description": "All 55 fields keyed by name; each has a value or a reason.",
            "additionalProperties": obj(
                {
                    "n": INTEGER,
                    "label": STRING,
                    "value": {"nullable": True},
                    "reason": nullable(STRING),
                }
            ),
        },
    },
    description="Everything the company page shows. See docs/api.md for every key.",
)

HEALTH = obj(
    {
        "generated_at": {"type": "string", "format": "date-time"},
        "last_batch": {**FREE, "nullable": True, "description": "The latest batch and its steps."},
        "sources": {**arr(FREE), "description": "Last success and last failure per feed."},
        "quality_checks": {**arr(FREE), "description": "Checks of the last batch, failures first."},
        "inputs": {**FREE, "nullable": True, "description": "Fresh, carried, expired, missing."},
        "active_alerts": {**arr(FREE), "description": "Conditions raised now."},
        "history": {**arr(FREE), "description": "The last 30 batch runs."},
    }
)

SCHEMAS: dict[str, Schema] = {
    "Error": obj(
        {
            "error": {**STRING, "example": "authentication_required"},
            "message": STRING,
            "login_url": {**STRING, "description": "Only on a 401."},
        },
        ["error", "message"],
    ),
    "Filters": FILTERS,
    "Failure": FAILURE,
    "SavedScreen": SAVED_SCREEN,
    "ScreenerRow": SCREENER_ROW,
    "ScreenerResponse": obj(
        {
            **FRESHNESS,
            "filters": ref("Filters"),
            "universe_n": INTEGER,
            "count": INTEGER,
            "rows": arr(ref("ScreenerRow")),
        },
        description="With no completed score run the response is `{empty: true, count: 0, "
        "rows: [], message}`.",
    ),
    "WhyExcluded": obj(
        {
            **FRESHNESS,
            "ticker": STRING,
            "company": STRING,
            "passed": BOOLEAN,
            "rank": nullable(INTEGER),
            "filters": ref("Filters"),
            "failures": arr(ref("Failure")),
        }
    ),
    "NearTheLine": obj(
        {
            **FRESHNESS,
            "filters": ref("Filters"),
            "margin": NUMBER,
            "count": INTEGER,
            "rows": arr(
                {
                    "allOf": [
                        ref("ScreenerRow"),
                        obj({"failures": arr(ref("Failure"))}),
                    ]
                }
            ),
        }
    ),
    "Funnel": obj(
        {
            "days": arr(
                obj(
                    {
                        "date": DATE,
                        "entered": arr(FUNNEL_ITEM),
                        "left": arr(FUNNEL_ITEM),
                    }
                )
            )
        }
    ),
    "SavedScreens": obj({"screens": arr(ref("SavedScreen"))}),
    "SavedScreenCreate": obj(
        {
            "name": {**STRING, "minLength": 1, "maxLength": 100, "example": "Strict screen"},
            "filters": {
                **ref("Filters"),
                "description": "Filters to save. Unknown keys give 400; missing ones keep their "
                "defaults.",
            },
        },
        ["name"],
    ),
    "CompanyPage": COMPANY_PAGE,
    "Health": HEALTH,
    "Login": obj(
        {"username": STRING, "password": {**STRING, "format": "password"}}, ["username", "password"]
    ),
    "Session": obj(
        {"authenticated": BOOLEAN, "username": {**STRING, "description": "When signed in."}}
    ),
}

# --------------------------------------------------------------------------------------- paths

CSRF_NOTE = (
    "Send the value of the `csrftoken` cookie in an `X-CSRFToken` header "
    "(the Swagger page here does it for you)."
)


def operation(
    summary: str,
    tag: str,
    responses: dict[str, Schema],
    *,
    description: str = "",
    parameters: list[Schema] | None = None,
    body: Schema | None = None,
    public: bool = False,
) -> Schema:
    op: Schema = {"summary": summary, "tags": [tag], "responses": responses}
    if description:
        op["description"] = description
    if parameters:
        op["parameters"] = parameters
    if body is not None:
        op["requestBody"] = {"required": True, "content": {JSON: {"schema": body}}}
    if public:
        op["security"] = []
    else:
        op["responses"] = {**responses, "401": UNAUTHENTICATED}
    return op


PATHS: dict[str, Schema] = {
    "/api/auth/csrf": {
        "get": operation(
            "Set the CSRF cookie",
            "Auth",
            {"200": response("The `csrftoken` cookie is set.", obj({"csrf": STRING}))},
            description="Call once when the app starts.",
            public=True,
        )
    },
    "/api/auth/me": {
        "get": operation(
            "Who is signed in",
            "Auth",
            {"200": response("Works when signed out.", "Session")},
            public=True,
        )
    },
    "/api/auth/login": {
        "post": operation(
            "Sign in",
            "Auth",
            {
                "200": response("Signed in; the session cookie is set.", "Session"),
                "400": error_response(
                    "The body is not a JSON object with a username and password."
                ),
                "401": error_response("Wrong username or password (`invalid_credentials`)."),
                "403": error_response("The CSRF token is missing or wrong."),
            },
            description=CSRF_NOTE,
            body=ref("Login"),
            public=True,
        )
    },
    "/api/auth/logout": {
        "post": operation(
            "Sign out",
            "Auth",
            {"200": response("Signed out.", "Session")},
            description=CSRF_NOTE,
            public=True,
        )
    },
    "/api/screener/": {
        "get": operation(
            "The screener table",
            "Screener",
            {
                "200": response(
                    "Passing companies, ranked by composite (ties by ticker).", "ScreenerResponse"
                ),
                "400": BAD_FILTERS,
            },
            description="Filters run live over the latest completed score run.",
            parameters=FILTER_PARAMETERS,
        )
    },
    "/api/screener/export.csv": {
        "get": operation(
            "The screener table as CSV",
            "Screener",
            {
                "200": {
                    "description": "The same rows as the table. Text cells that start with "
                    "`=`, `+`, `-` or `@` are prefixed with a quote.",
                    "content": {"text/csv": {"schema": STRING}},
                },
                "400": BAD_FILTERS,
            },
            parameters=FILTER_PARAMETERS,
        )
    },
    "/api/screener/near-the-line": {
        "get": operation(
            "Companies that just miss the screen",
            "Screener",
            {
                "200": response("Companies that fail exactly one filter.", "NearTheLine"),
                "400": BAD_FILTERS,
            },
            description="A company whose only failure is the composite floor counts only when it "
            "is within `margin` below it.",
            parameters=[
                *FILTER_PARAMETERS,
                {
                    "name": "margin",
                    "in": "query",
                    "required": False,
                    "description": "How far below the composite floor still counts. Default 0.5.",
                    "schema": NUMBER,
                },
            ],
        )
    },
    "/api/screener/funnel": {
        "get": operation(
            "Who entered and left the default list",
            "Screener",
            {"200": response("Events by day, newest first.", "Funnel"), "400": BAD_FILTERS},
            parameters=[
                {
                    "name": "days",
                    "in": "query",
                    "required": False,
                    "description": "How many days back, 1 to 365. Default 30.",
                    "schema": {"type": "integer", "minimum": 1, "maximum": 365, "default": 30},
                }
            ],
        )
    },
    "/api/screener/why/{ticker}": {
        "get": operation(
            "Why a company passed or was excluded",
            "Screener",
            {
                "200": response(
                    "Every failed filter with the actual value and the threshold.", "WhyExcluded"
                ),
                "400": BAD_FILTERS,
                "404": error_response("The ticker is not in the universe (`unknown_ticker`)."),
            },
            parameters=[TICKER_PATH, *FILTER_PARAMETERS],
        )
    },
    "/api/screens/": {
        "get": operation(
            "Saved screens",
            "Saved screens",
            {"200": response("All screens, the default first.", "SavedScreens")},
            description="Saved screens are shared; the owner is recorded.",
        ),
        "post": operation(
            "Save a screen",
            "Saved screens",
            {
                "201": response("Saved.", "SavedScreen"),
                "400": error_response("The name or a filter is not valid."),
                "403": error_response("The CSRF token is missing or wrong."),
                "409": error_response("You already have a screen with that name (`name_taken`)."),
            },
            description=CSRF_NOTE,
            body=ref("SavedScreenCreate"),
        ),
    },
    "/api/screens/{screen_id}": {
        "get": operation(
            "One saved screen",
            "Saved screens",
            {
                "200": response("The screen.", "SavedScreen"),
                "404": error_response("No such screen."),
            },
            parameters=[{"name": "screen_id", "in": "path", "required": True, "schema": INTEGER}],
        ),
        "delete": operation(
            "Delete a saved screen",
            "Saved screens",
            {
                "200": response("Deleted.", obj({"deleted": INTEGER})),
                "403": error_response("Not the owner, or the default screen (`forbidden`)."),
                "404": error_response("No such screen."),
            },
            description=CSRF_NOTE,
            parameters=[{"name": "screen_id", "in": "path", "required": True, "schema": INTEGER}],
        ),
    },
    "/api/company/{ticker}": {
        "get": operation(
            "The company page",
            "Company",
            {
                "200": response("Every block of the page and all 55 fields.", "CompanyPage"),
                "404": error_response("No page for that ticker (`unknown_ticker`)."),
            },
            description="One read of the latest completed score run plus the trial lists. Every "
            "missing value has a reason in `fields`.",
            parameters=[TICKER_PATH],
        )
    },
    "/api/health": {
        "get": operation(
            "Pipeline health",
            "Health",
            {"200": response("What the last daily batch did and what needs attention.", "Health")},
        )
    },
}

SPEC: dict[str, Any] = {
    "openapi": "3.0.3",
    "info": {
        "title": "OxHouse Research API",
        "version": "1.0.0",
        "description": (
            "JSON API for the screener, the company page and pipeline health. Sign in once; the "
            "session cookie then authorises every call. Unsafe requests (POST, DELETE) also need "
            "the CSRF token in an `X-CSRFToken` header. Errors are `{error, message}`."
        ),
    },
    "servers": [{"url": "/", "description": "This server"}],
    "tags": [
        {"name": "Auth"},
        {"name": "Screener"},
        {"name": "Saved screens"},
        {"name": "Company"},
        {"name": "Health"},
    ],
    "security": [{"sessionCookie": []}],
    "paths": PATHS,
    "components": {
        "securitySchemes": {
            "sessionCookie": {
                "type": "apiKey",
                "in": "cookie",
                "name": "sessionid",
                "description": "Sign in first (POST /api/auth/login, or the Django admin login). "
                "The browser sends the cookie by itself.",
            }
        },
        "parameters": FILTER_PARAM_DEFS,
        "schemas": SCHEMAS,
    },
}
