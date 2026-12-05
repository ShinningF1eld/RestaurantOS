"""Scoped inventory ledger and interval report queries."""

from decimal import Decimal
from typing import Any

from sqlalchemy.sql.elements import ColumnElement
from sqlalchemy.sql.selectable import CTE

from sqlalchemy import Boolean, and_, cast, null, false, func, literal, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import NotFoundError
from app.modules.analytics.domain.inventory_reports import (
    AvailabilityRow,
    Coverage,
    CoveredWindow,
    IngredientRow,
    IntervalRow,
    InventoryReport,
    InventoryTable,
    InventoryTotals,
    IngredientUsage,
    movement_totals,
)
from app.modules.analytics.domain.reporting import Metric, ReportPeriod
from app.modules.catalog.repo.models import AvailabilityInterval, Menu, MenuItem
from app.modules.inventory.repo.models import (
    Ingredient,
    InventoryMovement,
    StockoutInterval,
)
from app.modules.restaurants.repo.models import Restaurant
from app.modules.tenancy.access import restaurant_scope
from app.modules.tenancy.domain.policies import AccessContext


def overlaps(interval: Any, window: CoveredWindow) -> ColumnElement[bool]:
    if window.start is None or window.end is None:
        return false()
    return and_(
        interval.opened_at < window.end,
        or_(
            interval.closed_at.is_(None),
            interval.closed_at > window.start,
            interval.opened_at >= window.start,
        ),
    )


def duration(interval: Any, window: CoveredWindow) -> ColumnElement[Any]:
    if window.start is None:
        return literal(Decimal(0))
    return func.greatest(
        0,
        func.extract(
            "epoch",
            func.least(func.coalesce(interval.closed_at, window.end), window.end)
            - func.greatest(interval.opened_at, window.start),
        ),
    )


