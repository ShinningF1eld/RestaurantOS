from sqlalchemy import text

from app.db.database import AsyncSessionLocal


def test_inventory_report_clips_coverage_and_reconciles_ledger(authenticated_client):
    client = authenticated_client

    def post(path, **payload):
        response = client.post(path, json=payload)
        assert response.is_success, response.text
        return response.json()

    branch = post("/api/restaurants", name="Inventory reports")["id"]
    menu = post(f"/restaurants/{branch}/menus", name="Inventory report menu")["menu_id"]
    item = post(f"/menus/{menu}/items", name="Soup", price="5.00")["menu_item_id"]
    stock = f"/api/restaurants/{branch}/inventory/ingredients"
    ingredient = post(
        stock,
        name="Rice",
        unit="g",
        opening_quantity="0",
        reorder_threshold="5",
        idempotency_key="report-opening",
    )["id"]
    movements = f"{stock}/{ingredient}/movements"
    for kind in ("receipt", "waste"):
        post(
            movements,
            kind=kind,
            quantity="1.250",
            reason="Fixture",
            idempotency_key=kind,
        )

    async def dates():
        async with AsyncSessionLocal() as session, session.begin():
            for sql in (
                "UPDATE analytics_report_coverage SET observed_at = '2026-11-29 18:00Z' WHERE restaurant_id = :branch",
                "UPDATE catalog_availability_intervals SET opened_at = '2026-11-29 18:00Z' WHERE restaurant_id = :branch",
                "UPDATE inventory_stockout_intervals SET opened_at = '2026-11-29 18:00Z', closed_at = '2026-11-29 19:00Z' WHERE restaurant_id = :branch AND opening_origin = 'initial'",
                "UPDATE inventory_stockout_intervals SET opened_at = '2026-11-29 20:00Z' WHERE restaurant_id = :branch AND opening_origin = 'depleted'",
                "UPDATE inventory_movements SET occurred_at = '2026-11-29 20:00Z' WHERE ingredient_id = :ingredient",
            ):
                await session.execute(
                    text(sql), {"branch": branch, "ingredient": ingredient}
                )

    client.portal.call(dates)
    url = f"/api/restaurants/{branch}/analytics/inventory-availability"

    def report(day="2026-11-30", **params):
        response = client.get(
            url,
            params={
                "period": "custom",
                "start_date": day,
                "end_date": day,
                **params,
            },
        )
        assert response.status_code == 200, response.text
        return response.json()

    current = report()
    assert current["coverage"]["current"]["status"] == "partial"
    assert current["coverage"]["prior"]["status"] == "uncovered"
    row = current["rows"][0]
    assert row["movement"]["unit"] == "g"
    assert row["movement"]["usage"]["current"] == "0.000"
    assert row["movement"]["waste"]["current"] == "1.250"
    assert row["stockout_starts"]["current"] == 1
    assert row["stockout_seconds"]["current"] == 79200
    assert row["stockout_starts"]["change"] is None
    assert current["totals"]["stockout_seconds"]["current"] == 79200
    assert current["totals"]["stockout_starts"]["current"] == 1
    assert report(day="2026-11-29")["rows"][0]["stockout_seconds"]["current"] is None
    uncovered = report(
        day="2026-11-29", table="stockout_intervals", ingredient_id=ingredient
    )
    assert uncovered["total_rows"] == 0
    assert uncovered["totals"]["stockout_starts"]["current"] is None
    assert report(day="2026-12-01")["coverage"]["current"]["status"] == "covered"
    assert (
        report(table="availability")["rows"][0]["enabled_seconds"]["current"] == 82800
    )
    details = report(table="stockout_intervals", ingredient_id=ingredient, limit=1)
    assert details["total_rows"] == 2
    assert details["rows"][0]["opening_reason"] == "depleted"
    assert details["totals"]["stockout_starts"]["current"] == 1
    assert (
        report(table="stockout_intervals", ingredient_id=ingredient, offset=1)["rows"][
            0
        ]["opening_reason"]
        == "initial"
    )
    assert (
        report(table="availability_intervals", item_id=item)["rows"][0]["enabled"]
        is True
    )
    assert (
        client.get(
            url, params={"table": "availability_intervals", "item_id": item + 4000}
        ).status_code
        == 404
    )

    async def clear_marker():
        async with AsyncSessionLocal() as session, session.begin():
            await session.execute(
                text(
                    "DELETE FROM analytics_report_coverage WHERE restaurant_id = :branch"
                ),
                {"branch": branch},
            )

    client.portal.call(clear_marker)
    uninitialized = report()
    assert uninitialized["coverage"]["current"]["status"] == "uninitialized"
    assert uninitialized["rows"][0]["movement"]["waste"]["current"] == "1.250"
    assert uninitialized["rows"][0]["stockout_seconds"]["current"] is None
