"""Sales report reconciliation against live order changes and retained lines."""

from decimal import Decimal

from sqlalchemy import text

from app.db.database import AsyncSessionLocal


def test_sales_reconciles_late_completion_unknown_and_deletion(
    authenticated_client,
) -> None:
    client = authenticated_client

    def post(path, **body):
        response = client.post(path, json=body)
        assert response.is_success, response.text
        return response.json()

    branch = post("/api/restaurants", name="Sales")["id"]
    menu = post(f"/restaurants/{branch}/menus", name="Lunch")["menu_id"]
    item = post(f"/menus/{menu}/items", name="Rice", price="12.50")["menu_item_id"]
    orders = f"/api/restaurants/{branch}/orders"
    order = post(
        orders,
        idempotency_key="late-order",
        items=[{"menu_item_id": item, "quantity": 2}],
    )
    order_id = order["order_id"]
    sibling = post("/api/restaurants", name="Sibling sales")["id"]

    async def place_historical_orders():
        async with AsyncSessionLocal() as session, session.begin():
            await session.execute(
                text(
                    "UPDATE orders SET created_at = '2026-12-02 17:30:00' WHERE order_id = :id"
                ),
                {"id": order_id},
            )
            for restaurant, at, amount in (
                (branch, "2026-12-01 17:30", "10.00"),
                (sibling, "2026-12-02 17:30", "45.00"),
            ):
                legacy_id = await session.scalar(
                    text(
                        "INSERT INTO orders (restaurant_id,status,subtotal,total,created_at,updated_at) "
                        "VALUES (:branch,'COMPLETED',:amount,:amount,CAST(:at AS text)::timestamp,now()) "
                        "RETURNING order_id"
                    ),
                    {"branch": restaurant, "amount": Decimal(amount), "at": at},
                )
                await session.execute(
                    text(
                        "INSERT INTO order_items (order_id,quantity,item_name,unit_price,line_total) "
                        "VALUES (:id,1,'Historic item',:amount,:amount)"
                    ),
                    {"id": legacy_id, "amount": Decimal(amount)},
                )

    # Decimal binds must be exact at the PostgreSQL boundary.
    client.portal.call(place_historical_orders)
    params = {"period": "custom", "start_date": "2026-12-03", "end_date": "2026-12-03"}
    base = f"/api/restaurants/{branch}/analytics"
    sales = f"{base}/sales-breakdown"

    def report(path=sales, **overrides):
        response = client.get(path, params={**params, **overrides})
        assert response.status_code == 200, response.text
        return response.json()

    assert report()["totals"]["order_sales"]["current"] == "0.00"
    for state in ("SUBMITTED", "ACCEPTED", "PREPARING", "READY", "COMPLETED"):
        response = client.put(f"/api/orders/{order_id}", json={"status": state})
        assert response.is_success, response.text
    assert client.put(f"/menus/{menu}", json={"name": "Renamed menu"}).is_success

    breakdown = report(table="categories", limit=1)
    assert breakdown["total_rows"] == 2
    assert breakdown["rows"][0]["label"] == "Lunch"
    assert breakdown["rows"][0]["quantity"]["current"] == 2
    assert breakdown["totals"]["order_sales"]["current"] == "25.00"
    assert breakdown["totals"]["line_sales"]["current"] == "25.00"
    assert breakdown["totals"]["line_sales_minus_order_sales"]["current"] == "0.00"
    assert breakdown["totals"]["unknown_category_sales_share"]["prior"] == "100.00"
    assert (
        breakdown["totals"]["order_sales"]["current"]
        == report(f"{base}/overview")["completed_sales"]["current"]
    )
    assert (
        report(table="categories", limit=1, offset=1)["rows"][0]["identity"]
        == "unknown"
    )
    assert report(limit=1, offset=4)["total_rows"] == 2
    assert report(limit=1, offset=4)["rows"] == []
    assert report(limit=1, offset=1)["rows"][0]["identity"] == "legacy_name"

    response = client.delete(f"/api/orders/{order_id}")
    assert response.is_success, response.text
    assert report()["totals"]["line_sales"]["current"] == "0.00"
    assert report()["totals"]["line_sales"]["prior"] == "10.00"
