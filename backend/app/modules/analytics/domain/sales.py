"""Management sales reports over completed order line snapshots."""

from dataclasses import dataclass
from decimal import Decimal
from typing import Literal

from app.modules.analytics.domain.reporting import Metric, ReportPeriod, compare


SalesTable = Literal["items", "categories"]


@dataclass(frozen=True, slots=True)
class SalesAmounts:
    sales: Decimal
    quantity: int


@dataclass(frozen=True, slots=True)
class SalesRow:
    id: int | None
    label: str
    identity: Literal["id", "legacy_name", "unknown"]
    sales: Metric
    quantity: Metric


@dataclass(frozen=True, slots=True)
class SalesSummary:
    order_sales: Metric
    line_sales: Metric
    quantity: Metric
    line_sales_minus_order_sales: Metric
    unknown_category_sales: Metric
    unknown_category_quantity: Metric
    unknown_category_sales_share: Metric


@dataclass(frozen=True, slots=True)
class SalesBreakdown:
    range: ReportPeriod
    table: SalesTable
    limit: int
    offset: int
    total_rows: int
    totals: SalesSummary
    rows: list[SalesRow]


def summarize(
    current_orders: Decimal,
    prior_orders: Decimal,
    current_lines: SalesAmounts,
    prior_lines: SalesAmounts,
    current_unknown: SalesAmounts,
    prior_unknown: SalesAmounts,
) -> SalesSummary:
    return SalesSummary(
        order_sales=compare(current_orders, prior_orders),
        line_sales=compare(current_lines.sales, prior_lines.sales),
        quantity=compare(current_lines.quantity, prior_lines.quantity),
        line_sales_minus_order_sales=compare(
            current_lines.sales - current_orders, prior_lines.sales - prior_orders
        ),
        unknown_category_sales=compare(current_unknown.sales, prior_unknown.sales),
        unknown_category_quantity=compare(
            current_unknown.quantity, prior_unknown.quantity
        ),
        unknown_category_sales_share=compare(
            current_unknown.sales * 100 / current_lines.sales
            if current_lines.sales
            else None,
            prior_unknown.sales * 100 / prior_lines.sales
            if prior_lines.sales
            else None,
            reason="no_line_sales",
            rate=True,
        ),
    )
