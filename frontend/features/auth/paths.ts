import { periodLabels, reportQuery } from "@/features/analytics/filters";

const fallback = "/dashboard/restaurants";

function dashboardSearch(input: URLSearchParams): string {
  const { section, period, start, end, query } = reportQuery(Object.fromEntries(input));
  const result = new URLSearchParams();
  if (Object.hasOwn(periodLabels, input.get("period") ?? "")) result.set("period", period);
  if (section !== "overview") result.set("section", section);
  if (period === "custom") {
    const date = /^\d{4}-\d{2}-\d{2}$/;
    if (date.test(start)) result.set("start_date", start);
    if (date.test(end)) result.set("end_date", end);
  }
  for (const key of ["table", "offset", "ingredient_id", "item_id"] as const) {
    const value = query.get(key);
    if (input.has(key) && value !== null) result.set(key, value);
  }
  return result.size ? `?${result}` : "";
}

/** Only allow known workspace destinations; never navigate to a supplied origin. */
export function safeReturnPath(value: string | null | undefined): string {
  if (!value || /[\\\r\n]/.test(value) || !value.startsWith("/") || value.startsWith("//"))
    return fallback;
  const url = new URL(value, "https://restaurantos.invalid");
  if (url.origin !== "https://restaurantos.invalid") return fallback;
  if (
    url.pathname !== fallback &&
    !/^\/restaurants\/\d+\/(dashboard|orders|menu(?:\/\d+)?|inventory|employees)$/.test(
      url.pathname,
    )
  )
    return fallback;
  if (url.pathname.endsWith("/dashboard")) return url.pathname + dashboardSearch(url.searchParams);
  // Keep only pagination on other workspace routes.
  const offset = url.searchParams.get("offset");
  return url.pathname + (offset && /^\d+$/.test(offset) ? `?offset=${offset}` : "");
}

export function loginPath(next: string): string {
  return `/login?next=${encodeURIComponent(safeReturnPath(next))}`;
}
