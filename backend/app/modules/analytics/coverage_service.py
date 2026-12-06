"""Trusted interval coverage initialization with one durable baseline per branch."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.modules.analytics.repo.coverage import CoverageRepository
from app.modules.analytics.repo.models import ReportCoverage
from app.modules.catalog.service import seed_availability
from app.modules.inventory.service import seed_stockouts


async def register_new_branch_coverage(
    session: AsyncSession, organization_id: UUID, restaurant_id: int
) -> None:
    """Initialize an empty branch in the restaurant creation transaction."""
    if not session.in_transaction():
        raise RuntimeError("Branch coverage requires the caller's write transaction")
    repository = CoverageRepository(session)
    repository.add(
        ReportCoverage(
            organization_id=organization_id,
            restaurant_id=restaurant_id,
            observed_at=await repository.clock(),
            source="branch_creation",
            reason="New branch",
        )
    )


class ReportCoverageService:
    def __init__(self, sessions: async_sessionmaker[AsyncSession]) -> None:
        self.sessions = sessions

    async def initialize(
        self,
        organization_id: UUID,
        restaurant_id: int,
        *,
        reason: str,
        maintenance_confirmed: bool,
    ) -> dict[str, object]:
        if not maintenance_confirmed:
            raise ValueError("Quiesce writers before initializing report coverage")
        reason = reason.strip()
        if (
            not reason
            or len(reason) > 1000
            or any(ord(character) < 32 for character in reason)
        ):
            raise ValueError("A valid maintenance reason is required")
        async with self.sessions() as session, session.begin():
            repository = CoverageRepository(session)
            await repository.lock_branch(organization_id, restaurant_id)
            prior = await repository.get(organization_id, restaurant_id)
            observed_at = (
                prior.observed_at if prior is not None else await repository.clock()
            )
            if prior is None:
                await seed_availability(
                    session, organization_id, restaurant_id, observed_at
                )
                await seed_stockouts(
                    session, organization_id, restaurant_id, observed_at
                )
                repository.add(
                    ReportCoverage(
                        organization_id=organization_id,
                        restaurant_id=restaurant_id,
                        observed_at=observed_at,
                        source="maintenance",
                        reason=reason,
                        operator=await repository.operator(),
                    )
                )
                await session.flush()
            return {
                "organization_id": str(organization_id),
                "restaurant_id": restaurant_id,
                "observed_at": observed_at.isoformat(),
                "outcome": "initialized" if prior is None else "already_initialized",
            }
