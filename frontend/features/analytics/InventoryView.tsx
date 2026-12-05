import Link from "next/link";
import type { CoveredWindow, InventoryReport, ManagementMetric } from "@/types/analytics";

import { reportLink } from "./filters";
import { formatCount, MetricValue } from "./Overview";
import { Pagination } from "./SalesBreakdown";

const coverageLabels: Record<CoveredWindow["status"], string> = {
  covered: "Fully covered",
  partial: "Partially covered",
  uncovered: "Before coverage",
  uninitialized: "History has not been initialized",
};
const intervalReasons: Record<string, string> = {
  initial: "Initial zero stock",
  restored: "Restored at zero",
  depleted: "Stock depleted",
  baseline: "Cutover baseline",
  replenished: "Stock replenished",
  archived: "Ingredient archived",
  created: "Item created",
  enabled: "Enabled",
  disabled: "Disabled",
  deactivated: "Deactivated",
  deleted: "Deleted",
};

function local(value: string, timezone: string) {
  return new Date(value).toLocaleString("en-GB", { timeZone: timezone });
}

function duration(value: number | string) {
  return `${formatCount(value)} s`;
}

const quantity = (unit: string) => (value: number | string) => `${value} ${unit}`;

function MetricColumn({
  metric,
  format = duration,
}: {
  metric: ManagementMetric;
  format?: (value: number | string) => string;
}) {
  return (
    <td className="p-2 align-top">
      <MetricValue metric={metric} format={format} />
    </td>
  );
}

