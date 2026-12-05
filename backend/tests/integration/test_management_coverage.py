from decimal import Decimal
from uuid import UUID, uuid4

import pytest
from sqlalchemy import select

from app.db.database import AsyncSessionLocal
from app.modules.analytics import coverage_service
from app.modules.analytics.repo.models import ReportCoverage
from app.modules.catalog.repo.models import AvailabilityInterval, Menu, MenuItem
from app.modules.inventory.repo.models import (
    Ingredient,
    InventoryBalance,
    StockoutInterval,
)
from app.modules.restaurants.repo.models import Restaurant


def test_coverage_is_atomic_scoped_and_idempotent(
    authenticated_client, auth_user, monkeypatch
):
    client = authenticated_client
    organization = UUID(auth_user["organization_id"])
    normal_branch = client.post(
        "/api/restaurants", json={"name": "New coverage branch"}
    )
    assert normal_branch.status_code == 201, normal_branch.text
    new_branch_id = normal_branch.json()["id"]

    async def seed_legacy():
        async with AsyncSessionLocal() as db, db.begin():
            branch = Restaurant(organization_id=organization, name="Legacy branch")
            empty = Restaurant(organization_id=organization, name="Empty legacy branch")
            db.add_all([branch, empty])
            await db.flush()
            menu = Menu(restaurant_id=branch.id, name="Legacy menu")
            ingredient = Ingredient(
                restaurant_id=branch.id,
                name="Rice",
                normalized_name="rice",
                reorder_threshold=Decimal(5),
                unit="g",
            )
            db.add_all([menu, ingredient])
            await db.flush()
            item = MenuItem(menu_id=menu.menu_id, price=Decimal(5), name="Rice")
            db.add_all(
                [
                    item,
                    InventoryBalance(ingredient_id=ingredient.id, quantity=Decimal(0)),
                ]
            )
            await db.flush()
            return branch.id, empty.id, item.menu_item_id

    branch, empty, item = client.portal.call(seed_legacy)
    writer = coverage_service.ReportCoverageService(AsyncSessionLocal)

    async def initialize(target, org=organization):
        return await writer.initialize(
            org, target, reason="Fixture cutover", maintenance_confirmed=True
        )

    async def read(target):
        async with AsyncSessionLocal() as db:
            marker = await db.get(ReportCoverage, target)
            availability = (
                await db.scalars(
                    select(AvailabilityInterval)
                    .where(
                        AvailabilityInterval.restaurant_id == target,
                    )
                    .order_by(AvailabilityInterval.id)
                )
            ).all()
            stockouts = (
                await db.scalars(
                    select(StockoutInterval).where(
                        StockoutInterval.restaurant_id == target,
                    )
                )
            ).all()
            return marker, availability, stockouts

    assert (
        client.portal.call(read, normal_branch.json()["id"])[0].source
        == "branch_creation"
    )
    initial_marker = client.portal.call(read, new_branch_id)[0]
    renamed = client.put(
        f"/api/restaurants/{new_branch_id}", json={"name": "Renamed branch"}
    )
    assert renamed.status_code == 200, renamed.text
    assert (
        client.portal.call(read, new_branch_id)[0].observed_at
        == initial_marker.observed_at
    )
    with pytest.raises(ValueError, match="scope"):
        client.portal.call(initialize, branch, uuid4())
    before = coverage_service.seed_stockouts

    async def fail_before_marker(db, *args):
        await db.flush()
        raise ValueError("Fixture partial baseline failure")

    monkeypatch.setattr(coverage_service, "seed_stockouts", fail_before_marker)
    with pytest.raises(ValueError, match="partial baseline"):
        client.portal.call(initialize, branch)
    assert client.portal.call(read, branch) == (None, [], [])
    monkeypatch.setattr(coverage_service, "seed_stockouts", before)

    first = client.portal.call(initialize, branch)
    assert first["outcome"] == "initialized"
    marker, availability, stockouts = client.portal.call(read, branch)
    assert [entry.opening_cause for entry in availability] == ["baseline"]
    assert [entry.opening_origin for entry in stockouts] == ["baseline"]
    assert marker.observed_at == availability[0].opened_at == stockouts[0].opened_at
    assert client.put(f"/menu-items/{item}", json={"is_available": False}).is_success
    retried = client.portal.call(initialize, branch)
    assert retried["outcome"] == "already_initialized"
    assert retried["observed_at"] == first["observed_at"]
    assert [r.closing_cause for r in client.portal.call(read, branch)[1]] == [
        "disabled",
        None,
    ]

    assert client.portal.call(initialize, empty)["outcome"] == "initialized"
    assert client.delete(f"/api/restaurants/{empty}").status_code == 204
    assert client.portal.call(read, empty) == (None, [], [])
