import Link from "next/link";
import { notFound, redirect } from "next/navigation";

import PageHeader from "@/components/ui/PageHeader";
import { reportError, reportLink, reportQuery } from "@/features/analytics/filters";
import ReportControls from "@/features/analytics/ReportControls";
import ReportView, { type ReportState } from "@/features/analytics/ReportView";
import { ApiError, getAccess, getDashboardReport } from "@/lib/api/server";

interface DashboardPageProps {
  params: Promise<{ restaurant_id: string }>;
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}

export default async function DashboardPage({ params, searchParams }: DashboardPageProps) {
  const { restaurant_id } = await params;
  const restaurantId = Number(restaurant_id);
  const access = await getAccess();
  if (!access.capabilities.includes("analytics.read"))
    redirect(`/restaurants/${restaurantId}/orders`);
  const { period, start, end, query, section } = reportQuery(await searchParams);
  const endpoint = `/api/restaurants/${restaurantId}/analytics/${section}?${query}`;
  const path = `/restaurants/${restaurantId}/dashboard`;
  let initial: ReportState;
  try {
    initial = { report: await getDashboardReport(endpoint) };
  } catch (error) {
    if (!(error instanceof ApiError)) throw error;
    if (error.status === 404) notFound();
    if (error.status === 403) redirect(`/restaurants/${restaurantId}/orders`);
    initial = { error: reportError(error) };
  }

  return (
    <div className="space-y-4">
      <PageHeader
        title="Restaurant Overview"
        description="Sales, inventory movements, and staff availability by reporting period."
      />
      <nav
        aria-label="Report sections"
        className="flex flex-wrap gap-4 rounded-md border border-slate-200 bg-white p-3 text-sm"
      >
        {(
          [
            ["overview", "Overview"],
            ["sales-breakdown", "Sales Breakdown"],
            ["inventory-availability", "Inventory & Availability"],
          ] as const
        ).map(([value, label]) => (
          <Link
            key={value}
            href={reportLink(path, String(query), {
              section: value,
              table: undefined,
              offset: undefined,
              item_id: undefined,
              ingredient_id: undefined,
            })}
            prefetch={false}
            aria-current={value === section ? "page" : undefined}
            className={value === section ? "font-semibold" : "underline"}
          >
            {label}
          </Link>
        ))}
      </nav>
      <ReportControls
        key={String(query)}
        period={period}
        start={start}
        end={end}
        path={path}
        section={section}
      />
      <ReportView
        key={endpoint}
        endpoint={endpoint}
        initial={initial}
        path={path}
        query={String(query)}
      />
    </div>
  );
}
