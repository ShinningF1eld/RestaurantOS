import { notFound, redirect } from "next/navigation";

import PageHeader from "@/components/ui/PageHeader";
import { overviewQuery, reportError } from "@/features/analytics/filters";
import ReportControls from "@/features/analytics/ReportControls";
import ReportView, { type ReportState } from "@/features/analytics/ReportView";
import { ApiError, getAccess, getOverviewReport } from "@/lib/api/server";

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
  const { period, start, end, query } = overviewQuery(await searchParams);
  const endpoint = `/api/restaurants/${restaurantId}/analytics/overview?${query}`;
  let initial: ReportState;
  try {
    initial = { report: await getOverviewReport(endpoint) };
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
        description="Order value, completed sales, and cancellations by reporting period."
      />
      <ReportControls
        key={String(query)}
        period={period}
        start={start}
        end={end}
        path={`/restaurants/${restaurantId}/dashboard`}
      />
      <ReportView key={endpoint} endpoint={endpoint} initial={initial} />
    </div>
  );
}
