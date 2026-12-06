# Analytics interval coverage cutover

Perform the procedure on each branch after a disposable backup and restore
rehearsal. Identify the actual application database and revision using
`alembic current` from `backend/`. Follow the existing backup and restore
procedure and verify the backup against a separately restored database.
[Event maintenance](event-maintenance.md)

1. Quiesce old catalog, inventory and order writers and stop the worker during
   the maintenance window. Confirm that no older writer can commit after coverage
   starts. Apply the Alembic upgrade explicitly. Verify one head and run
   `alembic check` against the restored rehearsal database.
2. Verify the organization/restaurant pair, then run the command from `backend/`
   with trusted database credentials and a recorded reason.

   ```text
   python -m app.modules.events.cli analytics-init-coverage --organization-id <uuid> --restaurant-id <id> --maintenance-confirmed --reason "<maintenance record>"
   ```

3. Verify the returned coverage timestamp, the coverage row, the current
   staff setting for each extant item and the active-zero ingredients. A zero
   balance observed at cutover opens a baseline episode without increasing
   stockout frequency. An empty branch still has a marker.
4. On interruption, repeat the command for the same verified branch. A committed
   branch preserves its original observation and histories, including intervals
   that later closed. A failed branch leaves no partial marker or intervals.
   Resume only compatible writers after verifying the expected branches.

Before initialization the interval reports show unavailable coverage while
retained sales and ledger movement reports remain usable. A crossing period
reports the observed suffix.

If an incompatible writer ran after start, identify affected scopes and the
earliest verified gap. Suspend affected interval report use while assessing the
impact. Preserve the intervals and evidence. A verified forward repair must
record a new trustworthy boundary before claiming continuous coverage. The
initialization command preserves existing provenance on repeated calls.
Use the approved backup/restore procedure if recovery requires a restore,
and reconcile retained order, ledger, audit and event facts before reopening
writes. A guarded downgrade refuses populated M10 tables or attribution fields.
