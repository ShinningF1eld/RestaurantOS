"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";

import { apiFetch } from "@/lib/api/client";
import { ApiError } from "@/lib/api/errors";
import type { DashboardReport } from "@/types/analytics";

import Overview, { ReportDates } from "./Overview";
import { reportError } from "./filters";
import SalesBreakdown from "./SalesBreakdown";
import InventoryView from "./InventoryView";

export type ReportState =
  { report: DashboardReport; error?: never } | { report?: never; error: string };

export default function ReportView({
  endpoint,
  initial,
  path,
  query,
}: {
  endpoint: string;
  initial: ReportState;
  path: string;
  query: string;
}) {
  const router = useRouter();
  const [state, setState] = useState(initial);
  const [pending, setPending] = useState(false);
  const current = useRef<AbortController | null>(null);

  const refresh = useCallback(async () => {
    if (current.current) return;
    const request = new AbortController();
    current.current = request;
    setPending(true);
    try {
      const response = await apiFetch(endpoint, { signal: request.signal });
      const report = (await response.json()) as DashboardReport;
      if (!request.signal.aborted) setState({ report });
    } catch (error) {
      if (request.signal.aborted) return;
      if (error instanceof ApiError && [401, 403, 404].includes(error.status)) {
        setState({ error: "Report access is no longer available." });
        router.refresh();
      } else {
        setState({
          error: error instanceof ApiError ? reportError(error) : "The report could not be loaded.",
        });
      }
    } finally {
      if (current.current === request) {
        current.current = null;
        setPending(false);
      }
    }
  }, [endpoint, router]);

  useEffect(() => {
    const check = () => {
      if (document.visibilityState === "visible") void refresh();
    };
    const timer = window.setInterval(check, 15_000);
    window.addEventListener("focus", check);
    document.addEventListener("visibilitychange", check);
    return () => {
      current.current?.abort();
      current.current = null;
      window.clearInterval(timer);
      window.removeEventListener("focus", check);
      document.removeEventListener("visibilitychange", check);
    };
  }, [refresh]);

  if (!state.report) {
    return (
      <div className="rounded-md border border-slate-200 bg-white p-4" aria-busy={pending}>
        <p role="alert">{state.error}</p>
        <button
          onClick={() => void refresh()}
          disabled={pending}
          className="mt-2 rounded-md border border-slate-300 px-3 py-2 text-sm font-medium"
        >
          {pending ? "Loading report…" : "Retry report"}
        </button>
      </div>
    );
  }

  return (
    <div className="space-y-4" aria-busy={pending}>
      <ReportDates range={state.report.range} />
      {"coverage" in state.report ? (
        <InventoryView report={state.report} path={path} query={query} />
      ) : "table" in state.report ? (
        <SalesBreakdown report={state.report} path={path} query={query} />
      ) : (
        <Overview report={state.report} />
      )}
    </div>
  );
}
