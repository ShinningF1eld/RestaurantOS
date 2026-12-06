# Management analytics API

The dashboard reads three restaurant-scoped reports under
`GET /api/restaurants/{restaurant_id}/analytics/`. The authenticated response
uses `Cache-Control: no-store`. The report obtains current membership,
assignment and metrics from one read-only PostgreSQL repeatable-read snapshot.
Owners and assigned Managers can read reports. An in-scope caller without
`analytics.read` receives 403. A missing, foreign, or unassigned branch or a
foreign/missing detail ID receives 404. Reports disclose no customer names,
notes, audit identities or event payloads.

Statements have a three-second timeout. Report access and database reads share
an eight-second deadline. A timed-out query returns 503 with `Retry-After: 1`
and the normal error body. The dashboard offers retry and clears protected
content when authorization fails.

## Periods and common fields

Pass `period=today`, `last_7_complete_days`, `last_28_complete_days`, or
`custom`. Today is the default and compares elapsed Bangkok time with the same
time yesterday. Complete-day presets end at today's Bangkok midnight. For
custom ranges, provide inclusive ISO `start_date` and `end_date` spanning
1–90 complete dates. Invalid or incomplete ranges return 422. Comparison uses
the immediately preceding range with the same number of complete days.

The `range` object contains `period`, `timezone` (`Asia/Bangkok`),
`currency` (`THB`), UTC `as_of`, `granularity` and `current` and `prior`
windows. Each window has `local_start`, `local_end`, `utc_start` and
`utc_end`. All windows include the start and exclude the end.

Metrics provide `current`, `prior`, `change`, `change_percent`,
`change_percentage_points` and nullable reason fields. Amounts and rates are
decimal strings with two fraction digits. Inventory quantities have three
fraction digits. Counts and elapsed whole seconds are integers. Use absolute
and relative change for amounts, counts, and durations. Rates compare in
percentage points. A zero prior value leaves the relative change unavailable.
Arithmetic uses unrounded inputs with half-up rounding for displayed amount and
rate values. Durations truncate fractional seconds after aggregation.

## Overview

`GET .../analytics/overview`

| Metric | Definition |
| --- | --- |
| Gross order value | Sum retained order totals for SUBMITTED, ACCEPTED, PREPARING, READY and COMPLETED. |
| Completed sales | Sum retained COMPLETED order totals independently of the payment flag. |
| Completed orders | Count retained COMPLETED order IDs. |
| Average order value | Completed sales divided by completed orders. Unavailable at zero orders. |
| Cancellation rate | Cancelled orders divided by all retained non-draft orders, including cancelled drafts. The response includes both counts. The rate is unavailable at zero denominator. |
| Refund rate | Unavailable with `refunds_not_recorded`. |
| Timeline | Current and prior completed sales and counts by Bangkok creation hour for Today and by day otherwise. Empty elapsed buckets have zero values. Today labels its partial hour. |

Order reports use order creation time and current committed status. A late
completion updates the creation window on the next report. A permitted deletion
removes that order from management sales immediately.

## Sales breakdown

`GET .../analytics/sales-breakdown`

`table` selects `items` (default) or `categories`. The report includes
full-result `totals` and `total_rows`, followed by the requested `rows`.
`limit` defaults to 25 and accepts 1–100. `offset` defaults to zero.

Aggregate completed line quantity and line total. Item identity prefers the
captured item ID, then the retained operational ID, then a legacy snapshot name.
Categories use captured menu identity. Lines without menu snapshots contribute
to Unknown. Rows are ordered by current sales descending and stable identity.
The label comes from the latest contributing current snapshot, falling back to
the prior snapshot for prior-only rows. Order and line IDs break timestamp ties.
Totals report the Unknown contribution and its share of line sales, plus the
difference between order and line sales before pagination.

## Inventory and availability

`GET .../analytics/inventory-availability`

`table` accepts `ingredients` (default), `availability`,
`stockout_intervals` with `ingredient_id`, or `availability_intervals`
with `item_id`. Pagination uses the same limit and offset as Sales Breakdown.
Summary rows are ordered by name and ID. Interval rows are ordered by opening
time descending and interval ID.

| Metric | Definition |
| --- | --- |
| Usage | Sum the magnitude of committed consumption deltas for an ingredient and movement window. Cancellation leaves committed usage intact. |
| Waste | Sum the magnitude of explicit waste deltas. Receipts, opening stock and physical counts are distinct ledger kinds. Movement totals group by base unit. |
| Stockout starts | Count positive-to-zero transitions for ingredients already active. Initial, restored and cutover zero states appear as separate origins without increasing this count. |
| Stockout time | Sum the intersection of covered report windows and active-zero intervals. Replenishment or archive closes an interval. |
| Staff availability | Sum enabled and disabled covered time during the observed lifetime. Catalog deactivation switches to disabled and hard deletion ends observation. |

Coverage reports the observed timestamp and both window states
(`uninitialized`, `uncovered`, `partial`, `covered`). A partial interval
window returns data for its observed suffix and leaves comparison unavailable
when equivalent complete coverage is missing. Movement history remains usable
across all coverage states. Reports read committed PostgreSQL facts even while
Redis and the worker are unavailable.

The legacy `GET .../analytics/dashboard` keeps its response and date window.
The M8 completed-sales projection and M9 operator monitoring keep their UTC
creation-day contract. See the [metric design](../milestone10/milestone-10-design.md),
[cutover procedure](../runbooks/analytics-coverage.md), and
[verification matrix](../milestone10/acceptance-evidence.md).
