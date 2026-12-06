from datetime import datetime
from uuid import UUID
from decimal import Decimal
from typing import TYPE_CHECKING
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Numeric,
    String,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base

if TYPE_CHECKING:
    from app.modules.restaurants.repo.models import Restaurant


class Menu(Base):
    __tablename__ = "menus"

    menu_id: Mapped[int] = mapped_column(primary_key=True, index=True)

    restaurant_id: Mapped[int] = mapped_column(
        ForeignKey("restaurants.id"),
        nullable=False,
    )

    name: Mapped[str] = mapped_column(String, nullable=False)

    description: Mapped[str | None] = mapped_column(String, nullable=True)

    restaurant: Mapped["Restaurant"] = relationship(
        "Restaurant",
        back_populates="menus",
    )

    items: Mapped[list["MenuItem"]] = relationship(
        "MenuItem",
        back_populates="menu",
    )


class MenuItem(Base):
    __allow_unmapped__ = True
    restaurant_id: int
    out_of_stock: bool = False
    available_portions: int | None = None
    __tablename__ = "menu_items"
    __table_args__ = (
        CheckConstraint(
            "price >= 0 AND price <= 99999999.99", name="ck_menu_items_price_range"
        ),
    )

    menu_item_id: Mapped[int] = mapped_column(primary_key=True, index=True)

    menu_id: Mapped[int] = mapped_column(
        ForeignKey("menus.menu_id"),
        nullable=False,
    )

    name: Mapped[str] = mapped_column(String, nullable=False)

    description: Mapped[str | None] = mapped_column(String, nullable=True)

    price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)

    is_available: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
    )

    inventory_tracking: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default="false",
    )

    menu: Mapped["Menu"] = relationship(
        "Menu",
        back_populates="items",
    )


class AvailabilityInterval(Base):
    """Observed staff setting retained independently of the operational item."""

    __tablename__ = "catalog_availability_intervals"
    __table_args__ = (
        ForeignKeyConstraint(
            ["restaurant_id", "organization_id"],
            ["restaurants.id", "restaurants.organization_id"],
            ondelete="CASCADE",
            name="fk_catalog_availability_branch",
        ),
        CheckConstraint(
            "(closed_at IS NULL AND closing_cause IS NULL) OR "
            "(closed_at IS NOT NULL AND closed_at >= opened_at AND closing_cause IS NOT NULL)",
            name="ck_catalog_availability_close",
        ),
        Index(
            "uq_catalog_availability_open",
            "restaurant_id",
            "item_id",
            unique=True,
            postgresql_where=text("closed_at IS NULL"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    organization_id: Mapped[UUID] = mapped_column()
    restaurant_id: Mapped[int] = mapped_column()
    item_id: Mapped[int] = mapped_column()
    item_name: Mapped[str] = mapped_column()
    enabled: Mapped[bool] = mapped_column()
    opening_cause: Mapped[str] = mapped_column()
    opened_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    closing_cause: Mapped[str | None] = mapped_column()
