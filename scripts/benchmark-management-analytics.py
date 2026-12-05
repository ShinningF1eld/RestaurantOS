"""Benchmark the management report endpoints and their actual PostgreSQL SQL."""

import argparse
import asyncio
from datetime import UTC, datetime
from decimal import Decimal
import json
import math
import os
from pathlib import Path
import platform
import secrets
import subprocess
import sys
from time import perf_counter_ns
from uuid import UUID, uuid4

import asyncpg
import psycopg
from sqlalchemy import event

from test_support.disposable_postgres import disposable_database
from validate import BACKEND, ROOT, run, services


AS_OF = datetime(2026, 12, 5, 2, 15, tzinfo=UTC)
SEED = ROOT / "scripts" / "test_support" / "analytics_benchmark.sql"
ORGANIZATION = UUID(int=1)
REPORTS = (
    ("overview", {}),
    ("sales-breakdown", {"table": "items", "limit": 25, "offset": 25}),
    ("sales-breakdown", {"table": "categories", "limit": 5, "offset": 5}),
    ("inventory-availability", {"table": "ingredients", "limit": 25, "offset": 10}),
    ("inventory-availability", {"table": "availability", "limit": 25, "offset": 25}),
    (
        "inventory-availability",
        {"table": "stockout_intervals", "ingredient_id": 105, "limit": 1},
    ),
    (
        "inventory-availability",
        {"table": "availability_intervals", "item_id": 1001, "limit": 1},
    ),
)
PERIODS = {
    "today": {"period": "today"},
    "90_days": {
        "period": "custom",
        "start_date": "2026-09-06",
        "end_date": "2026-12-04",
    },
}


def seed(database, password):
    from app.modules.auth.security import hash_password

    user = uuid4()
    password_hash = asyncio.run(hash_password(password))
    with psycopg.connect(database.sync_url) as connection:
        connection.execute(SEED.read_text(encoding="utf-8"))
        connection.execute(
            "INSERT INTO users (id,email,password_hash,status) VALUES (%s,%s,%s,'active')",
            (user, "analytics-benchmark@example.test", password_hash),
        )
        connection.execute(
            "INSERT INTO memberships (id,user_id,organization_id,role) VALUES (%s,%s,%s,'MANAGER')",
            (uuid4(), user, ORGANIZATION),
        )
        connection.execute(
            "INSERT INTO restaurant_assignments (membership_id,organization_id,restaurant_id) "
            "SELECT id,organization_id,1 FROM memberships WHERE user_id=%s",
            (user,),
        )
        return {
            "postgres": connection.execute("SELECT version()").fetchone()[0],
            "work_mem": connection.execute("SHOW work_mem").fetchone()[0],
            "shared_buffers": connection.execute("SHOW shared_buffers").fetchone()[0],
            "orders_per_branch": connection.execute(
                "SELECT restaurant_id,count(*) FROM orders GROUP BY restaurant_id ORDER BY restaurant_id"
            ).fetchall(),
            "lines": connection.execute("SELECT count(*) FROM order_items").fetchone()[
                0
            ],
            "movements": connection.execute(
                "SELECT count(*) FROM inventory_movements"
            ).fetchone()[0],
            "stockout_intervals": connection.execute(
                "SELECT count(*) FROM inventory_stockout_intervals"
            ).fetchone()[0],
            "availability_intervals": connection.execute(
                "SELECT count(*) FROM catalog_availability_intervals"
            ).fetchone()[0],
        }


def reconcile_intervals(connection, body, filters, key):
    table = body["table"]
    covered = body["coverage"][key]
    assert covered["status"] == "covered"
    start = datetime.fromisoformat(covered["start"])
    end = datetime.fromisoformat(covered["end"])
    totals = body["totals"]

    def seconds(opened, closed):
        return max(0, (min(closed or end, end) - max(opened, start)).total_seconds())

    if table in {"ingredients", "stockout_intervals"}:
        records = connection.execute(
            "SELECT opened_at,closed_at,opening_origin FROM inventory_stockout_intervals "
            "WHERE restaurant_id=1 AND (CAST(%s AS integer) IS NULL OR ingredient_id=%s)",
            (filters.get("ingredient_id"), filters.get("ingredient_id")),
        ).fetchall()
        expected_starts = sum(
            origin == "depleted" and start <= opened < end
            for opened, _, origin in records
        )
        assert totals["stockout_starts"][key] == expected_starts
        assert totals["stockout_seconds"][key] == int(
            sum(seconds(opened, closed) for opened, closed, _ in records)
        )
    else:
        records = connection.execute(
            "SELECT opened_at,closed_at,enabled FROM catalog_availability_intervals "
            "WHERE restaurant_id=1 AND (CAST(%s AS integer) IS NULL OR item_id=%s)",
            (filters.get("item_id"), filters.get("item_id")),
        ).fetchall()
        for name, enabled in (("enabled_seconds", True), ("disabled_seconds", False)):
            assert totals[name][key] == int(
                sum(
                    seconds(opened, closed)
                    for opened, closed, setting in records
                    if setting == enabled
                )
            )


