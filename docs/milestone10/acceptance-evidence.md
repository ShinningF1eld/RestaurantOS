# Milestone 10 acceptance evidence

The worktree started at `443963f` on `d2e4f02`. All twelve
[GitHub issues](milestone-10-task.md) remained open at the 2026-12-06
recheck. All twelve live acceptance-criteria blocks matched the tracked task
plan, and the issues had no comments.
Verification used Python 3.12.13, Node 24.14.1, locked dependencies and
owned disposable PostgreSQL and Redis resources. Application cutover and
candidate publication are separate operations.

| Issue | Requirements | Evidence |
| --- | --- | --- |
| #80 Overview | R1, R2, R6, R7 | Frozen period cases, fixture reconciliation, live role and assignment changes, concurrent commit between reads and SQL-timeout recovery passed on PostgreSQL. |
| #81 Attribution | R3, R7, R8 | Draft creation, replacement, rename, replay, rejection and nullable operational reference passed. Seeded upgrade left legacy attribution unknown and rejected a populated snapshot downgrade. |
| #82 Sales breakdown | R1–R3, R6, R7 | Creation-period completion, permitted deletion, totals, Unknown category, empty offset page and scoped ranking fixture passed. Direct reads operate on committed rows. |
| #83 Staff availability | R5, R7, R8 | Create, disable, re-enable, repeated edit, unrelated edit, audit rollback and hard-delete interval retention passed. Deterministic overlap exercises use the existing restaurant lock. |
| #84 Ingredient stockouts | R4, R7, R8 | Initial zero, archived, restored, replenished and depleted episodes, low-but-positive stock and idempotent waste passed. Deterministic overlap verifies receipt while acceptance holds the branch lock, with waste and stale count rejection cases. |
| #85 Cutover | R4, R5, R7, R8 | Clean and seeded migrations, metadata drift, backup/restore, trusted CLI rerun and retained-history guards. Scoped baseline rollback and retry passed in PostgreSQL. Branch creation already adds an audit entry that makes the branch ineligible under the existing deletion guard. Coverage cascades on an otherwise eligible branch. |
| #86 Inventory reports | R1, R2, R4–R7 | Scoped ledger by unit, interval clipping, detail pagination, uncovered detail, and uninitialized ledger availability passed. Runtime totals reconcile under Redis interruption. |
| #87 Overview dashboard | R1, R2, R6 | Chromium verified authenticated Overview, preset persistence and refresh. The focused renewal and timeout-retry journey also passed, retaining the period across SSR renewal. |
| #88 Sales dashboard | R1, R3, R6 | Chromium verified late completion on the creation day, retained menu label after rename, section reload and tab URLs. |
| #89 Inventory dashboard | R1, R4–R6 | Chromium verified assigned Manager access, partial and pre-coverage states, both drill-downs, ledger quantity in grams, and clearing an open detail after assignment loss. |
| #90 Plans and indexes | R7, R9 | The 100,000-target-order benchmark compared the existing and experimental line lookup indexes with sibling and foreign branches, reconciliation, interruption, and retained plans. [Measured results](performance-milestone10.md) |
| #91 Integrated acceptance | R1–R9 | Both roadmap exits have local evidence. All ten locked gates and the separate stored-telemetry workload passed. Hosted PR CI remains pending publication authorization. |

| Roadmap exit | Evidence |
| --- | --- |
| Documented dashboard definitions and verified fixtures | The authoritative metric dictionary, PostgreSQL fixtures and integrated Chromium journeys cover sales, periods, inventory and availability. [Report contract](../api/management-analytics.md) |
| Explain plans and appropriate indexes for the dataset | Today and 90-day plans cover all seven report views, including detail, paging and comparison. Existing indexes and integrity indexes are retained. The benchmark documents plan costs, the experimental line index and the decision to defer it. [Query-plan report](performance-milestone10.md) |

## Fixture reconciliation

