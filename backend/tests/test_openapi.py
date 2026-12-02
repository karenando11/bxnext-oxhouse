"""The OpenAPI description, the Swagger page and the check that they match the routes."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pytest
from django.contrib.auth import get_user_model
from django.test import Client
from django.urls import URLPattern, get_resolver

from apps.web.management.commands.export_openapi import exported
from apps.web.openapi import PATHS, SPEC

HTTP_METHODS = ("get", "post", "put", "patch", "delete")
DOCS_ROUTES = {"/api/docs", "/api/openapi.json"}  # the description does not describe itself
EXPORT = Path(__file__).resolve().parents[2] / "docs" / "openapi.json"


def api_routes() -> set[str]:
    """Every route under /api/, written the OpenAPI way (``{ticker}`` for ``<str:ticker>``)."""
    found: set[str] = set()
    for pattern in get_resolver().url_patterns:
        if getattr(pattern, "namespace", None) is not None or "api/" not in str(pattern.pattern):
            continue
        for inner in pattern.url_patterns:  # type: ignore[union-attr]
            assert isinstance(inner, URLPattern)
            route = "/api/" + str(inner.pattern)
            found.add(re.sub(r"<\w+:(\w+)>", r"{\1}", route))
    return found


def concrete(path: str) -> str:
    return path.replace("{ticker}", "AAA").replace("{screen_id}", "1")


@pytest.fixture
def signed_in(db: None) -> Client:
    client = Client()
    client.force_login(get_user_model().objects.create_user("docs-reader", password="x"))
    return client


# ------------------------------------------------------------------ the description is complete


def test_every_route_is_described_and_every_description_has_a_route() -> None:
    described = set(PATHS)
    routes = api_routes() - DOCS_ROUTES
    assert routes - described == set(), "routes missing from the OpenAPI description"
    assert described - routes == set(), "described paths that are not routes"


@pytest.mark.django_db
def test_the_documented_methods_are_exactly_the_ones_the_routes_accept(signed_in: Client) -> None:
    for path, item in PATHS.items():
        documented = {m for m in HTTP_METHODS if m in item}
        for method in HTTP_METHODS:
            status = getattr(signed_in, method)(concrete(path)).status_code
            if method in documented:
                assert status != 405, f"{method.upper()} {path} is documented but not allowed"
            else:
                assert status == 405, f"{method.upper()} {path} works but is not documented"


def collect_refs(node: Any) -> set[str]:
    if isinstance(node, dict):
        found = {node["$ref"]} if "$ref" in node else set()
        for value in node.values():
            found |= collect_refs(value)
        return found
    if isinstance(node, list):
        return set().union(*(collect_refs(item) for item in node)) if node else set()
    return set()


def test_every_reference_points_at_something_that_exists() -> None:
    components = SPEC["components"]
    for target in collect_refs(SPEC):
        _, _, kind, name = target.split("/")
        assert name in components[kind], target


def test_every_operation_has_a_summary_a_tag_and_responses() -> None:
    tags = {t["name"] for t in SPEC["tags"]}
    for path, item in PATHS.items():
        for method in (m for m in HTTP_METHODS if m in item):
            op = item[method]
            assert op["summary"] and op["responses"], (method, path)
            assert set(op["tags"]) <= tags, (method, path)


def test_endpoints_that_need_sign_in_document_the_401() -> None:
    for path, item in PATHS.items():
        for method in (m for m in HTTP_METHODS if m in item):
            op = item[method]
            if op.get("security") == []:
                continue  # sign-in itself, the CSRF cookie and "who am I"
            assert "401" in op["responses"], (method, path)


def test_path_parameters_are_declared() -> None:
    for path, item in PATHS.items():
        names = set(re.findall(r"{(\w+)}", path))
        for method in (m for m in HTTP_METHODS if m in item):
            declared = {
                p["name"] for p in item[method].get("parameters", []) if p.get("in") == "path"
            }
            assert declared == names, (method, path)


def test_the_filter_parameters_match_the_filters_the_api_accepts() -> None:
    from apps.web.screener_api import NUMERIC_FILTERS

    defined = set(SPEC["components"]["parameters"])
    assert set(NUMERIC_FILTERS) | {"include_sparse", "screen"} == defined


def test_the_exported_file_is_current() -> None:
    assert EXPORT.read_text() == exported(), (
        "docs/openapi.json is out of date: run "
        "`python manage.py export_openapi > ../docs/openapi.json` from backend/"
    )
    assert json.loads(EXPORT.read_text()) == json.loads(json.dumps(SPEC))


# ------------------------------------------------------------------------------ the two pages


@pytest.mark.django_db
def test_the_description_needs_sign_in_and_is_openapi_3() -> None:
    assert Client().get("/api/openapi.json").status_code == 401
    client = Client()
    client.force_login(get_user_model().objects.create_user("reader", password="x"))
    body = client.get("/api/openapi.json").json()
    assert body["openapi"].startswith("3.0")
    assert body["info"]["title"] == "OxHouse Research API"
    assert "/api/screener/" in body["paths"]


@pytest.mark.django_db
def test_the_swagger_page_sends_anyone_not_signed_in_to_the_admin_sign_in() -> None:
    response = Client().get("/api/docs")
    assert response.status_code == 302
    assert response["Location"] == "/admin/login/?next=/api/docs"


@pytest.mark.django_db
def test_the_swagger_page_loads_the_description_and_sends_the_csrf_token(
    signed_in: Client,
) -> None:
    response = signed_in.get("/api/docs")
    assert response.status_code == 200
    page = response.content.decode()
    assert "swagger-ui-bundle.js" in page and '"/api/openapi.json"' in page
    assert "X-CSRFToken" in page and "csrftoken" in page
    assert (
        response["Cache-Control"].startswith("max-age=0") or "no-cache" in response["Cache-Control"]
    )
