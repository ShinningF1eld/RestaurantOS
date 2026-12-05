"""Provision an ephemeral browser account only in an explicitly isolated test DB."""

import asyncio
import json
import os
import sys
from pathlib import Path
from uuid import UUID, uuid4

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

url = os.environ.get("TEST_DATABASE_URL", "")
if not url or not (make_url(url).database or "").endswith("_test"):
    raise RuntimeError("Browser tests require TEST_DATABASE_URL ending in _test")
os.environ["DATABASE_URL"] = url
os.environ["ENVIRONMENT"] = "test"
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))
from app.modules.auth.security import hash_password

user_id = str(UUID(sys.argv[2]))
engine = create_engine(
    url.replace("postgresql+asyncpg://", "postgresql+psycopg://"),
    connect_args={"connect_timeout": 5},
    hide_parameters=True,
)
with engine.begin() as connection:
    if sys.argv[1] == "delete":
        retain_tenant = False
        org = connection.scalar(
            text("SELECT organization_id FROM memberships WHERE user_id=:id"),
            {"id": user_id},
        )
        if org:
            assert (
                connection.scalar(
                    text("SELECT slug FROM organizations WHERE id=:org"), {"org": org}
                )
                == "browser-" + user_id
            )
            # Immutable outbox facts reference this tenant. Retire its account
            # and leave the private fixture data for the suite-owned DB drop;
            # neither delete retained events nor truncate other tests' tenants.
            retain_tenant = bool(
                connection.scalar(
                    text(
                        "SELECT EXISTS (SELECT 1 FROM outbox_events WHERE organization_id=:org)"
                    ),
                    {"org": org},
                )
            )
            if retain_tenant:
                connection.execute(
                    text("UPDATE users SET status='disabled' WHERE id=:id"),
                    {"id": user_id},
                )
                connection.execute(
                    text(
                        "UPDATE auth_sessions SET revoked_at=COALESCE(revoked_at,now()) WHERE user_id=:id"
                    ),
                    {"id": user_id},
                )
            else:
                # Delete only this fixture's private tenant, in restrictive-FK order.
                for statement in [
                    "DELETE FROM recipe_components WHERE menu_item_id IN (SELECT i.menu_item_id FROM menu_items i JOIN menus m ON m.menu_id=i.menu_id JOIN restaurants r ON r.id=m.restaurant_id WHERE r.organization_id=:org)",
                    "DELETE FROM inventory_movements WHERE ingredient_id IN (SELECT id FROM inventory_ingredients WHERE restaurant_id IN (SELECT id FROM restaurants WHERE organization_id=:org))",
                    "DELETE FROM inventory_balances WHERE ingredient_id IN (SELECT id FROM inventory_ingredients WHERE restaurant_id IN (SELECT id FROM restaurants WHERE organization_id=:org))",
                    "DELETE FROM inventory_ingredients WHERE restaurant_id IN (SELECT id FROM restaurants WHERE organization_id=:org)",
                    "DELETE FROM audit_entries WHERE organization_id=:org",
                    "DELETE FROM restaurant_assignments WHERE organization_id=:org",
                    "DELETE FROM memberships WHERE organization_id=:org",
                    "DELETE FROM order_submissions WHERE restaurant_id IN (SELECT id FROM restaurants WHERE organization_id=:org)",
                    "DELETE FROM order_items WHERE order_id IN (SELECT order_id FROM orders WHERE restaurant_id IN (SELECT id FROM restaurants WHERE organization_id=:org))",
                    "DELETE FROM orders WHERE restaurant_id IN (SELECT id FROM restaurants WHERE organization_id=:org)",
                    "DELETE FROM menu_items WHERE menu_id IN (SELECT menu_id FROM menus WHERE restaurant_id IN (SELECT id FROM restaurants WHERE organization_id=:org))",
                    "DELETE FROM menus WHERE restaurant_id IN (SELECT id FROM restaurants WHERE organization_id=:org)",
                    "DELETE FROM restaurants WHERE organization_id=:org",
                    "DELETE FROM organizations WHERE id=:org",
                ]:
                    if statement.startswith(
                        "DELETE FROM order_submissions"
                    ) and not connection.scalar(
                        text("SELECT to_regclass('order_submissions')")
                    ):
                        continue
                    connection.execute(text(statement), {"org": org})
        if not retain_tenant:
            connection.execute(text("DELETE FROM users WHERE id=:id"), {"id": user_id})
    elif sys.argv[1] == "create":
        account = json.load(sys.stdin)
        connection.execute(
            text(
                "INSERT INTO users (id,email,password_hash,status) VALUES (:id,:email,:hash,'active')"
            ),
            {
                "id": user_id,
                "email": account["email"],
                "hash": asyncio.run(hash_password(account["password"])),
            },
        )
        organization_id = str(uuid4())
        connection.execute(
            text(
                "INSERT INTO organizations (id,name,slug) VALUES (:org,'Browser workspace',:slug)"
            ),
            {"org": organization_id, "slug": "browser-" + user_id},
        )
        connection.execute(
            text(
                "INSERT INTO memberships (id,user_id,organization_id,role) VALUES (:member,:user,:org,'OWNER')"
            ),
            {"member": str(uuid4()), "user": user_id, "org": organization_id},
        )
    elif sys.argv[1] == "order-date":
        from datetime import date, datetime, time, timezone
        from zoneinfo import ZoneInfo

        local_day = date.fromisoformat(sys.argv[4])
        created_at = datetime.combine(local_day, time(12), ZoneInfo("Asia/Bangkok"))
        updated = connection.execute(
            text(
                "UPDATE orders SET created_at=:at FROM restaurants r, memberships m "
                "WHERE orders.order_id=:order_id AND r.id=orders.restaurant_id "
                "AND m.organization_id=r.organization_id AND m.user_id=:user_id "
                "AND orders.status='DRAFT'"
            ),
            {
                "at": created_at.astimezone(timezone.utc).replace(tzinfo=None),
                "order_id": int(sys.argv[3]),
                "user_id": user_id,
            },
        )
        assert updated.rowcount == 1
    elif sys.argv[1] == "unassign":
        removed = connection.execute(
            text(
                "DELETE FROM restaurant_assignments a USING memberships m "
                "WHERE a.membership_id=m.id AND a.organization_id=m.organization_id "
                "AND m.user_id=:user AND a.restaurant_id=:branch"
            ),
            {"user": user_id, "branch": int(sys.argv[3])},
        )
        assert removed.rowcount == 1
    elif sys.argv[1] in {"employee", "manager"}:
        restaurant_id = int(sys.argv[3])
        member = connection.execute(
            text("SELECT id,organization_id FROM memberships WHERE user_id=:id"),
            {"id": user_id},
        ).one()
        assert (
            connection.scalar(
                text("SELECT organization_id FROM restaurants WHERE id=:id"),
                {"id": restaurant_id},
            )
            == member.organization_id
        )
        connection.execute(
            text("UPDATE memberships SET role=:role WHERE user_id=:id"),
            {"id": user_id, "role": sys.argv[1].upper()},
        )
        connection.execute(
            text(
                "INSERT INTO restaurant_assignments (membership_id,organization_id,restaurant_id) VALUES (:member,:org,:restaurant)"
            ),
            {
                "member": member.id,
                "org": member.organization_id,
                "restaurant": restaurant_id,
            },
        )
    else:
        raise ValueError("Unknown fixture operation")
