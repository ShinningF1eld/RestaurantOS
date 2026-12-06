"""Interval coverage and inventory report payloads."""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Literal

from app.modules.analytics.domain.reporting import Metric, ReportPeriod, Window, compare


InventoryTable = Literal[
    "ingredients", "availability", "stockout_intervals", "availability_intervals"
]
CoverageStatus = Literal["uninitialized", "uncovered", "partial", "covered"]


@dataclass(frozen=True, slots=True)
class CoveredWindow:
    status: CoverageStatus
    start: datetime | None
    end: datetime | None

    @classmethod
    def observe(cls, window: Window, boundary: datetime | None) -> "CoveredWindow":
        if boundary is None:
            return cls("uninitialized", None, None)
        if boundary <= window.utc_start:
            return cls("covered", window.utc_start, window.utc_end)
        if boundary >= window.utc_end:
            return cls("uncovered", None, None)
        return cls("partial", boundary, window.utc_end)


@dataclass(frozen=True, slots=True)
class Coverage:
    observed_at: datetime | None
    current: CoveredWindow
    prior: CoveredWindow

    @classmethod
    def observe(cls, period: ReportPeriod, boundary: datetime | None) -> "Coverage":
        return cls(
            boundary,
            CoveredWindow.observe(period.current, boundary),
            CoveredWindow.observe(period.prior, boundary),
        )

    def compare(self, current: int, prior: int) -> Metric:
        return compare(
            current if self.current.start is not None else None,
            prior if self.prior.start is not None else None,
            reason="coverage_unavailable",
            comparable=self.current.status == self.prior.status == "covered",
        )


@dataclass(frozen=True, slots=True)
class IngredientUsage:
    unit: str
    usage: Metric
    waste: Metric


@dataclass(frozen=True, slots=True)
class IngredientRow:
    id: int
    name: str
    movement: IngredientUsage
    stockout_starts: Metric
    stockout_seconds: Metric


@dataclass(frozen=True, slots=True)
class AvailabilityRow:
    id: int
    name: str
    enabled_seconds: Metric
    disabled_seconds: Metric


@dataclass(frozen=True, slots=True)
class IntervalRow:
    id: int
    opened_at: datetime
    closed_at: datetime | None
    opening_reason: str
    closing_reason: str | None
    enabled: bool | None
    current_seconds: int | None
    prior_seconds: int | None


@dataclass(frozen=True, slots=True)
class InventoryTotals:
    movements: list[IngredientUsage]
    stockout_starts: Metric | None = None
    stockout_seconds: Metric | None = None
    enabled_seconds: Metric | None = None
    disabled_seconds: Metric | None = None


@dataclass(frozen=True, slots=True)
class InventoryReport:
    range: ReportPeriod
    coverage: Coverage
    table: InventoryTable
    limit: int
    offset: int
    total_rows: int
    totals: InventoryTotals
    rows: list[IngredientRow] | list[AvailabilityRow] | list[IntervalRow]


def movement_totals(
    unit: str,
    current_usage: Decimal,
    prior_usage: Decimal,
    current_waste: Decimal,
    prior_waste: Decimal,
) -> IngredientUsage:
    return IngredientUsage(
        unit,
        compare(current_usage, prior_usage, precision="0.001"),
        compare(current_waste, prior_waste, precision="0.001"),
    )
