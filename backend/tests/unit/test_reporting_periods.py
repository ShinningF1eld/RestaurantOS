from datetime import date, datetime, timezone
from decimal import Decimal

import pytest

from app.core.errors import ValidationError
from app.modules.analytics.domain.reporting import compare, overview, report_period


NOW = datetime(2026, 12, 5, 2, 15, tzinfo=timezone.utc)


def test_today_compares_equivalent_elapsed_bangkok_hours() -> None:
    period = report_period("today", NOW, None, None)
    assert period.current.local_start.isoformat() == "2026-12-05T00:00:00+07:00"
    assert period.current.utc_start.isoformat() == "2026-12-04T17:00:00+00:00"
    assert period.prior.utc_end.isoformat() == "2026-12-04T02:15:00+00:00"
    data = overview(period, [], [])
    assert len(data.current_timeline) == len(data.prior_timeline) == 10
    assert data.current_timeline[-1].partial
    assert data.current_timeline[-1].completed_sales == Decimal("0.00")
    assert data.completed_sales.change_percent_reason == "zero_baseline"
    assert data.average_order_value.current_reason == "no_completed_orders"
    assert data.cancellation_rate.current_reason == "no_orders"
    assert data.refund_rate.current_reason == "refunds_not_recorded"


@pytest.mark.parametrize(
    ("name", "days"),
    [("last_7_complete_days", 7), ("last_28_complete_days", 28), ("custom", 90)],
)
def test_completed_days_have_adjacent_equal_windows(name, days) -> None:
    start = date(2026, 9, 6) if name == "custom" else None
    end = date(2026, 12, 4) if name == "custom" else None
    period = report_period(name, NOW, start, end)
    assert period.current.local_end.date() == NOW.date()
    assert period.prior.utc_end == period.current.utc_start
    assert (period.current.utc_end - period.current.utc_start).days == days
    assert (period.prior.utc_end - period.prior.utc_start).days == days
    assert len(overview(period, [], []).current_timeline) == days


@pytest.mark.parametrize(
    ("start", "end"),
    [
        (None, date(2026, 12, 4)),
        (date(2026, 12, 4), date(2026, 12, 3)),
        (date(2026, 12, 4), date(2026, 12, 5)),
        (date(2026, 9, 5), date(2026, 12, 4)),
        (date.min, date.min),
    ],
)
def test_custom_rejects_invalid_bounds(start, end) -> None:
    with pytest.raises(ValidationError):
        report_period("custom", NOW, start, end)


def test_comparison_rounds_after_subtraction_and_division() -> None:
    metric = compare(Decimal("2.015"), Decimal("1.004"))
    assert str(metric.current) == "2.02"
    assert str(metric.change) == "1.01"
    assert str(metric.change_percent) == "100.70"
    rate = compare(Decimal("25"), Decimal("5.005"), rate=True)
    assert str(rate.change_percentage_points) == "20.00"
    assert rate.change_percent is None