- Overview as of 2026-12-05 09:15 Bangkok returned THB 125.55 gross,
  THB 100.05 completed, two completed orders, THB 50.03 average, and one
  cancellation among four non-draft orders (25.00%). Prior completed sales
  were THB 30.00. Orders at an exclusive upper bound were excluded. A
  second connection committed between report queries without changing the
  in-flight snapshot. A query timeout returned 503 and the next read worked.
- Order creation captured Lunch and Rice at THB 5.00. Same-key replay kept
  the original result after catalog edits. Draft replacement captured Dinner
  and Fried rice at THB 12.00. A rejected status-and-line edit and a nulled
  operational reference left stable attribution intact.
- Sales returned THB 25.00 after a late completion and zero after deletion.
  Prior Unknown sales of THB 10.00 remained, and a same-tenant sibling order
  was excluded from totals. The benchmark independently reconciled retained
  order and line totals against both periods.
- The inventory fixture measured 1.250 g waste, one depleted start, 79,200
  covered stockout seconds and 82,800 enabled seconds for a partially observed
  day. Before coverage, interval values were unavailable. Removing the marker
  in the fixture preserved the movement result and exposed the distinct
  uninitialized state. A fully covered comparison window had interval values.
- The operator collector retained UTC creation dates through duplicate
  and out-of-order events, lagging deletion receipt and later reconciliation.
  While deletion delivery was queued, management sales used the committed facts.
- Disposable backup and restore preserved legacy business, ledger,
  outbox and receipt facts. Coverage initialization returned the original
  timestamp on retry. Guarded downgrades preserved attribution and interval
  facts. [Cutover and recovery procedure](../runbooks/analytics-coverage.md)

## Commands and execution status

| Command | Result |
| --- | --- |
| `./scripts/validate.ps1 -Gate backend-static,backend-unit,backend-integration -NoInstall` | Initial overview checkpoint had a corrected mypy annotation and later passed static and 546 unit cases. Earlier integration run had 380 passes, one opt-in monitoring skip, and two failures. Auth middleware emits `no-store` and the M9 collector uses an explicit route allowlist. Both failing cases passed in corrected targeted runs. |
| `python -m pytest -q tests/integration/test_management_overview.py tests/integration/test_order_sales_attribution.py tests/integration/test_management_sales.py --tb=short` | Individual runs of these selectors passed against disposable migrated PostgreSQL. |
| `python -m pytest -q tests/integration/test_management_availability.py tests/integration/test_management_stockouts.py tests/integration/test_management_coverage.py tests/integration/test_management_inventory_reports.py --tb=short` | Individual runs of these selectors passed. An initial incomplete archive fixture, untyped SQL null, and empty stockout aggregate were corrected. |
| `python -m pytest -q tests/integration/test_event_producers.py::test_overlapping_catalog_updates_use_locked_state_and_unique_revisions tests/integration/test_order_inventory.py::test_manual_receipt_waste_and_count_serialize_with_acceptance tests/integration/test_analytics_projection.py::test_completion_deletion_permutations_duplicates_and_reconciliation tests/integration/test_business_metrics.py::test_retained_sales_and_export_match_projection_through_replay_and_deletion --tb=short` | Ten focused cases passed on disposable PostgreSQL. The integrated gate also exercises the later management-sales assertions and worker recovery suite. |
| `./scripts/validate.ps1 -Gate migrations -NoInstall` | Passed at unique head `m10_report_coverage`. Restored a seeded backup, initialized the actual trusted CLI, preserved history and passed `alembic check`. The full candidate adds separate downgrade probes for both interval tables. |
| `./scripts/validate.ps1 -Gate frontend-static,frontend-tests -NoInstall` | Static and component, client and server unit suites passed on the dashboard slices. |
| `python scripts/run-browser-tests.py --grep "real authenticated menu\|sales breakdown preserves\|manager navigates inventory analytics"` | Three passed in an isolated production Next.js build against the real API, with traces disabled. The initial run found the uncovered stockout detail and the currency presentation issues, both corrected. |
| `./backend/.venv/Scripts/python.exe scripts/benchmark-management-analytics.py --samples 15 --compare-line-index --output test-results/analytics-management-reconciled.json` | Passed with all reports independently reconciled. Original metadata export failed due to the Windows Git configuration passed into the subprocess. The retained rerun isolates that configuration. |
| `./scripts/validate.ps1` | First run stopped on a public migration identifier flagged after the inline annotation moved during formatting. The annotation was restored. The next run surfaced duplicate coverage on branch update. The branch-update contract and unchanged marker passed after correction. A subsequent run passed 389 integration cases, skipped the opt-in monitoring case, and timed out in the restarted-worker trace test. The targeted rerun passed. See the serial acceptance below. |
| GitHub Actions pull-request runs and combined status | GitHub returned no workflow runs and no statuses for the unpublished candidate checked. Candidate PR CI and `Milestone 6 acceptance` are unverified. |

