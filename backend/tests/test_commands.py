"""Smoke tests for the management commands the scheduler and the operator run.

Each command is run end to end on an empty database (no network is needed with no companies), so a
typo in a command's wiring fails here and not on the first morning it runs.
"""

from __future__ import annotations

import io
from pathlib import Path

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError


def run(name: str, *args: str) -> str:
    out = io.StringIO()
    call_command(name, *args, stdout=out, stderr=io.StringIO())
    return out.getvalue()


@pytest.mark.django_db
@pytest.mark.parametrize("name", ["calculate_runway", "derive_catalyst", "collect_trials"])
def test_the_per_company_commands_run_on_an_empty_universe(name: str) -> None:
    assert run(name, "--date", "2026-10-12").startswith("0 companies")


@pytest.mark.django_db
@pytest.mark.parametrize(
    "name",
    [
        "calculate_runway",
        "derive_catalyst",
        "collect_trials",
        "collect_sec",
        "ingest_finviz",
        "run_batch",
        "score_day",
        "screen_day",
    ],
)
def test_a_bad_date_is_a_clear_error(name: str) -> None:
    args = ("nonsense",) if name in {"score_day", "screen_day"} else ("--date", "nonsense")
    with pytest.raises(CommandError, match="Not a date: nonsense"):
        run(name, *args)


@pytest.mark.django_db
def test_a_dry_run_needs_its_fixtures() -> None:
    with pytest.raises(CommandError, match="--fixtures"):
        run("run_batch", "--dry-run")


@pytest.mark.django_db
def test_check_disk_reports_each_path(tmp_path: Path) -> None:
    out = run("check_disk", "--path", str(tmp_path), "--limit", "100")
    assert f"{tmp_path}:" in out and "% used" in out
