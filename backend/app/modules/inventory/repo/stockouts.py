"""Persist stockouts independently of reorder-threshold episodes."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import Select, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.inventory.domain.transitions import InventoryStateSnapshot
from app.modules.inventory.repo.models import (
    Ingredient,
    InventoryBalance,
    StockoutInterval,
)


class StockoutRepository:
    def __init__(
        self, session: AsyncSession, organization_id: UUID, restaurant_id: int
    ):
        self._session = session
        self.organization_id = organization_id
        self.restaurant_id = restaurant_id

    def _open_intervals(self) -> Select[tuple[StockoutInterval]]:
        return select(StockoutInterval).where(
            StockoutInterval.organization_id == self.organization_id,
            StockoutInterval.restaurant_id == self.restaurant_id,
            StockoutInterval.closed_at.is_(None),
        )

    async def transition(
        self,
        before: InventoryStateSnapshot | None,
        after: InventoryStateSnapshot,
        occurred_at: datetime,
    ) -> None:
        was_zero = before is not None and before.is_active and before.quantity == 0
        is_zero = after.is_active and after.quantity == 0
        if was_zero == is_zero:
            return
        if is_zero:
            origin = (
                "initial"
                if before is None
                else "restored"
                if not before.is_active
                else "depleted"
            )
            self._add(after.ingredient_id, origin, occurred_at)
        else:
            row = await self._session.scalar(
                self._open_intervals().where(
                    StockoutInterval.ingredient_id == after.ingredient_id
                )
            )
            if row is not None:
                row.closed_at = max(occurred_at, row.opened_at)
                row.closing_cause = "replenished" if after.is_active else "archived"

    async def baseline(self, occurred_at: datetime) -> None:
        existing = set(
            await self._session.scalars(
                self._open_intervals().with_only_columns(StockoutInterval.ingredient_id)
            )
        )
        eligible = set(
            await self._session.scalars(
                select(Ingredient.id)
                .join(InventoryBalance, InventoryBalance.ingredient_id == Ingredient.id)
                .where(
                    Ingredient.restaurant_id == self.restaurant_id,
                    Ingredient.is_active.is_(True),
                    InventoryBalance.quantity == 0,
                )
            )
        )
        if existing - eligible:
            raise ValueError(
                "Open stockout interval disagrees with current inventory state"
            )
        for ingredient_id in sorted(eligible - existing):
            self._add(ingredient_id, "baseline", occurred_at)

    def _add(self, ingredient_id: int, origin: str, occurred_at: datetime) -> None:
        self._session.add(
            StockoutInterval(
                organization_id=self.organization_id,
                restaurant_id=self.restaurant_id,
                ingredient_id=ingredient_id,
                opening_origin=origin,
                opened_at=occurred_at,
            )
        )
