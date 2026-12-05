# RestaurantOS current state

## Milestone 10 management analytics candidate

The candidate adds three Bangkok-period reports on the restaurant dashboard.
Sales are calculated from retained order and line facts. Inventory and staff
availability history comes from transactional facts, with existing branches
requiring an explicit coverage cutover. Alembic head is `m10_report_coverage`.
The legacy dashboard API and UTC business monitoring retain their existing
contracts. Application cutover is a separate operation. See the
[report contract](api/management-analytics.md),
[cutover runbook](runbooks/analytics-coverage.md), and
[dated verification matrix](milestone10/acceptance-evidence.md) for results and
remaining acceptance items.

## Current M9 observability issue #67 — shared validation and acceptance

The required image gate exercises native monitoring configuration, dashboard
queries, alert rules and private stored API telemetry. Backend integration
matches committed outbox contexts to their originating HTTP spans and linked
worker exports after restart. The full paired benchmark evaluates the approved
local objectives and fails on a breach. All ten locked gates, all six incident
exercises and all six paired repetitions passed on 2026-11-21. Final milestone
acceptance remains open for candidate PR CI and R3 trace coverage. The
[issue #67 evidence](milestone9-observability/verification-milestone9-issue67.md)
maps the current requirements and roadmap exits to checks and dated results.

## Current M9 observability issue #66 — local incident response

Grafana provisions four operational incident rules and a separate telemetry
freshness rule at the approved 15-second cadence. The API samples durable
delivery age and depth independently of the worker. An opt-in disposable
runner exercises the real API, PostgreSQL, Redis, worker and monitoring stack,
and captures notifications on a private network. All six local exercises
passed, and the intentional-failure run verified owned-resource cleanup. See the
[response runbook](runbooks/local-incidents.md) and
[verification procedure](testing/monitoring.md#local-alerts-and-incident-verification-66).
The [dated issue report](milestone9-observability/verification-milestone9-issue66.md)
records verification outcomes and remaining gaps.

## Current M9 observability issue #65 — local baseline

The opt-in paired [application baseline](milestone9-observability/performance-milestone9-issue65.md)
exercises HTTP reads, order and inventory commands, authenticated Next.js SSR,
and asynchronous PostgreSQL/Redis worker effects in disposable containers. All
six repetitions passed, with zero unexpected HTTP results and a peak combined
monitoring working set of 0.766 GB. The user approved the local objectives and
alert settings on 2026-11-19. T9 owns alert rule implementation and exercises.

## Current M9 observability issue #64 — operator dashboards

The optional Grafana stack provisions Service Overview, Database & Redis,
Background Processing, and Business Activity in the RestaurantOS folder.
These read the existing Prometheus series and link investigations to Loki
request logs and Tempo worker traces. See the
[operator runbook](runbooks/monitoring.md#operator-dashboards) and
[isolated checks](testing/monitoring.md#operator-dashboard-verification-64).
Alert objectives and full M9 acceptance are separate.

## Current M9 observability issue #63 — business activity and projection freshness

The optional API telemetry runtime observes committed order transitions and
stock rejection attempts. The opt-in operator sampler reads low-stock
activity and state, a seven-UTC-date retained-sales window, and the analytics
delivery backlog in one read-only snapshot. Collection time and delivery
status remain independent. THB amounts require explicit currency attestation.
See the [metric contract](api/business-observability.md) and
[issue verification](milestone9-observability/verification-milestone9-issue63.md)
for the collection bounds, seeded query costs and verification limits.

## Current M9 observability issue #62 — durable worker diagnostics

Follow-up on 2026-11-06 resolves the reproduced multi-worker counter collision
using explicit bounded `MONITORING_WORKER_SLOT` assignments (0–31), preserved by
source instrumentation and Collector admission. Concurrent workers require
separate slots; an unassigned worker retains traces and durable gauges but omits
process-local event/SQL/Redis/pool metrics with a safe warning. API behavior and
business/event schemas are unchanged. See the [current issue #62 verification](milestone9-observability/verification-milestone9-issue62.md)
for the current six-criterion mapping and historical finding.

Fresh follow-up checks pass **527 unit tests**, Ruff/format/mypy, **373 integration
tests with one existing opt-in stored-API monitoring skip**, clean/seeded migrations
and drift detection, baseline, image and all four native monitoring parsers.
The focused telemetry module/native-export regression passes **16 tests**,
including independent counter/histogram streams and restart, non-NULL rollback,
all-consumer HTTP-to-restarted-worker exact ID links, publication outcomes,
pre-column legacy processing, SQL timeout/recovery, unavailable/rejecting/slow
Collector behavior, bounded queue drops, resumed export and Redis ACK recovery.
The pinned encoder's wire-link flag limitation and explicit slot assignment/reset
contract are documented. Full M9 incident/dashboard/capacity acceptance remains
separate. The earlier implementation evidence below predates this follow-up.

Outbox metadata now retains optional validated trace context without changing v1
payloads. Relay publications and durable consumer claims use independent linked
spans, shared worker lifecycle/exporters, operational attempt/routing metrics, and
bounded PostgreSQL backlog/recent-receipt snapshots. See the [event contract](api/events.md#restart-safe-worker-telemetry-m9-issue-62)
for definitions, privacy, migration compatibility and retention/loss limits, and
[verification commands](testing/monitoring.md#issue-62-worker-verification).
New additive migration `d4e9f2a63b85` has not been applied to the developer database.
Full M9 dashboard/alert and final operational acceptance remain separate.

Local verification on 2026-11-06 used
`backend/.venv/bin/python scripts/validate.py --gate <gate> --no-install` for
`backend-unit` (518 passed), `backend-integration` (363 passed, one existing
opt-in stored-API monitoring test skipped), `backend-static`, `migrations`,
`baseline` and `image`; all six final gates passed. The final integration gate
also passed `alembic check`. Clean and seeded migration paths retained one head,
legacy NULL context, business rows and event/delivery/attempt/receipt/replay
history through the metadata/index downgrade and re-upgrade. Offline SQL was
inspected: no event/business row deletion or payload update is introduced.

Six focused PostgreSQL/Redis tests also passed with actual decoded OTLP exports:
transactional persistence/rollback, linked failed/retried/terminal/replayed
attempts, duplicate receipt handling, all backlog states/age, real worker death
and restart after a claim, multiple consumers and NULL-context events, and
rejecting Collector responses. Real process repair/duplicate ACK preserves one
diagnostic effect; completed-order processing preserves one 12.50 sales
contribution and two consumer receipts even during Collector rejection. Span
links, attempt/replay IDs, metric names/bounded labels and synthetic canary
exclusion were inspected before Collector filtering. The pinned Collector,
Prometheus, Loki and Tempo parser checks passed. Test processes and disposable
Compose/database resources were cleaned up. Initial harness assertion/cleanup
failures were corrected before these final passes. No developer application
migration, dependency upgrade, commit, push or publication was performed.

## Current M9 observability issue #61 — PostgreSQL and Redis diagnostics

Optional API/worker engine hooks now observe safe SQL operation duration, slow/
failed executions, failed database transactions and real pool pressure/acquisition
outcomes. Generic Redis transports expose bounded operation/failure observations;
catalog owns hit/miss/bypass decisions after authorization and live inventory
validation. Dedicated PostgreSQL and Redis identities support opt-in collection
on the existing Collector with explicit metric allowlists and no business-table
or Redis-key access. No dependency, schema migration, business API or pool-limit
change is required. [The infrastructure contract](../monitoring/database-redis.md)
records exact units/mappings, minimum grants, setup, staleness and pinned receiver
limitations; [dated evidence](milestone9-observability/verification-milestone9-issue61.md)
records local checks and their boundaries. Worker traces/outbox correlation,
dashboards and full M9 acceptance remain subsequent work.


## Current M9 observability issue #60 — Next.js server traces

Optional Node-only server instrumentation now links authenticated SSR calls through
the existing API client to FastAPI traces. Exported spans use fixed names and
allowlisted route templates, with privacy snapshots before bounded queueing and
an independent Collector frontend policy. Existing access-cookie forwarding,
no-store/redirect protections, browser renewal, CSRF and tenant policies remain.
See the [frontend telemetry contract](api/frontend-observability.md) for explicit
host/container settings, trusted API peer configuration and shutdown/loss limits.

The [dated issue #60 evidence](milestone9-observability/verification-milestone9-issue60.md)
records real host/container Tempo ancestry and source-export canary checks,
Collector outage/startup/shutdown, standalone packaging, full browser journeys,
fast/static/build gates and remaining verification limits. No schema/business API
change or application database migration is required. Browser SDK/navigation
timings, infrastructure/worker tracing and final M9 acceptance remain separate.
The unchanged Next.js 16.3.7 pin has runtime security advisories recorded there;
this tracing change does not establish production readiness.

## Current M9 observability issue #59 — API implementation

The working implementation adds optional process-scoped API OpenTelemetry HTTP
pipelines and separate Collector API admission/sanitization, preserving the
synthetic policy. The [API contract](api/observability.md) documents settings,
metrics/units/outcomes, normalized routes, safe logs, correlation and lifecycle
loss boundaries. [Monitoring tests](testing/monitoring.md) describe SDK, real
PostgreSQL/export-failure and stored-signal checks. No application migration or
business endpoint change is required. Runtime dependencies and hash locks change.
The [Issue #59 verification](milestone9-observability/verification-milestone9-issue59.md)
records the initial review and the authorized corrections for large metric
snapshots and partial SDK initialization cleanup. Fresh verification includes
485 unit tests, 355 PostgreSQL integration tests, static/baseline/image gates,
and actual stored signals after a quiet cumulative re-export. This is API-slice
evidence, not full M9 acceptance. No commits or publication were requested.
Next.js server tracing is recorded in the #60 entry above. Infrastructure,
outbox/worker tracing, business signals and dashboards remain #61–#64 work.
The #58 entries below retain their dated scope.

## Current M9 observability issue #58 — local foundation

Pre-merge recheck on 2026-11-01: all six issue criteria were reviewed again.
Fresh host/container, restart, 180-second destination faults, queue rejection,
scraper gap, intentional cleanup and physical retention checks passed. Five new
pure safety regressions bring the unit total to 451; short deletion aliases and
explicit Docker-context precedence are now guarded, and fault checks require
zero restarts. See [the recheck](milestone9-observability/recheck-milestone9-issue58.md).
The user authorized a new branch and merge after success; the required ten-gate
PR check remains authoritative for publication/merge. The original implementation
checkpoint below records its pre-publication state.

On 2026-11-01, the optional five-service monitoring foundation supplies locked
Prometheus/Grafana/Loki/Tempo/Collector Contrib images, bounded synthetic pipelines,
private Grafana authentication, host/container workflows and ownership-safe test
cleanup. [The monitoring guide](../monitoring/README.md) explains setup and data
contracts; [the issue review](milestone9-observability/verification-milestone9-issue58.md)
maps the six acceptance criteria to retained evidence.

Both synthetic modes, restart persistence, 180-second Loki/Tempo outages,
reduced-queue rejection, intentional-failure cleanup and physical aged-fixture
retention have passed locally. Production retention is seven days for metrics
and 72 hours for logs/traces; durations are not byte quotas. The same
2,000,000,000-byte hard memory total was reallocated after retained Grafana startup
OOM failures: Collector 250 MB, Prometheus 300 MB, Grafana 650 MB, Loki/Tempo
400 MB each. One host and three container resource trials passed at five
operations/second for 120 seconds warmup plus 600 seconds measurement. Aggregate
sampled peaks were 0.880–0.928 GB; each reconciled 3,600 logs/traces and exact
counter/histogram totals without observed OOM/restarts/export failures. One
additional attempt failed a strict pacing check and is retained with an identical
passing retry. Initial disk planning is 13 GiB plus image/build cache, not a quota
or multi-day capacity guarantee. Unpinned Grafana startup plugins were discovered
in earlier candidates and disabled before the final trials. Baseline, backend-static,
446 pure tests, four native parsers and the separate image gate passed locally;
[the protocol/results](milestone9-observability/performance-milestone9-issue58.md)
records the workload and measurement limits.

No application instrumentation, schema, HTTP API, dependency lock, developer
monitoring state or application database changed. PostgreSQL/Redis receivers
remain disabled pending #61. No push, issue closure, remote CI, AMD64 runtime
acceptance or full M9 acceptance is claimed. #59–#67 still own application/worker
correlation, dashboards, operational objectives and incident exercises.
The dated Step 2/3 sections below are historical checkpoints, not outstanding
setup instructions. Historical deployment headings refer to current M15.

## Current M9 observability issue #58 — Step 3 signal pipelines

On 2026-11-01, Step 2 was committed locally as `1875fef` without pushing.
Step 3 adds Collector, Prometheus, Loki and Tempo configurations plus a pinned
binary parser checker and focused pure regressions. Collector accepts only the
declared synthetic fixture; no application instrumentation or PostgreSQL/Redis
collection is enabled. See the [configuration guide](../monitoring/README.md) and
[dated Step 3 verification](milestone9-observability/verification-milestone9-issue58-step3.md).

All four pinned native ARM64 parsers passed. A disposable four-service smoke
verified a counter, seconds histogram, freshness gauge, Loki log and two-span
Tempo trace, selected canary filtering, five healthy scrape jobs and stale-series
expiry. The host overlay required an additional bridge for Collector/Grafana after
the internal-only network made the published port unusable; failed and corrected
results are retained. The four non-Grafana services started as nonroot with their
declared limits, with no observed OOM/restarts. Exact project-label cleanup removed
only smoke resources. This is not full-stack resource/capacity evidence.

The backend unit gate passed 425 tests and backend-static passed. Baseline passed
after refreshing only existing public-hash line references in `.secrets.baseline`;
image references and detector policy are unchanged. Commands and omissions are
recorded in the verification. No application database was used or migrated and no
schema/API/dependency locks changed. Grafana provisioning, permanent lifecycle/
acceptance tools, retention deletion, restart/outage pressure and the sustained
resource workload remain pending. Issue #58 and M9 acceptance remain open.

## Current M9 observability issue #58 — Compose wiring, runtime pending

On 2026-11-01, Step 1's experiment and immutable five-image inventory were
committed locally as `394ac80`. Step 2 adds separate monitoring Compose files:
an internal project-scoped network with no host ports, plus an optional override
publishing only Grafana and OTLP/HTTP on loopback. Four project-owned data volumes
and hard memory limits totaling 2,000,000,000 bytes are declared. Grafana requires
private username/password files; no credentials are tracked. See the
[monitoring foundation](../monitoring/README.md) for allocations and boundaries.

The base, host and ephemeral-port Compose models passed configuration rendering;
missing state-directory configuration fails as intended. The backend unit gate
passed 420 tests, including four monitoring isolation/budget regressions, and
backend-static passed. These were partial `--no-install` checks. The initial
baseline run found missing pip in the local venv and public commit/documentation
hash false positives in the Step 1 lock. Python's bundled pip was restored with
`backend/.venv/bin/python -m ensurepip`; 23 distinct public hashes were reviewed
in the existing secret baseline without changing detector policy.
The final `baseline --no-install` rerun passed. Exact gate commands from the root:

```sh
backend/.venv/bin/python scripts/validate.py --gate baseline --no-install
backend/.venv/bin/python scripts/validate.py --gate backend-static --no-install
backend/.venv/bin/python scripts/validate.py --gate backend-unit --no-install
```

No monitoring containers were started and no application schema/API/dependency
locks changed. Service configurations (Step 3), data-source provisioning (Step 4)
and lifecycle initialization are still pending; this wiring is not yet a runnable
stack. Applied engine limits, nonroot volume permissions, host connectivity,
retention cleanup, restart persistence, telemetry delivery and resource fit remain
unverified. No application database was used or migrated. This is current M9
observability preparation; the historical deployment headings below belong to
current M15 under the roadmap's renumbering.

## Milestone 9 S2 preparation — hosted evidence pending

On 2026-10-28 S1 was merged through [PR #56](https://github.com/ShinningF1eld/RestaurantOS/pull/56).
S2 now has an offline strict two-host inventory checker, reviewed cloud-init
generation, staged SSH/Docker/metadata controls, a read-only local audit and
synthetic Ubuntu regressions. See the [host runbook](runbooks/oci-hosts.md) and
[dated preparation verification](milestone9/verification-milestone9-s2-preparation.md).
This work changes no application schema, API, runtime secrets or dependency locks.

The OCI browser opened at Cloud Sign In; no configured OCI CLI profile was
available. No cloud host/network resource was created or inspected. Eligibility,
actual Ubuntu ARM image, access isolation, external exposure, metadata denial,
Docker restart and host reboot evidence remain outstanding on both hosts.
Deployment access stays disabled pending the later restricted release wrapper.
S2 and M9 are incomplete. A separate [learning journal](../learning-journal/2026-10-28-m9-s2-while-you-were-away.md)
explains this work for the returning user.

## Milestone 9 S1 completed — container and gateway feasibility

S1 exit criteria were verified on 2026-10-28 at source `ef273e6` on
`codex/m9-s1-native-arm`. All ten shared gates and the unchanged
[`Milestone 6 acceptance` aggregate](https://github.com/ShinningF1eld/RestaurantOS/actions/runs/40653791909)
passed. [Native ARM verification](https://github.com/ShinningF1eld/RestaurantOS/actions/runs/40653791852)
passed both locked non-root images and all fifteen HTTPS gateway cases on an
`aarch64` host and Docker engine, including real durable worker effects.

Current verification includes 376 pure unit tests, 347 PostgreSQL integration
cases, 10 client/19 component tests, production builds, clean/legacy migration
checks, 29 host browser journeys, 15 HTTPS cases and both intentional-failure
cleanup probes. The native artifact records unchanged browser session cookies,
certificate identity, tenant data and exactly-once worker effect across down/up.
Resource/network/pool limits and API/worker image identity are inspected live.

The public read-only `/ready` endpoint has a shared two-second acquisition/query/
cleanup budget, separate from `/health` liveness. Timeout termination checks lease
ownership so it cannot close a connection already returned to another borrower.
Compose uses readiness and waits explicitly on applicable services; the worker's
process and durable effect are checked separately. Image smoke networking retains
PostgreSQL's original gateway (Docker Engine/CLI 28+). No schema/dependency changes
or application-database migrations were needed.

Natural BFCache restoration was not observed; actual Chromium reason enums and a
passing controlled persisted-pageshow identity-revalidation check are retained.
Local TLS uses a verified chain/hostname and browser-scoped leaf-key exception;
it does not establish native browser trust-store setup or public TLS. Public
egress, host reboot, hosted recovery, capacity and application deployment remain
later S2–S6 work. This completes S1, not Milestone 9.

Exact commands, failed attempts, compatibility fixes, source/run URLs and sanitized
artifacts are in the [S1 closure evidence](milestone9/verification-milestone9-s1-closure.md).
See the [health contract](api/health.md) and [native runner guide](testing/native-arm.md).

## Milestone 9 S1 HTTPS browser verification

On 2026-10-28, the container gateway matrix was added above `47535d1`. It uses
fresh isolated Compose projects and synthetic accounts through real images/API,
with trusted CLI expiry fixtures, strict TLS prechecks and a browser-scoped leaf
key exception. Neither the persistent rehearsal nor developer DB is used, and no
machine trust is installed. Temporary client-IP observation returns the real
resolver result unchanged; reports retain safe labels and comparisons only.

The existing browser gate now requires the gateway matrix and its verified
failure cleanup as well as the prior host workflows. Product code, schema,
dependencies and public routes are unchanged. Exact commands, current outcomes,
BFCache observations and external/native limitations are in the
[browser verification](milestone9/verification-milestone9-gateway-browser.md) and
[matrix guide](testing/gateway-browser.md). This does not mark S1/M9 complete.

Current partial checks passed static/baseline, 367 unit tests after the guard
follow-up, frontend component/client tests and build, the existing 29 Chromium
workflows, all 13 final HTTPS gateway cases and both intentional-failure cleanup
probes. Controlled peer/quota assertions run before and after down/up, including
single/chained header forgery and the real untrusted internal peer. Receipt plus
durable diagnostic effect persist exactly once. BFCache restoration was attempted
but zero persisted events were observed; that branch remains unverified. The
developer/persistent rehearsal data was not used, and no product/API/schema or
dependency changes were required.

## Milestone 9 S1 local gateway rehearsal

On 2026-10-27, local Compose/Caddy wiring was added above image commit `35cc02a`.
Six containers use four scoped bridges, a fixed exact-trusted Caddy peer and only
a loopback HTTPS entrypoint. API/worker share one recorded image identity. Secrets,
database and persistent PostgreSQL/Caddy volumes are separate from developer
Compose. Explicit migration targets the guarded synthetic rehearsal DB only;
startup checks its actual revision and never migrates automatically.

Certificate-verified local checks pass routing, cookie renewal/logout, CSRF,
protected SSR, a real worker receipt, spoofed identity-header allowance, applied
limits and down/up data/session/CA persistence. API pool settings permit an explicit
5/0/5 rehearsal budget while preserving host defaults. Source, commands, failures,
remaining gates and limits are in the [gateway evidence](milestone9/verification-milestone9-gateway.md)
and [runbook](runbooks/local-gateway.md). No browser/system CA was installed and no
cloud/public deployment or native ARM/capacity/S1/M9 completion is claimed.

Current partial validation passed baseline/backend static, 351 unit tests (final
guard follow-up), 342 integration tests, model-drift inspection and both AMD64
image checks. The real local gateway checks also passed explicit restart
persistence and final resource assertions. Frontend/browser and the dedicated
migration gates were omitted for this step; no frontend code or schema changed.

## Milestone 9 S1 image preparation

On 2026-10-27, routing preparation was committed as `2fcca62`, followed by local
image packaging. Backend/API and worker share a multi-stage pinned Python 3.12
image with locked binary dependencies; API startup explicitly disables Uvicorn
proxy rewriting. A pinned Node 24 frontend image packages Next.js standalone
output, public/static assets, fixed browser `/backend` routing and runtime-only
private API configuration. Both run non-root and never migrate at startup.
The shared image gate now requires both images without changing its name or
the required aggregate. Worker execution requires the documented command and
disabled API healthcheck; import inspection alone does not prove worker progress.

Docker Desktop was started for current disposable checks, superseding the earlier
unavailable-engine limitation below. See the [packaging verification](milestone9/verification-milestone9-packaging.md)
for exact commands, architecture evidence, results and omissions. No schema,
dependency or business/API-route change is introduced by packaging. Compose/TLS,
hosted security, native ARM capacity and remaining M9 acceptance are unverified;
no deployment, application migration or milestone completion is claimed.

Current partial checks passed baseline, backend/frontend static checks, 334 unit,
342 integration and 29 Chromium workflows, frontend component/client suites,
standalone production build, AMD64 image checks, ARM64 image checks under
emulation, and intentional frontend/browser failure cleanup. This also verifies
the earlier routing-preparation HTTP regressions. Locked installation and the
dedicated migration gate were omitted; native ARM and new-head CI were not run.

## Milestone 9 S1 routing preparation (partial)

On 2026-10-27, the first routing preparation change adds validated
`AUTH_REFRESH_COOKIE_PATH` (default `/auth`, `/backend/auth` for a gateway
stripping `/backend`). Cookie issuance, rotation, logout and invalid-refresh
cleanup share this path. Backend routes, session rules and schema are unchanged.
The homepage no longer probes localhost or displays API availability; it contains
static workspace text. Existing SSR access-cookie-only/no-store behavior remains.
Environment examples, the auth contract, ADR 0003 and runbook describe configuration
and cookie-path cutover limits. Disposable tests explicitly retain `/auth`.

Backend static checks, 329 unit tests, frontend static checks, component/client
tests and the production frontend build passed using installed dependencies
(locked installation was omitted). Commands and limits:

- `./scripts/validate.ps1 -Gate backend-static,backend-unit,frontend-static,frontend-tests,frontend-build -NoInstall`:
  backend-static passed, then stopped during the stalled unit run.
- `./scripts/validate.ps1 -Gate frontend-static,frontend-tests,frontend-build -NoInstall`:
  static/tests passed; the isolated build failed within the sandbox.
- `./scripts/validate.ps1 -Gate backend-unit,frontend-build -NoInstall` outside
  the sandbox: both passed (329 unit tests and production build).
- `./scripts/validate.ps1 -Gate backend-integration,browser -NoInstall`:
  failed before tests started because Docker was unavailable.
- Changed Python files passed Ruff lint/format; `git diff --check` passed.

The Windows sandbox stalled creating an
asyncio socket pair; the backend-unit gate passed outside it. Integration/browser
validation could not start because the Docker Linux engine pipe was unavailable,
including outside the sandbox. New HTTP cookie regressions are therefore unverified.
No application database migration, provisioning, deployment or S1 completion is
claimed; the HTTPS gateway/browser and ARM evidence remain later S1 work.

## Milestone 8 local continuation: worker database pool

On 2026-10-20 the user continued locally. Both preserved pushed checkpoint heads
were unchanged and passed all ten CI gates plus `Milestone 6 acceptance`.
The `codex/m8-worker-db-pool` follow-up gives each standalone worker
invocation its own bounded PostgreSQL pool: six connections by default, no
overflow, five-second checkout timeout, pre-ping and disposal on exit. API pooling,
business/handler/transaction/retry/fencing/schema/API/UI behavior is unchanged.

Fresh relay and relay-without-busy-revisits controls reproduced sink P95
28.226s/28.780s. The unchanged five-cell benchmark with worker pooling completed
1,980 correct effects, zero five-second exceedances and a worst bound of 2.009s.
Pooled paced P95 is 1.639s analytics / 1.614s alerts / 1.687s sink; pressure is
1.655/1.674/1.794s. This removes a test-mode `NullPool` connection penalty;
normal-mode workers already pooled connections, so equivalent production speedup
or deployment capacity is not established. See [measurements](milestone8/performance-milestone8-worker-db-pool.md)
and [current gate/review evidence](milestone8/verification-milestone8-worker-db-pool.md).
The complete locked-install ten-gate command passed: 312 unit, 339 integration,
10 client, 19 component and 29 Chromium tests, plus static/build, migrations,
intentional-failure cleanup and runtime-image checks. The user subsequently
authorized committing and merging the stacked branches into main. New-source
PR CI must pass before merging; publication checks are recorded in the branch PR.
No application migration, deployment or M8 completion is claimed.

## Milestone 8 relay scheduling experiment and cloud handoff

On 2026-10-19 the busy-reference work was committed/pushed as `b9b6931` on
`codex/m8-worker-throughput`. The separate `codex/m8-relay-drain` continuation
preserves that checkpoint and publishes relay scheduling, tests and evidence for
cloud continuation. A successful nonempty relay batch now yields and immediately
checks for more work; empty claims retain the 1,500 ms wait. Other tuning,
producer/business/consumer/auth/API/UI/schema/dependency contracts remain unchanged.

All five unchanged benchmark cells completed 1,980 correct effects with no healthy
charged retries/failures/missing or pending work after drain. Paced pooled P95
is 3.952s analytics / 6.293s alerts / 37.125s sink: analytics/alerts improve, but
the sink regresses from 19.447s. The five-second target is still unmet. All light
upper bounds are below 3.805s; pressure P95 is 44.165/45.719/61.717s.
See the [comparison](milestone8/performance-milestone8-relay-drain.md).

All ten local gates have passing evidence across an initial locked-install run
and unchanged retry: 307 unit, 337 integration, 10 client, 19 component, 29 browser
cases plus static/build/migrations/cleanup/image checks. The first run failed one
existing auth bucket assertion; it passed unchanged on retry, with exact cause
unverified. Both checkpoint CI runs were confirmed passing on 2026-10-20;
see the newer local continuation above. No application DB operation,
deployment, merge or M8 completion is claimed. Follow the structured
[cloud handoff](milestone8/cloud-handoff-worker-freshness.md) and
[verification](milestone8/verification-milestone8-relay-drain.md).

## Milestone 8 first freshness follow-up: busy references

Implemented and measured locally on 2026-10-19, uncommitted above
`3c0da95ffebcdd20b499d39cc2be9d9407a8833a`. Same-owner busy Stream references
receive at most 20 short 50–250 ms revisits, with bounded residency and new-message
progress; authoritative due/claim/receipt checks and normal recovery remain.
Relay cadence, failure backoff/attempt limits, business/API/UI/schema/config and
dependencies are unchanged. No application-database operation occurred.

The unchanged five-cell benchmark produced 1,980 correct effects with no healthy
charged retries, failures or unfinished work. Light has zero five-second upper
exceedances and max 3.809s versus two proven misses/max 63.967s before. Paced pooled
P95 worsened to 18.670s analytics / 20.094s alerts / 19.447s sink, while overall
paced max fell from 73.511s to 22.245s. Pressure P95 worsened to 74–75s; max fell
from 121.475s to 77.913s. The five-second target is still unmet at those loads;
these serial observations do not establish a general throughput improvement.
See the [comparison and raw samples](milestone8/performance-milestone8-busy-retry.md).

All ten locked-install local gates passed: 301 unit, 336 integration, 10 client,
19 component and 29 Chromium cases, plus migrations/backup-restore, cleanup,
static/build and image checks. The [compatibility review](milestone8/verification-milestone8-busy-retry.md)
separates functional passes from the performance failure and untested new-head CI.
The previously published baseline's CI does not validate these uncommitted changes.

## Milestone 8 Issue #41 T11 evidence

Measured/reviewed locally on 2026-10-19 (Asia/Bangkok), from initially clean
`88eee5483838f531e446969e731a34d2dcbeee29`. A guarded disposable workload exercises
all eight contracts through the unchanged production worker and three consumers.
Five retained cells contain 1,440 events / 1,980 correct unique effects. Original
paced repetitions at four events/second have pooled P95 16.268s analytics,
18.168s alerts and 17.352s sink, with 1,125 proven five-second misses out of 1,320.
The lighter two-events/second check has P95 below five seconds but two 61–64s
outliers. At 16 events/second, P95 is 68–69s and the maximum is 121.475s.
All cells drain with zero pending work, charged retries or failed deliveries.

The [report and raw samples](milestone8/performance-milestone8.md) retain workload,
environment/source fingerprint, latency intervals, target misses, backlog/age,
retained counts, stream size and safe correlated tail evidence. Actual CLI
status/inspect/repair/replay preserves original event/correlation and successful
analytics while recording a new replay ID; queued-work forced stop/stream loss,
graceful shutdown and scoped initialize/rerun/rebuild/reconcile passed separately
from the healthy latency samples. Default tuning is unchanged. Available
dependencies do not establish the five-second processing target; the UI's
visible 15-second refresh is a separate cadence.

The full locked-install command passed all ten local gates: 298 unit, 333
integration, 10 client, 19 component and 29 Chromium cases, plus cleanup probes,
static/build, migration/backup-restore and image checks. The
[acceptance review](milestone8/verification-milestone8-issue41.md) maps R1–R14 and
the three roadmap exits to dated evidence. Criteria 1–4/6 pass their evidence
requirements; criterion 5 retains untested final complete PR CI. M8 is not marked
complete, and measured target misses remain an operational risk.
No production/schema/API/UI/dependency change, application revision inspection,
application migration/cutover, commit or push occurred. Repository/test head
`c3d8e1f52a74` is not evidence of the actual application revision.

## Milestone 8 Issue #40 T10 implementation

Implemented locally on 2026-10-17: cross-feature API-death recovery now completes
through actual worker effects after direct recovery, ambiguous publication and
stream loss. A real-clock poison worker restarts during backoff and preserves
eight attempts, successful-consumer isolation and safe replay. Physical Redis
restart coverage also checks the final durable sink outcome.

Shared gates include CI/discovery/cleanup policy regressions, actual owned
worker/database/service failure cleanup, static checks of the modified harness,
and a required intended-failure Chromium cleanup probe with separate safe
artifacts. Browser cleanup attempts every owned process even if one fails.
Full validation also exposed an existing refresh-accounting test's assumption
that rotations stay within one fixed minute window. Its test-only setup now
establishes a known open window with real Redis time; quotas, Lua, deadlines and
the separate boundary-expiry regression remain intact.
No production business/schema/API/UI/image/dependency change or application
database operation. See [the T10 verification](milestone8/verification-milestone8-issue40.md)
for current commands/results/omissions and [the regression map](testing/milestone8.md).
The full locked-install command passed all ten local gates on Python 3.12 / Node
24: 294 unit, 333 integration, 10 client, 19 component and 29 Chromium cases,
required browser failure cleanup, clean/legacy migrations and image smoke.
The failed auth accounting run and ten passing focused correction/boundary
repetitions remain documented. Criteria 1–5 pass local review; criterion 6 remains
open for final PR CI. #41 freshness/operational evidence and M8 acceptance remain
open. No commit or push has been performed.

## Milestone 8 Issue #39 T9 implementation

On 2026-10-15 (Asia/Bangkok), T9 adds authenticated scoped active-alert and
all-episode history reads under the existing restaurant inventory namespace.
Both use default 20/max 100 `limit`/`offset`, scoped totals and newest opening/UUID
ordering. Live stock and producer episode identity exclude recovered/archived/
superseded alerts without waiting for the worker; history retains opening and
baseline provenance. No new tables or migration.

The inventory page places active alerts above ingredients with collapsible
paginated history. Visible 15-second refresh, local-write/manual refresh and
request fencing preserve editor values/focus and physical-count versions.
Failed reads retain marked stale data with retry; access loss and restaurant
changes clear scoped data. Baselines read “Low when tracking started.”

All six issue criteria passed implementation review. Backend unit passed 282
tests, final integration passed 328 tests with no Alembic model drift, and
backend-static passed. Baseline, frontend tests (10 client/19 component),
frontend-static and production build passed. Two fresh full Chromium runs passed
29 tests each with a real standalone worker; expected-failure cleanup also passed.
The [T9 verification](milestone8/verification-milestone8-issue39.md) records exact
commands, initial failures/corrections, scope and limits. No application migration,
initialization, commit or push. T10/T11, full M8 acceptance and remote CI remain open.

## Milestone 8 Issue #38 T8 implementation

On 2026-10-15 (Asia/Bangkok), T8 adds trusted scoped `initialize` and
`analytics-rebuild` CLI operations with required reason/maintenance attestation.
Initialization atomically seeds analytics revision watermarks, observes suppressed
legacy low-stock baselines, reconstructs alert state and persists database-role
provenance. A scoped marker makes reruns a no-op, including after baseline
resolution. Rebuild preserves events, attempts, replays, receipts and sink/history
records. Existing producer episodes keep their original provenance/eligibility.

Additive revision `c3d8e1f52a74` follows T7 and protects retained maintenance
provenance on downgrade. No application migration or initialization was run.
The [maintenance runbook](runbooks/event-maintenance.md) documents the separate
backup/restore/quiesce/cutover sequence; validation rehearses it only on disposable
legacy data. The final focused suite passed nine cases, including actual worker
startup after baseline and resumed stock writes. Full integration passed 320
tests, unit passed 282, and baseline/static plus clean/seeded migrations passed.
All six issue criteria passed the implementation review; see
[issue #38 verification](milestone8/verification-milestone8-issue38.md) for exact
commands, final-suite differences, failures/corrections and limits. No frontend,
HTTP, dependency or image change. Full M8 acceptance and remote CI remain open.

## Milestone 8 Issue #37 T7 implementation

On 2026-10-15 (Asia/Bangkok), T7 installs alerts-owned episode snapshots and
revisioned current inventory state, plus notifications-owned unique low-stock
outcomes and deduplicated order/menu diagnostic records. Effects, receipts and
delivery success commit together. Both alert event paths and notification stock
checks use inventory's public state/lock interface. Delayed historical events
cannot reopen resolved/superseded state; baseline episodes remain suppressed.
Trusted scoped read and repeatable rebuild hooks prepare T8/T9 integration.

Focused PostgreSQL/Redis verification passed 16 tests, including actual lock-wait
overlap in both stock/stub directions, rollback and real worker death before
commit and after commit/before ACK. Unit verification passed 282 tests; Ruff
lint/format and mypy (159 sources) passed. Full backend integration passed 313
tests with no model drift. Clean/seeded migrations, retained-data guards,
empty T7 downgrade/re-upgrade and baseline checks passed. All six issue criteria
passed this implementation review; commands and limits are recorded in the
[issue #37 report](milestone8/verification-milestone8-issue37.md).
No HTTP/frontend, dependency or runtime image changes, external provider, commit
or push. Independent review and full M8 acceptance remain open.

Application database incident: on 2026-10-14 an ad hoc migration command set only
`TEST_DATABASE_URL`, allowing Alembic's configured `DATABASE_URL` to select the
application database. It advanced from `a936d8e4c021` to additive T7 revision
`b2c7d9a41e63`, creating empty tables without rewriting business data. A read-only
revision check confirmed that result; no downgrade was attempted. The 2026-10-15
continuation used only guarded disposable databases for migration validation and
performed no further application migration. T8 application initialization has
not been run. See the report for the incident and exact verification limits.

## Milestone 8 Issue #36 T6 implementation

On 2026-10-14 (Asia/Bangkok), T6 installs the analytics consumer: completed-order
contributions, deletion revision tombstones and daily completed count/sales by
UTC order creation date. Effects, daily deltas, receipts and delivery success
commit together, using the shared restaurant lock to serialize competing orders.
Dashboard routes continue querying live SQL. Trusted CLI inspection/reconciliation
returns scoped projection rows and SQL discrepancies. The T8 maintenance interface
rebuilds totals from current order/deletion watermarks without deleting receipts
or queued events; combined maintenance operations remain T8.

Additive revision `a936d8e4c021` follows `b8f34c2a91de` and rejects downgrade with
retained projection data. No HTTP API, frontend, dependency or image changes;
no application migration or commit. See [the projection contract](api/analytics-projection.md)
and [issue #36 verification](milestone8/verification-milestone8-issue36.md) for
current commands/results and final acceptance status. Focused final analytics/
transport coverage passed 12 tests with no model drift; unit, static, baseline
and clean/seeded migration gates passed. Final full backend integration passed
297 tests with no model drift; 282 unit tests passed and mypy checked 149 sources.
All five issue #36 criteria passed the implementation agent's acceptance review.
Alert/sink effects remain issue #37; full M8 acceptance remains open.

## Milestone 8 Issue #34 T4 implementation evidence

On 2026-10-12, T4 added `python -m app.worker`, a standalone runtime with a
dedicated bounded Redis pool, PostgreSQL delivery claiming/fencing, one namespaced
Redis Stream, and independent analytics, alerts and notification-sink groups.
The worker validates stream references against typed PostgreSQL facts, keeps
subscribed work unfinished for T5, and recovers claims, pending messages and lost
stream state from PostgreSQL. It does not run migrations or start with FastAPI.
No schema, API, image or dependency changes were made. See the
[event worker runbook](runbooks/event-worker.md), [Redis architecture](architecture/redis.md),
and [event contract](api/events.md).

Initial implementation validation used the available Python 3.13.15 environment:
`backend-unit` passed 270 tests,
`backend-integration` passed 268 tests with no Alembic model drift, and
`backend-static` passed. The worker-focused unit module passed 8 tests. The
integration gate used disposable PostgreSQL 16 and Redis 7 services and cleaned
up its Compose resources. Python 3.12 was unavailable on this host; the initial
sandboxed unit run stalled in an existing async auth socket guard, then the gate
passed outside the restricted process environment. Exact commands, exercised
failure cases and omitted gates are recorded in
[Issue #34 verification](milestone8/verification-milestone8-issue34.md).
Independent review identified F1/F2; implementation follow-up is recorded below
and is awaiting an independent rerun. Full Milestone 8 acceptance remains open.

Follow-up on 2026-10-12 addresses findings F1 and F2 in the independent Issue
#34 review. The worker now retries transient PostgreSQL-read and Redis-XACK
failures for the same still-owned PEL reference with bounded exponential delay;
an ambiguous XACK is reconciled against the PEL before retrying. Repository
worker queries now accept an active `AsyncSession` and stage changes only; the
worker-specific service owns sessions and short transactions. A separate worker
service module also avoids importing producer business models in the standalone
process. Regressions cover transient PostgreSQL read failure, XACK failure before
execution, ambiguous XACK after execution, and caller-owned repository
transactions.

Follow-up validation on the available Python 3.13.15 environment passed
`backend-static` (Ruff, 200 formatted files, mypy on 140 source files),
`backend-unit` (270 tests), and `backend-integration` (272 tests against
disposable PostgreSQL 16 and Redis 7, followed by a clean `alembic check`). The
integration run emitted 807 existing deprecation warnings. The first sandboxed
unit attempt stalled in an existing Windows async auth socket test; the complete
unit gate passed when rerun outside that restricted process environment. No
migration, API, image or dependency changes were required. The independent
reviewer has not rerun the verification after these changes, so Issue #34
acceptance and full Milestone 8 acceptance remain open. Exact follow-up evidence
is appended to the [Issue #34 verification report](milestone8/verification-milestone8-issue34.md).

Milestone 7 measurements and operational/failure evidence are dated 2026-10-10
in [issue #27 verification](milestone7/verification-milestone7-issue27.md).
Catalog/dashboard experiments and full ten-gate local validation passed;
final PR CI remains required. Full milestone acceptance is not yet claimed.

## Milestone 8 Issue #35 T5 implementation

On 2026-10-13, T5 added fixed-registry consumer execution with fenced persisted
attempts and atomic effect/receipt/success transactions, bounded retries and safe
operator status/inspect/replay. The original event and earlier history survive
single-delivery replay; provenance uses PostgreSQL's authenticated session role.
The user agreed that actual analytics/alert/sink handlers remain #36–#37:
unimplemented handlers stay pending without receipts or spent attempts. Started
attempts interrupted by process death count toward the retry limit; observed
shared outages retain diagnostic history while refunding the allowance.

On 2026-10-14 the user confirmed immediate `event_constraint` failure for
integrity violations; serialization/deadlock errors use the retry policy.
Final validation on Linux/Python 3.12.14 passed `backend-unit` (280 tests),
`backend-integration` (286 tests and no Alembic model drift), `backend-static`
(Ruff/mypy) and `baseline` (Compose/dependencies/secret scan). Crash tests kill
actual workers before effect commit and after commit/before ACK; lock barriers
prove duplicate overlap. No implementation policy questions remain open. See
[Issue #35 verification](milestone8/verification-milestone8-issue35.md) and the
[worker runbook](runbooks/event-worker.md). No schema/HTTP API, frontend or runtime
image change, application migration, push or remote CI was performed. Validation
preceded the requested commit on `milestone8/issue35`.
Full M8 acceptance remains open.

## Milestone 8 Issue #33 T3 implementation evidence

On 2026-10-12, T3 integrated order lifecycle/deletion, catalog change and
inventory state/episode event producers into existing business transactions.
Business state, stock ledger, audit, events and fixed delivery fan-out commit
atomically. No-op/status retries and idempotent replays emit no additional event.
Completion and deletion capture authoritative totals, UTC creation timestamps
and revisions; acceptance's stock/order events share command correlation.
Catalog revisions use retained scoped events under the restaurant lock. Legacy
low rows without initialized episodes emit truthful state changes without false
low-stock openings. See [event contracts](api/events.md).

Python 3.12.13 validation passed `backend-unit` (262 tests),
`backend-integration` (257 tests and no Alembic model drift) and `backend-static`
(Ruff lint/format and mypy). Regressions include twelve rollback injections,
locked concurrent catalog edits and a real API killed after commit with Redis
unavailable, leaving complete pending delivery records in PostgreSQL. Earlier
test-fixture failures were corrected before the final passing run. No schema/API
changes or application migration were performed. Worker processing and full M8
acceptance remain later tasks. Exact commands, acceptance mapping and omissions
are in [Issue #33 verification](milestone8/verification-milestone8-issue33.md).

## Milestone 8 Issue #31 T1 implementation evidence

On 2026-10-11, T1 added the eight typed event contracts, fixed subscription
registry, transaction-bound PostgreSQL outbox and delivery/history tables, and
order revision metadata. The API does not emit these events yet; inventory
transition production, Redis publication, and consumers remain later M8 tasks.
`backend-static` passed, the event contract unit module passed (6 tests), the
PostgreSQL integration gate passed (228 tests) with model drift check, and the
clean/seeded `migrations` gate passed, including both downgrade guards. The full
`backend-unit` gate could not complete on this Windows host: its existing
unit-only socket guard blocks in Python's Windows Proactor `socketpair()` during
the first asynchronous auth test. This is a validation limitation, not a claim
that the full unit gate passed. M8 remains in progress; see
[`docs/api/events.md`](api/events.md) for the implemented contract.

Follow-up on 2026-10-11 fixes the Issue #31 P2 contract finding: event payloads
and producer boundaries reject contradictory episode opening/resolution states,
and low-stock opening quantities cannot exceed their thresholds. Legacy low
producer snapshots remain valid without an episode until initialization. The
focused suites passed 34 tests; full `backend-unit` passed 259 tests and
`backend-static` passed using Python 3.12.13 outside the sandbox. Integration
passed 234 tests with no Alembic model drift. The earlier Windows stall is sandbox-dependent in
this run, rather than proof of a current socket-guard defect. See the
[updated Issue #31 report](milestone8/verification-milestone8-issue31.md) for
pre-fix evidence and follow-up results. No schema or application migration is
needed by this fix; full M8 acceptance remains open.

## Milestone 8 Issue #32 T2 implementation evidence

On 2026-10-11, T2 added monotonic inventory state revisions and durable low-stock
episode facts. Manual stock commands and order acceptance call the same
transaction-bound transition writer; episode opening snapshots and one-time
resolution facts are retained independently of ingredient deletion. A partial
unique index prevents multiple open episodes per ingredient, and a database
trigger protects recorded history. The baseline interface records observation
time and notification suppression for later Issue #38 maintenance. No event is
emitted by T2.

The `backend-static` gate passed. The disposable `backend-integration` gate
passed all 234 tests with Alembic model-drift check, and `migrations` passed
clean/seeded upgrades, legacy inventory preservation, and the retained-episode
downgrade guard. The focused transition/event unit modules passed 18 tests. The
full `backend-unit` gate was attempted but remains unverified because the
existing unit-only socket guard stalls at Python's Windows Proactor
`socketpair()` path in the first asynchronous auth test. This is not a full
backend-unit pass. The host ran Python 3.13.15; the supported baseline is Python
3.12. These partial runs do not establish Milestone 8 acceptance. The
application database was not migrated. See the [Issue #32 verification record](milestone8/verification-milestone8-issue32.md) and
[`docs/api/inventory.md`](api/inventory.md).

Milestone 6 verification is dated 2026-10-06 in
[the acceptance review](milestone6/milestone-6-verification.md). The complete local command
passed, and all three roadmap exit criteria were verified with full GitHub CI and
missing/pending/failing/passing enforcement proof. Historical
results below retain their original dates.

Milestone 5 verification is dated 2026-10-05 and recorded below. Milestone 4
PostgreSQL acceptance and live cutover were verified on 2026-10-02. Historical
Milestone 3/schema results are dated below.

Milestone 4 schema/model expansion was verified separately on 2026-10-01.
The new migration was tested in disposable databases only; the application
database was not migrated by that work. See the Milestone 4 section below.

This document describes the repository as it exists. It is not a statement that
roadmap features are complete.

## Repository and runtime baseline

- Backend: FastAPI 0.141.1, SQLAlchemy 2.0.52 async sessions, Alembic 1.19.1.
- Frontend: Next.js 16.3.7, React 19.2.8, TypeScript, and Tailwind CSS 4.
- Database: PostgreSQL 16 in Docker Compose, host port `5433` to container port
  `5432`, with the named volume `postgres_data`.
- Supported baseline: Python 3.12 in documentation and CI; Node.js 24 in CI.
- Earlier audit host: Python 3.13.15, Node.js 24.14.1, npm 11.11.0.
- Milestone 6 validation: isolated Python 3.12.13 environment, Node.js 24.14.1,
  npm 11.11.0; the older developer virtual environment was not replaced.
- Repository instructions live in root `AGENTS.md` and `frontend/AGENTS.md`.

Developer Docker Compose manages PostgreSQL and optional nonpersistent Redis
on loopback port 6379. The independent
`docker-compose.test.yml` adds disposable PostgreSQL/Redis for validation. The API
and frontend run as host processes. Compose credentials are predictable local
development defaults and are not suitable for shared or deployed environments.

## Milestone 6 quality gates — 2026-10-06

`./scripts/validate.ps1` is the full Windows command; Linux/macOS use
`backend/.venv/bin/python scripts/validate.py`. Python 3.12 and Node 24 are the
supported baseline. Dependency locks are installed without rewriting them.
The command runs ten shared local/CI gates, allocates independent services and
databases, and cleans owned resources on success or failure. Partial selectors
are explicitly labelled and do not claim milestone acceptance.

The local full run passed 133 unit, 183 service, 10 client, 12 component and
24 Chromium tests, static checks, migrations, Redis infrastructure checks and
both production builds. [Testing strategy](testing/README.md) links the critical
business/isolation regression map and labelled coverage reports.

The active `main` ruleset requires the GitHub Actions `Milestone 6 acceptance`
aggregate with an up-to-date branch and no bypass actors. Missing/pending/failing
checks disabled ordinary merge on the disposable proof PR; restored passing
checks enabled merge, after which the probe PR was closed without merging.
Evidence is recorded in the [acceptance review](milestone6/milestone-6-verification.md).

Worker/event delivery, retry, duplicate and failure-recovery tests remain deferred
to Milestone 8 under the approved plan. No worker coverage is claimed. Redis
application caching/rate limiting remains Milestone 7; M6 verifies infrastructure.
The application database was not migrated by validation. Earlier milestone
cutover results below are historical, not evidence of an M6 application cutover.

## Configuration

| Component | Variable | Example file |
|---|---|---|
| Backend and Alembic | `DATABASE_URL` | `backend/.env.example` |
| Shared Redis | Secret `REDIS_URL`, `REDIS_OPERATION_BUDGET_MS` (default/maximum 100), `REDIS_MAX_CONNECTIONS` (20), `REDIS_TEST_NAMESPACE` | `backend/.env.example` |
| Backend runtime | `ENVIRONMENT`, `LOG_LEVEL`, `DATABASE_ECHO` | `backend/.env.example` |
| Authentication | Required independent `AUTH_JWT_SECRET`, `AUTH_RATE_LIMIT_SECRET`; trusted origins, cookie security, lifetimes and limits | `backend/.env.example` | <!-- pragma: allowlist secret -->
| Backend tests | `TEST_DATABASE_URL` (database name must end in `_test`) | `backend/.env.example` |
| Frontend | `NEXT_PUBLIC_API_URL`, server-only `API_URL` | `frontend/.env.example` |

Both real local environment files are ignored. The example files contain no
real credentials and remain commit-trackable.

Milestone 7 T3 adds the asynchronous shared Redis adapter through API lifespan,
lazy connections, one total command deadline and safe failure categories. Startup
and `/health` remain independent of Redis. T4 caches
`GET /restaurants/{restaurant_id}/menus` and `GET /menus/{menu_id}/items` after
fresh membership, assignment, resource-scope and capability checks. Payloads use
typed tenant-scoped keys and a 10-second absolute age. Stock, recipe tracking and
availability remain live PostgreSQL reads on every item-list request. T4 evidence
is dated 2026-10-08: the explicit `backend-unit` gate passed 182 tests,
`backend-integration` passed 197 tests using disposable PostgreSQL/Redis, and
`backend-static` passed lint, format and mypy. Regressions cover two organizations,
revoked membership and assignment, deleted resources, cache corruption, live
receipt/waste/count/consumption and recipe changes, authoritative order prices,
and slow/concurrent fill age bounds. These `--no-install` gate runs are partial
repository validation, not full Milestone 7 acceptance. T4 adds no schema
migration. T5 invalidates only affected menu-list and item-list keys after the
service-owned PostgreSQL transaction commits. Redis invalidation failures are
logged safely and do not fail or roll back committed catalog writes; recipe and
stock changes need no invalidation because those fields are read live. Issue #24
replaces runtime PostgreSQL limiter writes with atomic Redis login admission and
failure accounting plus separately accepted refresh accounting. The limiter
table/history and PostgreSQL sessions remain in place. Stricter bounded local
fallback and controlled recovery are wired without database shadow counters;
issue #25 now hardens recovery/finalization and verifies physical Redis
outage/restart, two API processes, flapping, bounded memory and process restart
loss under approved revision 13. On 2026-10-10, baseline, 210 unit tests,
221 PostgreSQL/Redis integration tests, Ruff, format and mypy passed; model drift
was absent. The isolated production frontend build and all 24 Chromium journeys
also passed. These are partial repository gates, not full Milestone 7 acceptance.
See [issue 25 evidence](milestone7/verification-milestone7-issue25.md), including
the reproducible local allocation measurement and deployment-sizing limits.
See [issue 23 verification](milestone7/verification-milestone7-issue23.md) and
[issue 24 evidence](milestone7/verification-milestone7-issue24.md).
See [Redis infrastructure](architecture/redis.md).
T3 verification on 2026-10-07 passed baseline/static, 169 unit tests, 189
integration tests, image smoke and 24 browser journeys; owned cleanup passed on
success and injected failure. See [issue 21 evidence](milestone7/verification-milestone7-issue21.md).
This does not establish full Milestone 7 acceptance.

Issue #26 pre-commit verification on 2026-10-10 passed the complete ten-gate
local command with locked installation: 210 backend unit, 223 PostgreSQL/Redis
integration, 22 frontend and 26 Chromium tests, static checks, both production
build gates, clean/legacy migrations and image startup without migrations.
Existing regressions were reused and missing browser/race coverage was added.
Injected service/browser failure cleanup passed. No production/API/schema changes
or application database migration were made. Remote PR CI on the final changes
remains required; issue #26 and full Milestone 7 acceptance are not complete.
See [issue 26 evidence](milestone7/verification-milestone7-issue26.md).

Issue #27 measurement evidence (2026-10-10) reuses the corrected original
uncached artifact and records complete cold/warm/current-control captures
(48,000 attempts each), plus physical outage/restart captures (18,000 each).
Cold has one transport error/unknown SQL observation; the other catalog captures
have zero request errors. Warm SQL rates fall by approximately 8.3–16.6%, while
historical-baseline median P95s regress 14.0–90.2%. The matched current control
shows mixed differences and substantial repetition variation, so a consistent
latency speedup is not established. All raw data, observer changes and failed
attempts are disclosed in [issue 27 evidence](milestone7/verification-milestone7-issue27.md),
[measurements](milestone7/performance-milestone7.md) and
[current control](milestone7/performance-milestone7-control.md).
The [catalog contract](api/catalog-cache.md) and [Redis runbook](runbooks/redis-cache.md)
document lookup age, post-commit invalidation, live stock/access, fallback,
limiter accounting/recovery, memory and process/restart limitations.

GitHub #26 is closed and its starting revision `4ff9aee` passed all ten push-CI
jobs and `Milestone 6 acceptance` in [run 38034397930](https://github.com/ShinningF1eld/RestaurantOS/actions/runs/38034397930).
Its explicit PR-CI verification remains pending; a closed issue/passing push
does not establish that requirement. Issue #27 dashboard live/prototype captures
passed (12,000 attempts each, zero errors), with approximately 40% fewer prototype
queries but mixed latency results. The real Owner-authorized delete probe proved
immediate live visibility versus stale prototype values until expiry, with Manager
denial, unchanged stock and a transactional audit; production caching is deferred.
Failure-cleanup probes passed. Full ten-gate local validation with locked
installation passed: 225 backend unit, 223 PostgreSQL/Redis integration, 22
frontend and 26 Chromium tests, static/build, migrations and image checks.
Final PR evidence remains pending, so full milestone acceptance is not claimed.
No production behavior, schema, dependencies or
application database migration change for these measurements.

## Database schema and migrations

The current models and tables are:

| Entity | Primary key | Important relationships/fields |
|---|---|---|
| Restaurant | `id` | Belongs to exactly one organization; has menus and orders |
| Menu | `menu_id` | Belongs to a restaurant; has menu items |
| MenuItem | `menu_item_id` | Belongs to a menu; numeric price; availability and explicit inventory-tracking flags |
| RecipeComponent | `id` | Unique menu item/ingredient pair; positive base-unit quantity per portion |
| Order | `order_id` | Belongs to a restaurant; controlled lifecycle and payment status; subtotal/total; explicit inventory-processing flag |
| OrderSubmission | `id` | Restaurant/key uniqueness; request fingerprint and original creation response snapshot |
| OrderItem | `order_item_id` | Belongs to an order; nullable catalog reference plus immutable name, price, and line-total snapshots |
| User | UUID `id` | Normalized unique email, Argon2id hash, active/disabled status |
| AuthSession | UUID `id` | User, absolute expiry, family revocation |
| RefreshToken | UUID `id` | Token digest, family, consumed history and successor |
| RateLimitBucket | Key digest + window start | Retained PostgreSQL limiter history; runtime limits use Redis/local state |
| Organization | UUID `id` | Unique generated display number and slug; active/archived status |
| Membership | UUID `id` | Unique user; one organization; OWNER/MANAGER/EMPLOYEE; active/revoked |
| RestaurantAssignment | `membership_id` + `restaurant_id` | Membership and restaurant must belong to the same organization |
| AuditEntry | UUID `id` | Organization-scoped safe mutation facts; Owner-only inspection |
| InventoryIngredient | `id` | Restaurant-scoped name, base unit, reorder threshold, active/archive state, and monotonic `state_revision` |
| InventoryBalance | `ingredient_id` | Current nonnegative quantity and optimistic stock version |
| InventoryMovement | `id` | Opening, receipt, waste, count or consumption delta; balance snapshot, actor, reason; manual idempotency or order reference |
| InventoryLowStockEpisode | UUID `episode_id` | Immutable opening snapshot and one-time resolution facts, including organization/restaurant scope and operation provenance; retained across ingredient deletion |

Alembic has one linear chain:

```text
9007636220c5 -> 694f7189fe51 -> 2d7747d9f5b1 -> 4a1e9a2dc8e4 -> 72bd03a1f901 -> 83c7e1b4a902 -> 94d8f2c5b013 -> b37a6d91e204 -> c48b7e02f315 -> d57c8f13a426 -> e68d9a24b537 -> c61a0f3d9e42 -> b8f34c2a91de (repository head)
```

The existing application database is currently verified at
`c48b7e02f315`. Recipe and order revisions remain unapplied there; they were
checked against disposable databases. Run `alembic upgrade head` during deployment
before serving this version. Verification does not modify application data.

At Milestone 3, the existing local database was verified at its head and `alembic check` reported
no model drift. A separately named empty local database was upgraded through all
five revisions to head, checked for drift, and removed. CI also performs the
zero-to-head upgrade against a clean PostgreSQL service before integration tests.

Known deferred data-model work includes explicit currency and restaurant
timezone fields, database-level status constraints, and broader restaurant/menu
deletion policies. Milestone 1 preserves ordered-item history and centralizes
status transitions in the application.

Catalog price hardening adds revision `b37a6d91e204` after the previously
verified Milestone 4 head and has been applied to the existing application
database. Menu-item create/update inputs and service calls accept
only finite prices from `0` through `99999999.99`, with at most two meaningful
decimal places (trailing zeros are allowed). Invalid API prices return 422
instead of being rounded or overflowing the database column. The new database
constraint rejects negative and non-finite stored prices; PostgreSQL's existing
`NUMERIC(10,2)` still rounds direct SQL inputs with fractional cents, so importers
must use the service validation too. Run `alembic upgrade head` when deploying
this change. If existing prices violate the constraint, the migration fails
without rewriting them; review and correct those values before retrying.

## Backend endpoint inventory

There are 36 protected business endpoints, four authentication endpoints and
three utility endpoints. `/api/test-db` requires authentication and returns 404
in production. Public health/probe responses and API docs contain no business data.

| Area | Methods and paths |
|---|---|
| Restaurants | `POST/GET /api/restaurants`; `GET/PUT/DELETE /api/restaurants/{restaurant_id}` |
| Menus | `POST/GET /restaurants/{restaurant_id}/menus`; `GET/PUT/DELETE /menus/{menu_id}` |
| Menu items | `POST/GET /menus/{menu_id}/items`; `GET/PUT/DELETE /menu-items/{menu_item_id}` |
| Recipes | `GET/PUT /menu-items/{menu_item_id}/recipe` |
| Orders | `POST/GET /api/restaurants/{restaurant_id}/orders`; `GET/PUT/DELETE /api/orders/{order_id}` |
| Analytics | `GET /api/restaurants/{restaurant_id}/analytics/dashboard` |
| Tenancy | `GET /api/access`; `POST /api/organizations`; `GET /api/organization`; `GET/POST /api/memberships`; `PUT/DELETE /api/memberships/{membership_id}` |
| Audit | `GET /api/audit` |
| Inventory | `GET/POST /api/restaurants/{restaurant_id}/inventory/ingredients`; `PUT /api/restaurants/{restaurant_id}/inventory/ingredients/{ingredient_id}`; `POST/GET /api/restaurants/{restaurant_id}/inventory/ingredients/{ingredient_id}/movements` |
| Authentication | `POST /auth/login`; `POST /auth/refresh`; `POST /auth/logout`; `GET /auth/me` |
| Utility | `GET /health`; `GET /api/test`; `GET /api/test-db` |

The current prefixes are intentionally documented, not endorsed: menu routes
are unprefixed while other business routes use `/api`, and no route uses the
roadmap's target `/api/v1` convention.

## Frontend route inventory

- `/`
- `/login`
- `/session/renew`
- `/dashboard/restaurants`
- `/restaurants/[restaurant_id]/dashboard`
- `/restaurants/[restaurant_id]/orders`
- `/restaurants/[restaurant_id]/menu`
- `/restaurants/[restaurant_id]/menu/[menu_id]`
- `/restaurants/[restaurant_id]/inventory`
- `/restaurants/[restaurant_id]/employees`

Restaurant CRUD, menu CRUD, menu-item CRUD, multi-item order entry, paginated
order listing/status actions, dashboard metrics, and ledger-backed ingredient
inventory are present. The restaurant workspace has route-level `loading.tsx`,
`error.tsx`, and `not-found.tsx` boundaries. Staff access uses the real Owner
membership administration API. Controls/navigation reflect capabilities.

The shared restaurant navigation still links to nonexistent `tables` and
`settings` routes, and the root page shows hardcoded operational figures. These
are later product gaps; the restaurant workspace itself now surfaces not-found
and API failures instead of substituting mock data.

## Core request flows

### Catalog management

The browser usually uses small modules under `frontend/lib/api` and
`NEXT_PUBLIC_API_URL` to call FastAPI through the shared credentialed browser
transport. Server-rendered pages use a separate server-only transport forwarding
only the access cookie. The root-page connectivity probe is an
exception: it hardcodes `http://localhost:8000/api/test`. Router handlers
translate HTTP schemas into typed commands and delegate to restaurant/catalog
application services. Services own explicit transaction contexts and focused
repositories contain the SQLAlchemy queries without committing.

Frontend contracts are handwritten and have verified drift: Restaurant address
and phone are non-null strings and response timestamps are omitted in the
frontend type, while the backend permits nulls and returns timestamps. Menu-item
price is a JavaScript `number` in the frontend but a Pydantic `Decimal` in the
backend.

### Order creation

The backend accepts one or more menu-item IDs and quantities, scopes menu items
to the restaurant, rejects unavailable items, reads prices from PostgreSQL,
calculates totals, snapshots item names/prices, and commits the order and items
together. Framework-independent domain functions control lifecycle and payment
rules, while the order service owns the transaction and repositories own
explicit persistence queries. Orders carry a basic payment status, and
restaurant order lists are paginated. The
frontend exposes order entry and sequential kitchen/status actions.

### Analytics

The dashboard endpoint counts only orders whose status is `COMPLETED`.
It returns daily sales/orders, average order value, a seven-day graph, and top
items. Calculations currently use host-local dates and order creation time,
rather than restaurant timezone and completion time. The router delegates to a
typed analytics service and focused read repository.

### Session, errors, and logging

The request dependency owns async-session lifetime and defensively rolls back
unfinished work. Write services own successful transaction boundaries;
repositories never commit or roll back. Domain/application failures use typed
exceptions mapped by one HTTP adapter while preserving the existing
`{"detail": ...}` response contract. Structured JSON logging includes request
method, path, status, duration, and the validated/generated request ID returned
in `X-Request-ID`.

## Quality baseline

The repository now defines these local and CI gates:

```text
docker compose config --quiet
python -m pip check
detect-secrets-hook --baseline .secrets.baseline <repository files>
python -m ruff check app tests
python -m mypy app
python -m pytest
python -m alembic upgrade head       # clean CI database
python -m alembic check
npm run lint
npm run typecheck
npm run build
python scripts/run-browser-tests.py # from root, with built frontend and isolated DB
```

Mypy now checks the full backend application. Important core, domain,
repository, schema, service, and HTTP-adapter modules additionally disallow
untyped function definitions.

### Historical reproduced results (Milestones 0–2, 2026-09-16)

| Command/check | Reproduced result |
|---|---|
| `./scripts/validate.ps1` | Passed locally on Windows, including every configured local gate |
| `docker compose config --quiet` | Passed |
| `python -m pip check` | Passed; no broken requirements |
| `detect-secrets-hook --baseline .secrets.baseline ...` | Passed over tracked and untracked candidate files; two Alembic revision IDs are audited false positives |
| `python -m ruff check app tests` | Passed |
| `python -m mypy app` | Passed; 41 source files |
| `python -m pytest` | Passed; 56 tests including domain, service, transaction, characterization, analytics, and the Milestone 1 critical flow |
| Existing DB `alembic current` and `alembic check` | Passed at `4a1e9a2dc8e4 (head)` with no model drift |
| Empty temporary DB `alembic upgrade head`, `current`, and `check` | Passed through all four revisions; temporary database removed afterward |
| `npm run lint` | Passed |
| `npm run typecheck` | Passed after Next.js route type generation |
| `npm run build` | Passed; production build generated all current routes |
| GitHub Actions workflow | Passed after the Milestone 0 baseline commit |

Milestone 0 is complete: setup and validation are documented, local validation
passes, tracked files pass secret scanning, the schema and endpoint inventory is
recorded, and GitHub Actions reproduced the checks with clean service state.

## Milestone 1 completion evidence

Milestone 1 is complete. The PostgreSQL integration flow creates restaurants,
menus and items, rejects cross-restaurant and unavailable items, proves that
client-supplied prices do not affect totals, verifies lifecycle transitions and
payment status, completes a sale, preserves history after catalog deactivation,
and verifies completed-only dashboard revenue and top items. The same test
confirms cancelled tickets do not contribute revenue.

Local validation passed Ruff, full-app mypy, PostgreSQL-backed pytest, Alembic
upgrade/drift checks, secret scanning, ESLint, TypeScript, and the Next.js
production build. A separately named empty PostgreSQL database was migrated
from zero through `4a1e9a2dc8e4` and removed after verification. OpenAPI was
inspected for the order create request, paginated response, payment status, and
nullable historical catalog reference.

At Milestone 1 completion, authentication, multi-tenancy, inventory, events, currency/timezone modeling,
and production payment integration are
intentionally deferred to later milestones.

That historical Milestone 1 workflow was an unauthenticated local-development
flow. Milestone 3 added authentication; Milestone 4 now enforces tenant isolation
and RBAC. Milestone 5 adds ingredient inventory, recipes and transactional order
consumption. Events and provider integration remain future work.

## Milestone 2 completion evidence

Milestone 2 is complete. Restaurant, menu, menu-item, order, and analytics
routers now delegate to typed application services and focused repositories.
Order lifecycle/payment rules are framework-independent and directly unit
tested. All critical writes use explicit service-owned transactions, and
database-backed tests verify rollback of a partially applied order update.

Typed settings are shared by the API and Alembic. SQL echo is configurable and
off by default. Domain errors have centralized HTTP mapping, and structured
request logs carry the same request ID returned to clients. ORM declarations
use SQLAlchemy 2 typed mappings while API schemas remain separate.

The isolated PostgreSQL test harness refuses database names without a `_test`
suffix. The final lead review passed Ruff, full-app mypy, 56 backend tests,
Alembic drift detection, frontend ESLint and TypeScript, and the Next.js
production build. No schema migration or public API route/schema change was
introduced.

## Milestone 3 completion evidence

Milestone 3 is complete locally on 2026-09-30. Two GPT-6.1 Sol agents at medium
reasoning implemented backend and test work; the lead integrated the frontend,
reviewed the code, corrected findings, and ran the combined verification.

Authentication is the first feature-first module under `app/modules/auth`.
The service/domain/repository responsibilities from Milestone 2 remain intact.
Legacy catalog, order and analytics folders are intentionally unchanged.

| Roadmap exit criterion | Verified evidence |
|---|---|
| Protected routes require authentication | Real HTTP tests enumerate all business operations and reject anonymous access; authenticated catalog/order transaction and sale regressions pass. |
| Browser refresh preserves a valid session safely | Chromium verifies reload, expired-access SSR deep-link renewal, one rotation across concurrent tabs, HttpOnly cookies and absence of tokens from browser storage/HTML. |
| Happy path and abuse cases covered | Generic login failures, disabled users, JWT claim/signature/expiry checks, refresh replay committing family revocation, rotation/logout/disable races, atomic rollback, CSRF/CORS, rate limits and storage-outage failures pass. |

Reproduced validation (Windows; Python 3.13.15, Node 24; CI targets Python 3.12):

| Command | Result |
|---|---|
| `npm run build` in frontend | Passed on patched Next.js 16.3.7 |
| `./scripts/validate.ps1 -SkipBuild` from root, immediately after the current build | Passed all remaining gates, including Compose, pip check, candidate-file secret scan, Ruff, mypy (60 sources), application/test DB migrations, model drift, pytest, ESLint, TypeScript and real browser tests |
| Backend pytest in that validation | 147 passed; 57 existing deprecation warnings |
| Browser suite via `scripts/run-browser-tests.py` in that validation | 12 passed against real FastAPI/PostgreSQL and production Next.js with Chromium |
| `python scripts/check-auth-migration.py` using the backend venv and `TEST_DATABASE_URL` | Clean-to-head and previous-head upgrade passed; auth downgrade/re-upgrade on disposable data preserved restaurant/order/name/price history; no model drift |
| `npm audit fix` after patch dependency updates | Reported zero known vulnerabilities |

The full validation uses an explicit isolated `TEST_DATABASE_URL` ending in
`_test`. Browser runs fail clearly if ports are occupied or database setup is
unavailable. Temporary migration databases were dropped after verification.
The existing application DB was upgraded additively to `72bd03a1f901`; its
restaurant/order data was not rewritten. Local secrets were initialized in the
ignored `.env` without printing or replacing existing values. No default account
was created: operators provision their own password using the documented CLI.

Lead review fixed an access-expiry response clearing the usable refresh cookie,
a redundant migration constraint that caused model drift, per-call password
limiter allocation, malformed JWT claim handling, and credential-bearing CLI
validation errors. Browser verification additionally prevented repeated automatic
refresh after a failed/ambiguous rotation. Tests exercise real auth dependencies;
there is no production bypass flag.

Remaining boundaries and limitations:

- At Milestone 3 completion, provisioned accounts shared the workspace. Milestone 4
  now enforces organization authorization and roles; public registration remains
  unimplemented.
- Production requires a same-host HTTPS frontend/API gateway; hosting/deployment
  has not been implemented or verified. Local Chromium is verified, other browser
  engines are not. Browsers without Web Locks require re-login at expiry.
- A lost refresh response can require re-login. Fixed-window auth limits can
  burst at a boundary; Redis migration and measured tuning remain future work.
- Existing naive-UTC ORM timestamp and Starlette TestClient deprecations remain.
  A cancelled Next.js streamed navigation logged a destination-stream-close
  diagnostic during browser testing; all browser assertions passed.
- GitHub Actions definitions include a separate real-browser job, but were not
  executed remotely because this work is intentionally not pushed.

See [authentication operations](runbooks/authentication.md),
[API contract](api/authentication.md), [feature module ADR](adr/0002-feature-modules.md)
and [session ADR](adr/0003-authentication-sessions.md).

## Milestone 4 completion evidence

The schema-only slice adds Organization, Membership, RestaurantAssignment and
AuditEntry models in new tenancy/audit feature modules, using the shared Base.
Revision `83c7e1b4a902` extends `72bd03a1f901`, adds the nullable restaurant
organization FK, and backfills legacy restaurants into a named development
organization. Composite FKs reject cross-organization assignments and audit
restaurant links. Membership roles are exactly OWNER, MANAGER and EMPLOYEE;
EMPLOYEE receives the planned kitchen permissions in the completed slice below.

Verified on 2026-10-01: Ruff and full-backend mypy (68 sources), 163 PostgreSQL
backend tests including 16 new schema tests, clean/previous-head migration
upgrades, no model drift, and downgrade/re-upgrade preserving historical orders
and users. Checks ran against newly created disposable databases, which were
removed afterward. No application database upgrade or commit was performed.

Implemented on 2026-10-02: one-organization-per-user uniqueness, non-null
restaurant tenant scope, organization display numbers (development workspace 1),
explicit idempotent legacy Owner bootstrap and authenticated first-Owner creation,
Owner staff administration, fresh membership/assignment checks, centralized
capabilities, scoped repositories and transactional allowlisted audits. Business
implementations now reside in corresponding feature modules. The unused top-level
domain/repository/service/router/schema compatibility folders have been removed.
Role-aware screens include Owner staff administration and Employee
preparation controls without financial/menu/staff mutation controls.

Verified on 2026-10-02 after PostgreSQL recovered:

- All 231 backend tests passed, including 104 database-free unit tests and
  PostgreSQL integration coverage for isolation, assignments, revocation, role
  changes, last-Owner protection, bootstrap and transactional audit rollback.
- All 13 Chromium tests passed against a separate disposable database, including
  real kitchen controls and direct forbidden/mixed writes. Browser findings fixed
  outage messaging and a session-renewal broadcast that reloaded the page during
  a retried write. Renewal now preserves the page; login/logout still coordinate
  identity changes across tabs. The regression asserts one retry and no reload.
- Clean and previous-head migration rehearsals passed with no model drift,
  preserved users/order snapshots, idempotent bootstrap and disposable
  downgrade/re-upgrade. The checker removed its temporary databases.
- Ruff, full-app mypy (98 sources), frontend ESLint, TypeScript and the production
  build passed. Candidate repository files passed secret scanning.
- The live database was backed up, the backup restored and fingerprint-verified
  in a disposable database, and the live database migrated to `94d8f2c5b013`
  with no model drift. Restaurant 1 belongs to organization 1 and the sole
  existing user has an active OWNER membership. Bootstrap ran twice with exactly
  one membership and one bootstrap audit entry. All original account, catalog,
  order and item data was preserved except the new restaurant organization link.
  Restore/browser databases created for verification were removed; the backup
  remains in the ignored `.local-backups` folder.

Milestone 4's exit criteria are verified locally: every business endpoint has an
explicit policy, cross-tenant integration tests cover reads/writes/nested IDs/list
endpoints, and sensitive mutation audits contain safe facts without secrets.
Remote CI was not run. See [role/API policies](api/tenancy.md),
[schema](architecture/tenancy-schema.md) and [cutover runbook](runbooks/tenancy.md).

## Milestone 5 inventory steps 1-3

Milestone 5 steps 1–3 are implemented: inventory includes a restaurant-scoped
ingredient catalog, current balances with stock versions, and a movement ledger for opening
stock, receipts, waste and physical counts. Owners and assigned Managers can
read and manage inventory. The API scopes queries to the caller's organization
and restaurant assignments, audits successful changes, and makes retries
idempotent. Counts reject stale stock versions; ingredients with remaining
stock must be cleared before archiving. The browser page supports ingredient
creation/editing/archive/restore, low-stock status, receipt/waste/count actions,
and paginated movement history.

The full backend suite passed on 2026-10-05: 278 tests, including 11 inventory
unit tests and 12 inventory integration tests. Clean and previous-head
migration upgrades, downgrade/re-upgrade, and Alembic model drift checks passed
on disposable databases; the downgrade/re-upgrade preserved completed-order
snapshots and temporary databases were removed. Frontend ESLint, TypeScript,
production build, candidate-file secret scan and diff checks passed. All 17
Chromium tests passed, including owner inventory lifecycle, retry behavior,
history outage handling and Employee restrictions. Migration
`c48b7e02f315` was also found applied to the existing application database during
the 2026-10-05 follow-up audit, correcting the earlier unapplied-migration note.

The subsequent recipe/order delivery and its verification are recorded below.
Supplier and purchase-order workflows, expiry batches, cross-restaurant transfers,
costing, and automatic unit conversion remain outside this milestone's scope.

## Milestone 5 completion evidence

Milestone 5 is complete for the selected policy, verified on 2026-10-05. Owners
and assigned Managers can create ingredients, receive stock, record waste and
reasoned physical counts, inspect paginated movements, edit menu-item recipes,
and accept orders against real stock. Recipe quantities are positive, unique per
ingredient, restaurant-scoped, and expressed in the ingredient's fixed unit.
Tracking is explicit and defaults to false for existing menu items; enabling it
requires a valid recipe. Unused menu items can be deleted; items with order
history are deactivated to preserve historical references.

Draft creation, draft edits and submission check aggregate ingredient needs
without reserving or deducting stock. Acceptance locks the restaurant, order,
and ingredient balances in a consistent order, records the actual consumption,
advances balance versions, and commits stock, order and audit together.
Preparation, ready and completion do not deduct again. Cancellation **never
returns stock**, including after a recipe change or repeated cancellation.
Legacy orders are explicitly unprocessed and are not consumed retroactively.
Orders with inventory movements cannot be hard-deleted. Manual and automatic
stock writes share the same lock, balance and ledger; stale counts return 409.

Verification results:

- All **309 backend tests** passed against a disposable PostgreSQL database,
  including the existing 278 tests and 31 additional recipe/order cases.
- Two distinct Managers overlapped acceptance of orders when stock could satisfy
  only one: one accepted, one conflicted, and the balance stayed nonnegative.
  Other tests overlap acceptance with receipt, waste, physical count, and recipe
  replacement, and reconcile consumption movements with balances.
- Same-key concurrent creation produces one order and original response;
  different content returns 409. Stock retries remain idempotent. Audit, order,
  movement and balance failures are injected at service flush and database
  constraint writes; all related state rolls back. Database uniqueness rejects
  duplicate consumption.
- All **21 Chromium tests** passed against a separate production Next build and
  disposable API database. Flows include ingredient creation/receiving/waste,
  stale counts, recipe setup and deletion, stock labels, shortage errors,
  acceptance, cancellation after recipe edits, and retry after a lost creation
  response. Recipe desktop and mobile screenshots were visually inspected.
- Clean and inventory-head upgrades through the separate recipe/order revisions,
  Alembic model drift checks, and legacy-only downgrade/re-upgrade passed.
  Existing restaurant, menu, order snapshots, ingredients, balances and ledger
  rows were preserved; legacy items stayed untracked and orders unprocessed.
  Downgrade with consumption and submission history was rejected without
  changing any rows or the schema revision.
- Backend Ruff and mypy, frontend ESLint and TypeScript, production build,
  candidate secret scan and Git diff checks passed. Existing dependency
  deprecation warnings remain. Remote CI was not run by this verification.

The roadmap's exit criteria are met: [the order contract](api/orders.md) documents
transactions and concurrency; consumption is auditable in the movement ledger;
and real PostgreSQL concurrency tests prove the selected locking strategy.
The user's no-restock cancellation policy replaces the earlier proposed
reversal policy, so reversal movements and duplicate-reversal tests do not apply.

Run `backend/.venv/Scripts/python.exe scripts/verify-milestone5.py --tests --browser`
to reproduce the migration, backend and browser verification. The harness removes
its temporary databases and builds and avoids the existing developer servers.
The application database remains at `c48b7e02f315`; the verified additive recipe
and order migrations must be applied with `alembic upgrade head` for deployment.
