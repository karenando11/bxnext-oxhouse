"""Fixtures for the private (licensed) export files. They are never committed."""

from __future__ import annotations

import csv
import os
import socket
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

import pytest

PRIVATE = Path(__file__).resolve().parent / "fixtures" / "private"


def _private_file(env_var: str, default_name: str) -> Path:
    path = Path(os.environ.get(env_var, PRIVATE / default_name))
    if not path.exists():
        pytest.skip(f"{path} not found. Place it in tests/fixtures/private/ or set {env_var}.")
    return path


@pytest.fixture(scope="session")
def golden_path() -> Path:
    return _private_file("OXHOUSE_GOLDEN_EXPORT", "golden_export_2026-10-12.csv")


@pytest.fixture(scope="session")
def finviz_raw_path() -> Path:
    """A real, unprocessed Finviz export saved with `finviz_contract_check --save`."""
    return _private_file("OXHOUSE_FINVIZ_RAW", "finviz_raw.csv")


@pytest.fixture(scope="session")
def runway_path() -> Path:
    return _private_file("OXHOUSE_RUNWAY_EXPORT", "edgar_runway_export_2026-10-14.csv")


GOLDEN_DAY = date(2026, 10, 12)
GOLDEN_NOW = datetime(2026, 10, 12, 20, 30, tzinfo=UTC)  # 16:30 US Eastern


@pytest.fixture
def golden_day(golden_path: Path, runway_path: Path) -> tuple[Any, list[dict[str, str]]]:
    """The golden day loaded and scored, with the stored composite put back into each result.

    The export has ``eps_this`` blank, so our own composite differs slightly from the stored one
    for some rows. Tests that check counts use the stored composite so the filter logic is checked
    against the numbers the existing system produced.
    """
    from apps.platform.golden import load_golden
    from apps.scoring.models import ScoreResult
    from apps.scoring.service import run_scoring

    load_golden(golden_path, runway_path)
    run = run_scoring(GOLDEN_DAY, now=GOLDEN_NOW)  # the old system's 16:30 snapshot time
    with golden_path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    stored = {r["ticker"]: float(r["composite_score"]) for r in rows}
    results = list(ScoreResult.objects.filter(score_run=run).prefetch_related("company__tickers"))
    for result in results:
        result.composite = stored[result.company.tickers.get().ticker]
    ScoreResult.objects.bulk_update(results, ["composite"])
    return run, rows


@pytest.fixture(autouse=True)
def no_outbound_network(monkeypatch: pytest.MonkeyPatch) -> None:
    """Global rule: tests never reach the network.

    Every Python-level internet connection is refused, loopback included: an HTTP proxy on
    loopback would otherwise carry a "local" connection out to the internet. The test database is
    unaffected, because the PostgreSQL driver opens its sockets in C and never passes through here.
    """

    def refuse(self: socket.socket, address: Any) -> Any:
        if self.family in (socket.AF_INET, socket.AF_INET6):
            host = address[0] if isinstance(address, tuple) and address else address
            raise AssertionError(f"A test tried to open a network connection to {host}")
        return real_connect(self, address)

    real_connect = socket.socket.connect
    monkeypatch.setattr(socket.socket, "connect", refuse)


def pytest_sessionstart(session: pytest.Session) -> None:
    """Tests create a database and write rows, so they must not run against a shared server."""
    from django.conf import settings

    from apps.platform.safety import (
        ALLOW_REMOTE_TESTS_VAR,
        RemoteDatabaseRefused,
        ensure_local_database,
    )

    try:
        ensure_local_database(
            settings.DATABASES["default"]["HOST"],
            "run the test suite",
            allowed=os.environ.get(ALLOW_REMOTE_TESTS_VAR) == "1",
        )
    except RemoteDatabaseRefused as exc:
        pytest.exit(f"{exc} Set {ALLOW_REMOTE_TESTS_VAR}=1 to override.", returncode=2)
