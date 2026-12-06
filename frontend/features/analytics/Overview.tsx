import type {
  ManagementMetric,
  OverviewReport,
  ReportRange,
  ReportWindow,
  SalesBucket,
} from "@/types/analytics";

export const formatMoney = (value: string | number) =>
  Number(value).toLocaleString("th-TH", {
    style: "currency",
    currency: "THB",
    minimumFractionDigits: 2,
  });
export const formatCount = (value: string | number) => Number(value).toLocaleString("en-US");
const formatRate = (value: string | number) => `${value}%`;
const signed = (value: string | number) => `${Number(value) > 0 ? "+" : ""}${value}`;

export function localTime(instant: string, dateOnly = false) {
  const date = instant.slice(0, 10);
  return dateOnly ? date : `${date} ${instant.slice(11, 16)}`;
}

const reasonText: Record<string, string> = {
  no_completed_orders: "No completed orders",
  no_orders: "No non-draft orders",
  refunds_not_recorded: "Refunds are not recorded",
  zero_baseline: "Zero comparison baseline",
  no_line_sales: "No completed line sales",
  coverage_unavailable: "Equivalent coverage unavailable",
};

export function MetricValue({
  metric,
  format,
}: {
  metric: ManagementMetric;
  format: (value: string | number) => string;
}) {
  return (
    <>
      <div className="font-semibold tabular-nums">
        {metric.current === null ? "Unavailable" : format(metric.current)}
      </div>
      <div className="text-xs text-slate-600">
        {metric.current_reason
          ? reasonText[metric.current_reason]
          : metric.prior !== null
            ? `Prior ${format(metric.prior)}`
            : "Prior unavailable"}
      </div>
      {metric.change !== null && (
        <div className="text-xs">
          Change {Number(metric.change) > 0 ? "+" : ""}
          {format(metric.change)}
        </div>
      )}
      {metric.change_percentage_points !== null ? (
        <div className="text-xs">{signed(metric.change_percentage_points)} pp</div>
      ) : metric.change_percent !== null ? (
        <div className="text-xs">{signed(metric.change_percent)}%</div>
      ) : metric.change_percent_reason ? (
        <div className="text-xs text-slate-600">{reasonText[metric.change_percent_reason]}</div>
      ) : metric.change_reason && !metric.current_reason ? (
        <div className="text-xs text-slate-600">{reasonText[metric.change_reason]}</div>
      ) : null}
    </>
  );
}

function windowLabel(window: ReportWindow, hourly: boolean) {
  return `${localTime(window.local_start, !hourly)} to ${localTime(window.local_end, !hourly)} (exclusive)`;
}

export function ReportDates({ range }: { range: ReportRange }) {
  const hourly = range.granularity === "hour";
  const asOf = new Date(range.as_of).toLocaleString("en-GB", { timeZone: range.timezone });
  return (
    <dl className="flex flex-wrap gap-x-7 gap-y-2 rounded-md border border-slate-200 bg-white p-4 text-sm">
      <div>
        <dt className="text-slate-600">Current period</dt>
        <dd>{windowLabel(range.current, hourly)}</dd>
      </div>
      <div>
        <dt className="text-slate-600">Comparison period</dt>
        <dd>{windowLabel(range.prior, hourly)}</dd>
      </div>
      <div>
        <dt className="text-slate-600">Report time</dt>
        <dd>
          {asOf} · {range.timezone} · {range.currency}
        </dd>
      </div>
    </dl>
  );
}

export default function Overview({ report }: { report: OverviewReport }) {
  const metrics = [
    ["Gross order value", report.gross_order_value, formatMoney],
    ["Completed sales", report.completed_sales, formatMoney],
    ["Completed orders", report.completed_orders, formatCount],
    ["Average order value", report.average_order_value, formatMoney],
    ["Cancellation rate", report.cancellation_rate, formatRate],
    ["Refund rate", report.refund_rate, formatRate],
  ] as const;
  const hourly = report.range.granularity === "hour";
  const maxSales = Math.max(
    0,
    ...[...report.current_timeline, ...report.prior_timeline].map((bucket) =>
      Number(bucket.completed_sales),
    ),
  );

  function SalesCell({ bucket }: { bucket: SalesBucket }) {
    const value = Number(bucket.completed_sales);
    return (
      <td className="px-3 py-2 text-right tabular-nums">
        <div>
          {formatMoney(bucket.completed_sales)} · {formatCount(bucket.completed_orders)}
        </div>
        <div
          aria-hidden
          className="mt-1 h-1 rounded-full bg-emerald-800"
          style={{ width: maxSales ? `${(value / maxSales) * 100}%` : 0 }}
        />
      </td>
    );
  }

  return (
    <>
      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
        {metrics.map(([label, metric, format]) => (
          <section key={label} className="rounded-md border border-slate-200 bg-white p-4">
            <h2 className="mb-2 text-sm font-medium text-slate-600">{label}</h2>
            <MetricValue metric={metric} format={format} />
            {label === "Gross order value" && (
              <p className="text-xs text-slate-600">Includes open orders</p>
            )}
            {label === "Cancellation rate" && (
              <p className="text-xs text-slate-600">
                {report.cancelled_orders.current} of {report.non_draft_orders.current} non-draft
                orders
              </p>
            )}
          </section>
        ))}
      </div>
      <section className="overflow-x-auto rounded-md border border-slate-200 bg-white p-4">
        <h2 className="text-lg font-semibold">{hourly ? "Hourly" : "Daily"} completed sales</h2>
        {report.completed_orders.current === 0 && (
          <p className="py-2 text-sm text-slate-600">No completed sales in the current period.</p>
        )}
        {report.current_timeline.length > 0 && (
          <table className="mt-2 w-full text-sm">
            <thead>
              <tr className="border-b border-slate-200 text-left">
                <th scope="col">Current bucket</th>
                <th scope="col" className="px-3 text-right">
                  Sales · orders
                </th>
                <th scope="col">Prior bucket</th>
                <th scope="col" className="px-3 text-right">
                  Sales · orders
                </th>
              </tr>
            </thead>
            <tbody>
              {report.current_timeline.map((current, index) => {
                const prior = report.prior_timeline[index];
                return (
                  <tr key={current.local_start} className="border-b border-slate-100">
                    <th scope="row" className="py-2 text-left font-medium">
                      {localTime(current.local_start, !hourly)} {current.partial ? "(partial)" : ""}
                    </th>
                    <SalesCell bucket={current} />
                    <td>
                      {localTime(prior.local_start, !hourly)} {prior.partial ? "(partial)" : ""}
                    </td>
                    <SalesCell bucket={prior} />
                  </tr>
                );
              })}
            </tbody>
          </table>
        )}
      </section>
    </>
  );
}
