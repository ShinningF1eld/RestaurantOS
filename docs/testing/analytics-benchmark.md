# Analytics query benchmark

Run the locked Python environment from the repository root. The runner owns a
unique Compose project, allocates a guarded disposable PostgreSQL database,
uses a synthetic Manager account with only the target branch assignment, and
stops its Redis service to verify report reads during interruption.

```powershell
./backend/.venv/Scripts/python.exe scripts/benchmark-management-analytics.py `
  --samples 15 --compare-line-index --output test-results/analytics-management.json
```

The fixed report clock is 2026-12-05 09:15 in Bangkok. The SQL fixture generates
100,000 target-branch orders over a year, 35,000 same-tenant sibling orders and
45,000 foreign-tenant orders. Each order has two lines, including legacy
unknowns. The fixture also seeds stock movements and open and closed intervals.
It represents a synthetic reporting workload with deterministic source values.
[Fixture](../../scripts/test_support/analytics_benchmark.sql)

The runner times in-process authenticated HTTP requests with the normal API pool
and a real PostgreSQL 16 container. The numbers exclude network transit and
browser rendering. It records individual timings, nearest-rank P50 and P95,
maximum, database environment, and actual PostgreSQL execution plans with buffer
activity. The optional candidate adds an order-line lookup index only to the
disposable database. The sampling order is existing indexes then candidate.