def reconcile(database, path, body, filters):
    with psycopg.connect(database.sync_url) as connection:
        for key in ("current", "prior"):
            window = body["range"][key]
            start, end = (
                datetime.fromisoformat(window[field]).replace(tzinfo=None)
                for field in ("utc_start", "utc_end")
            )
            if path in {"overview", "sales-breakdown"}:
                sales, count = connection.execute(
                    "SELECT COALESCE(SUM(total),0), COUNT(*) FROM orders "
                    "WHERE restaurant_id=1 AND status='COMPLETED' AND created_at >= %s AND created_at < %s",
                    (start, end),
                ).fetchone()
                if path == "overview":
                    assert Decimal(body["completed_sales"][key]) == sales
                    assert body["completed_orders"][key] == count
                else:
                    assert Decimal(body["totals"]["order_sales"][key]) == sales
                    assert Decimal(body["totals"]["line_sales"][key]) == sales
                    assert (
                        Decimal(body["totals"]["line_sales_minus_order_sales"][key])
                        == 0
                    )
            elif body["table"] == "ingredients":
                result = connection.execute(
                    "SELECT i.unit, m.kind, SUM(-quantity_delta) FROM inventory_movements m "
                    "JOIN inventory_ingredients i ON i.id=m.ingredient_id "
                    "WHERE i.restaurant_id=1 AND m.kind IN ('consumption','waste') "
                    "AND m.occurred_at >= %s AND m.occurred_at < %s GROUP BY i.unit,m.kind",
                    (start.replace(tzinfo=UTC), end.replace(tzinfo=UTC)),
                ).fetchall()
                expected = {(unit, kind): value for unit, kind, value in result}
                for row in body["totals"]["movements"]:
                    assert Decimal(row["usage"][key]) == expected.get(
                        (row["unit"], "consumption"), 0
                    )
                    assert Decimal(row["waste"][key]) == expected.get(
                        (row["unit"], "waste"), 0
                    )
            if path == "inventory-availability":
                reconcile_intervals(connection, body, filters, key)
        if "total_rows" in body:
            assert len(body["rows"]) == max(
                0, min(body["limit"], body["total_rows"] - body["offset"])
            )


async def explain(database, queries):
    url = database.sync_url.replace("postgresql+psycopg", "postgresql")
    connection = await asyncpg.connect(url)
    try:
        return [
            {
                "sql": sql,
                "explain": json.loads(
                    await connection.fetchval(
                        "EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + sql, *parameters
                    )
                )[0],
            }
            for sql, parameters in queries
        ]
    finally:
        await connection.close()


def percentile(samples, fraction):
    return sorted(samples)[math.ceil(len(samples) * fraction) - 1]


