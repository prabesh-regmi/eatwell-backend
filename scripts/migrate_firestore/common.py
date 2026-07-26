"""Shared migration constants and time helpers."""

from __future__ import annotations

from datetime import UTC, datetime

ADMIN_ID = "5985bf68-9fa6-40c0-9f23-a40d1ca2c062"
ADMIN_EMAIL = "admin@example.com"
ADMIN_PASSWORD = "ChangeMe123!"

_active_admin_id = ADMIN_ID


def set_admin_id(user_id: str) -> None:
    global _active_admin_id
    _active_admin_id = user_id


def admin_id() -> str:
    return _active_admin_id


def ms_to_dt(ms: int | float | None) -> datetime | None:
    if ms is None:
        return None
    try:
        return datetime.fromtimestamp(float(ms) / 1000.0, tz=UTC)
    except (OverflowError, OSError, ValueError, TypeError):
        return None


def firestore_ts_to_dt(value: object) -> datetime | None:
    """Parse Firestore timestamp dict {_seconds,_nanoseconds} or ms int."""
    if value is None:
        return None
    if isinstance(value, dict) and "_seconds" in value:
        try:
            return datetime.fromtimestamp(int(value["_seconds"]), tz=UTC)
        except (OverflowError, OSError, ValueError, TypeError):
            return None
    if isinstance(value, (int, float)):
        # Heuristic: ms vs seconds
        if value > 10_000_000_000:
            return ms_to_dt(value)
        try:
            return datetime.fromtimestamp(float(value), tz=UTC)
        except (OverflowError, OSError, ValueError, TypeError):
            return None
    return None
