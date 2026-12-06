import { describe, expect, it } from "vitest";
import { loginPath, safeReturnPath } from "@/features/auth/paths";

describe("safe authentication return paths", () => {
  it("preserves supported workspace routes and only safe pagination", () => {
    expect(safeReturnPath("/restaurants/17/orders?offset=20&next=https://evil.example")).toBe(
      "/restaurants/17/orders?offset=20",
    );
    expect(loginPath("/restaurants/17/inventory")).toBe(
      "/login?next=%2Frestaurants%2F17%2Finventory",
    );
  });

  it("preserves bounded management report filters through login and renewal", () => {
    const dashboard = "/restaurants/17/dashboard";
    expect(safeReturnPath(dashboard)).toBe(dashboard);
    expect(
      safeReturnPath(
        dashboard +
          "?section=inventory-availability&table=stockout_intervals&ingredient_id=8&period=custom&start_date=2026-11-01&end_date=2026-11-30&offset=25&next=//evil.example",
      ),
    ).toBe(
      dashboard +
        "?period=custom&section=inventory-availability&start_date=2026-11-01&end_date=2026-11-30&table=stockout_intervals&offset=25&ingredient_id=8",
    );
    expect(safeReturnPath(dashboard + "?period=foo&section=elsewhere&item_id=evil")).toBe(
      dashboard,
    );
  });

  it.each([
    "https://evil.example/",
    "//evil.example/",
    "/restaurants/17/settings",
    "/restaurants/17/orders\\\\evil",
  ])("falls back for an unsafe destination: %s", (path) => {
    expect(safeReturnPath(path)).toBe("/dashboard/restaurants");
  });

  it("drops unsupported pagination without rejecting a safe route", () => {
    expect(safeReturnPath("/restaurants/17/orders?offset=-1")).toBe("/restaurants/17/orders");
  });
});
