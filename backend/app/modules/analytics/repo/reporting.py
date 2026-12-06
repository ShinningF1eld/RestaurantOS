"""Scoped PostgreSQL report queries over committed management facts."""

from typing import Any

from sqlalchemy import String, case, func, literal, select
from sqlalchemy.sql.elements import ColumnElement
from sqlalchemy.sql.selectable import CTE
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.analytics.domain.reporting import (
    BANGKOK,
    GROSS_STATUSES,
    Granularity,
    OrderBucket,
    ReportPeriod,
    Window,
)
from app.modules.analytics.domain.reporting import compare
from app.modules.analytics.domain.sales import (
    SalesAmounts,
    SalesRow,
    SalesSummary,
    SalesTable,
    summarize,
)
from app.modules.orders.repo.models import Order, OrderItem
from app.modules.restaurants.repo.models import Restaurant
from app.modules.tenancy.access import restaurant_scope
from app.modules.tenancy.domain.policies import AccessContext


class ReportRepository:
    def __init__(self, session: AsyncSession, scope: AccessContext, restaurant_id: int):
        self._session = session
        self._scope = scope
        self._restaurant_id = restaurant_id

    async def order_buckets(
        self, window: Window, granularity: Granularity
    ) -> list[OrderBucket]:
        local_time = func.timezone(BANGKOK.key, func.timezone("UTC", Order.created_at))
        bucket = func.date_trunc(granularity, local_time)
        completed = Order.status == "COMPLETED"
        result = await self._session.execute(
            select(
                bucket.label("local_start"),
                func.coalesce(
                    func.sum(Order.total).filter(Order.status.in_(GROSS_STATUSES)), 0
                ).label("gross"),
                func.coalesce(func.sum(Order.total).filter(completed), 0).label(
                    "sales"
                ),
                func.count().filter(completed).label("completed"),
                func.count().filter(Order.status == "CANCELLED").label("cancelled"),
                func.count().filter(Order.status != "DRAFT").label("non_draft"),
            )
            .select_from(Order)
            .join(Restaurant, Restaurant.id == Order.restaurant_id)
            .where(
                Order.restaurant_id == self._restaurant_id,
                restaurant_scope(self._scope),
                Order.created_at >= window.utc_start.replace(tzinfo=None),
                Order.created_at < window.utc_end.replace(tzinfo=None),
            )
            .group_by(bucket)
        )
        return [
            OrderBucket(
                row.local_start.replace(tzinfo=BANGKOK),
                row.gross,
                row.sales,
                row.completed,
                row.cancelled,
                row.non_draft,
            )
            for row in result
        ]

    def _sales_orders(self, periods: ReportPeriod) -> CTE:
        def in_window(window: Window) -> ColumnElement[bool]:
            return (Order.created_at >= window.utc_start.replace(tzinfo=None)) & (
                Order.created_at < window.utc_end.replace(tzinfo=None)
            )

        current = in_window(periods.current)
        return (
            select(
                Order.order_id,
                Order.total,
                Order.created_at,
                current.label("is_current"),
            )
            .join(Restaurant, Restaurant.id == Order.restaurant_id)
            .where(
                Order.restaurant_id == self._restaurant_id,
                restaurant_scope(self._scope),
                Order.status == "COMPLETED",
                current | in_window(periods.prior),
            )
            .cte("completed_orders")
        )

    async def sales_summary(self, periods: ReportPeriod) -> SalesSummary:
        orders = self._sales_orders(periods)
        current = orders.c.is_current
        unknown = OrderItem.menu_snapshot_id.is_(None)

        def total(column: Any, predicate: Any) -> ColumnElement[Any]:
            return func.coalesce(func.sum(column).filter(predicate), 0)

        result = (
            await self._session.execute(
                select(
                    total(orders.c.total, current).label("current_orders"),
                    total(orders.c.total, ~current).label("prior_orders"),
                )
            )
        ).one()
        lines = (
            await self._session.execute(
                select(
                    total(OrderItem.line_total, current).label("current_sales"),
                    total(OrderItem.line_total, ~current).label("prior_sales"),
                    total(OrderItem.quantity, current).label("current_quantity"),
                    total(OrderItem.quantity, ~current).label("prior_quantity"),
                    total(OrderItem.line_total, current & unknown).label(
                        "current_unknown_sales"
                    ),
                    total(OrderItem.line_total, ~current & unknown).label(
                        "prior_unknown_sales"
                    ),
                    total(OrderItem.quantity, current & unknown).label(
                        "current_unknown_quantity"
                    ),
                    total(OrderItem.quantity, ~current & unknown).label(
                        "prior_unknown_quantity"
                    ),
                )
                .select_from(orders)
                .join(OrderItem, OrderItem.order_id == orders.c.order_id)
            )
        ).one()
        return summarize(
            result.current_orders,
            result.prior_orders,
            SalesAmounts(lines.current_sales, lines.current_quantity),
            SalesAmounts(lines.prior_sales, lines.prior_quantity),
            SalesAmounts(lines.current_unknown_sales, lines.current_unknown_quantity),
            SalesAmounts(lines.prior_unknown_sales, lines.prior_unknown_quantity),
        )

    async def sales_page(
        self, periods: ReportPeriod, table: SalesTable, limit: int, offset: int
    ) -> tuple[int, list[SalesRow]]:
        orders = self._sales_orders(periods)
        current = orders.c.is_current
        stable_id = (
            OrderItem.menu_snapshot_id
            if table == "categories"
            else func.coalesce(OrderItem.item_snapshot_id, OrderItem.menu_item_id)
        )
        label = (
            func.coalesce(OrderItem.menu_snapshot_name, "Unknown")
            if table == "categories"
            else OrderItem.item_name
        )
        legacy_name = (
            case((stable_id.is_(None), label))
            if table == "items"
            else literal(None, String)
        )
        identity = (stable_id, legacy_name)
        window_order = (
            current.desc(),
            orders.c.created_at.desc(),
            orders.c.order_id.desc(),
            OrderItem.order_item_id.desc(),
        )
        ranked = (
            select(
                stable_id.label("stable_id"),
                legacy_name.label("legacy_name"),
                label.label("label"),
                func.coalesce(
                    func.sum(OrderItem.line_total)
                    .filter(current)
                    .over(partition_by=identity),
                    0,
                ).label("current_sales"),
                func.coalesce(
                    func.sum(OrderItem.line_total)
                    .filter(~current)
                    .over(partition_by=identity),
                    0,
                ).label("prior_sales"),
                func.coalesce(
                    func.sum(OrderItem.quantity)
                    .filter(current)
                    .over(partition_by=identity),
                    0,
                ).label("current_quantity"),
                func.coalesce(
                    func.sum(OrderItem.quantity)
                    .filter(~current)
                    .over(partition_by=identity),
                    0,
                ).label("prior_quantity"),
                func.row_number()
                .over(partition_by=identity, order_by=window_order)
                .label("position"),
            )
            .select_from(orders)
            .join(OrderItem, OrderItem.order_id == orders.c.order_id)
            .cte("ranked_sales")
        )
        # Counting independently of OFFSET also covers empty pages.
        count = select(func.count()).select_from(ranked).where(ranked.c.position == 1)
        result = await self._session.execute(
            select(ranked, count.scalar_subquery().label("total_rows"))
            .where(ranked.c.position == 1)
            .order_by(
                ranked.c.current_sales.desc(),
                ranked.c.stable_id.asc().nulls_last(),
                ranked.c.legacy_name.collate("C").asc().nulls_last(),
            )
            .limit(limit)
            .offset(offset)
        )
        page = result.all()
        total_rows = page[0].total_rows if page else await self._session.scalar(count)
        rows = [
            SalesRow(
                id=row.stable_id,
                label=row.label,
                identity=(
                    "id"
                    if row.stable_id is not None
                    else "legacy_name"
                    if table == "items"
                    else "unknown"
                ),
                sales=compare(row.current_sales, row.prior_sales),
                quantity=compare(row.current_quantity, row.prior_quantity),
            )
            for row in page
        ]
        return int(total_rows or 0), rows
