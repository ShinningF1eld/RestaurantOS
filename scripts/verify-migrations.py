"""Verify clean and representative legacy migrations on disposable PostgreSQL databases."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from collections.abc import Mapping
from pathlib import Path
from uuid import uuid4

import psycopg
from alembic.config import Config
from alembic.script import ScriptDirectory
from test_support.disposable_postgres import TestDatabase, disposable_database

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
LEGACY_BASELINE = "c48b7e02f315"  # pragma: allowlist secret
RECIPE_REVISION = "d57c8f13a426"  # pragma: allowlist secret
ORDER_INVENTORY_REVISION = "e68d9a24b537"  # pragma: allowlist secret
EVENTS_REVISION = "c61a0f3d9e42"  # pragma: allowlist secret
RESTAURANT_ID = 101
MENU_ID = 101
MENU_ITEM_ID = 101
ACCEPTED_ORDER_ID = 101
COMPLETED_ORDER_ID = 102
INGREDIENT_ID = 101


def migration_script() -> ScriptDirectory:
    config = Config(str(BACKEND / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND / "alembic"))
    return ScriptDirectory.from_config(config)


def unique_head(script: ScriptDirectory) -> str:
    heads = script.get_heads()
    if len(heads) != 1:
        raise RuntimeError(f"Expected one Alembic head; found {len(heads)}")
    return heads[0]


def ancestors(script: ScriptDirectory, revision: str) -> set[str]:
    visited: set[str] = set()
    pending = [revision]
    while pending:
        current = pending.pop()
        if current in visited:
            continue
        visited.add(current)
        migration = script.get_revision(current)
        if migration is None:
            raise RuntimeError(
                f"Unknown Alembic revision in migration graph: {current}"
            )
        down_revisions = migration.down_revision
        if isinstance(down_revisions, tuple):
            pending.extend(down_revisions)
        elif down_revisions:
            pending.append(down_revisions)
    return visited


def run_alembic(*arguments: str, env: Mapping[str, str]) -> None:
    subprocess.run(
        [sys.executable, "-m", "alembic", *arguments],
        cwd=BACKEND,
        env=dict(env),
        check=True,
    )


def current_revision(database: TestDatabase) -> str:
    with psycopg.connect(database.sync_url) as connection:
        row = connection.execute("SELECT version_num FROM alembic_version").fetchone()
    if row is None:
        raise AssertionError("The disposable database has no Alembic revision")
    return row[0]


def seed_legacy_data(database: TestDatabase) -> None:
    """Create business rows at c48b7e02f315 to exercise later additive migrations."""

    with psycopg.connect(database.sync_url) as connection:
        organization_id = uuid4()
        connection.execute(
            "INSERT INTO organizations(id,name,slug) "
            "VALUES(%s,'Migration verification tenant',%s)",
            (
                organization_id,
                f"m6-migration-{database.name[-16:]}",
            ),
        )
        connection.execute(
            "INSERT INTO restaurants(id,organization_id,name,created_at,updated_at) "
            "VALUES(%s,%s,'Migration verification restaurant',now(),now())",
            (RESTAURANT_ID, organization_id),
        )
        connection.execute(
            "INSERT INTO menus(menu_id,restaurant_id,name) VALUES(%s,%s,'Legacy menu')",
            (MENU_ID, RESTAURANT_ID),
        )
        connection.execute(
            "INSERT INTO menu_items(menu_item_id,menu_id,name,price,is_available) "
            "VALUES(%s,%s,'Historical chicken',25,true)",
            (MENU_ITEM_ID, MENU_ID),
        )
        for order_id, status in (
            (ACCEPTED_ORDER_ID, "ACCEPTED"),
            (COMPLETED_ORDER_ID, "COMPLETED"),
        ):
            connection.execute(
                "INSERT INTO orders(order_id,restaurant_id,status,subtotal,total,created_at,updated_at) "
                "VALUES(%s,%s,%s,50,50,now(),now())",
                (order_id, RESTAURANT_ID, status),
            )
            connection.execute(
                "INSERT INTO order_items(order_item_id,order_id,menu_item_id,item_name,quantity,unit_price,line_total) "
                "VALUES(%s,%s,%s,'Historical chicken',2,25,50)",
                (order_id, order_id, MENU_ITEM_ID),
            )
        connection.execute(
            "INSERT INTO inventory_ingredients(id,restaurant_id,name,normalized_name,unit,reorder_threshold,is_active,created_at,updated_at) "
            "VALUES(%s,%s,'Chicken','chicken','g',100,true,now(),now())",
            (INGREDIENT_ID, RESTAURANT_ID),
        )
        connection.execute(
            "INSERT INTO inventory_balances(ingredient_id,quantity,version) VALUES(%s,1000,1)",
            (INGREDIENT_ID,),
        )
        connection.execute(
            "INSERT INTO inventory_movements(ingredient_id,kind,quantity_delta,balance_after,version_after,reason,idempotency_key,request_fingerprint,occurred_at) "
            "VALUES(%s,'opening',1000,1000,1,'Legacy opening','legacy-opening',%s,now())",
            (INGREDIENT_ID, "0" * 64),
        )


def legacy_data_snapshot(connection: psycopg.Connection) -> dict[str, list[tuple]]:
    queries = {
        "tenant_restaurant": (
            (
                "SELECT o.id,o.name,o.slug,r.id,r.organization_id,r.name "
                "FROM organizations o JOIN restaurants r ON r.organization_id=o.id "
                "WHERE r.id=%s"
            ),
            (RESTAURANT_ID,),
        ),
        "menus": (
            "SELECT menu_id,restaurant_id,name FROM menus WHERE menu_id=%s",
            (MENU_ID,),
        ),
        "menu_items": (
            (
                "SELECT menu_item_id,menu_id,name,price,is_available "
                "FROM menu_items WHERE menu_item_id=%s"
            ),
            (MENU_ITEM_ID,),
        ),
        "orders": (
            (
                "SELECT order_id,restaurant_id,status,subtotal,total,payment_status "
                "FROM orders WHERE order_id IN (%s,%s) ORDER BY order_id"
            ),
            (ACCEPTED_ORDER_ID, COMPLETED_ORDER_ID),
        ),
        "order_snapshots": (
            (
                "SELECT order_id,menu_item_id,item_name,quantity,unit_price,line_total "
                "FROM order_items WHERE order_id IN (%s,%s) ORDER BY order_id,order_item_id"
            ),
            (ACCEPTED_ORDER_ID, COMPLETED_ORDER_ID),
        ),
        "inventory_ingredients": (
            (
                "SELECT id,restaurant_id,name,normalized_name,unit,reorder_threshold,is_active "
                "FROM inventory_ingredients WHERE id=%s"
            ),
            (INGREDIENT_ID,),
        ),
        "inventory_balances": (
            "SELECT ingredient_id,quantity,version FROM inventory_balances WHERE ingredient_id=%s",
            (INGREDIENT_ID,),
        ),
        "inventory_movements": (
            (
                "SELECT id,ingredient_id,kind,quantity_delta,balance_after,version_after,reason,occurred_at "
                "FROM inventory_movements WHERE ingredient_id=%s ORDER BY id"
            ),
            (INGREDIENT_ID,),
        ),
    }
    return {
        name: connection.execute(query, parameters).fetchall()
        for name, (query, parameters) in queries.items()
    }


def schema_snapshot(connection: psycopg.Connection) -> tuple[list[tuple], ...]:
    columns = connection.execute(
        "SELECT table_name,column_name,ordinal_position,is_nullable,data_type,column_default "
        "FROM information_schema.columns WHERE table_schema='public' "
        "ORDER BY table_name,ordinal_position"
    ).fetchall()
    constraints = connection.execute(
        "SELECT relation.relname,con.conname,con.contype,pg_get_constraintdef(con.oid,true) "
        "FROM pg_constraint AS con "
        "JOIN pg_class AS relation ON relation.oid=con.conrelid "
        "JOIN pg_namespace AS namespace ON namespace.oid=relation.relnamespace "
        "WHERE namespace.nspname='public' ORDER BY relation.relname,con.conname"
    ).fetchall()
    indexes = connection.execute(
        "SELECT tablename,indexname,indexdef FROM pg_indexes WHERE schemaname='public' "
        "ORDER BY tablename,indexname"
    ).fetchall()
    sequences = connection.execute(
        "SELECT sequence_name,data_type,start_value,minimum_value,maximum_value,increment,cycle_option "
        "FROM information_schema.sequences WHERE sequence_schema='public' "
        "ORDER BY sequence_name"
    ).fetchall()
    return columns, constraints, indexes, sequences


def guarded_history_snapshot(connection: psycopg.Connection) -> tuple[list[tuple], ...]:
    movements = connection.execute(
        "SELECT id,ingredient_id,kind,quantity_delta,balance_after,version_after,reason,order_id "
        "FROM inventory_movements ORDER BY id"
    ).fetchall()
    submissions = connection.execute(
        "SELECT restaurant_id,idempotency_key,order_id,request_fingerprint,response_snapshot "
        "FROM order_submissions ORDER BY id"
    ).fetchall()
    processed = connection.execute(
        "SELECT order_id,inventory_processed FROM orders ORDER BY order_id"
    ).fetchall()
    return movements, submissions, processed


def verify_untracked_legacy_rows(database: TestDatabase) -> None:
    with psycopg.connect(database.sync_url) as connection:
        tracking = connection.execute(
            "SELECT inventory_tracking FROM menu_items WHERE menu_item_id=%s",
            (MENU_ITEM_ID,),
        ).fetchone()
        processed = connection.execute(
            "SELECT order_id,inventory_processed,revision FROM orders "
            "WHERE order_id IN (%s,%s) ORDER BY order_id",
            (ACCEPTED_ORDER_ID, COMPLETED_ORDER_ID),
        ).fetchall()
        assert tracking == (False,), (
            f"Legacy menu item became inventory tracked: {tracking}"
        )
        assert processed == [
            (ACCEPTED_ORDER_ID, False, 1),
            (COMPLETED_ORDER_ID, False, 1),
        ], f"Legacy orders became inventory processed: {processed}"
        revision = connection.execute(
            "SELECT state_revision FROM inventory_ingredients WHERE id=%s",
            (INGREDIENT_ID,),
        ).fetchone()
        episode_count = connection.execute(
            "SELECT count(*) FROM inventory_low_stock_episodes WHERE ingredient_id=%s",
            (INGREDIENT_ID,),
        ).fetchone()
        assert revision == (1,), f"Legacy inventory watermark changed: {revision}"
        assert episode_count == (0,), (
            "Inventory migration fabricated a historical low-stock episode"
        )


def verify_inventory_episode_downgrade_guard(
    database: TestDatabase, env: Mapping[str, str], head: str
) -> None:
    """Prove a T2 downgrade refuses to discard retained producer episode facts."""
    episode_id = uuid4()
    with psycopg.connect(database.sync_url) as connection:
        organization_id = connection.execute(
            "SELECT organization_id FROM restaurants WHERE id=%s",
            (RESTAURANT_ID,),
        ).fetchone()[0]
        connection.execute(
            "INSERT INTO inventory_low_stock_episodes(episode_id,organization_id,"
            "restaurant_id,ingredient_id,ingredient_name,unit,opening_quantity,"
            "opening_reorder_threshold,opened_at,opening_revision,opening_source,"
            "notification_suppressed) VALUES(%s,%s,%s,%s,'Legacy chicken','g',"
            "100,100,now(),1,'maintenance_initialization',true)",
            (episode_id, organization_id, RESTAURANT_ID, INGREDIENT_ID),
        )
        before_schema = schema_snapshot(connection)
        before_facts = connection.execute(
            "SELECT episode_id,organization_id,restaurant_id,ingredient_id,"
            "ingredient_name,unit,opening_quantity,opening_reorder_threshold,"
            "opened_at,opening_revision,opening_source,opening_actor_user_id,"
            "opening_order_id,notification_suppressed,resolved_at,resolution_reason,"
            "closing_quantity,closing_reorder_threshold,closing_is_active,"
            "resolution_revision,resolution_source,resolution_actor_user_id,"
            "resolution_order_id FROM inventory_low_stock_episodes WHERE episode_id=%s",
            (episode_id,),
        ).fetchall()

    result = subprocess.run(
        [sys.executable, "-m", "alembic", "downgrade", EVENTS_REVISION],
        cwd=BACKEND,
        env=dict(env),
        capture_output=True,
        text=True,
        check=False,
    )
    diagnostics = result.stdout + result.stderr
    if (
        result.returncode == 0
        or "Cannot downgrade inventory episode facts" not in diagnostics
    ):
        raise AssertionError(
            "The retained-inventory-episode downgrade guard did not reject history loss"
        )

    with psycopg.connect(database.sync_url) as connection:
        after_schema = schema_snapshot(connection)
        after_facts = connection.execute(
            "SELECT episode_id,organization_id,restaurant_id,ingredient_id,"
            "ingredient_name,unit,opening_quantity,opening_reorder_threshold,"
            "opened_at,opening_revision,opening_source,opening_actor_user_id,"
            "opening_order_id,notification_suppressed,resolved_at,resolution_reason,"
            "closing_quantity,closing_reorder_threshold,closing_is_active,"
            "resolution_revision,resolution_source,resolution_actor_user_id,"
            "resolution_order_id FROM inventory_low_stock_episodes WHERE episode_id=%s",
            (episode_id,),
        ).fetchall()
    if current_revision(database) != head:
        raise AssertionError(
            "Rejected inventory-episode downgrade changed the Alembic revision"
        )
    if after_schema != before_schema:
        raise AssertionError(
            "Rejected inventory-episode downgrade left partial schema changes"
        )
    if after_facts != before_facts:
        raise AssertionError(
            "Rejected inventory-episode downgrade changed retained episode facts"
        )
    run_alembic("check", env=env)
    print(
        "PASS: retained inventory-episode downgrade left schema and facts unchanged",
        flush=True,
    )


def verify_history_downgrade_guard(
    database: TestDatabase, env: Mapping[str, str], head: str
) -> None:
    """Prove a prohibited downgrade rolls back both schema and business history."""

    with psycopg.connect(database.sync_url) as connection:
        connection.execute(
            "UPDATE orders SET inventory_processed=true WHERE order_id=%s",
            (ACCEPTED_ORDER_ID,),
        )
        connection.execute(
            "UPDATE inventory_balances SET quantity=990,version=2 WHERE ingredient_id=%s",
            (INGREDIENT_ID,),
        )
        connection.execute(
            "INSERT INTO inventory_movements(ingredient_id,kind,quantity_delta,balance_after,version_after,reason,order_id,occurred_at) "
            "VALUES(%s,'consumption',-10,990,2,'Migration verification accepted order',%s,now())",
            (INGREDIENT_ID, ACCEPTED_ORDER_ID),
        )
        connection.execute(
            "INSERT INTO order_submissions(restaurant_id,idempotency_key,order_id,request_fingerprint,response_snapshot,created_at) "
            "VALUES(%s,'m6-migration-order',%s,%s,'{}'::jsonb,now())",
            (RESTAURANT_ID, ACCEPTED_ORDER_ID, "0" * 64),
        )
        before_schema = schema_snapshot(connection)
        before_history = guarded_history_snapshot(connection)

    result = subprocess.run(
        [sys.executable, "-m", "alembic", "downgrade", RECIPE_REVISION],
        cwd=BACKEND,
        env=dict(env),
        capture_output=True,
        text=True,
        check=False,
    )
    diagnostics = result.stdout + result.stderr
    if result.returncode == 0 or "Cannot downgrade" not in diagnostics:
        raise AssertionError(
            "The order-inventory downgrade guard did not reject the seeded history"
        )

    with psycopg.connect(database.sync_url) as connection:
        after_schema = schema_snapshot(connection)
        after_history = guarded_history_snapshot(connection)
    if current_revision(database) != head:
        raise AssertionError("Rejected downgrade changed the Alembic revision")
    if after_schema != before_schema:
        raise AssertionError("Rejected downgrade left partial schema changes")
    if after_history != before_history:
        raise AssertionError("Rejected downgrade changed inventory or replay history")
    run_alembic("check", env=env)
    print(
        "PASS: prohibited order-history downgrade left schema and data unchanged",
        flush=True,
    )


def verify_event_history_downgrade_guard(
    database: TestDatabase, env: Mapping[str, str], head: str
) -> None:
    """Prove retained outbox data prevents destructive M8 schema downgrade."""
    event_id = uuid4()
    delivery_id = uuid4()
    attempt_id = uuid4()
    replay_id = uuid4()
    with psycopg.connect(database.sync_url) as connection:
        connection.execute(
            "INSERT INTO outbox_events(event_id,event_type,schema_version,organization_id,"
            "restaurant_id,aggregate_type,aggregate_id,aggregate_revision,occurred_at,"
            "correlation_id,payload) SELECT %s,'order.completed.v1',1,organization_id,%s,"
            "'order',%s,1,now(),'migration-correlation',"
            '\'{"order_id":102,"total":"50.00","created_at":"2026-10-11T00:00:00+00:00"}\'::jsonb '
            "FROM restaurants WHERE id=%s",
            (event_id, RESTAURANT_ID, str(COMPLETED_ORDER_ID), RESTAURANT_ID),
        )
        connection.execute(
            "INSERT INTO event_deliveries(id,event_id,consumer_name) "
            "VALUES(%s,%s,'analytics')",
            (delivery_id, event_id),
        )
        connection.execute(
            "INSERT INTO event_receipts(consumer_name,event_id,outcome) "
            "VALUES('analytics',%s,'processed')",
            (event_id,),
        )
        connection.execute(
            "INSERT INTO event_delivery_attempts(id,delivery_id,retry_cycle,attempt_number,status) "
            "VALUES(%s,%s,0,1,'succeeded')",
            (attempt_id, delivery_id),
        )
        connection.execute(
            "INSERT INTO event_delivery_replays(replay_id,delivery_id,from_cycle,to_cycle,operator,reason,correlation_id) "
            "VALUES(%s,%s,0,1,'migration-check','retention guard check','migration-replay')",
            (replay_id, delivery_id),
        )
        before_schema = schema_snapshot(connection)
        before_facts = connection.execute(
            "SELECT event_id,event_type,schema_version,organization_id,restaurant_id,"
            "aggregate_type,aggregate_id,aggregate_revision,occurred_at,correlation_id,payload "
            "FROM outbox_events WHERE event_id=%s",
            (event_id,),
        ).fetchall()

    verify_trace_metadata_migration(database, env, head)
    with psycopg.connect(database.sync_url) as connection:
        before_schema = schema_snapshot(connection)

    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "alembic",
            "downgrade",
            "e68d9a24b537",  # pragma: allowlist secret - public Alembic revision ID
        ],  # pragma: allowlist secret - public Alembic revision ID
        cwd=BACKEND,
        env=dict(env),
        capture_output=True,
        text=True,
        check=False,
    )
    diagnostics = result.stdout + result.stderr
    if result.returncode == 0 or "retained event/delivery history" not in diagnostics:
        raise AssertionError(
            "The retained-event downgrade guard did not reject history loss"
        )

    with psycopg.connect(database.sync_url) as connection:
        after_schema = schema_snapshot(connection)
        after_facts = connection.execute(
            "SELECT event_id,event_type,schema_version,organization_id,restaurant_id,"
            "aggregate_type,aggregate_id,aggregate_revision,occurred_at,correlation_id,payload "
            "FROM outbox_events WHERE event_id=%s",
            (event_id,),
        ).fetchall()
    if current_revision(database) != head:
        raise AssertionError(
            "Rejected event-history downgrade changed Alembic revision"
        )
    if after_schema != before_schema:
        raise AssertionError(
            "Rejected event-history downgrade left partial schema changes"
        )
    if after_facts != before_facts:
        raise AssertionError(
            "Rejected event-history downgrade changed retained event facts"
        )
    run_alembic("check", env=env)
    print(
        "PASS: retained event/delivery downgrade left schema and facts unchanged",
        flush=True,
    )


def inject_failure(
    stage: str, requested_stage: str | None, database: TestDatabase
) -> None:
    if requested_stage == stage:
        raise RuntimeError(
            f"Injected failure after {stage}; disposable database was {database.name}"
        )


def verify_analytics_downgrade_guard(
    database: TestDatabase, env: Mapping[str, str], head: str
) -> None:
    """Retained contribution/tombstone or aggregate alone must block downgrade."""
    for table, insert in (
        (
            "analytics_order_contributions",
            "INSERT INTO analytics_order_contributions SELECT id,102,organization_id,4,CURRENT_DATE,0,'deleted' FROM restaurants WHERE id=101",
        ),
        (
            "analytics_daily_sales",
            "INSERT INTO analytics_daily_sales SELECT id,CURRENT_DATE,organization_id,0,0 FROM restaurants WHERE id=101",
        ),
    ):
        with psycopg.connect(database.sync_url) as connection:
            connection.execute(insert)
            before_schema = schema_snapshot(connection)
            before_rows = connection.execute(f"SELECT * FROM {table}").fetchall()
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "alembic",
                "downgrade",
                "b8f34c2a91de",  # pragma: allowlist secret - public Alembic revision ID
            ],
            cwd=BACKEND,
            env=dict(env),
            capture_output=True,
            text=True,
            check=False,
        )
        if (
            result.returncode == 0
            or "retained analytics projection data" not in result.stdout + result.stderr
        ):
            raise AssertionError(
                "Analytics downgrade did not reject retained projection data"
            )
        with psycopg.connect(database.sync_url) as connection:
            assert schema_snapshot(connection) == before_schema
            assert (
                connection.execute(f"SELECT * FROM {table}").fetchall() == before_rows
            )
            # Disposable fixture only: isolate each guard branch.
            connection.execute(f"DELETE FROM {table}")
        assert current_revision(database) == head
    run_alembic("check", env=env)
    print(
        "PASS: analytics downgrade guards preserve tombstones, totals and schema",
        flush=True,
    )


def verify_alert_sink_downgrade_guard(
    database: TestDatabase, env: Mapping[str, str], head: str
) -> None:
    """Each retained T7 projection/effect table independently blocks data loss."""
    parent_revision = "a936d8e4c021"  # pragma: allowlist secret
    episode_id, event_id, stub_id = uuid4(), uuid4(), uuid4()
    inserts = (
        (
            "alert_episodes",
            (
                "INSERT INTO alert_episodes (episode_id,organization_id,restaurant_id,ingredient_id,opening_revision) "
                "SELECT %s,organization_id,id,102,1 FROM restaurants WHERE id=101"
            ),
            (episode_id,),
        ),
        (
            "alert_ingredient_states",
            (
                "INSERT INTO alert_ingredient_states (organization_id,restaurant_id,ingredient_id,revision,ingredient_name,unit,quantity,reorder_threshold,is_active,is_low,occurred_at) "
                "SELECT organization_id,id,103,1,'T7 test','g',0,0,true,true,now() FROM restaurants WHERE id=101"
            ),
            (),
        ),
        (
            "notification_stubs",
            (
                "INSERT INTO notification_stubs (id,episode_id,event_id,organization_id,restaurant_id,ingredient_id,ingredient_name,unit,opening_quantity,reorder_threshold,opened_at,outcome,correlation_id) "
                "SELECT %s,%s,%s,organization_id,id,102,'T7 test','g',0,0,now(),'skipped','t7-migration-test' FROM restaurants WHERE id=101"
            ),
            (stub_id, episode_id, event_id),
        ),
        (
            "event_diagnostics",
            (
                "INSERT INTO event_diagnostics (event_id,organization_id,restaurant_id,event_type,aggregate_type,aggregate_id,aggregate_revision,correlation_id,facts) "
                "SELECT %s,organization_id,id,'menu.updated.v1','menu','101',1,'t7-migration-test','{}'::jsonb FROM restaurants WHERE id=101"
            ),
            (event_id,),
        ),
    )
    for table, insert, parameters in inserts:
        with psycopg.connect(database.sync_url) as connection:
            connection.execute(insert, parameters)
            before_schema = schema_snapshot(connection)
            before_rows = connection.execute(f"SELECT * FROM {table}").fetchall()
        result = subprocess.run(
            [sys.executable, "-m", "alembic", "downgrade", parent_revision],
            cwd=BACKEND,
            env=dict(env),
            capture_output=True,
            text=True,
            check=False,
        )
        if (
            result.returncode == 0
            or "retained alert or sink data" not in result.stdout + result.stderr
        ):
            raise AssertionError(f"T7 downgrade did not reject retained {table} data")
        with psycopg.connect(database.sync_url) as connection:
            assert schema_snapshot(connection) == before_schema
            assert (
                connection.execute(f"SELECT * FROM {table}").fetchall() == before_rows
            )
            connection.execute(f"DELETE FROM {table}")
        assert current_revision(database) == head
    # Once the test-owned retained rows are removed, commit an empty T7
    # downgrade and re-upgrade rather than relying only on transactional rollback.
    run_alembic("downgrade", parent_revision, env=env)
    assert current_revision(database) == parent_revision
    run_alembic("upgrade", head, env=env)
    assert current_revision(database) == head
    run_alembic("check", env=env)
    print(
        "PASS: alert/sink downgrade guards and empty downgrade/re-upgrade preserve schema and history",
        flush=True,
    )


def verify_trace_metadata_migration(
    database: TestDatabase, env: Mapping[str, str], head: str
) -> None:
    """Seeded historical event/delivery/attempt/receipt/replay preservation."""
    tables = (
        "outbox_events",
        "event_deliveries",
        "event_delivery_attempts",
        "event_receipts",
        "event_delivery_replays",
    )

    def snapshot(connection):
        return {
            table: connection.execute(
                "SELECT to_jsonb(t) - 'traceparent' FROM "
                + table
                + " t ORDER BY to_jsonb(t)::text"
            ).fetchall()
            for table in tables
        }

    with psycopg.connect(database.sync_url) as connection:
        before = snapshot(connection)
        business = legacy_data_snapshot(connection)
        assert (
            connection.execute(
                "SELECT count(*) FROM outbox_events WHERE traceparent IS NOT NULL"
            ).fetchone()[0]
            == 0
        )
    # Compatible old code only: no ORM from the current app is run during downgrade.
    run_alembic(
        "downgrade",
        "c3d8e1f52a74",  # pragma: allowlist secret - public revision
        env=env,
    )
    with psycopg.connect(database.sync_url) as connection:
        assert snapshot(connection) == before
        assert legacy_data_snapshot(connection) == business
    run_alembic("upgrade", head, env=env)
    with psycopg.connect(database.sync_url) as connection:
        assert snapshot(connection) == before
        assert legacy_data_snapshot(connection) == business
        assert (
            connection.execute(
                "SELECT count(*) FROM outbox_events WHERE traceparent IS NOT NULL"
            ).fetchone()[0]
            == 0
        )
    run_alembic("check", env=env)
    print(
        "PASS: seeded trace metadata downgrade/legacy upgrade preserve all history",
        flush=True,
    )


def verify_clean(head: str, fail_after: str | None) -> None:
    with disposable_database(prefix="restaurantos_m6_clean") as database:
        print(f"Created clean migration database {database.name}", flush=True)
        inject_failure("clean-created", fail_after, database)
        env = database.environment()
        run_alembic("upgrade", head, env=env)
        run_alembic("check", env=env)
        if current_revision(database) != head:
            raise AssertionError("Clean database did not reach the unique Alembic head")
        inject_failure("clean-upgrade", fail_after, database)
        print(
            f"PASS: clean database upgraded to unique Alembic head {head}", flush=True
        )


def verify_maintenance_cutover(
    database: TestDatabase, env: Mapping[str, str], head: str
) -> None:
    """Rehearse backup/restore and offline cutover only on owned disposable databases."""
    container = env.get("TEST_POSTGRES_CONTAINER")
    if container:
        dump_command = [
            "docker",
            "exec",
            container,
            "pg_dump",
            "-U",
            "restaurantos",
            "-Fc",
            database.name,
        ]
    else:
        if not shutil.which("pg_dump") or not shutil.which("pg_restore"):
            raise RuntimeError(
                "Cutover rehearsal requires PostgreSQL pg_dump/pg_restore or TEST_POSTGRES_CONTAINER"
            )
        dump_command = ["pg_dump", "-Fc", "-d", database.sync_url]
    archive = subprocess.run(dump_command, check=True, capture_output=True).stdout
    assert archive.startswith(b"PGDMP")
    with disposable_database(
        prefix="restaurantos_t8_restore", test_url=env["TEST_DATABASE_URL"]
    ) as restored:
        restore_command = (
            [
                "docker",
                "exec",
                "-i",
                container,
                "pg_restore",
                "-U",
                "restaurantos",
                "--exit-on-error",
                "-d",
                restored.name,
            ]
            if container
            else ["pg_restore", "--exit-on-error", "-d", restored.sync_url]
        )
        subprocess.run(restore_command, input=archive, check=True, capture_output=True)
        assert current_revision(restored) == current_revision(database)
        with (
            psycopg.connect(database.sync_url) as source,
            psycopg.connect(restored.sync_url) as target,
        ):
            assert legacy_data_snapshot(source) == legacy_data_snapshot(target)
            organization_id = target.execute(
                "SELECT organization_id FROM restaurants WHERE id=101"
            ).fetchone()[0]
            # Test-owned legacy low stock, with ledger kept consistent.
            target.execute(
                "UPDATE inventory_ingredients SET reorder_threshold=1000 WHERE id=101"
            )
            before = legacy_data_snapshot(target)
        isolated = restored.environment(env)
        run_alembic("current", env=isolated)
        run_alembic("upgrade", head, env=isolated)
        scope = ["--organization-id", str(organization_id), "--restaurant-id", "101"]

        def cli(command: str) -> dict:
            mutation = (
                ["--maintenance-confirmed", "--reason", "Disposable cutover rehearsal"]
                if command != "analytics-reconcile"
                else []
            )
            result = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "app.modules.events.cli",
                    command,
                    *scope,
                    *mutation,
                ],
                cwd=BACKEND,
                env=isolated,
                check=True,
                capture_output=True,
                text=True,
            )
            return json.loads(result.stdout)

        first, second = cli("initialize"), cli("initialize")
        assert (
            first["outcome"] == "completed"
            and second["outcome"] == "already_initialized"
        )
        assert first["operation_id"] == second["operation_id"]
        assert cli("analytics-reconcile")["matches"]
        assert cli("analytics-rebuild")["outcome"] == "completed"
        assert cli("analytics-reconcile")["matches"]
        with psycopg.connect(restored.sync_url) as connection:
            assert legacy_data_snapshot(connection) == before
            assert (
                connection.execute("SELECT count(*) FROM outbox_events").fetchone()[0]
                == 0
            )
            assert (
                connection.execute("SELECT count(*) FROM event_receipts").fetchone()[0]
                == 0
            )
            assert connection.execute(
                "SELECT notification_suppressed,opening_source FROM inventory_low_stock_episodes"
            ).fetchall() == [(True, "maintenance_initialization")]
            snapshot = schema_snapshot(connection)
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "alembic",
                "downgrade",
                "b2c7d9a41e63",  # pragma: allowlist secret
            ],
            cwd=BACKEND,
            env=isolated,
            capture_output=True,
            text=True,
            check=False,
        )
        assert (
            result.returncode != 0
            and "retained maintenance provenance" in result.stdout + result.stderr
        )
        with psycopg.connect(restored.sync_url) as connection:
            assert schema_snapshot(connection) == snapshot
            assert (
                connection.execute(
                    "SELECT count(*) FROM event_maintenance_operations"
                ).fetchone()[0]
                == 2
            )
        assert current_revision(restored) == head
        if "m10_report_coverage" in ancestors(migration_script(), head):
            first_coverage = cli("analytics-init-coverage")
            second_coverage = cli("analytics-init-coverage")
            assert first_coverage["outcome"] == "initialized"
            assert second_coverage["outcome"] == "already_initialized"
            assert first_coverage["observed_at"] == second_coverage["observed_at"]
            with psycopg.connect(restored.sync_url) as connection:
                assert legacy_data_snapshot(connection) == before
                coverage = connection.execute(
                    "SELECT observed_at, source, reason, operator FROM analytics_report_coverage"
                ).fetchone()
                assert coverage is not None
                assert coverage[1:3] == ("maintenance", "Disposable cutover rehearsal")
                assert coverage[3]
                assert connection.execute(
                    "SELECT opened_at, opening_cause FROM catalog_availability_intervals"
                ).fetchall() == [(coverage[0], "baseline")]
                after = schema_snapshot(connection)
            rejected = subprocess.run(
                [sys.executable, "-m", "alembic", "downgrade", "m10_stockouts"],
                cwd=BACKEND,
                env=isolated,
                capture_output=True,
                text=True,
                check=False,
            )
            assert rejected.returncode != 0
            assert (
                "Downgrade would discard interval coverage provenance"
                in rejected.stderr
            )
            assert current_revision(restored) == head
            with psycopg.connect(restored.sync_url) as connection:
                assert schema_snapshot(connection) == after
                assert (
                    connection.execute(
                        "SELECT observed_at, source, reason, operator FROM analytics_report_coverage"
                    ).fetchone()
                    == coverage
                )
            print(
                "PASS: restored M10 baseline, stable rerun, and coverage downgrade guard",
                flush=True,
            )
        run_alembic("check", env=isolated)
    print(
        "PASS: disposable backup/restore, legacy cutover CLI/rerun/rebuild/reconcile and maintenance downgrade guard",
        flush=True,
    )


def verify_order_sales_attribution(
    database: TestDatabase, env: Mapping[str, str], head: str
) -> None:
    with psycopg.connect(database.sync_url) as connection:
        assert connection.execute(
            "SELECT count(*) FROM order_items "
            "WHERE num_nonnulls(item_snapshot_id, menu_snapshot_id, menu_snapshot_name) <> 0"
        ).fetchone() == (0,)
        connection.execute(
            "UPDATE order_items SET item_snapshot_id = menu_item_id, "
            "menu_snapshot_id = %s, menu_snapshot_name = 'Snapshot menu' "
            "WHERE order_id = %s",
            (MENU_ID, COMPLETED_ORDER_ID),
        )
        before = connection.execute(
            "SELECT * FROM order_items ORDER BY order_item_id"
        ).fetchall()
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "alembic",
            "downgrade",
            "d4e9f2a63b85",  # pragma: allowlist secret - public revision
        ],
        cwd=BACKEND,
        env=dict(env),
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode != 0
    assert "Downgrade would discard retained sales attribution" in result.stderr
    assert current_revision(database) == head
    with psycopg.connect(database.sync_url) as connection:
        assert (
            connection.execute(
                "SELECT * FROM order_items ORDER BY order_item_id"
            ).fetchall()
            == before
        )
        connection.execute(
            "UPDATE order_items SET item_snapshot_id = NULL, menu_snapshot_id = NULL, "
            "menu_snapshot_name = NULL WHERE order_id = %s",
            (COMPLETED_ORDER_ID,),
        )
    print(
        "PASS: legacy attribution stays unknown and downgrade preserves snapshots",
        flush=True,
    )


def verify_interval_downgrade_guards(
    database: TestDatabase, env: Mapping[str, str], head: str
) -> None:
    for table, insert, target, message in (
        (
            "catalog_availability_intervals",
            "INSERT INTO catalog_availability_intervals "
            "(organization_id,restaurant_id,item_id,item_name,enabled,opening_cause,opened_at) "
            "SELECT organization_id,id,101,'Legacy item',true,'baseline',now() FROM restaurants WHERE id=101",
            "m10_order_snapshots",
            "Downgrade would discard staff availability history",
        ),
        (
            "inventory_stockout_intervals",
            "INSERT INTO inventory_stockout_intervals "
            "(organization_id,restaurant_id,ingredient_id,opening_origin,opened_at) "
            "SELECT organization_id,id,101,'baseline',now() FROM restaurants WHERE id=101",
            "m10_availability",
            "Downgrade would discard ingredient stockout history",
        ),
    ):
        with psycopg.connect(database.sync_url) as connection:
            connection.execute(insert)
            schema = schema_snapshot(connection)
            before = connection.execute(f"SELECT * FROM {table}").fetchall()
            assert len(before) == 1
        rejected = subprocess.run(
            [sys.executable, "-m", "alembic", "downgrade", target],
            cwd=BACKEND,
            env=dict(env),
            capture_output=True,
            text=True,
            check=False,
        )
        assert rejected.returncode != 0 and message in rejected.stderr
        assert current_revision(database) == head
        with psycopg.connect(database.sync_url) as connection:
            assert schema_snapshot(connection) == schema
            assert connection.execute(f"SELECT * FROM {table}").fetchall() == before
            connection.execute(f"DELETE FROM {table} WHERE id = %s", (before[0][0],))
    print(
        "PASS: interval downgrade guards preserve staff and stockout histories",
        flush=True,
    )


def verify_legacy(head: str, script: ScriptDirectory, fail_after: str | None) -> None:
    graph = ancestors(script, head)
    if LEGACY_BASELINE not in graph:
        raise RuntimeError(
            f"Legacy baseline {LEGACY_BASELINE} is not an ancestor of current head {head}; "
            "advance the documented baseline and fixture before relying on this check"
        )

    with disposable_database(prefix="restaurantos_m6_legacy") as database:
        print(f"Created legacy migration database {database.name}", flush=True)
        inject_failure("legacy-created", fail_after, database)
        env = database.environment()
        run_alembic("upgrade", LEGACY_BASELINE, env=env)
        seed_legacy_data(database)
        with psycopg.connect(database.sync_url) as connection:
            before = legacy_data_snapshot(connection)

        verify_maintenance_cutover(database, env, head)

        run_alembic("upgrade", head, env=env)
        run_alembic("check", env=env)
        if current_revision(database) != head:
            raise AssertionError(
                "Legacy database did not reach the unique Alembic head"
            )
        with psycopg.connect(database.sync_url) as connection:
            after = legacy_data_snapshot(connection)
        if after != before:
            changed = [name for name in before if before[name] != after[name]]
            raise AssertionError(
                f"Legacy business data changed during upgrade: {changed}"
            )
        verify_untracked_legacy_rows(database)
        inject_failure("legacy-upgrade", fail_after, database)
        print(
            "PASS: legacy tenant, order snapshots, and inventory history survived upgrade",
            flush=True,
        )

        if "m10_order_snapshots" in graph:
            verify_order_sales_attribution(database, env, head)

        if "m10_stockouts" in graph:
            verify_interval_downgrade_guards(database, env, head)

        if ORDER_INVENTORY_REVISION in graph:
            if RECIPE_REVISION not in graph:
                raise RuntimeError(
                    "Order-inventory revision is present without its recipe predecessor"
                )
            verify_history_downgrade_guard(database, env, head)
            verify_event_history_downgrade_guard(database, env, head)
            verify_inventory_episode_downgrade_guard(database, env, head)
            verify_analytics_downgrade_guard(database, env, head)
            verify_alert_sink_downgrade_guard(database, env, head)
        else:
            print(
                "SKIP: current migration graph has no order-inventory downgrade guard",
                flush=True,
            )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=__doc__,
        epilog=(
            "Requires an explicit TEST_DATABASE_URL ending in _test on a local or "
            "documented test-service host. The configured database is never migrated."
        ),
    )
    parser.add_argument(
        "--scenario",
        choices=("both", "clean", "legacy"),
        default="both",
        help="Choose clean-head verification, seeded legacy verification, or both (default)",
    )
    parser.add_argument(
        "--inject-failure-after",
        choices=("clean-created", "clean-upgrade", "legacy-created", "legacy-upgrade"),
        help="Intentionally fail at a named stage to verify nonzero exit and database cleanup",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.inject_failure_after and args.scenario not in {
        "both",
        args.inject_failure_after.split("-", maxsplit=1)[0],
    }:
        print(
            "FAIL: injected stage is not included in the selected scenario",
            file=sys.stderr,
        )
        return 2

    try:
        script = migration_script()
        head = unique_head(script)
        if args.scenario in {"both", "clean"}:
            verify_clean(head, args.inject_failure_after)
        if args.scenario in {"both", "legacy"}:
            verify_legacy(head, script, args.inject_failure_after)
    except Exception as exc:  # noqa: BLE001 - report every verifier failure at the CLI boundary
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
