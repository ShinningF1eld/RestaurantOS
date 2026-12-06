# Milestone 10 — Analytics data model

**Status** — Approved v1, 2026-11-21 (Asia/Bangkok). The user accepted the
design choices in four discussion rounds and approved the reviewed document
with “I approve it.” The accepted technical baseline is Draft v1 with this
approval record.

**Repository evidence** — Inspected on 2026-11-21 at `f9a65d6` on
`issue67-observability-validation` with a clean working tree before this draft.

## Objective and boundaries

Give Owners and assigned Managers reliable restaurant-level management reports
and give Milestone 11 a typed source for the same numbers. Keep one FastAPI
application, one PostgreSQL database and one Next.js frontend. Start with
indexed SQL over committed records. Introduce aggregates or materialized views
only after measuring representative reports and reviewing the tradeoff.

M10 covers reporting and the transactional history needed to support it.
Refund rate is explicitly unavailable until the application records refunds.
Staff availability and ingredient stockouts have independent definitions.
Actual item orderability over time, new category management, payment and refund
workflows, cross-restaurant rollups, multi-currency reporting, AI tools and
forecasting remain outside this design.

The roadmap describes restaurant timezone, order currency and item category
fields in its target model. The current ORM has none of them. The current
dashboard uses a server-derived reporting date, naive-UTC creation timestamps,
completed orders and THB presentation. The M8 worker projection separately
uses UTC creation dates and feeds M9 operator monitoring. M10 sets a fixed
reporting policy of `Asia/Bangkok` and THB for every restaurant and derives
reporting categories from menus. There is no new branch settings workflow.

M9's 2026-11-21 local evidence records all ten gates, six incident exercises and
six paired repetitions passing. Candidate PR CI and R3 trace coverage were
still open at inspection. Keep those acceptance items visible independently.

