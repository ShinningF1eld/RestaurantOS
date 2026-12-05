"""Bound management reads and resolve access inside one PostgreSQL snapshot."""

from asyncio import timeout
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import date, datetime, timezone

from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import UnavailableError, ValidationError
from app.modules.analytics.domain.reporting import (
    Overview,
    Period,
    overview,
    report_period,
)
from app.modules.analytics.domain.sales import SalesBreakdown, SalesTable
from app.modules.analytics.repo.reporting import ReportRepository
from app.modules.auth.domain.principal import AuthenticatedPrincipal
from app.modules.tenancy.access import AccessService


class ReportService:
    def __init__(
        self, session: AsyncSession, principal: AuthenticatedPrincipal
    ) -> None:
        self._session = session
        self._access = AccessService(session, principal)

    @asynccontextmanager
    async def _snapshot(self, restaurant_id: int) -> AsyncIterator[ReportRepository]:
        try:
            async with timeout(8), self._session.begin():
                await self._session.execute(
                    text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
                )
                await self._session.execute(
                    text("SET LOCAL statement_timeout = '3000ms'")
                )
                context = await self._access.current()
                await self._access.restaurant(context, restaurant_id, "analytics.read")
                yield ReportRepository(self._session, context, restaurant_id)
        except TimeoutError as error:
            raise UnavailableError(
                "Analytics report timed out. Retry the request."
            ) from error
        except DBAPIError as error:
            if getattr(error.orig, "sqlstate", None) == "57014":
                raise UnavailableError(
                    "Analytics report timed out. Retry the request."
                ) from error
            raise

    async def overview(
        self,
        restaurant_id: int,
        period: Period,
        start_date: date | None = None,
        end_date: date | None = None,
        *,
        as_of: datetime | None = None,
    ) -> Overview:
        async with self._snapshot(restaurant_id) as repository:
            periods = report_period(
                period, as_of or datetime.now(timezone.utc), start_date, end_date
            )
            current = await repository.order_buckets(
                periods.current, periods.granularity
            )
            prior = await repository.order_buckets(periods.prior, periods.granularity)
            return overview(periods, current, prior)

    async def sales_breakdown(
        self,
        restaurant_id: int,
        period: Period,
        start_date: date | None,
        end_date: date | None,
        table: SalesTable,
        limit: int,
        offset: int,
    ) -> SalesBreakdown:
        if not 1 <= limit <= 100 or offset < 0:
            raise ValidationError(
                "Report pagination requires a limit of 1 to 100 and a nonnegative offset"
            )
        async with self._snapshot(restaurant_id) as repository:
            periods = report_period(
                period, datetime.now(timezone.utc), start_date, end_date
            )
            totals = await repository.sales_summary(periods)
            total_rows, rows = await repository.sales_page(
                periods, table, limit, offset
            )
            return SalesBreakdown(
                periods, table, limit, offset, total_rows, totals, rows
            )
