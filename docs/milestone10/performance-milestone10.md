# Milestone 10 query plan evidence

The retained run used revision `4435d607386d642ecb33c97c8f28e30f61c1886d` and finished at
`2026-12-05T11:13:45.429952+00:00`. It used 12 logical cores on Windows 11,
Docker 29.6.2, Python 3.12.13, and PostgreSQL 16.15
with 128 MB shared buffers and 4 MB work memory. The report clock was frozen
at 2026-12-05 09:15 Asia/Bangkok.

The dataset contained 100,000 target, 35,000 sibling and 45,000 foreign
orders, 360,000 lines, 35,452 movements, 840 stockout intervals and 2,100
staff availability intervals. The Manager had only the target assignment.
Sibling and foreign requests returned 404. Independent ledger, sales and
interval reconciliation passed in all measured windows and for all Today views
after stopping Redis. The worker was absent throughout this benchmark.
Separate worker delivery and replay evidence is in the
[acceptance matrix](acceptance-evidence.md).

The [compressed capture](analytics-plans.json.gz) retains 100
`EXPLAIN (ANALYZE, BUFFERS)` results and every sample from both profiles.
The decompressed JSON SHA-256 is `6a72f5b58eec8af07689a42b63a1290171e3e544a16de147237f93b1beeff281`. See the
[reproduction command](../testing/analytics-benchmark.md).

## Latency and pagination

Each cell contains 15 sequential authenticated requests. Times are P50 / P95
in milliseconds. With 15 samples, nearest-rank P95 equals the largest sample.
The in-process HTTP timings use a real database and a warm API pool. Each
profile ran one reconciliation request before timing.

| Period | Report | Rows before paging | Plans per profile | Existing indexes (ms) | Candidate line index (ms) |
| --- | --- | ---: | ---: | ---: | ---: |
| Today | Overview | — | 2 | 16.50 / 24.66 | 16.33 / 24.88 |
| Today | Sales items | 85 | 3 | 47.90 / 97.83 | 22.12 / 32.74 |
| Today | Sales categories | 11 | 3 | 48.09 / 59.73 | 20.05 / 28.94 |
| Today | Ingredients | 40 | 4 | 86.09 / 159.23 | 80.39 / 131.45 |
| Today | Staff availability | 100 | 4 | 30.76 / 36.02 | 24.28 / 59.76 |
| Today | Stockout detail | 1 | 5 | 26.18 / 31.16 | 23.47 / 30.64 |
| Today | Availability detail | 2 | 4 | 24.75 / 27.73 | 20.37 / 30.40 |
| 90 days | Overview | — | 2 | 70.54 / 80.22 | 64.51 / 76.56 |
| 90 days | Sales items | 170 | 3 | 217.16 / 268.01 | 282.95 / 333.46 |
| 90 days | Sales categories | 11 | 3 | 208.16 / 217.43 | 274.69 / 310.52 |
| 90 days | Ingredients | 40 | 4 | 82.49 / 98.43 | 88.67 / 95.93 |
| 90 days | Staff availability | 100 | 4 | 25.99 / 32.63 | 29.18 / 35.35 |
| 90 days | Stockout detail | 3 | 5 | 21.89 / 31.68 | 25.83 / 28.47 |
| 90 days | Availability detail | 4 | 4 | 21.41 / 30.96 | 24.90 / 30.55 |

Completed sales were THB 5,261.25 versus THB 5,060.00 for Today and
THB 1,236,451.25 versus THB 1,237,888.75 for the 90-day case. Sales reconciled
to line totals in both windows. Today had 40 countable openings and 295,200
combined stockout seconds. The 90-day windows had 40 and 80 countable
openings and 288,000 and 576,000 seconds respectively.

## Index rationale

- The existing `ix_orders_restaurant_created_at` index supports the
  half-open branch and time predicates. Today scanned about 106 orders per
  window. The wide plans used bitmap scans for about 24,866 orders per
  window, then filtered state.
- The experimental `order_items(order_id)` index changed the Today line
  join from scanning 360,000 line records across workers to nested lookup
  for 145 completed orders with two lines each. The line-total query used
  4,260 shared buffer hits and
  20.54 ms before the candidate. It used
  627 hits and 0.59 ms
  after. The 90-day case selected 34,822 completed orders across both windows.
  PostgreSQL kept a parallel scan for those broader joins. The wide item page
  took 165.41 ms and used
  5,096 shared buffer hits in the baseline plan.
- The existing inventory movement ingredient index supported scoped movement
  lookups. Today’s ingredients totals touched
  47,683 shared buffers because usage and waste
  filter by kind and time after the ingredient lookup. The plans identify an
  ingredient/kind/time index and a grouped ledger scan as potential options
  if branch movement history grows.
- PostgreSQL scanned the small interval relations. One-open-interval partial
  indexes enforce the writer invariant and support scoped open-state lookup.
  The detail plans touched at most a few dozen shared buffers. Coverage lookup
  uses the branch primary key.

The candidate retains the existing order and ledger indexes together with
the interval integrity indexes. The experimental line index improved narrow
sales plans. The wider plans kept their original join, and request tails varied
across profiles. Persisting the candidate would add maintenance to line
inserts, replacements and deletes and require an index build on rollout.
Index adoption and numerical objectives remain open pending representative
write and concurrent-load measurements.

The fixed fixture has two lines per order, limited item and ingredient
cardinality, and sequential traffic. It measures neither production
capacity nor an operational latency objective.
