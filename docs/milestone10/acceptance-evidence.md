# Milestone 10 acceptance evidence

Issues [#80–91](milestone-10-task.md) were read on 2026-12-05. They were all open.
The prepared branch started at `443963f` on `d2e4f02`. Implementation and
validation use the separate Milestone 10 worktree and disposable test resources.

| Issue | Requirements | Evidence and remaining work |
| --- | --- | --- |
| #80 Overview | R1, R2, R6, R7 | Overview fixture, live assignment/role changes, repeatable-read snapshot and timeout recovery passed the targeted PostgreSQL run. Full integration rerun is pending. |
| #81 Line attribution | R3, R7, R8 | Live creation, draft replacement, rename, request replay, failed transition, and a nulled operational reference passed the targeted PostgreSQL regression. Seeded migration verification is pending. |
| #82 Sales breakdown | R1–R3, R6, R7 | Targeted PostgreSQL fixture reconciled late completion, deletion, legacy grouping and pagination. Bounded M9 collector route admission passed. Worker interruption and broader replay checks remain. |
| #83 Staff availability intervals | R5, R7, R8 | PostgreSQL fixture proved create, disable, re-enable, idempotent updates, unrelated edits, audit rollback and retained hard-delete history. Controlled lock-overlap and migration-specific evidence remain. |
| #84 Ingredient stockout intervals | R4, R7, R8 | PostgreSQL fixture proved initial, archived, restored, replenished and depleted origins, plus an idempotent waste replay. Acceptance overlap and migration runner evidence remain. |
| #85 Coverage initialization and cutover rehearsal | R4, R5, R7, R8 | Targeted coverage rollback, retry, shared timestamp, branch scope and eligible branch deletion passed. The migrations gate passed the guarded restore rehearsal. Existing deletion guard counts the creation audit entry as operational history. Preserve that guard and demonstrate that coverage metadata leaves previously deletable branches eligible. |
| #86 Inventory and availability reports | R1, R2, R4–R7 | PostgreSQL fixture reconciled 1.250 g waste, one depleted start, 79,200 covered stockout seconds and 82,800 enabled seconds. Verified coverage states, interval pagination and a missing detail ID. Broader interruption and concurrency checks remain. |
| #87 Overview dashboard | R1, R2, R6 | Implemented SSR and browser refresh. Frontend static and test gates passed. Real Chromium verification remains. |
| #88 Sales dashboard | R1, R3, R6 | Implemented item/category tables, paging and URL state. Frontend static passed. Real Chromium late-completion and rename journey is pending. |
| #89 Inventory and availability dashboard | R1, R4–R6 | Implemented ledger, coverage, and interval details with shared controls. Frontend static and test gates ran. Targeted Chromium jobs are running. |
| #90 Plans and representative workload | R7, R9 | Pending |
| #91 Integrated acceptance | R1–R9 | Pending. Candidate CI depends on publication authorization. |

| Roadmap exit | Evidence |
| --- | --- |
| Documented dashboard metric definitions and verified fixture results | Open. The backend overview fixture exercises the published contract. The integrated walkthrough is pending. |
| Explain plans and appropriate indexes for the test dataset | Open. The 100,000-order benchmark and index review are pending. |

## Overview checkpoint

`./scripts/validate.ps1 -Gate backend-static,backend-unit,backend-integration -NoInstall`
was run with Python 3.12.13, the hash-verified development lock, and a unique
Compose project. The first run stopped on a mypy error in the comparison reason
type. The rerun passed backend static checks and all 546 unit tests. The initial
integration run failed the overview cache assertion. The authentication middleware
sets the authenticated response header to no-store. After correcting that expectation,
python -m pytest -q tests/integration/test_management_overview.py --tb=short
passed all three cases against separately provisioned PostgreSQL and Redis.

The forced report fixture uses 2026-12-05 09:15 Bangkok time. It expects
THB 125.55 gross, THB 100.05 completed sales, two completed orders,
THB 50.03 average, and one cancellation among four non-draft orders (25.00%).
Prior completed sales are THB 30.00. Rows at either exclusive upper bound are
excluded. The timeout test checks retry signaling via HTTP 503 and a subsequent
successful request.


The initial backend integration gate collected 383 cases. It finished with
380 passed, one monitoring-only skip, and two failures. The targeted rerun
corrected the overview header assertion. The monitoring failure found that the
collector's explicit HTTP route filters needed to include the new report template.

## Order line attribution checkpoint

After disposable `alembic upgrade head` reached `m10_order_snapshots`,
`python -m pytest -q tests/integration/test_order_sales_attribution.py --tb=short`
passed. The first snapshot recorded Lunch and Rice at THB 5.00. Replay
preserved that response after catalog edits. Draft replacement captured Dinner
and Fried rice at THB 12.00. The stable identities survived a null operational
item reference. The seeded migration and downgrade guard still require the
`migrations` gate.

## Interval and migration checkpoint

`./scripts/validate.ps1 -Gate migrations -NoInstall` passed at the unique
`m10_report_coverage` head. Clean and seeded legacy upgrades and Alembic drift
checks passed. A disposable pg_dump/pg_restore rehearsal preserved legacy
business facts. The scoped CLI seeded an availability baseline and preserved
its timestamp on rerun. The seeded attribution guard and restored coverage
guard rejected downgrade and preserved their facts and revision.

`./scripts/validate.ps1 -Gate backend-static -NoInstall` passed after correcting
repository typing. Targeted disposable regression commands from `backend/` were
`python -m pytest -q tests/integration/test_management_availability.py --tb=short`,
`python -m pytest -q tests/integration/test_management_stockouts.py --tb=short`,
`python -m pytest -q tests/integration/test_management_coverage.py --tb=short`,
and `python -m pytest -q tests/integration/test_management_inventory_reports.py tests/integration/test_http_observability.py::test_collector_route_admission_covers_every_current_api_template --tb=short`.
All passed. Relevant initial failures were an incomplete ingredient update fixture
and an untyped SQL null in the stockout detail query, both corrected.