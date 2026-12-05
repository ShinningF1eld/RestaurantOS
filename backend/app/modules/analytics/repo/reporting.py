"""Scoped PostgreSQL report queries over committed management facts."""

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.analytics.domain.reporting import (
    BANGKOK,
    GROSS_STATUSES,
    Granularity,
    OrderBucket,
    Window,
)
from app.modules.orders.repo.models import Order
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
