from sqlalchemy import select

from app.db.database import AsyncSessionLocal
from app.modules.catalog import service
from app.modules.catalog.repo.models import AvailabilityInterval


def test_staff_availability_tracks_setting_and_ends_deleted_lifetime(
    authenticated_client, monkeypatch
) -> None:
    client = authenticated_client

    def post(path, **data):
        response = client.post(path, json=data)
        assert response.is_success, response.text
        return response.json()

    branch = post("/api/restaurants", name="Staff availability")["id"]
    menu = post(f"/restaurants/{branch}/menus", name="Menu")["menu_id"]
    item = post(f"/menus/{menu}/items", name="Soup", price="5.00")["menu_item_id"]
    path = f"/menu-items/{item}"

    async def intervals():
        async with AsyncSessionLocal() as session:
            rows = (
                await session.scalars(
                    select(AvailabilityInterval)
                    .where(
                        AvailabilityInterval.restaurant_id == branch,
                        AvailabilityInterval.item_id == item,
                    )
                    .order_by(AvailabilityInterval.id)
                )
            ).all()
            return [
                (
                    row.enabled,
                    row.opening_cause,
                    row.closing_cause,
                    row.opened_at,
                    row.closed_at,
                )
                for row in rows
            ]

    assert client.put(path, json={"price": "6.00", "name": "Tomatoes"}).is_success
    assert client.put(path, json={"is_available": False}).is_success
    assert client.put(path, json={"is_available": False}).is_success
    assert client.put(path, json={"is_available": True}).is_success
    before = client.portal.call(intervals)
    assert [(r[0], r[1], r[2]) for r in before] == [
        (True, "created", "disabled"),
        (False, "disabled", "enabled"),
        (True, "enabled", None),
    ]
    assert before[0][4] == before[1][3]
    assert before[1][4] == before[2][3]
    audit = service.record

    def reject(*args, **kwargs):
        from app.core.errors import ConflictError

        raise ConflictError("Fixture audit failure")

    monkeypatch.setattr(service, "record", reject)
    assert client.put(path, json={"is_available": False}).status_code == 409
    assert client.get(path).json()["is_available"] is True
    assert client.portal.call(intervals) == before
    monkeypatch.setattr(service, "record", audit)
    assert client.delete(path).is_success
    assert client.get(path).status_code == 404
    closed = client.portal.call(intervals)
    assert closed[-1][2] == "deleted"
    assert closed[-1][4] >= closed[-1][3]
