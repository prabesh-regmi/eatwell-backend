from datetime import UTC, date, datetime

from app.services.domain.weeks import (
    calendar_weeks,
    current_week_index,
    is_program_recipe_visible_for_user,
)


def test_calendar_weeks_length_and_bounds() -> None:
    joined = datetime(2026, 1, 5, 15, 30, tzinfo=UTC)
    weeks = calendar_weeks(joined, 4)
    assert len(weeks) == 4
    assert weeks[0].week == 1
    assert weeks[0].start_date == date(2026, 1, 5)
    assert weeks[0].end_date == date(2026, 1, 11)
    assert weeks[1].start_date == date(2026, 1, 12)
    assert weeks[3].week == 4
    assert weeks[3].end_date == date(2026, 2, 1)


def test_calendar_weeks_single_week() -> None:
    joined = datetime(2026, 3, 1, tzinfo=UTC)
    weeks = calendar_weeks(joined, 1)
    assert len(weeks) == 1
    assert weeks[0].start_date == date(2026, 3, 1)
    assert weeks[0].end_date == date(2026, 3, 7)


def test_calendar_weeks_zero_returns_empty() -> None:
    joined = datetime(2026, 1, 1, tzinfo=UTC)
    assert calendar_weeks(joined, 0) == []


def test_current_week_index_mid_program() -> None:
    joined = datetime(2026, 1, 5, tzinfo=UTC)
    assert current_week_index(joined, 4, today=date(2026, 1, 5)) == 1
    assert current_week_index(joined, 4, today=date(2026, 1, 11)) == 1
    assert current_week_index(joined, 4, today=date(2026, 1, 12)) == 2
    assert current_week_index(joined, 4, today=date(2026, 1, 4)) == 0
    assert current_week_index(joined, 4, today=date(2026, 2, 2)) == 4


def test_current_week_index_naive_joined() -> None:
    joined = datetime(2026, 6, 1, 12, 0, 0)
    assert current_week_index(joined, 2, today=date(2026, 6, 1)) == 1
    assert current_week_index(joined, 2, today=date(2026, 6, 8)) == 2


def test_recipe_week_visibility_past_and_current() -> None:
    assert is_program_recipe_visible_for_user(0, 2) is False
    assert is_program_recipe_visible_for_user(1, 2) is True
    assert is_program_recipe_visible_for_user(2, 2) is True
    assert is_program_recipe_visible_for_user(3, 2) is False
    assert is_program_recipe_visible_for_user(1, 0) is False


def test_recipe_week_visibility_locked_before_start() -> None:
    assert is_program_recipe_visible_for_user(0, 1) is False
    assert is_program_recipe_visible_for_user(0, 0) is False


def test_current_week_index_timezone_aware_joined() -> None:
    # Late evening US Pacific still maps to UTC calendar date for week start.
    joined = datetime(2026, 1, 5, 23, 0, tzinfo=UTC)
    assert current_week_index(joined, 3, today=date(2026, 1, 5)) == 1
    assert current_week_index(joined, 3, today=date(2026, 1, 12)) == 2


def test_current_week_index_after_end_unlocks_all() -> None:
    joined = datetime(2026, 1, 1, tzinfo=UTC)
    # 2 weeks: Jan 1–7 and Jan 8–14; Jan 15 is after end → returns number_of_weeks
    assert current_week_index(joined, 2, today=date(2026, 1, 15)) == 2
    assert is_program_recipe_visible_for_user(1, 2) is True
    assert is_program_recipe_visible_for_user(2, 2) is True


def test_current_week_index_zero_weeks() -> None:
    joined = datetime(2026, 1, 1, tzinfo=UTC)
    assert current_week_index(joined, 0, today=date(2026, 1, 1)) == 0
    assert current_week_index(joined, -1, today=date(2026, 1, 1)) == 0


def test_calendar_weeks_from_date_input() -> None:
    weeks = calendar_weeks(date(2026, 5, 1), 2)
    assert weeks[0].start_date == date(2026, 5, 1)
    assert weeks[1].end_date == date(2026, 5, 14)