def measurements(database, client, samples, captured):
    results = []
    for period, filters in PERIODS.items():
        for path, selector in REPORTS:
            endpoint = "/api/restaurants/1/analytics/" + path
            parameters = filters | selector
            captured.clear()
            response = client.get(endpoint, params=parameters)
            response.raise_for_status()
            queries = captured[:]
            body = response.json()
            reconcile(database, path, body, selector)
            durations = []
            for _ in range(samples):
                captured.clear()
                started = perf_counter_ns()
                response = client.get(endpoint, params=parameters)
                durations.append((perf_counter_ns() - started) / 1_000_000)
                response.raise_for_status()
            results.append(
                {
                    "period": period,
                    "endpoint": path,
                    "parameters": parameters,
                    "latency_ms": {
                        "p50": percentile(durations, 0.5),
                        "p95": percentile(durations, 0.95),
                        "max": max(durations),
                        "samples": durations,
                    },
                    "total_rows": body.get("total_rows"),
                    "report": body.get(
                        "totals", {"completed_sales": body.get("completed_sales")}
                    ),
                    "plans": asyncio.run(explain(database, queries)),
                }
            )
            print(
                period,
                path,
                selector.get("table", ""),
                round(results[-1]["latency_ms"]["p95"], 2),
                flush=True,
            )
    return results


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--samples", type=int, default=15)
    args.add_argument("--output", type=Path, required=True)
    args.add_argument("--compare-line-index", action="store_true")
    options = args.parse_args()
    if options.samples < 1:
        args.error("--samples must be positive")

    with (
        services(False) as env,
        disposable_database(
            prefix="restaurantos_m10_analytics",
            test_url=env["TEST_DATABASE_URL"],
        ) as database,
    ):
        isolated = database.environment(env)
        isolated.update(
            ENVIRONMENT="development",
            LOG_LEVEL="WARNING",
            MONITORING_ENABLED="false",
            MONITORING_BUSINESS_AGGREGATES_ENABLED="false",
        )
        run(
            sys.executable,
            "-m",
            "alembic",
            "upgrade",
            "head",
            cwd=BACKEND,
            env=isolated,
        )
        os.environ.update(isolated)
        sys.path.insert(0, str(BACKEND))
        from fastapi.testclient import TestClient

        from app.db.database import engine
        from app.main import app
        from app.modules.analytics import report_service

        class ReportClock(datetime):
            @classmethod
            def now(cls, tz=None):
                return AS_OF.astimezone(tz) if tz else AS_OF.replace(tzinfo=None)

        report_service.datetime = ReportClock
        password = secrets.token_urlsafe(36)
        data = seed(database, password)
        captured = []

        @event.listens_for(engine.sync_engine, "before_cursor_execute")
        def collect(connection, cursor, statement, parameters, context, executemany):
            tables = (
                " orders",
                "order_items",
                "inventory_movements",
                "inventory_stockout_intervals",
                "catalog_availability_intervals",
                "analytics_report_coverage",
            )
            if statement.startswith(("SELECT", "WITH")) and any(
                table in statement for table in tables
            ):
                captured.append((statement, tuple(parameters)))

        with TestClient(app) as client:
            response = client.post(
                "/auth/login",
                json={
                    "email": "analytics-benchmark@example.test",
                    "password": password,
                },
                headers={"Origin": "http://localhost:3000", "X-CSRF-Protection": "1"},
            )
            response.raise_for_status()
            for branch in (2, 3):
                for endpoint in (
                    "overview",
                    "sales-breakdown",
                    "inventory-availability",
                ):
                    assert (
                        client.get(
                            f"/api/restaurants/{branch}/analytics/{endpoint}"
                        ).status_code
                        == 404
                    )
            baseline = measurements(database, client, options.samples, captured)
            candidate = None
            if options.compare_line_index:
                with psycopg.connect(database.sync_url) as connection:
                    connection.execute(
                        "CREATE INDEX benchmark_order_items_order_id ON order_items (order_id)"
                    )
                    connection.execute("ANALYZE order_items")
                candidate = measurements(database, client, options.samples, captured)

            # Only this runner's Compose project is eligible for the outage.
            project = subprocess.check_output(
                [
                    "docker",
                    "inspect",
                    "--format",
                    '{{index .Config.Labels "com.docker.compose.project"}}',
                    env["TEST_POSTGRES_CONTAINER"],
                ],
                text=True,
            ).strip()
            if not project.startswith("restaurantos-m6-"):
                raise RuntimeError(
                    "Benchmark Redis interruption requires its owned Compose project"
                )
            run(
                "docker",
                "compose",
                "-f",
                str(ROOT / "docker-compose.test.yml"),
                "-p",
                project,
                "stop",
                "redis",
            )
            for path, params in REPORTS:
                response = client.get(
                    "/api/restaurants/1/analytics/" + path, params=params
                )
                response.raise_for_status()
                reconcile(database, path, response.json(), params)

        options.output.parent.mkdir(parents=True, exist_ok=True)
        options.output.write_text(
            json.dumps(
                {
                    "report_as_of_utc": AS_OF.isoformat(),
                    "measured_at_utc": datetime.now(UTC).isoformat(),
                    "revision": subprocess.check_output(
                        ["git", "rev-parse", "HEAD"],
                        cwd=ROOT,
                        text=True,
                        env={
                            key: value
                            for key, value in os.environ.items()
                            if not key.startswith("GIT_CONFIG_")
                        },
                    ).strip(),
                    "host": platform.platform(),
                    "python": platform.python_version(),
                    "logical_cores": os.cpu_count(),
                    "docker": subprocess.check_output(
                        ["docker", "info", "--format", "{{.ServerVersion}}"], text=True
                    ).strip(),
                    "dataset": data,
                    "manager_sibling_and_foreign_404": True,
                    "redis_stopped_report_reconciliation": True,
                    "worker_started": False,
                    "baseline": baseline,
                    "candidate": candidate,
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )


if __name__ == "__main__":
    main()
