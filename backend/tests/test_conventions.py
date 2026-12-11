from dataclasses import dataclass
from datetime import date

import pytest

from app.services.conventions import (
    Closing,
    ConventionConflict,
    active_on,
    is_active_on,
    plan_new_period,
)


@dataclass
class P:
    valid_from: date
    valid_to: date | None = None


def test_is_active_on_bounds_inclusive():
    p = P(date(2027, 1, 1), date(2027, 12, 31))
    assert is_active_on(p, date(2027, 1, 1))
    assert is_active_on(p, date(2027, 12, 31))
    assert not is_active_on(p, date(2026, 12, 31))
    assert not is_active_on(p, date(2028, 1, 1))


def test_active_on_picks_matching_period():
    old = P(date(2026, 1, 1), date(2026, 12, 31))
    new = P(date(2027, 1, 1))
    assert active_on([old, new], date(2026, 6, 1)) is old
    assert active_on([old, new], date(2027, 6, 1)) is new
    assert active_on([old, new], date(2025, 6, 1)) is None
    assert active_on([], date(2027, 1, 1)) is None


def test_first_convention_needs_no_closing():
    assert plan_new_period([], date(2027, 1, 1), None) is None


def test_new_convention_closes_open_one_the_day_before():
    existing = [P(date(2026, 1, 1))]
    assert plan_new_period(existing, date(2027, 1, 1), None) == Closing(0, date(2026, 12, 31))


def test_new_convention_shortens_overlapping_end():
    existing = [P(date(2026, 1, 1), date(2027, 6, 30))]
    assert plan_new_period(existing, date(2027, 1, 1), None) == Closing(0, date(2026, 12, 31))


def test_no_closing_when_previous_already_ended():
    existing = [P(date(2026, 1, 1), date(2026, 6, 30))]
    assert plan_new_period(existing, date(2027, 1, 1), None) is None


def test_only_latest_convention_is_closed():
    existing = [P(date(2025, 1, 1), date(2025, 12, 31)), P(date(2026, 1, 1))]
    assert plan_new_period(existing, date(2027, 1, 1), None) == Closing(1, date(2026, 12, 31))


def test_cannot_rewrite_the_past():
    existing = [P(date(2026, 1, 1))]
    with pytest.raises(ConventionConflict):
        plan_new_period(existing, date(2026, 1, 1), None)
    with pytest.raises(ConventionConflict):
        plan_new_period(existing, date(2025, 6, 1), None)


def test_end_before_start_rejected():
    with pytest.raises(ConventionConflict):
        plan_new_period([], date(2027, 1, 1), date(2026, 12, 31))