export default function InventoryView({
  report,
  path,
  query,
}: {
  report: InventoryReport;
  path: string;
  query: string;
}) {
  const { table, totals, coverage, range } = report;
  const timezone = range.timezone;
  const link = (values: Record<string, string | number | undefined>) =>
    reportLink(path, query, { section: "inventory-availability", ...values });
  const detail = table === "stockout_intervals" || table === "availability_intervals";
  const labels =
    table === "ingredients"
      ? ["Ingredient", "Used", "Waste", "New stockouts", "Stockout time"]
      : table === "availability"
        ? ["Item", "Staff enabled", "Staff disabled"]
        : [
            "Opened",
            "Closed",
            "Origin",
            "Resolution",
            ...(table === "availability_intervals" ? ["Staff setting"] : []),
            "Current time",
            "Comparison time",
          ];

  return (
    <section className="space-y-4 rounded-md border border-slate-200 bg-white p-4">
      <h2 className="text-lg font-semibold">
        {table === "stockout_intervals"
          ? "Stockout history"
          : table === "availability_intervals"
            ? "Staff availability history"
            : "Inventory & Availability"}
      </h2>
      <nav aria-label="Inventory and availability tables" className="flex flex-wrap gap-3 text-sm">
        {(
          [
            ["ingredients", "Ingredients"],
            ["availability", "Staff availability"],
          ] as const
        ).map(([value, label]) => (
          <Link
            key={value}
            href={link({
              table: value,
              item_id: undefined,
              ingredient_id: undefined,
              offset: undefined,
            })}
            prefetch={false}
            className={table === value ? "font-semibold" : "underline"}
            aria-current={table === value ? "page" : undefined}
          >
            {label}
          </Link>
        ))}
      </nav>
      <div className="rounded-md border border-slate-200 bg-stone-50 p-3 text-sm">
        <h3 className="font-medium">Interval coverage</h3>
        {coverage.observed_at && <p>Observation started {local(coverage.observed_at, timezone)}</p>}
        {(
          [
            ["Current", coverage.current],
            ["Comparison", coverage.prior],
          ] as const
        ).map(([label, window]) => (
          <p key={label}>
            {label} · {coverageLabels[window.status]}
            {window.status === "partial" &&
              window.start &&
              window.end &&
              ` · ${local(window.start, timezone)} to ${local(window.end, timezone)}`}
          </p>
        ))}
      </div>
      <dl className="grid gap-3 text-sm sm:grid-cols-3">
        {totals.movements.map((movement) => (
          <div className="rounded-md bg-stone-50 p-3" key={movement.unit}>
            <dt>Usage ({movement.unit})</dt>
            <dd>
              <MetricValue metric={movement.usage} format={quantity(movement.unit)} />
            </dd>
            <dt className="mt-2">Waste ({movement.unit})</dt>
            <dd>
              <MetricValue metric={movement.waste} format={quantity(movement.unit)} />
            </dd>
          </div>
        ))}
        {(
          [
            [totals.stockout_starts, "Total new stockouts", formatCount],
            [totals.stockout_seconds, "Total stockout time", duration],
            [totals.enabled_seconds, "Total enabled time", duration],
            [totals.disabled_seconds, "Total disabled time", duration],
          ] as const
        ).map(
          ([metric, label, format]) =>
            metric && (
              <div className="rounded-md bg-stone-50 p-3" key={label}>
                <dt>{label}</dt>
                <dd>
                  <MetricValue metric={metric} format={format} />
                </dd>
              </div>
            ),
        )}
      </dl>
      {report.rows.length === 0 ? (
        <p className="text-sm">
          {coverage.current.status === "covered"
            ? "No results on this page."
            : "No observed results on this page."}
        </p>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead>
              <tr className="border-b border-slate-200">
                {labels.map((label) => (
                  <th key={label} scope="col" className="p-2">
                    {label}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {report.table === "ingredients" &&
                report.rows.map((row) => (
                  <tr key={row.id} className="border-b border-slate-100">
                    <th scope="row" className="p-2 font-medium">
                      <Link
                        className="underline"
                        prefetch={false}
                        href={link({
                          table: "stockout_intervals",
                          ingredient_id: row.id,
                          offset: undefined,
                        })}
                      >
                        {row.name}
                      </Link>
                    </th>
                    <MetricColumn
                      metric={row.movement.usage}
                      format={quantity(row.movement.unit)}
                    />
                    <MetricColumn
                      metric={row.movement.waste}
                      format={quantity(row.movement.unit)}
                    />
                    <MetricColumn metric={row.stockout_starts} format={formatCount} />
                    <MetricColumn metric={row.stockout_seconds} />
                  </tr>
                ))}
              {report.table === "availability" &&
                report.rows.map((row) => (
                  <tr key={row.id} className="border-b border-slate-100">
                    <th scope="row" className="p-2 font-medium">
                      <Link
                        className="underline"
                        prefetch={false}
                        href={link({
                          table: "availability_intervals",
                          item_id: row.id,
                          offset: undefined,
                        })}
                      >
                        {row.name}
                      </Link>
                    </th>
                    <MetricColumn metric={row.enabled_seconds} />
                    <MetricColumn metric={row.disabled_seconds} />
                  </tr>
                ))}
              {detail &&
                report.rows.map((row) => (
                  <tr key={row.id} className="border-b border-slate-100">
                    <th scope="row" className="p-2 font-medium">
                      {local(row.opened_at, timezone)}
                    </th>
                    <td className="p-2">
                      {row.closed_at ? local(row.closed_at, timezone) : "Open"}
                    </td>
                    <td className="p-2">{intervalReasons[row.opening_reason]}</td>
                    <td className="p-2">
                      {row.closing_reason ? intervalReasons[row.closing_reason] : "—"}
                    </td>
                    {table === "availability_intervals" && (
                      <td className="p-2">{row.enabled ? "Enabled" : "Disabled"}</td>
                    )}
                    <td className="p-2">
                      {row.current_seconds === null ? "Unavailable" : duration(row.current_seconds)}
                    </td>
                    <td className="p-2">
                      {row.prior_seconds === null ? "Unavailable" : duration(row.prior_seconds)}
                    </td>
                  </tr>
                ))}
            </tbody>
          </table>
        </div>
      )}
      <Pagination
        offset={report.offset}
        limit={report.limit}
        total={report.total_rows}
        href={(offset) => link({ offset })}
      />
    </section>
  );
}
