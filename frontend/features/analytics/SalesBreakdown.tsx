import Link from "next/link";

import type { SalesBreakdownReport } from "@/types/analytics";

import { reportLink } from "./filters";
import { formatCount, formatMoney, MetricValue } from "./Overview";

export function Pagination({
  offset,
  limit,
  total,
  href,
}: {
  offset: number;
  limit: number;
  total: number;
  href: (offset: number) => string;
}) {
  return (
    <nav
      aria-label="Results pages"
      className="flex flex-wrap items-center gap-3 border-t border-slate-200 pt-3 text-sm"
    >
      <span>{formatCount(total)} results</span>
      {offset > 0 && (
        <Link href={href(Math.max(0, offset - limit))} prefetch={false} className="underline">
          Previous page
        </Link>
      )}
      {offset + limit < total && (
        <Link href={href(offset + limit)} prefetch={false} className="underline">
          Next page
        </Link>
      )}
    </nav>
  );
}

export default function SalesBreakdown({
  report,
  path,
  query,
}: {
  report: SalesBreakdownReport;
  path: string;
  query: string;
}) {
  const { table, totals, rows, offset, limit, total_rows: totalRows } = report;
  const href = (next: number) =>
    reportLink(path, query, { section: "sales-breakdown", offset: next });
  return (
    <section className="space-y-4 rounded-md border border-slate-200 bg-white p-4">
      <h2 className="text-lg font-semibold">Sales breakdown</h2>
      <nav aria-label="Sales tables" className="flex gap-3 text-sm">
        {(
          [
            ["items", "Items"],
            ["categories", "Categories"],
          ] as const
        ).map(([value, label]) => (
          <Link
            key={value}
            href={reportLink(path, query, {
              section: "sales-breakdown",
              table: value,
              offset: undefined,
            })}
            prefetch={false}
            aria-current={table === value ? "page" : undefined}
            className={table === value ? "font-semibold" : "underline"}
          >
            {label}
          </Link>
        ))}
      </nav>
      <dl className="grid gap-3 rounded-md bg-stone-50 p-3 text-sm sm:grid-cols-3">
        <div>
          <dt>Completed line sales</dt>
          <dd>
            <MetricValue metric={totals.line_sales} format={formatMoney} />
          </dd>
        </div>
        <div>
          <dt>Quantity sold</dt>
          <dd>
            <MetricValue metric={totals.quantity} format={formatCount} />
          </dd>
        </div>
        <div>
          <dt>Unknown category sales</dt>
          <dd>
            <MetricValue metric={totals.unknown_category_sales} format={formatMoney} />
          </dd>
          {totals.unknown_category_sales_share.current !== null && (
            <dd>{totals.unknown_category_sales_share.current}% of current line sales</dd>
          )}
        </div>
      </dl>
      {[
        totals.line_sales_minus_order_sales.current,
        totals.line_sales_minus_order_sales.prior,
      ].some((value) => value !== null && Number(value) !== 0) && (
        <p role="status" className="text-sm">
          Line sales differ from order totals. Current difference{" "}
          {formatMoney(totals.line_sales_minus_order_sales.current ?? 0)}. Prior difference{" "}
          {formatMoney(totals.line_sales_minus_order_sales.prior ?? 0)}.
        </p>
      )}
      {rows.length === 0 ? (
        <p className="text-sm">No completed sales groups on this page.</p>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead>
              <tr className="border-b border-slate-200">
                <th scope="col">{table === "items" ? "Item" : "Menu category"}</th>
                <th scope="col" className="p-2">
                  Quantity sold
                </th>
                <th scope="col" className="p-2">
                  Sales
                </th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr
                  key={`${row.identity}-${row.id ?? row.label}`}
                  className="border-b border-slate-100"
                >
                  <th scope="row" className="py-2 font-medium">
                    {row.label}
                  </th>
                  <td className="p-2">
                    <MetricValue metric={row.quantity} format={formatCount} />
                  </td>
                  <td className="p-2">
                    <MetricValue metric={row.sales} format={formatMoney} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <Pagination offset={offset} limit={limit} total={totalRows} href={href} />
    </section>
  );
}
