"""Branch-scoped storage for the interval history reporting boundary."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.analytics.repo.models import ReportCoverage
from app.modules.restaurants.repo.models import Restaurant


class CoverageRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def lock_branch(self, organization_id: UUID, restaurant_id: int) -> None:
        branch = await self.session.scalar(
            select(Restaurant.id)
            .where(
                Restaurant.id == restaurant_id,
                Restaurant.organization_id == organization_id,
            )
            .with_for_update()
        )
        if branch is None:
            raise ValueError("Unknown coverage scope")

    async def get(
        self, organization_id: UUID, restaurant_id: int
    ) -> ReportCoverage | None:
        return await self.session.scalar(
            select(ReportCoverage).where(
                ReportCoverage.restaurant_id == restaurant_id,
                ReportCoverage.organization_id == organization_id,
            )
        )

    async def clock(self) -> datetime:
        return (await self.session.execute(select(func.clock_timestamp()))).scalar_one()

    async def operator(self) -> str:
        return (await self.session.execute(select(func.current_user()))).scalar_one()

    def add(self, row: ReportCoverage) -> None:
        self.session.add(row)
