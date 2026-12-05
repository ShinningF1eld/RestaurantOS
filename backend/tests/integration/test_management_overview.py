from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import text

from app.db.database import AsyncSessionLocal
from app.modules.analytics.repo.reporting import ReportRepository
from app.modules.analytics.report_service import ReportService
from app.modules.orders.repo.models import Order


NOW = datetime(2026, 12, 5, 2, 15, tzinfo=timezone.utc)


def order(restaurant_id, status, total, at, payment="UNPAID"):
    return Order(
        restaurant_id=restaurant_id,
        status=status,
        payment_status=payment,
        subtotal=Decimal(total),
        total=Decimal(total),
        created_at=datetime.fromisoformat(at),
    )


def test_overview_http_reconciles_retained_orders_and_exclusive_bounds(
    authenticated_client, monkeypatch
) -> None:
    client = authenticated_client
    branch = client.post("/api/restaurants", json={"name": "Overview"}).json()["id"]
    original = ReportService.overview

    async def frozen(self, *args, **kwargs):
        return await original(self, *args, **kwargs, as_of=NOW)

    monkeypatch.setattr(ReportService, "overview", frozen)

    async def seed():
        async with AsyncSessionLocal() as session, session.begin():
            session.add_all(
                [
                    order(
                        branch, "COMPLETED", "51.05", "2026-12-04T17:00:00", "UNPAID"
                    ),
                    order(branch, "COMPLETED", "49.00", "2026-12-05T02:00:00", "PAID"),
                    order(branch, "READY", "25.50", "2026-12-04T18:00:00"),
                    order(branch, "CANCELLED", "70", "2026-12-04T18:00:00", "VOID"),
                    order(branch, "DRAFT", "90", "2026-12-04T18:00:00"),
                    order(branch, "COMPLETED", "30", "2026-12-03T17:00:00"),
                    order(branch, "COMPLETED", "10", "2026-12-04T02:15:00"),
                    order(branch, "COMPLETED", "900", "2026-12-05T02:15:00"),
                ]
            )

    client.portal.call(seed)
    url = f"/api/restaurants/{branch}/analytics/overview"
    response = client.get(url)
    assert response.status_code == 200, response.text
    assert response.headers["cache-control"] == "private, no-store"
    report = response.json()
    assert report["range"]["currency"] == "THB"
    assert report["range"]["timezone"] == "Asia/Bangkok"
    assert report["gross_order_value"]["current"] == "125.55"
    assert report["completed_sales"]["current"] == "100.05"
    assert report["completed_sales"]["prior"] == "30.00"
    assert report["completed_orders"]["current"] == 2
    assert report["average_order_value"]["current"] == "50.03"
    assert report["cancelled_orders"]["current"] == 1
    assert report["non_draft_orders"]["current"] == 4
    assert report["cancellation_rate"]["current"] == "25.00"
    assert report["refund_rate"]["current_reason"] == "refunds_not_recorded"
    assert report["current_timeline"][0]["completed_sales"] == "51.05"
    assert report["current_timeline"][-1]["completed_sales"] == "49.00"
    assert report["current_timeline"][-1]["partial"]
    assert (
        client.get(
            url, params={"period": "custom", "start_date": "2026-02-30"}
        ).status_code
        == 422
    )
    assert client.get(url, params={"start_date": "1764892800"}).status_code == 422


def test_report_reuses_snapshot_and_recovers_from_statement_timeout(
    authenticated_client, monkeypatch
) -> None:
    client = authenticated_client
    branch = client.post("/api/restaurants", json={"name": "Snapshot"}).json()["id"]
    url = f"/api/restaurants/{branch}/analytics/overview"
    original = ReportRepository.order_buckets
    calls = 0

    async def with_concurrent_commit(self, window, granularity):
        nonlocal calls
        result = await original(self, window, granularity)
        calls += 1
        if calls == 1:
            # Commit into the prior window after the report has read its current window.
            async with AsyncSessionLocal() as writer, writer.begin():
                writer.add(order(branch, "COMPLETED", "11", prior_at))
        return result

    first = client.get(url)
    assert first.status_code == 200, first.text
    prior_at = first.json()["range"]["prior"]["utc_start"].removesuffix("Z")
    monkeypatch.setattr(ReportRepository, "order_buckets", with_concurrent_commit)
    report = client.get(url)
    assert report.status_code == 200, report.text
    assert report.json()["completed_sales"]["prior"] == "0.00"
    assert client.get(url).json()["completed_sales"]["prior"] == "11.00"

    async def timeout(self, window, granularity):
        await self._session.execute(text("SET LOCAL statement_timeout = '10ms'"))
        await self._session.execute(text("SELECT pg_sleep(1)"))

    monkeypatch.setattr(ReportRepository, "order_buckets", timeout)
    response = client.get(url)
    assert response.status_code == 503, response.text
    assert response.headers["retry-after"] == "1"
    monkeypatch.setattr(ReportRepository, "order_buckets", original)
    assert client.get(url).status_code == 200


def test_overview_resolves_current_branch_assignment_and_role(
    authenticated_client,
) -> None:
    client = authenticated_client
    branch = client.post("/api/restaurants", json={"name": "Assigned"}).json()["id"]
    sibling = client.post("/api/restaurants", json={"name": "Sibling"}).json()["id"]

    async def set_scope(role, assign=False, revoke=False):
        async with AsyncSessionLocal() as session, session.begin():
            member = (
                await session.execute(
                    text(
                        "UPDATE memberships SET role = :role RETURNING id, organization_id"
                    ),
                    {"role": role},
                )
            ).one()
            if assign:
                await session.execute(
                    text(
                        "INSERT INTO restaurant_assignments "
                        "(membership_id, organization_id, restaurant_id) "
                        "VALUES (:member, :organization, :branch)"
                    ),
                    {
                        "member": member.id,
                        "organization": member.organization_id,
                        "branch": branch,
                    },
                )
            if revoke:
                await session.execute(
                    text(
                        "DELETE FROM restaurant_assignments WHERE membership_id = :member"
                    ),
                    {"member": member.id},
                )

    def status(restaurant_id):
        return client.get(
            f"/api/restaurants/{restaurant_id}/analytics/overview"
        ).status_code

    assert status(branch) == 200
    client.portal.call(set_scope, "MANAGER", True)
    assert status(branch) == 200
    assert status(sibling) == 404
    client.portal.call(set_scope, "EMPLOYEE")
    assert status(branch) == 403
    assert status(sibling) == 404
    client.portal.call(set_scope, "MANAGER", False, True)
    assert status(branch) == 404