## Serial acceptance on 2026-12-06

Implementation candidate `c7fb592affd51cb9d9a6bfb58a7205cfe86bbd43`
passed `./scripts/validate.ps1` in one serial invocation after Docker Desktop
startup. The command installed the committed Python and npm locks and took
the normal ten gates. `PYTEST_ADDOPTS` supplied a unique `--basetemp` path
for diagnostic retention. No gate or test selection was changed. The runner
exited 0 and recorded `PASS: full validation`.

| Gate | Result |
| --- | --- |
| baseline | Compose configuration, package integrity and the tracked secret scan passed. |
| backend-static | Ruff lint and format, mypy and the shared harness checks passed. |
| frontend-static | ESLint, Prettier, Next.js type generation and TypeScript passed. |
| backend-unit | 546 passed. |
| backend-integration | 390 passed, with the explicit stored-telemetry workload skipped by its normal marker. The integrated database had no Alembic drift. The separate stored-telemetry run below covered the skip. |
| frontend-tests | 11 client, 19 component and 7 server tests passed. |
| frontend-build | The production Next.js build and route generation passed. |
| migrations | Clean and seeded upgrades reached the single head `m10_report_coverage` with no drift. Backup and restore, CLI rerun and snapshot, staff availability, stockout and coverage downgrade guards passed. |
| browser | 31 Chromium tests and the HTTPS gateway scenarios passed. Both intentional failure probes propagated failure and removed their owned resources. Auth traces stayed disabled. |
| image | Backend and standalone frontend image checks, the locked monitoring parsers, dashboard/PromQL checks and private production API export to Prometheus, Loki and Tempo passed. |

The previous restarted-worker trace test waited 25 seconds for all deliveries
and had an empty restarted-worker log. The isolated rerun and the full serial
rerun passed. The serial worker log retained startup, shutdown, and 18 consumer
attempt records across analytics, alerts and the notification sink. The
prior timeout's root cause remains undetermined. Worker behavior and the
deadline were unchanged. The UTC operator sales, projection replay and
deletion cases passed in the serial run.

`./backend/.venv/Scripts/python.exe scripts/check-api-observability.py` ran
after the ten gates and exited 0. The isolated stored-telemetry workload
verified 260 metric series, 246 capacity groups after a quiet re-export,
zero in-flight requests, correlated Loki/Tempo records, Collector privacy
filters and owned cleanup.

Local logs are in `test-results/m10-serial-c1c3bd3533/validation.log` and
`test-results/m10-serial-c1c3bd3533/stored-telemetry.log`. The serial run
tested the implementation candidate above. The evidence commit changes
this document only. The benchmark and candidate have identical report
implementation, Alembic revisions, benchmark harness and seed SQL.
The shared workflow and `Milestone 6 acceptance` enforcement are unchanged.
GitHub returned zero pull-request workflow runs and zero commit statuses for
the local implementation candidate.


The developer application environment was outside the validation scope. No application migration, cutover, merge, issue closure or publication
was performed.
