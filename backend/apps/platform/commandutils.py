"""Helpers shared by the management commands."""

from __future__ import annotations

from datetime import date, datetime

from django.core.management.base import CommandError

from apps.platform.schedule import MARKET_TZ


def parse_day(text: str | None) -> date:
    """A command's date argument: ``YYYY-MM-DD``, or today in US Eastern when it is not given."""
    if not text:
        return datetime.now(MARKET_TZ).date()
    try:
        return date.fromisoformat(text)
    except ValueError as exc:
        raise CommandError(f"Not a date: {text}") from exc
