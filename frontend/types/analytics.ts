import type { Money } from "@/types/order";

export interface DashboardMetric {
  value: Money | number;
  change_percent: Money;
}

export interface SalesPoint {
  date: string;
  sales: Money;
  orders: number;
}

export interface TopSellingItem {
  menu_item_id: number;
  name: string;
  quantity_sold: number;
  sales: Money;
}

export interface RestaurantDashboardAnalytics {
  sales: DashboardMetric;
  orders: DashboardMetric;
  average_order: DashboardMetric;
  sales_graph: SalesPoint[];
  top_selling_items: TopSellingItem[];
}

export type ReportPeriodName =
  "today" | "last_7_complete_days" | "last_28_complete_days" | "custom";

export interface ReportWindow {
  local_start: string;
  local_end: string;
  utc_start: string;
  utc_end: string;
}

export interface ReportRange {
  period: ReportPeriodName;
  timezone: string;
  currency: string;
  as_of: string;
  granularity: "hour" | "day";
  current: ReportWindow;
  prior: ReportWindow;
}

export interface ManagementMetric {
  current: Money | number | null;
  prior: Money | number | null;
  change: Money | number | null;
  change_percent: Money | null;
  change_percentage_points: Money | null;
  current_reason: string | null;
  prior_reason: string | null;
  change_reason: string | null;
  change_percent_reason: string | null;
}

export interface SalesBucket {
  local_start: string;
  local_end: string;
  completed_sales: Money;
  completed_orders: number;
  partial: boolean;
}

export interface OverviewReport {
  range: ReportRange;
  gross_order_value: ManagementMetric;
  completed_sales: ManagementMetric;
  completed_orders: ManagementMetric;
  average_order_value: ManagementMetric;
  cancellation_rate: ManagementMetric;
  cancelled_orders: ManagementMetric;
  non_draft_orders: ManagementMetric;
  refund_rate: ManagementMetric;
  current_timeline: SalesBucket[];
  prior_timeline: SalesBucket[];
}