class InventoryReportRepository:
    def __init__(
        self, session: AsyncSession, scope: AccessContext, restaurant_id: int
    ) -> None:
        self.session = session
        self.scope = scope
        self.restaurant_id = restaurant_id

    def _branch(self) -> ColumnElement[bool]:
        return and_(Restaurant.id == self.restaurant_id, restaurant_scope(self.scope))

    async def _page(
        self, source: CTE, sort: tuple[ColumnElement[Any], ...], limit: int, offset: int
    ) -> tuple[int, list[Any]]:
        count = await self.session.scalar(select(func.count()).select_from(source))
        rows = (
            await self.session.execute(
                select(source).order_by(*sort).limit(limit).offset(offset)
            )
        ).all()
        return int(count or 0), list(rows)

    async def ingredients(
        self, report: ReportPeriod, coverage: Coverage, limit: int, offset: int
    ) -> InventoryReport:
        fields = select(Ingredient.id, Ingredient.name, Ingredient.unit)
        movement = InventoryMovement
        stockout = StockoutInterval
        for suffix, period, covered in (
            ("current", report.current, coverage.current),
            ("prior", report.prior, coverage.prior),
        ):
            movement_period = and_(
                movement.occurred_at >= period.utc_start,
                movement.occurred_at < period.utc_end,
            )
            for kind, name in (("consumption", "usage"), ("waste", "waste")):
                fields = fields.add_columns(
                    select(func.coalesce(-func.sum(movement.quantity_delta), 0))
                    .where(
                        movement.ingredient_id == Ingredient.id,
                        movement.kind == kind,
                        movement_period,
                    )
                    .correlate(Ingredient)
                    .scalar_subquery()
                    .label(f"{name}_{suffix}")
                )
            countable = (
                and_(
                    stockout.opened_at >= covered.start,
                    stockout.opened_at < covered.end,
                )
                if covered.start is not None and covered.end is not None
                else false()
            )
            for name, aggregation in (
                (
                    "starts",
                    func.count().filter(
                        stockout.opening_origin == "depleted", countable
                    ),
                ),
                ("seconds", func.coalesce(func.sum(duration(stockout, covered)), 0)),
            ):
                fields = fields.add_columns(
                    select(aggregation)
                    .where(
                        stockout.restaurant_id == Ingredient.restaurant_id,
                        stockout.ingredient_id == Ingredient.id,
                        stockout.organization_id == Restaurant.organization_id,
                        overlaps(stockout, covered),
                    )
                    .correlate(Ingredient, Restaurant)
                    .scalar_subquery()
                    .label(f"{name}_{suffix}")
                )
        source = (
            fields.join(Restaurant, Restaurant.id == Ingredient.restaurant_id)
            .where(self._branch())
            .cte("ingredient_report")
        )
        count, page = await self._page(
            source, (source.c.name.collate("C"), source.c.id), limit, offset
        )
        by_unit_totals = (
            await self.session.execute(
                select(
                    source.c.unit,
                    func.sum(source.c.usage_current).label("usage_current"),
                    func.sum(source.c.usage_prior).label("usage_prior"),
                    func.sum(source.c.waste_current).label("waste_current"),
                    func.sum(source.c.waste_prior).label("waste_prior"),
                    func.sum(source.c.starts_current).label("starts_current"),
                    func.sum(source.c.starts_prior).label("starts_prior"),
                    func.sum(source.c.seconds_current).label("seconds_current"),
                    func.sum(source.c.seconds_prior).label("seconds_prior"),
                )
                .group_by(source.c.unit)
                .order_by(source.c.unit)
            )
        ).all()

        def by_unit(row: Any) -> IngredientUsage:
            return movement_totals(
                row.unit,
                row.usage_current,
                row.usage_prior,
                row.waste_current,
                row.waste_prior,
            )

        totals = InventoryTotals(
            movements=[by_unit(row) for row in by_unit_totals],
            stockout_starts=coverage.compare(
                int(sum(row.starts_current for row in by_unit_totals)),
                int(sum(row.starts_prior for row in by_unit_totals)),
            ),
            stockout_seconds=coverage.compare(
                int(sum(row.seconds_current for row in by_unit_totals)),
                int(sum(row.seconds_prior for row in by_unit_totals)),
            ),
        )
        rows = [
            IngredientRow(
                row.id,
                row.name,
                by_unit(row),
                coverage.compare(row.starts_current, row.starts_prior),
                coverage.compare(int(row.seconds_current), int(row.seconds_prior)),
            )
            for row in page
        ]
        return InventoryReport(
            report, coverage, "ingredients", limit, offset, count, totals, rows
        )

    async def availability(
        self, report: ReportPeriod, coverage: Coverage, limit: int, offset: int
    ) -> InventoryReport:
        interval = AvailabilityInterval
        # Fetch the latest label independently of the interval durations. Retained
        # snapshots supply the label after hard deletion.
        latest = (
            select(AvailabilityInterval.item_name)
            .where(
                AvailabilityInterval.restaurant_id == self.restaurant_id,
                AvailabilityInterval.organization_id == self.scope.organization_id,
            )
            .order_by(
                AvailabilityInterval.opened_at.desc(), AvailabilityInterval.id.desc()
            )
            .limit(1)
        )
        fields = [
            interval.item_id.label("id"),
        ]
        for suffix, window in (
            ("current", coverage.current),
            ("prior", coverage.prior),
        ):
            for enabled, label in ((True, "enabled"), (False, "disabled")):
                fields.append(
                    func.coalesce(
                        func.sum(duration(interval, window)).filter(
                            interval.enabled == enabled
                        ),
                        0,
                    ).label(f"{label}_{suffix}")
                )
        durations = (
            select(*fields)
            .join(Restaurant, Restaurant.id == interval.restaurant_id)
            .where(
                self._branch(),
                interval.organization_id == Restaurant.organization_id,
                or_(
                    overlaps(interval, coverage.current),
                    overlaps(interval, coverage.prior),
                ),
            )
            .group_by(interval.item_id)
            .cte("availability_durations")
        )
        snapshot_label = latest.where(
            AvailabilityInterval.item_id == durations.c.id
        ).scalar_subquery()
        current_name = (
            select(MenuItem.name)
            .join(Menu)
            .where(
                Menu.restaurant_id == self.restaurant_id,
                MenuItem.menu_item_id == durations.c.id,
            )
            .scalar_subquery()
        )
        source = select(
            durations, func.coalesce(current_name, snapshot_label).label("name")
        ).cte("availability_report")
        count, page = await self._page(
            source, (source.c.name.collate("C"), source.c.id), limit, offset
        )
        total = (
            await self.session.execute(
                select(
                    func.coalesce(func.sum(durations.c.enabled_current), 0).label(
                        "enabled_current"
                    ),
                    func.coalesce(func.sum(durations.c.enabled_prior), 0).label(
                        "enabled_prior"
                    ),
                    func.coalesce(func.sum(durations.c.disabled_current), 0).label(
                        "disabled_current"
                    ),
                    func.coalesce(func.sum(durations.c.disabled_prior), 0).label(
                        "disabled_prior"
                    ),
                )
            )
        ).one()

        def enabled_for(row: Any) -> Metric:
            return coverage.compare(int(row.enabled_current), int(row.enabled_prior))

        def disabled_for(row: Any) -> Metric:
            return coverage.compare(int(row.disabled_current), int(row.disabled_prior))

        totals = InventoryTotals(
            movements=[],
            enabled_seconds=enabled_for(total),
            disabled_seconds=disabled_for(total),
        )
        rows = [
            AvailabilityRow(row.id, row.name, enabled_for(row), disabled_for(row))
            for row in page
        ]
        return InventoryReport(
            report, coverage, "availability", limit, offset, count, totals, rows
        )

    async def detail(
        self,
        report: ReportPeriod,
        coverage: Coverage,
        table: InventoryTable,
        entity_id: int,
        limit: int,
        offset: int,
    ) -> InventoryReport:
        interval: type[StockoutInterval] | type[AvailabilityInterval]
        staff_setting: Any
        if table == "stockout_intervals":
            await self._check_ingredient(entity_id)
            interval = StockoutInterval
            identity = interval.ingredient_id
            reason = interval.opening_origin
            staff_setting = cast(null(), Boolean)
        else:
            await self._check_item(entity_id)
            interval = AvailabilityInterval
            identity = interval.item_id
            reason = interval.opening_cause
            staff_setting = interval.enabled
        source = (
            select(
                interval.id,
                interval.opened_at,
                interval.closed_at,
                reason.label("opening_reason"),
                interval.closing_cause,
                staff_setting.label("enabled"),
                duration(interval, coverage.current).label("current_seconds"),
                duration(interval, coverage.prior).label("prior_seconds"),
            )
            .join(Restaurant, Restaurant.id == interval.restaurant_id)
            .where(
                self._branch(),
                interval.organization_id == Restaurant.organization_id,
                identity == entity_id,
                or_(
                    overlaps(interval, coverage.current),
                    overlaps(interval, coverage.prior),
                ),
            )
            .cte("interval_detail")
        )
        count, page = await self._page(
            source, (source.c.opened_at.desc(), source.c.id), limit, offset
        )
        rows = [
            IntervalRow(
                row.id,
                row.opened_at,
                row.closed_at,
                row.opening_reason,
                row.closing_cause,
                row.enabled,
                int(row.current_seconds)
                if coverage.current.start is not None
                else None,
                int(row.prior_seconds) if coverage.prior.start is not None else None,
            )
            for row in page
        ]
        aggregate = (
            await self.session.execute(
                select(
                    func.coalesce(func.sum(source.c.current_seconds), 0).label(
                        "current_seconds"
                    ),
                    func.coalesce(func.sum(source.c.prior_seconds), 0).label(
                        "prior_seconds"
                    ),
                    func.coalesce(
                        func.sum(source.c.current_seconds).filter(
                            source.c.enabled.is_(True)
                        ),
                        0,
                    ).label("current_enabled"),
                    func.coalesce(
                        func.sum(source.c.prior_seconds).filter(
                            source.c.enabled.is_(True)
                        ),
                        0,
                    ).label("prior_enabled"),
                    func.coalesce(
                        func.sum(source.c.current_seconds).filter(
                            source.c.enabled.is_(False)
                        ),
                        0,
                    ).label("current_disabled"),
                    func.coalesce(
                        func.sum(source.c.prior_seconds).filter(
                            source.c.enabled.is_(False)
                        ),
                        0,
                    ).label("prior_disabled"),
                )
            )
        ).one()
        if table == "stockout_intervals":

            def starts(window: CoveredWindow) -> ColumnElement[int]:
                if window.start is None:
                    return func.count().filter(false())
                return func.count().filter(
                    source.c.opening_reason == "depleted",
                    source.c.opened_at >= window.start,
                    source.c.opened_at < window.end,
                )

            current_starts, prior_starts = (
                await self.session.execute(
                    select(
                        starts(coverage.current), starts(coverage.prior)
                    ).select_from(source)
                )
            ).one()
            totals = InventoryTotals(
                movements=[],
                stockout_starts=coverage.compare(current_starts, prior_starts),
                stockout_seconds=coverage.compare(
                    int(aggregate.current_seconds), int(aggregate.prior_seconds)
                ),
            )
        else:
            totals = InventoryTotals(
                movements=[],
                enabled_seconds=coverage.compare(
                    int(aggregate.current_enabled), int(aggregate.prior_enabled)
                ),
                disabled_seconds=coverage.compare(
                    int(aggregate.current_disabled), int(aggregate.prior_disabled)
                ),
            )
        return InventoryReport(
            report, coverage, table, limit, offset, count, totals, rows
        )

    async def _check_ingredient(self, ingredient_id: int) -> None:
        found = await self.session.scalar(
            select(Ingredient.id)
            .join(Restaurant, Restaurant.id == Ingredient.restaurant_id)
            .where(self._branch(), Ingredient.id == ingredient_id)
        )
        if found is None:
            raise NotFoundError("Ingredient not found")

    async def _check_item(self, item_id: int) -> None:
        found = await self.session.scalar(
            select(MenuItem.menu_item_id)
            .join(Menu)
            .join(Restaurant)
            .where(self._branch(), MenuItem.menu_item_id == item_id)
        )
        if found is None:
            found = await self.session.scalar(
                select(AvailabilityInterval.item_id)
                .join(Restaurant, Restaurant.id == AvailabilityInterval.restaurant_id)
                .where(
                    self._branch(),
                    AvailabilityInterval.organization_id == Restaurant.organization_id,
                    AvailabilityInterval.item_id == item_id,
                )
                .limit(1)
            )
        if found is None:
            raise NotFoundError("Item not found")
