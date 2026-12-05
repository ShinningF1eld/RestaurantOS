import type { ReportPeriodName } from "@/types/analytics";

export const periodLabels: Record<ReportPeriodName, string> = {
  today: "Today",
  last_7_complete_days: "Last 7 complete days",
  last_28_complete_days: "Last 28 complete days",
  custom: "Custom dates",
};

type SearchParams = Record<string, string | string[] | undefined>;

export function overviewQuery(values: SearchParams) {
  const selected = values.period;
  const period =
    typeof selected === "string" && Object.hasOwn(periodLabels, selected)
      ? (selected as ReportPeriodName)
      : "today";
  const start = typeof values.start_date === "string" ? values.start_date : "";
  const end = typeof values.end_date === "string" ? values.end_date : "";
  const query = new URLSearchParams({ period });
  if (period === "custom") {
    query.set("start_date", start);
    query.set("end_date", end);
  }
  return { period, start, end, query };
}

export function reportError(error: { status: number; message: string }) {
  return error.status === 503 ? "The report timed out. Try again." : error.message;
}
