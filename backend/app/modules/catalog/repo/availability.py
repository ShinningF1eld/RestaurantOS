"""Persist staff availability under the caller's restaurant write lock."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import Select, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.catalog.repo.models import AvailabilityInterval, Menu, MenuItem


class AvailabilityRepository:
    def __init__(
        self, session: AsyncSession, organization_id: UUID, restaurant_id: int
    ):
        self._session = session
        self.organization_id = organization_id
        self.restaurant_id = restaurant_id

    def _open_intervals(self) -> Select[tuple[AvailabilityInterval]]:
        return select(AvailabilityInterval).where(
            AvailabilityInterval.organization_id == self.organization_id,
            AvailabilityInterval.restaurant_id == self.restaurant_id,
            AvailabilityInterval.closed_at.is_(None),
        )

    async def set_state(
        self, item: MenuItem, enabled: bool | None, cause: str, occurred_at: datetime
    ) -> None:
        row = await self._session.scalar(
            self._open_intervals().where(
                AvailabilityInterval.item_id == item.menu_item_id
            )
        )
        if row is not None:
            if row.enabled == enabled:
                return
            occurred_at = max(occurred_at, row.opened_at)
            row.closed_at = occurred_at
            row.closing_cause = cause
            await self._session.flush()
        if enabled is not None:
            self._add(item, enabled, cause, occurred_at)

    async def baseline(self, occurred_at: datetime) -> None:
        existing = {
            row.item_id: row
            for row in (await self._session.scalars(self._open_intervals()))
        }
        items = await self._session.scalars(
            select(MenuItem).join(Menu).where(Menu.restaurant_id == self.restaurant_id)
        )
        for item in items:
            row = existing.get(item.menu_item_id)
            if row is None:
                self._add(item, item.is_available, "baseline", occurred_at)
            elif row.enabled != item.is_available:
                raise ValueError(
                    "Open availability interval disagrees with current catalog state"
                )

    def _add(
        self, item: MenuItem, enabled: bool, cause: str, occurred_at: datetime
    ) -> None:
        self._session.add(
            AvailabilityInterval(
                organization_id=self.organization_id,
                restaurant_id=self.restaurant_id,
                item_id=item.menu_item_id,
                item_name=item.name,
                enabled=enabled,
                opening_cause=cause,
                opened_at=occurred_at,
            )
        )
