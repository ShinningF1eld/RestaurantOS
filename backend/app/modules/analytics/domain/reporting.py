"""Bangkok report periods and authoritative management metric calculations."""

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from decimal import ROUND_HALF_UP, Decimal
from typing import Literal
from zoneinfo import ZoneInfo

from app.core.errors import ValidationError


BANGKOK = ZoneInfo("Asia/Bangkok")
CURRENCY = "THB"
GROSS_STATUSES = ("SUBMITTED", "ACCEPTED", "PREPARING", "READY", "COMPLETED")
Period = Literal["today", "last_7_complete_days", "last_28_complete_days", "custom"]
Granularity = Literal["hour", "day"]
Reason = Literal[
    "no_completed_orders",
    "no_orders",
    "refunds_not_recorded",
    "no_line_sales",
    "coverage_unavailable",
]


@dataclass(frozen=True, slots=True)
class Window:
    local_start: datetime
    local_end: datetime
    utc_start: datetime
    utc_end: datetime

    @classmethod
    def from_local(cls, start: datetime, end: datetime) -> "Window":
        return cls(
            start, end, start.astimezone(timezone.utc), end.astimezone(timezone.utc)
        )


@dataclass(frozen=True, slots=True)
class ReportPeriod:
    period: Period
    timezone: str
    currency: str
    as_of: datetime
    granularity: Granularity
    current: Window
    prior: Window


def report_period(
    period: Period, as_of: datetime, start: date | None, end: date | None
) -> ReportPeriod:
    local_now = as_of.astimezone(BANGKOK)
    midnight = datetime.combine(local_now.date(), time.min, BANGKOK)
    day = timedelta(days=1)
    if period != "custom" and (start is not None or end is not None):
        raise ValidationError("Dates are only accepted for a custom period")

    if period == "today":
        return ReportPeriod(
            period,
            BANGKOK.key,
            CURRENCY,
            as_of.astimezone(timezone.utc),
            "hour",
            Window.from_local(midnight, local_now),
            Window.from_local(midnight - day, local_now - day),
        )

    if period == "custom":
        if start is None or end is None:
            raise ValidationError("A custom period requires start_date and end_date")
        days = (end - start).days + 1
        if not 1 <= days <= 90 or end >= midnight.date():
            raise ValidationError("A custom period must include 1 to 90 complete dates")
        current_start = datetime.combine(start, time.min, BANGKOK)
        current_end = datetime.combine(end + day, time.min, BANGKOK)
    else:
        days = 7 if period == "last_7_complete_days" else 28
        current_start = midnight - days * day
        current_end = midnight

    try:
        current = Window.from_local(current_start, current_end)
        prior = Window.from_local(current_start - days * day, current_start)
    except OverflowError as error:
        raise ValidationError(
            "The comparison period falls outside supported dates"
        ) from error
    return ReportPeriod(
        period,
        BANGKOK.key,
        CURRENCY,
        as_of.astimezone(timezone.utc),
        "day",
        current,
        prior,
    )


def round_decimal(value: Decimal, precision: str = "0.01") -> Decimal:
    rounded = value.quantize(Decimal(precision), rounding=ROUND_HALF_UP)
    return rounded.copy_abs() if rounded.is_zero() else rounded


@dataclass(frozen=True, slots=True)
class Metric:
    current: Decimal | int | None
    prior: Decimal | int | None
    change: Decimal | int | None
    change_percent: Decimal | None = None
    change_percentage_points: Decimal | None = None
    current_reason: Reason | None = None
    prior_reason: Reason | None = None
    change_reason: Reason | None = None
    change_percent_reason: Literal["zero_baseline"] | Reason | None = None


