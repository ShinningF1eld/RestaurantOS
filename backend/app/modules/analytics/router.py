from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import ValidationError
from app.db.database import get_db
from app.modules.auth.dependencies import get_current_principal
from app.modules.auth.domain.principal import AuthenticatedPrincipal
from app.modules.analytics.domain.inventory_reports import (
    InventoryReport,
    InventoryTable,
)
from app.modules.analytics.domain.reporting import Overview, Period
from app.modules.analytics.domain.sales import SalesBreakdown, SalesTable
from app.modules.analytics.report_service import ReportService
from app.modules.analytics.schemas import (
    DashboardMetric,
    RestaurantDashboardAnalytics,
    SalesPoint,
    TopSellingItem,
)
from app.modules.analytics.service import AnalyticsService


router = APIRouter(
    prefix="/api",
    tags=["analytics"],
)


def get_analytics_service(
    db: AsyncSession = Depends(get_db),
    principal: AuthenticatedPrincipal = Depends(get_current_principal),
) -> AnalyticsService:
    return AnalyticsService(db, principal)


@router.get(
    "/restaurants/{restaurant_id}/analytics/dashboard",
    response_model=RestaurantDashboardAnalytics,
)
async def get_restaurant_dashboard_analytics(
    restaurant_id: int,
    service: AnalyticsService = Depends(get_analytics_service),
) -> RestaurantDashboardAnalytics:
    data = await service.get_restaurant_dashboard_analytics(restaurant_id)
    return RestaurantDashboardAnalytics(
        sales=DashboardMetric(
            value=data.sales.value,
            change_percent=data.sales.change_percent,
        ),
        orders=DashboardMetric(
            value=data.orders.value,
            change_percent=data.orders.change_percent,
        ),
        average_order=DashboardMetric(
            value=data.average_order.value,
            change_percent=data.average_order.change_percent,
        ),
        sales_graph=[
            SalesPoint(
                date=point.date,
                sales=point.sales,
                orders=point.orders,
            )
            for point in data.sales_graph
        ],
        top_selling_items=[
            TopSellingItem(
                menu_item_id=item.menu_item_id,
                name=item.name,
                quantity_sold=item.quantity_sold,
                sales=item.sales,
            )
            for item in data.top_selling_items
        ],
    )


ReportDate = Annotated[str | None, Query(pattern=r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")]


@router.get("/restaurants/{restaurant_id}/analytics/overview")
async def get_overview(
    restaurant_id: int,
    response: Response,
    db: Annotated[AsyncSession, Depends(get_db)],
    principal: Annotated[AuthenticatedPrincipal, Depends(get_current_principal)],
    period: Period = "today",
    start_date: ReportDate = None,
    end_date: ReportDate = None,
) -> Overview:
    response.headers["Cache-Control"] = "private, no-store"
    return await ReportService(db, principal).overview(
        restaurant_id,
        period,
        parse_report_date(start_date),
        parse_report_date(end_date),
    )


def parse_report_date(value: str | None) -> date | None:
    if value is None:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError as error:
        raise ValidationError("Report dates must be valid ISO dates") from error


@router.get("/restaurants/{restaurant_id}/analytics/sales-breakdown")
async def get_sales_breakdown(
    restaurant_id: int,
    response: Response,
    db: Annotated[AsyncSession, Depends(get_db)],
    principal: Annotated[AuthenticatedPrincipal, Depends(get_current_principal)],
    period: Period = "today",
    start_date: ReportDate = None,
    end_date: ReportDate = None,
    table: SalesTable = "items",
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> SalesBreakdown:
    response.headers["Cache-Control"] = "private, no-store"
    return await ReportService(db, principal).sales_breakdown(
        restaurant_id,
        period,
        parse_report_date(start_date),
        parse_report_date(end_date),
        table,
        limit,
        offset,
    )


@router.get("/restaurants/{restaurant_id}/analytics/inventory-availability")
async def get_inventory_availability(
    restaurant_id: int,
    response: Response,
    db: Annotated[AsyncSession, Depends(get_db)],
    principal: Annotated[AuthenticatedPrincipal, Depends(get_current_principal)],
    period: Period = "today",
    start_date: ReportDate = None,
    end_date: ReportDate = None,
    table: InventoryTable = "ingredients",
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    offset: Annotated[int, Query(ge=0)] = 0,
    ingredient_id: Annotated[int | None, Query(gt=0)] = None,
    item_id: Annotated[int | None, Query(gt=0)] = None,
) -> InventoryReport:
    response.headers["Cache-Control"] = "private, no-store"
    return await ReportService(db, principal).inventory_availability(
        restaurant_id,
        period,
        parse_report_date(start_date),
        parse_report_date(end_date),
        table,
        limit,
        offset,
        ingredient_id,
        item_id,
    )
