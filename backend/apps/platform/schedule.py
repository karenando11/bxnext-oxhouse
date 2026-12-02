"""The batch's clock: the one market time zone, the scheduled start and deadline, the holidays."""

from __future__ import annotations

from datetime import date, datetime
from datetime import time as clock_time
from zoneinfo import ZoneInfo

from apps.platform.settings_store import get_setting

MARKET_TZ = ZoneInfo("America/New_York")
DEFAULT_START_ET = "06:00"
DEFAULT_DEADLINE_ET = "07:00"


def at(day: date, text: str) -> datetime:
    """``HH:MM`` on ``day`` in US Eastern time, as an aware datetime."""
    hour, minute = (int(part) for part in text.split(":"))
    return datetime.combine(day, clock_time(hour, minute), tzinfo=MARKET_TZ)


def scheduled_start(run_date: date) -> datetime:
    """06:00 US Eastern on the run date (setting ``schedule.batch_start_et``), as an aware time."""
    return at(run_date, str(get_setting("schedule.batch_start_et", DEFAULT_START_ET)))


def deadline_for(run_date: date) -> datetime:
    return at(run_date, str(get_setting("schedule.batch_deadline_et", DEFAULT_DEADLINE_ET)))


def settings_holidays() -> list[date]:
    """Extra market holidays from the ``market_holidays`` setting (ISO dates)."""
    raw = get_setting("market_holidays", []) or []
    return [date.fromisoformat(str(item)) for item in raw]
