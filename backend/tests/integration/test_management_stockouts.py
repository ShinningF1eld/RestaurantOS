from sqlalchemy import select

from app.db.database import AsyncSessionLocal
from app.modules.inventory.repo.models import StockoutInterval


def test_stockouts_distinguish_initial_restored_depleted_and_low(authenticated_client):
    client = authenticated_client
    branch = client.post("/api/restaurants", json={"name": "Stockouts"}).json()["id"]
    path = f"/api/restaurants/{branch}/inventory/ingredients"
    response = client.post(
        path,
        json={
            "name": "Rice",
            "unit": "g",
            "opening_quantity": "0",
            "reorder_threshold": "5",
            "idempotency_key": "initial-rice",
        },
    )
    assert response.status_code == 201, response.text
    ingredient = response.json()["id"]
    path += f"/{ingredient}"

    def change(kind, quantity, key):
        response = client.post(
            f"{path}/movements",
            json={
                "kind": kind,
                "quantity": quantity,
                "reason": "Fixture",
                "idempotency_key": key,
            },
        )
        assert response.is_success, response.text
        return response

    assert client.put(
        path,
        json={
            "name": "Rice",
            "unit": "g",
            "reorder_threshold": "5",
            "is_active": False,
        },
    ).is_success
    assert client.put(
        path,
        json={"name": "Rice", "unit": "g", "reorder_threshold": "5", "is_active": True},
    ).is_success
    change("receipt", "4", "rice-arrived")
    change("waste", "4", "rice-wasted")
    change("waste", "4", "rice-wasted")

    async def episodes():
        async with AsyncSessionLocal() as session:
            rows = (
                await session.scalars(
                    select(StockoutInterval)
                    .where(
                        StockoutInterval.ingredient_id == ingredient,
                    )
                    .order_by(StockoutInterval.id)
                )
            ).all()
            return [(row.opening_origin, row.closing_cause) for row in rows]

    assert client.portal.call(episodes) == [
        ("initial", "archived"),
        ("restored", "replenished"),
        ("depleted", None),
    ]
