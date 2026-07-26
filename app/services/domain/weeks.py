"""Calendar-week helpers for participant program pacing."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta


@dataclass(frozen=True)
class CalendarWeek:
    week: int  # 1-based
    start_date: date
    end_date: date  # inclusive


def _as_utc_date(value: datetime | date) -> date:
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    dt = value
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC).date()


def calendar_weeks(joined_at: datetime | date, number_of_weeks: int) -> list[CalendarWeek]:
    """Build week windows from join date (start of calendar day) for `number_of_weeks`.

    Week 1 starts on the join day; each week is 7 days (start inclusive, end inclusive).
    """
    if number_of_weeks < 1:
        return []
    start = _as_utc_date(joined_at)
    weeks: list[CalendarWeek] = []
    for i in range(number_of_weeks):
        week_start = start + timedelta(days=7 * i)
        week_end = week_start + timedelta(days=6)
        weeks.append(CalendarWeek(week=i + 1, start_date=week_start, end_date=week_end))
    return weeks


def current_week_index(
    joined_at: datetime | date,
    number_of_weeks: int,
    *,
    today: date | None = None,
) -> int:
    """Return 1-based current week index.

    - 0 if before the first week starts
    - `number_of_weeks` if after the last week ends (all weeks unlocked)
    """
    if number_of_weeks < 1:
        return 0
    today = today or datetime.now(UTC).date()
    weeks = calendar_weeks(joined_at, number_of_weeks)
    if today < weeks[0].start_date:
        return 0
    if today > weeks[-1].end_date:
        return number_of_weeks
    for week in weeks:
        if week.start_date <= today <= week.end_date:
            return week.week
    return 0


def is_program_recipe_visible_for_user(recipe_week: int, current_week: int) -> bool:
    """USER visibility: past + current weeks; week 0 is unassigned / hidden."""
    return recipe_week != 0 and 0 < recipe_week <= current_week
