"""Read editable settings (the ``Setting`` table) with a default for a missing key."""

from __future__ import annotations

from typing import Any

from apps.platform.models import Setting


def get_setting(key: str, default: Any = None) -> Any:
    row = Setting.objects.filter(key=key).values_list("value", flat=True).first()
    return default if row is None else row


def get_int_setting(key: str, default: int) -> int:
    """A whole-number setting; the default when it is missing or not a whole number."""
    value = get_setting(key)
    return value if isinstance(value, int) and not isinstance(value, bool) else default
