import Link from "next/link";

import { periodLabels, reportLink, type ReportSection } from "./filters";
import type { ReportPeriodName } from "@/types/analytics";

export default function ReportControls({
  period,
  start,
  end,
  path,
  section,
}: {
  period: ReportPeriodName;
  start: string;
  end: string;
  path: string;
  section: ReportSection;
}) {
  return (
    <div className="flex flex-wrap items-end gap-3">
      <nav aria-label="Reporting period" className="flex flex-wrap gap-2">
        {(["today", "last_7_complete_days", "last_28_complete_days"] as const).map((value) => (
          <Link
            key={value}
            href={reportLink(path, "", { section, period: value })}
            prefetch={false}
            aria-current={value === period ? "page" : undefined}
            className={`rounded-md border px-3 py-2 text-sm font-medium ${value === period ? "border-slate-950 bg-slate-950 text-white" : "border-slate-300 bg-white text-slate-700"}`}
          >
            {periodLabels[value]}
          </Link>
        ))}
      </nav>
      <form action={path} className="flex flex-wrap items-end gap-2">
        <input type="hidden" name="section" value={section} />
        <input type="hidden" name="period" value="custom" />
        <label className="grid gap-1 text-sm">
          Start date
          <input
            required
            type="date"
            name="start_date"
            defaultValue={start}
            className="rounded border border-slate-300 bg-white px-2 py-1.5"
          />
        </label>
        <label className="grid gap-1 text-sm">
          End date
          <input
            required
            type="date"
            name="end_date"
            defaultValue={end}
            className="rounded border border-slate-300 bg-white px-2 py-1.5"
          />
        </label>
        <button className="rounded-md border border-slate-300 bg-white px-3 py-2 text-sm font-medium">
          Apply dates
        </button>
      </form>
    </div>
  );
}
