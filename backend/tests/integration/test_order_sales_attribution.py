"""Live order writes capture immutable management attribution."""

from sqlalchemy import select, text

from app.db.database import AsyncSessionLocal
from app.modules.orders.repo.models import OrderItem


def test_order_line_captures_catalog_at_each_draft_write(authenticated_client) -> None:
    client = authenticated_client

    def post(path, **data):
        response = client.post(path, json=data)
        assert response.is_success, response.text
        return response.json()

    branch = post("/api/restaurants", name="Sales attribution")["id"]
    menu = post(f"/restaurants/{branch}/menus", name="Lunch")["menu_id"]
    item = post(f"/menus/{menu}/items", name="Rice", price="5.00")["menu_item_id"]
    orders = f"/api/restaurants/{branch}/orders"
    payload = {
        "idempotency_key": "immutable-attribution",
        "items": [{"menu_item_id": item, "quantity": 1}],
    }
    created = post(orders, **payload)
    order_id = created["order_id"]

    async def snapshot():
        async with AsyncSessionLocal() as session:
            line = await session.scalar(
                select(OrderItem).where(OrderItem.order_id == order_id)
            )
            assert line is not None
            return (
                line.item_snapshot_id,
                line.menu_snapshot_id,
                line.menu_snapshot_name,
                line.item_name,
                str(line.line_total),
                line.menu_item_id,
            )

    assert client.portal.call(snapshot) == (item, menu, "Lunch", "Rice", "5.00", item)
    assert client.put(f"/menus/{menu}", json={"name": "Dinner"}).is_success
    assert client.put(
        f"/menu-items/{item}", json={"name": "Fried rice", "price": "6.00"}
    ).is_success
    assert post(orders, **payload) == created
    assert client.portal.call(snapshot) == (item, menu, "Lunch", "Rice", "5.00", item)

    updated = client.put(
        f"/api/orders/{order_id}",
        json={"items": [{"menu_item_id": item, "quantity": 2}]},
    )
    assert updated.is_success, updated.text
    expected = (item, menu, "Dinner", "Fried rice", "12.00")
    assert client.portal.call(snapshot) == (*expected, item)
    assert post(orders, **payload) == created
    rejected = client.put(
        f"/api/orders/{order_id}",
        json={"status": "SUBMITTED", "items": [{"menu_item_id": item, "quantity": 3}]},
    )
    assert rejected.status_code == 409
    assert client.portal.call(snapshot) == (*expected, item)

    async def remove_operational_reference():
        async with AsyncSessionLocal() as session, session.begin():
            await session.execute(
                text(
                    "UPDATE order_items SET menu_item_id = NULL WHERE order_id = :order"
                ),
                {"order": order_id},
            )

    client.portal.call(remove_operational_reference)
    assert client.portal.call(snapshot) == (*expected, None)