def compare(
    current: Decimal | int | None,
    prior: Decimal | int | None,
    *,
    reason: Reason | None = None,
    rate: bool = False,
    comparable: bool = True,
    precision: str = "0.01",
) -> Metric:
    current_reason = reason if current is None else None
    prior_reason = reason if prior is None else None
    change_reason = (
        "coverage_unavailable" if not comparable else current_reason or prior_reason
    )
    difference = (
        current - prior
        if comparable and current is not None and prior is not None
        else None
    )
    relative = None
    relative_reason: Literal["zero_baseline"] | Reason | None = None
    if not rate:
        if difference is None:
            relative_reason = change_reason
        elif prior == 0:
            relative_reason = "zero_baseline"
        elif prior is not None:
            relative = round_decimal(Decimal(difference) * 100 / Decimal(prior))
    return Metric(
        current=round_decimal(current, precision)
        if isinstance(current, Decimal)
        else current,
        prior=round_decimal(prior, precision) if isinstance(prior, Decimal) else prior,
        change=(
            None
            if rate
            else round_decimal(difference, precision)
            if isinstance(difference, Decimal)
            else difference
        ),
        change_percent=relative,
        change_percentage_points=(
            round_decimal(Decimal(difference))
            if rate and difference is not None
            else None
        ),
        current_reason=current_reason,
        prior_reason=prior_reason,
        change_reason=change_reason,
        change_percent_reason=relative_reason,
    )


@dataclass(frozen=True, slots=True)
class OrderBucket:
    local_start: datetime
    gross: Decimal
    sales: Decimal
    completed: int
    cancelled: int
    non_draft: int


@dataclass(frozen=True, slots=True)
class OrderTotals:
    gross: Decimal
    sales: Decimal
    completed: int
    cancelled: int
    non_draft: int

    @classmethod
    def from_buckets(cls, buckets: list[OrderBucket]) -> "OrderTotals":
        return cls(
            sum((bucket.gross for bucket in buckets), Decimal(0)),
            sum((bucket.sales for bucket in buckets), Decimal(0)),
            sum(bucket.completed for bucket in buckets),
            sum(bucket.cancelled for bucket in buckets),
            sum(bucket.non_draft for bucket in buckets),
        )

    @property
    def average(self) -> Decimal | None:
        return self.sales / self.completed if self.completed else None

    @property
    def cancellation_rate(self) -> Decimal | None:
        return (
            Decimal(self.cancelled) * 100 / self.non_draft if self.non_draft else None
        )


@dataclass(frozen=True, slots=True)
class SalesBucket:
    local_start: datetime
    local_end: datetime
    partial: bool
    completed_sales: Decimal
    completed_orders: int


def sales_timeline(
    window: Window, granularity: Granularity, buckets: list[OrderBucket]
) -> list[SalesBucket]:
    by_start = {bucket.local_start: bucket for bucket in buckets}
    step = timedelta(hours=1) if granularity == "hour" else timedelta(days=1)
    timeline = []
    start = window.local_start
    while start < window.local_end:
        end = start + step
        bucket = by_start.get(start)
        timeline.append(
            SalesBucket(
                start,
                min(end, window.local_end),
                end > window.local_end,
                round_decimal(bucket.sales if bucket else Decimal(0)),
                bucket.completed if bucket else 0,
            )
        )
        start = end
    return timeline


@dataclass(frozen=True, slots=True)
class Overview:
    range: ReportPeriod
    gross_order_value: Metric
    completed_sales: Metric
    completed_orders: Metric
    average_order_value: Metric
    cancellation_rate: Metric
    cancelled_orders: Metric
    non_draft_orders: Metric
    refund_rate: Metric
    current_timeline: list[SalesBucket]
    prior_timeline: list[SalesBucket]


def overview(
    periods: ReportPeriod,
    current_buckets: list[OrderBucket],
    prior_buckets: list[OrderBucket],
) -> Overview:
    current = OrderTotals.from_buckets(current_buckets)
    prior = OrderTotals.from_buckets(prior_buckets)
    return Overview(
        range=periods,
        gross_order_value=compare(current.gross, prior.gross),
        completed_sales=compare(current.sales, prior.sales),
        completed_orders=compare(current.completed, prior.completed),
        average_order_value=compare(
            current.average, prior.average, reason="no_completed_orders"
        ),
        cancellation_rate=compare(
            current.cancellation_rate,
            prior.cancellation_rate,
            reason="no_orders",
            rate=True,
        ),
        cancelled_orders=compare(current.cancelled, prior.cancelled),
        non_draft_orders=compare(current.non_draft, prior.non_draft),
        refund_rate=compare(None, None, reason="refunds_not_recorded", rate=True),
        current_timeline=sales_timeline(
            periods.current, periods.granularity, current_buckets
        ),
        prior_timeline=sales_timeline(
            periods.prior, periods.granularity, prior_buckets
        ),
    )