[Roadmap](../../RestaurantOS_Master_Roadmap.md#milestone-10--analytics-data-model) ·
[ADR 0001](../adr/0001-modular-monolith.md) · [ADR 0002](../adr/0002-feature-modules.md) ·
[Current state](../current-state.md) ·
[Restaurant model](../../backend/app/modules/restaurants/repo/models.py) ·
[Order model](../../backend/app/modules/orders/repo/models.py) ·
[Catalog model](../../backend/app/modules/catalog/repo/models.py) ·
[Current dashboard queries](../../backend/app/modules/analytics/repo/queries.py) ·
[M9 verification](../milestone9-observability/verification-milestone9-issue67.md)

## Requirements

| ID | Requirement | Observable acceptance criterion |
| --- | --- | --- |
| R1 | Deliver one authoritative metric contract. | A seeded PostgreSQL fixture proves each dictionary formula and the frontend renders the API values, units, labels and unavailable states. |
| R2 | Use Bangkok reporting periods and equivalent comparisons. | Frozen-clock tests prove local midnight, exclusive upper bounds, partial-day equivalence, equal calendar-day comparisons, empty buckets and zero baselines. |
| R3 | Preserve historical sales attribution. | A late completion updates its creation period. A permitted deletion removes the order and its lines. Renames and catalog removals preserve snapshot attribution, and legacy unknowns reconcile to the full totals. |
| R4 | Report usage, waste and ingredient stockouts with truthful coverage. | Ledger fixtures reproduce quantities by unit. State-transition fixtures distinguish zero stock from low stock and prove frequency, duration, opening origins, archive and restore behavior. |
| R5 | Report staff availability with truthful coverage. | A baseline, item creation, disable, re-enable, deactivation and deletion produce the expected intervals. Pre-cutover time is uncovered. Retries, unrelated edits and rollbacks add no interval. |
| R6 | Provide accessible, scoped reports for all three dashboard sections. | Real API and browser checks cover Owner and assigned Manager access, Employee denial, foreign and unassigned branches, access revocation, period selection, pagination, and protected-data clearing on loss of access. Existing callers retain their route and response contract. |
| R7 | Keep reporting and history consistent under failure and concurrent writes. | Real PostgreSQL tests show consistent report snapshots, atomic business/history/audit writes, preserved lock order, and stable results through Redis and worker interruption, duplicate commands, late events and out-of-order replay. |
| R8 | Support safe cutover and recovery. | The disposable gate proves clean and seeded upgrades, one Alembic head, no model drift, preservation, restartable initialization, guarded downgrade, and backup/restore rehearsal. |
| R9 | Demonstrate query behavior on a representative test dataset. | Retain query plans, row counts, buffer activity, latency and index rationale for all sections and representative boundary cases, then pass the ten shared gates and candidate PR checks. |

## Metric dictionary

An order report selects currently retained orders by `orders.created_at` and
reads their current committed state. A prior period is calculated from today's
retained records for that earlier creation window and can change as records
change. Legacy naive timestamps represent UTC. M10 dates and
hours are Bangkok local time, with midnight as the business-day boundary.

| Metric | Source, calculation and units |
| --- | --- |
| Gross order value | Sum authoritative `orders.total` in THB for `SUBMITTED`, `ACCEPTED`, `PREPARING`, `READY` and `COMPLETED`. Open orders contribute. Drafts and cancellations contribute zero. This is the roadmap's gross revenue measure and the dashboard label makes its open-order component explicit. |
| Completed sales | Sum `orders.total` in THB for `COMPLETED`, independent of the local payment flag. This is the roadmap's completed revenue measure. It measures the value of completed orders. |
| Completed orders and average order value | Count completed order IDs once. Divide completed sales by completed count. The average is unavailable at count zero. |
| Cancellation rate | Divide retained `CANCELLED` orders by all retained orders whose current status is outside `DRAFT`. A draft explicitly cancelled contributes to both numerator and denominator. Return both counts. A zero denominator gives an unavailable rate. |
| Refund rate | Unavailable with a reason such as `refunds_not_recorded`. `VOID`, `UNPAID` and `PAID` provide no refund amount or occurrence. No refund count or amount is inferred. |
| Sales by day or hour | Sum completed order totals and count completed orders in the local creation bucket. Fill elapsed empty buckets with zero. Omit future hours for Today and label its partial final bucket. |
| Sales by item or category | Sum snapshotted line quantities and line totals for completed orders. A category is the snapshotted menu identity. Include Unknown category in the breakdown and its share in coverage. On internally consistent order fixtures, item and category totals reconcile to completed sales before pagination. Expose any source order/line discrepancy in reconciliation evidence rather than distributing it across items. |
| Inventory usage | Sum the magnitude of committed `consumption` deltas by ingredient and movement time. Consumption remains after cancellation and is independent of sales. |
| Inventory waste | Sum the magnitude of committed `waste` deltas by ingredient and movement time. Opening stock, receipts and physical count adjustments remain distinct. Never add quantities across different units. |
| Stockout frequency and time | Count interval starts in the period when an already-active ingredient goes from positive balance to zero. Stockouts end on positive balance or archive. Report zero stock at initial creation, restoration or cutover separately by origin. Sum elapsed time intersecting covered active-zero intervals with the report window, including the covered portion of intervals already open at its start. No duration or opening count is inferred before coverage. |
| Staff availability duration | Per item, sum the covered lengths of enabled and disabled intervals within the report window. Both describe the staff-controlled setting. Item creation starts its observed lifetime. Deactivation closes an enabled interval and opens a disabled one if necessary. Hard deletion ends observation. Ingredient stock, recipe validity and order rejection do not change this metric. |

For the agreed sample, eight completed orders worth ฿800, one open order worth
฿100 and one cancelled order produce ฿900 gross order value, ฿800 completed
sales, eight completed orders, ฿100 average order value and a 10% cancellation
rate.

Use PostgreSQL `NUMERIC` and Python `Decimal` for money, quantities and ratios.
Serialize money and quantities as decimal strings with two and three fraction
digits respectively. Compute differences and ratios from unrounded inputs.
Round displayed money and rates to two places using half-up rounding. Counts
and elapsed whole seconds are integers, with seconds rounded down after
summing interval lengths. For counts, amounts and durations, return absolute
change and relative percent change when the prior value is nonzero. A zero
prior value leaves relative change unavailable. For rates return a percentage
point difference. A change requiring an unavailable or only partially covered
input is unavailable, with the coverage reason retained.

[Order policy](../../backend/app/modules/orders/domain/policies.py) ·
[Order and stock contract](../api/orders.md) · [Inventory ledger](../api/inventory.md) ·
[Event payloads](../api/events.md#typed-payloads)

## Periods and historical identity

- **Today** begins at Bangkok midnight and ends at the request's report time.
  Compare with yesterday from midnight to the same local clock time. The
  current and prior charts use equivalent elapsed hourly buckets.
- **Last 7 complete days**, **Last 28 complete days**, and custom ranges use
  completed local dates. Custom ranges choose 1–90 inclusive dates, with the
  latest selectable date being yesterday. Compare with the immediately
  preceding range containing the same number of calendar dates. Use daily
  buckets for these views.
- Convert local boundaries to UTC once per period. Apply `>= start` and
  `< end` to stored timestamps, preserving the existing indexed timestamp
  predicate. Bucket timestamps in the reporting timezone. An event or order
  exactly at a shared boundary belongs to the later bucket.
- Capture the menu ID and menu name when each order line is written or replaced
  in a draft, at the same point as the existing name and price snapshots.
  Completion and catalog edits never rewrite those values. Keep a durable item
  identity on new snapshots if the operational item reference can become null.
  Group by stable item and menu identity. For a group whose label changed,
  display the latest contributing snapshot in the selected window, falling
  back to the comparison window for comparison-only groups. Break timestamp
  ties by order and line ID. For legacy rows use an existing stable item ID
  where available and a separately identified snapshotted-name group otherwise.
  Keep legacy category fields null unless captured by a normal new line write.
- Preserve existing deletion rules. Once a permitted order deletion commits,
  its sales and counts disappear from management reports. Consumed stock still
  follows the existing ledger and order-deletion guard. A late completion
  updates the earlier creation period once it commits.

[Order item persistence](../../backend/app/modules/orders/service.py) ·
[PostgreSQL date and time functions](https://www.postgresql.org/docs/16/functions-datetime.html)

## Dashboard and report contracts

Keep the existing restaurant dashboard URL. Owners and assigned Managers can
switch among **Overview**, **Sales Breakdown**, and **Inventory & Availability**.
The URL carries the active section and period so reload and navigation preserve
the view. Use the existing server API transport for SSR and browser transport
for interactive requests where needed. Display the reporting timezone and
currency, selected and comparison dates, report time, and coverage alongside
affected values. The UI formats backend numbers. Empty, unavailable,
partial-coverage and request-failure states have distinct labels. Access loss
clears protected content and uses the existing session recovery flow.

Proposed paths share `GET /api/restaurants/{restaurant_id}/analytics/`.

| Path suffix | Report contents |
| --- | --- |
| `overview` | Gross order value, completed sales, completed orders, average order value, cancellation rate, unavailable refund rate, and completed-sales timeline. |
| `sales-breakdown` | Completed sales and quantity by item and menu, period comparisons, and unknown-category contribution. Include present and comparison-only groups. |
| `inventory-availability` | Usage, waste and stockout figures by ingredient; staff availability duration by item; and scoped interval detail for a selected ingredient or item. |

The shared `period` input accepts `today`, `last_7_complete_days`,
`last_28_complete_days` or `custom`, defaulting to Today. Custom supplies
`start_date` and `end_date` as inclusive local ISO dates. Reject inverted,
oversized, future or partially specified custom ranges with the existing
validation shape. Return the normalized local
and UTC boundaries, `as_of`, timezone, currency, and metric values with current
value, prior value, applicable change and availability reason. Include the
coverage start and the covered portion of each requested interval where
coverage applies. When initialization has not run, interval results are
unavailable. Uncovered time cannot be filled with zero.

Page the relevant table or detail list independently with `limit` (default 25,
maximum 100) and `offset` (default 0). For a section with several lists, a
`table` selector chooses one per call. Sales supports `items` (default) and
`categories`. Inventory supports `ingredients` (default), `availability`,
`stockout_intervals` with an `ingredient_id`, and `availability_intervals` with
an `item_id`. Return totals and `total_rows` before pagination. Use completed
sales descending for sales tables, ingredient or item name then stable ID for
operational summaries, and opening timestamp descending then stable interval ID
for interval history. Use stable identity to break rank ties and validate
optional detail IDs inside the authorized branch. A new request has a new
snapshot and may reflect intervening writes. The response exposes its report
time for that reason.

Reuse the immutable principal, `analytics.read`, and tenancy scope on every
operation and every count, breakdown and detail query. Missing or foreign and
unassigned resources return 404. A caller in scope without the capability
receives 403. Responses contain no customer names, notes, audit actors or raw
event payloads. Use the existing cookie and SSR renewal contracts and private,
non-shared response caching directives. Keep the existing `dashboard` API
shape and historical window behavior for callers using that endpoint. The
management UI consumes the new reports. M11 can call the typed report service
with its authenticated scope and bounded parameters when M11 is implemented.

[Current dashboard API](../../backend/app/modules/analytics/router.py) ·
[Tenancy contract](../api/tenancy.md) · [Session ADR](../adr/0003-authentication-sessions.md)

## Persistence and consistency

- Keep report shapes, period and calculation rules, and scoped repositories
  in the analytics feature module. Keep catalog state writes and availability
  intervals in catalog and ingredient state writes and stockout intervals in
  inventory. Orders own their line snapshots. Restaurant creation initializes
  the empty branch coverage record through an explicit feature interface.
  Cross-feature relational joins live in analytics repositories.
- Add nullable line snapshot fields and scoped history for staff availability,
  zero stock and per-branch coverage. Store UTC instants, stable entity and
  restaurant identity, state or opening origin, and the closing time and cause
  when known. Preserve item history across hard item deletion. Keep the
  established restaurant-deletion behavior for otherwise empty branches and
  ensure coverage metadata cannot make a new empty restaurant undeletable.
- Use the existing restaurant write lock before observing or changing interval
  state. Preserve the order and ascending ingredient locks for acceptance.
  Enforce at most one open interval per entity and validate time ordering.
  Close/open transitions, business changes, audit facts and existing events
  commit in the same service transaction. Only genuine state changes affect
  history. A rejected, retried or rolled-back command cannot create an extra
  interval.
- Use a read-only repeatable-read transaction for each report, with access
  resolution and all report reads in the same snapshot. Bound statements,
  request duration and response size. On timeout, stop the request and use an
  explicit retryable unavailable response through the existing error adapter.
  Next.js shows a retry state, and never displays zeros in place of a failure.
- Calculate management reports directly from committed records. They need no
  Redis transport or worker catch-up. Keep the existing UTC projection,
  tombstones, reconciliation commands and monitoring metrics. Out-of-order
  completion and deletion replays still use their existing revision rules.
- Reuse the branch-and-creation-time order index first. Evaluate indexes for
  order lines by order ID, branch-scoped movement time through the ingredient
  relationship, and branch/interval lookups. Compare representative plans
  before adding indexes and retain evidence for each addition. Record source
  and report invariants that can be independently reconciled, including order
  and line totals, distinct orders, ledger totals and covered interval lengths.

[Feature boundaries](../adr/0002-feature-modules.md) ·
[Tenancy schema](../architecture/tenancy-schema.md) ·
[Operator sales projection](../api/analytics-projection.md) ·
[PostgreSQL transaction isolation](https://www.postgresql.org/docs/16/transaction-iso.html)

## Migration, cutover and recovery

1. Add one Alembic migration chain for the snapshot fields, coverage and
   interval facts, and any measured indexes. Leave old snapshots and stock
   and replay history intact. Create no reconstructed pre-cutover estimates.
2. Check the real application revision and take a verified backup before an
   application cutover. Rehearse the procedure first on a disposable restored
   copy. Quiesce old writers before recording history coverage. Apply migrations
   explicitly, then use a trusted maintenance command with verified
   organization and restaurant identifiers, maintenance attestation and a
   reason.
3. In one transaction per existing branch under its write lock, record the
   current availability state of each extant item and active zero stock for
   affected ingredients, with a single coverage timestamp. Baseline intervals
   begin at that timestamp and do not count as stockout openings. A branch
   with no qualifying rows still gets a coverage marker. New branches start
   coverage atomically at creation.
4. Rerun after partial rollout or uncertain command outcome. A completed
   branch is a no-op and keeps its original provenance and intervals. A failed
   branch keeps no partial marker or baseline. Verify marker, scope and live
   state before resuming compatible writers and exposing interval reports.
5. Before coverage is set, reports may show retained sales and movement data,
   with interval analytics unavailable. A report crossing the cutover uses
   only the observed interval suffix. To recover from an interruption after
   cutover, preserve observed history, repair forward under maintenance and
   document any verified gap. Running older writers without the new history
   hooks breaks continuity and requires a new verified coverage boundary.
   Guard downgrade from dropping retained snapshots or history. For a
   rollback requiring database restore, rehearse the restore and verify the
   revision, preserved data and impact on writes since backup.

[Migration test procedure](../testing/migrations.md) ·
[Maintenance, backup and restore](../runbooks/event-maintenance.md)

## Validation and delivery sequence

1. Implement the period and metric contracts and prove them with pure
   calculations and a small known PostgreSQL fixture. Include cents, empty
   periods, prior zero, local midnight, a cross-midnight order, draft
   cancellation, mixed order states, legacy unknowns and line pagination.
2. Add snapshot capture, transactional intervals and branch initialization.
   Run seeded migration and backup checks. Exercise concurrent writers with
   deterministic lock overlap, write failure rollback, repeated initialization,
   stock transitions and catalog lifecycle changes. Assert no regression in
   M8 projection replay, tombstones or M9 operator reporting.
3. Connect the report API and dashboard, then verify authorized and denied
   access through real Chromium. Check section and period navigation, all
   coverage states, report timeout/retry, session renewal and revocation. Verify
   that enabled and disabled availability are presented separately from
   inventory stockouts. Consult installed Next.js documentation before changing
   frontend code.
4. Run a reproducible synthetic plan and latency exercise. Seed 100,000 orders
   over one year in the target branch, with status skew, multiple lines per
   order, legacy unknowns, movement history and open and closed intervals.
   Include substantial sibling-branch and foreign-tenant data. Record exact
   seed, row counts, hardware, configuration, query parameters, plans and
   latency distributions. Capture `EXPLAIN (ANALYZE, BUFFERS)` on isolated
   PostgreSQL 16 for Today and the 90-day case, including detail, count and
   comparison queries. Review observed costs and latency before selecting a
   numerical target or adopting precomputed aggregates. A sequential scan
   can be appropriate when the measured selectivity supports it.
5. Retain dated evidence mapping results to R1–R9, including both roadmap exit
   criteria. Run the full repository suite with `./scripts/validate.ps1` on
   Windows or `backend/.venv/bin/python scripts/validate.py` on Linux/macOS.
   Confirm candidate PR CI and the required `Milestone 6 acceptance` aggregate.
   Update the public report contract, current state, runbook and roadmap
   evidence as part of the implementation. These checks are planned. This
   design records no implementation or test pass.

[Shared validation gates](../testing/README.md) ·
[Browser tests](../testing/browser.md) ·
[PostgreSQL EXPLAIN guide](https://www.postgresql.org/docs/16/using-explain.html)

## Decision record

| Discussion | Accepted choices on 2026-11-21 |
| --- | --- |
| 1 | Attribute completed sales to creation time, expose refund rate as unavailable, use menus as categories, and measure staff availability separately from ingredient stockouts. |
| 2 | Adopt the retained-order formulas and cancellation denominator, matched local comparison windows and zero-baseline behavior, and use Asia/Bangkok and THB for all restaurants. |
| 3 | Use ledger movements and active-zero episodes, record history from an explicit baseline, and deliver all three dashboard sections with Today, 7-day, 28-day and bounded custom periods. |
| 4 | Adopt scoped typed reports, snapshot-based sales grouping, explicit additive cutover, compatibility for the old endpoint, direct SQL reconciliation and measured query plans with a 100,000-order target branch. |

Exact index choices and numerical latency targets depend on the planned
measurements. Pagination, URL state, rounding and deterministic display labels
are implementation defaults recorded in the accepted baseline.
