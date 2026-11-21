# Milestone 10 analytics task plan

**Status** — Published, revision 1, 2026-11-21 (Asia/Bangkok).

**Source** — [Milestone 10 design, Approved v1](milestone-10-design.md).
The user approved the reviewed design on 2026-11-21 with “I approve it.”
Approved source SHA-256 is
`4770DBDEA7D6AC6DFC199E208A60EE21907E3BE002E075AC0C73FDA355DA96FD`.

**Repository** — `ShinningF1eld/RestaurantOS`, from `origin`. Inspected
HEAD `f9a65d6`. The M10 design was the only local change before task drafting.

**Publication** — The user authorized publishing revision 1 to GitHub with the
`milestone10` issue label on 2026-11-21. All 12 issues were created and read
back to verify their titles, bodies, dependency links, and label. Assignees
and GitHub milestone assignment are unset.

## Ordered issues

| ID | Issue outcome | Design requirements | Depends on | Publication |
| --- | --- | --- | --- | --- |
| [T1](#t1-serve-scoped-overview-metrics-and-comparisons) | Serve scoped overview metrics and comparisons | R1, R2, R6, R7 | None | [#80](https://github.com/ShinningF1eld/RestaurantOS/issues/80) |
| [T2](#t2-preserve-item-and-menu-attribution-on-order-lines) | Preserve item and menu attribution on order lines | R3, R7, R8 | None | [#81](https://github.com/ShinningF1eld/RestaurantOS/issues/81) |
| [T3](#t3-serve-item-and-category-sales-breakdowns) | Serve item and category sales breakdowns | R1–R3, R6, R7 | T1, T2 | [#82](https://github.com/ShinningF1eld/RestaurantOS/issues/82) |
| [T4](#t4-record-staff-availability-intervals) | Record staff availability intervals | R5, R7, R8 | None | [#83](https://github.com/ShinningF1eld/RestaurantOS/issues/83) |
| [T5](#t5-record-ingredient-stockout-intervals) | Record ingredient stockout intervals | R4, R7, R8 | None | [#84](https://github.com/ShinningF1eld/RestaurantOS/issues/84) |
| [T6](#t6-initialize-history-coverage-and-rehearse-cutover) | Initialize history coverage and rehearse cutover | R4, R5, R7, R8 | T2, T4, T5 | [#85](https://github.com/ShinningF1eld/RestaurantOS/issues/85) |
| [T7](#t7-serve-inventory-and-availability-reports) | Serve inventory and availability reports | R1, R2, R4–R7 | T1, T6 | [#86](https://github.com/ShinningF1eld/RestaurantOS/issues/86) |
| [T8](#t8-show-overview-and-period-comparisons-on-the-dashboard) | Show overview and period comparisons on the dashboard | R1, R2, R6 | T1 | [#87](https://github.com/ShinningF1eld/RestaurantOS/issues/87) |
| [T9](#t9-show-item-and-category-sales-on-the-dashboard) | Show item and category sales on the dashboard | R1, R3, R6 | T3, T8 | [#88](https://github.com/ShinningF1eld/RestaurantOS/issues/88) |
| [T10](#t10-show-inventory-and-availability-on-the-dashboard) | Show inventory and availability on the dashboard | R1, R4–R6 | T7, T8 | [#89](https://github.com/ShinningF1eld/RestaurantOS/issues/89) |
| [T11](#t11-measure-report-plans-and-justify-indexes) | Measure report plans and justify indexes | R7, R9 | T3, T7 | [#90](https://github.com/ShinningF1eld/RestaurantOS/issues/90) |
| [T12](#t12-verify-milestone-10-exit-criteria) | Verify Milestone 10 exit criteria | R1–R9 | T9, T10, T11 | [#91](https://github.com/ShinningF1eld/RestaurantOS/issues/91) |

## Coverage and sequencing

All requirement IDs refer to [the approved M10 design](milestone-10-design.md#requirements).
Each issue owns its focused verification. T12 assembles milestone evidence and
runs the complete gate set.

| Requirement | Primary evidence tasks |
| --- | --- |
| R1 Metric definitions and UI fidelity | T1, T3, T7–T10 |
| R2 Bangkok periods and comparisons | T1, T3, T7, T8 |
| R3 Historical sales attribution | T2, T3, T9 |
| R4 Usage, waste and stockouts | T5–T7, T10 |
| R5 Staff availability | T4, T6, T7, T10 |
| R6 Reports, scope and dashboard interactions | T1, T3, T7–T10 |
| R7 Atomicity, consistency and replay | T1–T7, T11, T12 |
| R8 Safe migration, cutover and recovery | T2, T4–T6, T11 if indexes change |
| R9 Dataset plans and final gates | T11, T12 |

T1, T2, T4 and T5 are logically independent. Coordinate the migration chain
when landing T2, T4 and T5 so it retains one head. T4 and T5 each own their
feature's interval persistence and transactional capture. T6 uses both feature
interfaces to seed current state and own coverage provenance across the two
histories. Those slices are delivered together before activating production
history coverage. T8 can proceed after T1 while the detailed reports are being
built. T11 can run against the APIs while T9 and T10 finish the browser views.

The draft sequence follows the roadmap's M9 → M10 → M11 dependency. The latest
M9 evidence at inspection leaves candidate PR CI and R3 trace coverage open.
Use current evidence when considering milestone transitions.
[M9 acceptance evidence](../milestone9-observability/verification-milestone9-issue67.md)

The approved design supplies the API names, paging defaults and 90-day bound.
T11 owns measurement-dependent index choices and latency objectives. No issue
assumes that a new index, aggregate table or numerical target is necessary.
Refunds, actual item orderability history, category administration, currency
expansion, cross-branch reports, and M11 tool implementation remain outside the
issue set. Validation uses disposable data and preserves the existing ten gates
and their required aggregate check.

## Complete issue drafts

### T1. Serve scoped overview metrics and comparisons

**GitHub title** — `[M10 Analytics] T1: Serve scoped overview metrics and comparisons`

#### Purpose and references

Establish the shared period, money, metric and authorization contract through a
working overview endpoint. Source is
`docs/milestone10/milestone-10-design.md`, Approved v1, R1, R2, R6 and R7.

#### Scope

Add typed report values, period and comparison rules, scoped PostgreSQL queries
and `GET /api/restaurants/{restaurant_id}/analytics/overview`. Reuse the
analytics feature module, existing auth/session behavior and tenancy access
interface. Keep the existing dashboard endpoint compatible. Detailed reports
and dashboard UI have separate issues.

#### Dependencies

None.

#### Acceptance criteria

- [ ] A hand-calculated PostgreSQL fixture proves gross order value, completed
  sales, completed count, AOV and cancellation rate against mixed states and
  payment flags. It covers draft cancellation, decimal precision, empty
  denominators and explicit refund unavailability. (R1)
- [ ] All four period choices normalize to Bangkok local and UTC boundaries.
  Today matches yesterday's elapsed local time, and complete ranges match
  preceding equal-length ranges. Boundary orders appear in just one bucket.
  Empty elapsed buckets, partial buckets, zero-baseline changes and invalid
  date inputs match the design. (R1, R2)
- [ ] The response carries report time, currency, zone, periods and comparison
  values. Owners and assigned Managers can read it. Employees in scope receive
  403 and foreign/unassigned branches receive 404. Existing dashboard
  callers retain their response shape and window behavior. (R6)
- [ ] Access and metrics use a bounded read-only repeatable-read snapshot.
  A controlled concurrent commit between report queries cannot split the
  snapshot. A query timeout returns a retryable unavailable response and leaves
  subsequent requests usable. (R7)

#### Verification

Run `backend-unit`, `backend-integration` and `backend-static`. Verify the
API contract through authenticated HTTP on disposable PostgreSQL and exercise
snapshot overlap with synchronization at query boundaries.

<!-- github-plan: docs/milestone10/milestone-10-design.md | T1 -->

### T2. Preserve item and menu attribution on order lines

**GitHub title** — `[M10 Analytics] T2: Preserve item and menu attribution on order lines`

#### Purpose and references

Make item and menu grouping durable across renames and catalog removal. Source
is `docs/milestone10/milestone-10-design.md`, Approved v1, R3, R7 and R8.

#### Scope

Capture menu ID/name and sufficient stable item identity at normal order line
creation and replacement. Add nullable fields and migration verification.
Existing API and idempotent response snapshots retain their published shape.

#### Dependencies

None. Coordinate migration order with T4 and T5.

#### Acceptance criteria

- [ ] Creating an order or replacing draft lines captures the scoped menu and
  item identity with the existing price/name/line-total snapshots. A rename,
  completion or accepted same-key retry cannot rewrite those facts. Foreign
  menu items remain inaccessible. (R3, R7)
- [ ] An item or menu relationship becoming unavailable leaves new snapshot
  identity usable. Legacy lines retain null category fields and existing names,
  totals and inventory-processing flags. (R3, R8)
- [ ] Clean and seeded upgrades preserve order, stock, audit and replay facts.
  Any downgrade that would discard populated snapshots is rejected without
  altering rows or revision. The migration chain has one head and
  `alembic check` passes. (R8)

#### Verification

Run `backend-unit`, `backend-integration`, `backend-static` and
`migrations`. Exercise live order creation/edits, same-key replay and
rollback on disposable PostgreSQL.

<!-- github-plan: docs/milestone10/milestone-10-design.md | T2 -->

### T3. Serve item and category sales breakdowns

**GitHub title** — `[M10 Analytics] T3: Serve item and category sales breakdowns`

#### Purpose and references

Explain completed sales by item and menu with the same period and revenue
rules as overview. Source is `docs/milestone10/milestone-10-design.md`,
Approved v1, R1–R3, R6 and R7.

#### Scope

Add `GET /api/restaurants/{restaurant_id}/analytics/sales-breakdown` with its
typed, paged tables and shared report contract. Use retained order and line
facts. Keep operator projection behavior and reconciliation interfaces intact.

#### Dependencies

[T1 (#80)](https://github.com/ShinningF1eld/RestaurantOS/issues/80) for shared report access and period behavior. [T2 (#81)](https://github.com/ShinningF1eld/RestaurantOS/issues/81) for durable attribution.

#### Acceptance criteria

- [ ] Completed line sales and quantities use immutable line values. Item and
  category totals reconcile to overview for a consistent fixture before
  pagination. Reconciliation identifies anomalous line totals without
  distributing the discrepancy among items. (R1, R2)
- [ ] Stable IDs merge renamed items or menus into one group. Deterministic
  snapshot labels, legacy item fallback, Unknown category and its share, and
  comparison-only groups match the design. Totals and row counts cover the
  full scoped result and equal ranks page consistently. (R3, R6)
- [ ] A late completion appears in its creation period on the next report. A
  permitted deletion removes the contribution immediately. Duplicate commands
  and delayed or out-of-order events cannot double count management sales or
  resurrect a deleted contribution in the UTC operator projection. (R3, R7)
- [ ] A second organization and an unassigned branch contaminate neither
  rankings nor totals. Reads remain available with the event consumer paused
  and Redis unavailable. (R6, R7)

#### Verification

Run `backend-unit`, `backend-integration` and `backend-static`. Verify
snapshot attribution, order/line totals, page bounds, authorization, and
completion/deletion replay against real PostgreSQL and the existing worker
regressions.

<!-- github-plan: docs/milestone10/milestone-10-design.md | T3 -->

### T4. Record staff availability intervals

**GitHub title** — `[M10 Analytics] T4: Record staff availability intervals`

#### Purpose and references

Capture how long staff left items enabled or disabled. Source is
`docs/milestone10/milestone-10-design.md`, Approved v1, R5, R7 and R8.

#### Scope

Add catalog-owned scoped interval facts and a transaction-bound interface that
T6 can use to capture a baseline. Wire normal catalog writes and add the
additive migration. Report reads and coverage orchestration follow separately.

#### Dependencies

None. Coordinate migration order with T2 and T5.

#### Acceptance criteria

- [ ] Item creation starts its configured state. Disable, re-enable and
  deactivation close/open intervals correctly. Hard deletion closes history
  while preserving it for the branch. A seed baseline records observed state
  from its supplied time. (R5)
- [ ] Name, price, recipe and stock changes that leave the staff setting
  untouched cannot open intervals. Repeated state changes or retries create
  no extra interval. A simulated audit or history write failure rolls back
  the business change and associated facts. (R5, R7)
- [ ] Concurrent catalog writes overlap at the existing restaurant lock and
  leave ordered, non-overlapping facts and at most one open interval per
  scoped item. Additive schema upgrades and retained-history downgrade guards
  preserve legacy behavior. (R7, R8)

#### Verification

Run `backend-unit`, `backend-integration`, `backend-static` and
`migrations`. Use real catalog lifecycle commands and lock synchronization.

<!-- github-plan: docs/milestone10/milestone-10-design.md | T4 -->

### T5. Record ingredient stockout intervals

**GitHub title** — `[M10 Analytics] T5: Record ingredient stockout intervals`

#### Purpose and references

Capture committed active-zero stock episodes and distinguish genuine new
stockouts from initial and restored zero states. Source is
`docs/milestone10/milestone-10-design.md`, Approved v1, R4, R7 and R8.

#### Scope

Add inventory-owned interval facts and a transaction-bound baseline interface
for T6. Use existing ingredient transitions across inventory commands and
order acceptance. Maintain stock movement, lock, audit and low-stock semantics.

#### Dependencies

None. Coordinate migration order with T2 and T4.

#### Acceptance criteria

- [ ] Positive-to-zero on an active ingredient opens a countable stockout.
  Opening, restoring or baselining an ingredient at zero opens a separately
  identified interval. Recovery above zero or archive closes the interval.
  Positive balances below the reorder threshold never open a stockout. (R4)
- [ ] Verify consumption, waste, count, receipt, archive and restore. Repeated
  zero states, threshold changes, replays and cancellations cannot add a
  duplicate stockout. An injected audit or interval failure rolls back the
  stock change, ledger and any affected order together. (R4, R7)
- [ ] Acceptance and a concurrent inventory write overlap at controlled locks.
  The final intervals agree with authoritative stock and existing ledger and
  low-stock assertions. Clean and seeded upgrades and guarded downgrade
  preserve retained facts and one Alembic head. (R7, R8)

#### Verification

Run `backend-unit`, `backend-integration`, `backend-static` and
`migrations`. Include both manual and order-driven inventory changes on
disposable PostgreSQL.

<!-- github-plan: docs/milestone10/milestone-10-design.md | T5 -->

### T6. Initialize history coverage and rehearse cutover

**GitHub title** — `[M10 Analytics] T6: Initialize history coverage and rehearse cutover`

#### Purpose and references

Give both interval histories a truthful, durable reporting start and an
operator recovery procedure. Source is
`docs/milestone10/milestone-10-design.md`, Approved v1, R4, R5, R7 and R8.

#### Scope

Create branch coverage provenance, a trusted scoped initialization command
and automatic coverage for new branches. Add the migration/runbook and extend
the guarded migration runner with backup/restore evidence. Production cutover
is a separately operated maintenance activity.

#### Dependencies

[T2 (#81)](https://github.com/ShinningF1eld/RestaurantOS/issues/81) for snapshot migration coverage in the rehearsal. [T4 (#83)](https://github.com/ShinningF1eld/RestaurantOS/issues/83) and [T5 (#84)](https://github.com/ShinningF1eld/RestaurantOS/issues/84) for feature
interval persistence and initialization interfaces.

#### Acceptance criteria

- [ ] Under the branch lock, the command checks organization/restaurant scope,
  maintenance attestation and reason, records one shared coverage timestamp,
  and seeds current item state and active zero stock. A branch with no
  qualifying rows still has coverage. Baseline zero stock adds no new-stockout
  count. (R4, R5, R7)
- [ ] Failure leaves no partial baseline or marker. A retry after failure
  succeeds. A retry after commit preserves the original provenance and
  existing intervals, including already closed intervals. New branch
  creation seeds coverage atomically and an otherwise empty branch remains
  deletable under existing rules. (R7, R8)
- [ ] A disposable seeded backup restores and migrates with one head, passes
  `alembic check`, retains business/event/ledger facts and rejects a
  downgrade that would destroy M10 history. Document writer quiescence,
  interrupted rollout, verified coverage gaps, forward repair and restoration
  checks. (R8)

#### Verification

Run `backend-unit`, `backend-integration`, `backend-static` and
`migrations`. Exercise the actual scoped operator entry point and recovery
procedure using a disposable restored database.

<!-- github-plan: docs/milestone10/milestone-10-design.md | T6 -->

### T7. Serve inventory and availability reports

**GitHub title** — `[M10 Analytics] T7: Serve inventory and availability reports`

#### Purpose and references

Make ledger usage, waste, stockouts and staff-controlled availability
queryable through the same bounded report contract. Source is
`docs/milestone10/milestone-10-design.md`, Approved v1, R1, R2 and R4–R7.

#### Scope

Add `GET /api/restaurants/{restaurant_id}/analytics/inventory-availability`
with the approved four table/detail selectors, scoping, comparison and paging.
Use committed inventory, catalog and coverage facts.

#### Dependencies

[T1 (#80)](https://github.com/ShinningF1eld/RestaurantOS/issues/80) for report access, period and snapshot behavior. [T6 (#85)](https://github.com/ShinningF1eld/RestaurantOS/issues/85) for both histories and
coverage provenance.

#### Acceptance criteria

- [ ] Usage reconciles to consumption and waste reconciles to explicit waste
  by ingredient, period and base unit. Physical counts remain distinct and
  cancellations do not subtract already consumed stock. (R1, R2, R4)
- [ ] Stockout starts use only countable origins. Detail shows other origins
  and resolution. Time clips intervals to the covered window, including open
  or crossing intervals. Staff availability returns enabled/disabled duration
  within the observed lifetime. (R4, R5)
- [ ] Uninitialized, fully uncovered, partially covered and covered empty
  ranges remain distinguishable. Partial comparisons that cannot be
  supported have no numeric change. Sales/movement history stays usable when
  interval coverage is unavailable. (R1, R4, R5)
- [ ] Detail IDs, lists, full totals and row counts all enforce live scope.
  Positions and totals are consistent within a single read snapshot, and
  Redis or worker interruption cannot make committed interval facts disappear.
  (R6, R7)

#### Verification

Run `backend-unit`, `backend-integration` and `backend-static`. Compare
reports and detail pages with independently calculated ledger and interval
fixtures, including mixed-tenant and concurrent read/write cases.

<!-- github-plan: docs/milestone10/milestone-10-design.md | T7 -->

### T8. Show overview and period comparisons on the dashboard

**GitHub title** — `[M10 Analytics] T8: Show overview and period comparisons on the dashboard`

#### Purpose and references

Give managers a usable first view of the new reports on the existing dashboard
URL. Source is `docs/milestone10/milestone-10-design.md`, Approved v1,
R1, R2 and R6.

#### Scope

Replace the UI's legacy metric source with the Overview report. Add shared URL
and period controls, layout for report sections and request-state handling.
Use installed Next.js guidance and the existing API transports. T9 and T10
activate the remaining sections with their own data.

#### Dependencies

[T1 (#80)](https://github.com/ShinningF1eld/RestaurantOS/issues/80).

#### Acceptance criteria

- [ ] Today, 7-day and 28-day presets and valid custom dates work through the
  existing dashboard route. Reload and navigation preserve the period. The
  UI shows authoritative metric labels, THB, Bangkok time, report time, both
  period windows, hourly/daily buckets and backend change values. (R1, R2)
- [ ] Empty results, no average, zero baseline, refund unavailable and
  report timeout have distinct visible states. Retry recovers a report
  without inventing zero values. (R1, R6)
- [ ] Owner and assigned Manager journeys use the existing SSR cookie flow.
  Employee and unassigned access follow current capability and scope behavior.
  Expired sessions use existing renewal and revoked access clears protected
  report values. (R6)

#### Verification

Run `frontend-tests`, `frontend-static`, `frontend-build` and `browser`.
Verify real API/SSR journeys with disposable services and auth traces disabled.

<!-- github-plan: docs/milestone10/milestone-10-design.md | T8 -->

### T9. Show item and category sales on the dashboard

**GitHub title** — `[M10 Analytics] T9: Show item and category sales on the dashboard`

#### Purpose and references

Make sales comparisons explainable by item and menu from verified data.
Source is `docs/milestone10/milestone-10-design.md`, Approved v1, R1, R3 and R6.

#### Scope

Add the Sales Breakdown dashboard section and use the typed breakdown report.
Reuse the shared period controls and API transports from T8.

#### Dependencies

[T3 (#82)](https://github.com/ShinningF1eld/RestaurantOS/issues/82) and [T8 (#87)](https://github.com/ShinningF1eld/RestaurantOS/issues/87).

#### Acceptance criteria

- [ ] Owners and assigned Managers can view both tables, select the period,
  page results and reload the selected section. The section requests sales
  data and preserves full-result totals while paging. (R1, R6)
- [ ] Sold quantity and THB sales, comparable changes, stable labels and
  Unknown category coverage match the backend, including comparison-only
  groups and an empty period. (R1, R3)
- [ ] An authenticated browser fixture shows that an order completed after
  its creation day belongs to its creation period and a catalog rename
  leaves the totals grouped by the same identity. (R3, R6)

#### Verification

Run `frontend-tests`, `frontend-static`, `frontend-build` and `browser`.
Use the real sales endpoint in the selected journey.

<!-- github-plan: docs/milestone10/milestone-10-design.md | T9 -->

### T10. Show inventory and availability on the dashboard

**GitHub title** — `[M10 Analytics] T10: Show inventory and availability on the dashboard`

#### Purpose and references

Show managers ledger activity and truthful downtime history in the existing
dashboard. Source is `docs/milestone10/milestone-10-design.md`, Approved v1,
R1 and R4–R6.

#### Scope

Add the Inventory & Availability section, the ingredient and item tables and
their scoped interval details. Reuse the shared filters and request states.

#### Dependencies

[T7 (#86)](https://github.com/ShinningF1eld/RestaurantOS/issues/86) and [T8 (#87)](https://github.com/ShinningF1eld/RestaurantOS/issues/87).

#### Acceptance criteria

- [ ] Users can compare periods, page results and drill into a selected
  ingredient or item. Usage and waste show the correct base units. Stockout
  frequency and time remain distinct from staff-enabled and staff-disabled
  durations. (R1, R4–R6)
- [ ] A period before coverage, a period crossing cutover, no initialization
  and a fully observed zero-result period produce the agreed distinct states.
  Known baseline stockouts are visible with their origin. (R4, R5)
- [ ] Real browser verification exercises the three dashboard sections, URL
  transitions and access revocation while a detail view is active. Changing
  range or scope cannot show stale detail as the new report. (R6)

#### Verification

Run `frontend-tests`, `frontend-static`, `frontend-build` and `browser`.
Use disposable stock, catalog and cutover data and retain the existing trace
privacy settings.

<!-- github-plan: docs/milestone10/milestone-10-design.md | T10 -->

### T11. Measure report plans and justify indexes

**GitHub title** — `[M10 Analytics] T11: Measure report plans and justify indexes`

#### Purpose and references

Demonstrate how direct SQL behaves on the approved synthetic workload before
choosing indexes or performance objectives. Source is
`docs/milestone10/milestone-10-design.md`, Approved v1, R7 and R9.

#### Scope

Create a reproducible disposable PostgreSQL 16 measurement exercise for all
three report APIs. Start from existing indexes. Compare candidate indexes only
where plans or observed costs warrant them. If measurements warrant
precomputed aggregates, bring that design tradeoff back for review.

#### Dependencies

[T3 (#82)](https://github.com/ShinningF1eld/RestaurantOS/issues/82) and [T7 (#86)](https://github.com/ShinningF1eld/RestaurantOS/issues/86). T1 is a transitive dependency.

#### Acceptance criteria

- [ ] The fixture seeds 100,000 target-branch orders across a year with
  realistic status skew, multiple line items, legacy unknowns, movements and
  open/closed intervals. It includes substantial sibling-branch and
  foreign-tenant data and can be recreated from a documented seed. (R9)
- [ ] Retain `EXPLAIN (ANALYZE, BUFFERS)`, actual row counts and buffers,
  timestamps/revisions, dataset and environment configuration, and API
  latency distributions for Today and the 90-day range. Cover each section,
  detail, pagination counts and comparisons. Validate report totals and scope
  while measuring. (R7, R9)
- [ ] Record why each existing or proposed index fits the observed workload.
  If an index is added, provide comparable before/after evidence, evaluate
  write and migration implications and keep the Alembic chain at one head.
  Surface any proposed numerical target with the measurements and limitations
  that support it. (R9)

#### Verification

Run the opt-in disposable benchmark and retain its reproduction command and
results. For changes to queries or schema, run the affected backend gates and
the `migrations` gate as applicable. Record deliberate omissions and any
remaining performance concerns for T12.

<!-- github-plan: docs/milestone10/milestone-10-design.md | T11 -->

### T12. Verify Milestone 10 exit criteria

**GitHub title** — `[M10 Analytics] T12: Verify Milestone 10 exit criteria`

#### Purpose and references

Demonstrate the roadmap exits and preserve the evidence M11 needs. Source is
`docs/milestone10/milestone-10-design.md`, Approved v1, R1–R9, and the
Milestone 10 section of `RestaurantOS_Master_Roadmap.md`.

#### Scope

Review the integrated reports, contracts, migration and performance evidence.
Run and record the full shared gates and candidate PR checks. Update the API
docs, setup and current-state guidance where relevant, roadmap evidence and
cutover runbook. Carry unresolved prerequisites or criteria explicitly.

#### Dependencies

[T9 (#88)](https://github.com/ShinningF1eld/RestaurantOS/issues/88), [T10 (#89)](https://github.com/ShinningF1eld/RestaurantOS/issues/89) and [T11 (#90)](https://github.com/ShinningF1eld/RestaurantOS/issues/90), which incorporate the earlier backend, cutover and dashboard
work.

#### Acceptance criteria

- [ ] Publish repository documentation for the implemented dictionary, report
  interfaces, coverage limits and cutover steps. Map every requirement and
  both roadmap exits to exact fixture results, report plans or checks with
  the tested revision, commands and outcomes. (R1–R9)
- [ ] Reconcile the integrated walkthrough through all three dashboard
  sections with seeded source facts. Verify permissions, late/deleted orders,
  replay, snapshot consistency, and report operation through worker/Redis
  interruption. Preserve the legacy route and UTC operator monitoring
  contracts. (R1–R7)
- [ ] Record clean and seeded upgrade, drift, downtime/recovery rehearsal
  and downgrade safeguards. Confirm the measured query plans and index
  rationale match the integrated candidate. (R8, R9)
- [ ] Run every locked shared gate and verify candidate PR CI and its
  `Milestone 6 acceptance` aggregate. Record any failure, skipped check or
  unmet exit criterion with its remaining work before claiming completion.
  (R9)

#### Verification

Run `./scripts/validate.ps1` from the root on Windows or
`backend/.venv/bin/python scripts/validate.py` on Linux/macOS. Reproduce the
T11 measurement and T6 restore/cutover verification as needed against the
integrated candidate. Record exact evidence and approvals with dates.

<!-- github-plan: docs/milestone10/milestone-10-design.md | T12 -->

## Publication record

| Tasks | Attempt | GitHub issue mapping | Remaining action |
| --- | --- | --- | --- |
| T1–T12 | Created and verified on 2026-11-21 | [#80](https://github.com/ShinningF1eld/RestaurantOS/issues/80) through [#91](https://github.com/ShinningF1eld/RestaurantOS/issues/91), mapped individually above | None |
