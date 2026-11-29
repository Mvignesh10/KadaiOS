import type { LanguageCode } from './api';

export interface IntelligenceProduct {
  product_id: number;
  name: string;
  localized_names: Partial<Record<LanguageCode, string>>;
  unit: string;
}

export interface RestockPreferences {
  supplier_days: number;
  buffer_days: number;
  coverage_days: number;
}

export type StockRisk = 'critical' | 'restock_soon' | 'monitor' | 'insufficient_data' | 'healthy';

export interface Forecast extends IntelligenceProduct {
  available_milli: number;
  threshold_milli: number;
  observed_days: number;
  average_daily_milli: number | null;
  days_remaining: number | null;
  reorder_point_milli: number | null;
  recommended_milli: number | null;
  risk: StockRisk;
  warnings: ('near_expiry' | 'unknown_shelf_life' | 'availability_gap' | 'changing_sales')[];
  target_coverage_days: number;
}

export interface StockIntelligence {
  assumptions: RestockPreferences;
  products: Forecast[];
}

export type ExpiryState = 'expired' | 'today' | 'tomorrow' | 'three_days' | 'seven_days' | 'clear' | 'unknown';

export interface ExpiryBatch extends IntelligenceProduct {
  batch_id: number;
  quantity_milli: number;
  purchase_date: string;
  expiry_date: string | null;
  days_until_expiry: number | null;
  state: ExpiryState;
  cost_paise: number | null;
  potential_retail_paise: number | null;
  estimated_unsold_milli: number | null;
  action: 'remove_expired' | 'sell_earliest' | null;
}

export interface ExpirySummary {
  near_expiry_count: number;
  expired_count: number;
  cost_paise: number;
  unknown_cost_count: number;
}

export interface ExpenseCategory {
  category: string;
  amount_paise: number;
}

export interface IntelligencePeriod {
  sales_paise: number;
  bill_count: number;
  average_bill_paise: number | null;
  cash_paise: number;
  upi_paise: number;
  other_income_paise: number;
  expense_paise: number;
  credit_paise: number;
  received_paise: number;
  net_flow_paise: number;
  expense_categories: ExpenseCategory[];
}

export interface ProductPerformance extends IntelligenceProduct {
  sales_paise: number;
  quantity_milli: number;
  bill_count: number;
  selling_days: number;
}

export interface Comparison {
  state: 'no_baseline' | 'insufficient_data' | 'up' | 'down' | 'flat';
  change_pct: number | null;
}

export interface BusinessIntelligence {
  today: IntelligencePeriod;
  week: IntelligencePeriod;
  previous_week: IntelligencePeriod;
  month: IntelligencePeriod;
  observed_days: number;
  sales_comparison: Comparison;
  expense_comparison: Comparison;
  outstanding_paise: number;
  best_products: ProductPerformance[];
  fast_products: ProductPerformance[];
  slow_products: (IntelligenceProduct & { available_milli: number })[];
  sales_categories: { category: string; sales_paise: number }[];
  daily_sales: { date: string; sales_paise: number }[];
}

export type TipCategory = 'expired' | 'expiry' | 'stockout' | 'restock' | 'money_flow'
  | 'credit' | 'expenses' | 'slow' | 'fast' | 'growth' | 'insufficient';

export interface Recommendation {
  id: string;
  category: TipCategory;
  priority: number;
  shop_id: number;
  action: 'remove_expired' | 'sell_earliest' | 'review_purchase' | 'review_money' | 'review_sales';
  evidence: Partial<IntelligenceProduct> & {
    batch_id?: number;
    available_milli?: number;
    average_daily_milli?: number | null;
    days_remaining?: number | null;
    cost_paise?: number | null;
    expiry_date?: string | null;
    amount_paise?: number;
    expense_paise?: number;
    received_paise?: number;
    category?: string;
    observed_days?: number;
    change_pct?: number | null;
  };
  generated_at: string;
}

export interface IntelligenceOverview extends ExpirySummary {
  notification_count: number;
  critical_count: number;
  restock_count: number;
  recommendations: Recommendation[];
}

export type IntelligenceCard =
  | { kind: 'intelligence'; section: 'stock'; forecasts: Forecast[]; assumptions: RestockPreferences }
  | { kind: 'intelligence'; section: 'expiry'; batches: ExpiryBatch[]; expiry: ExpirySummary }
  | { kind: 'intelligence'; section: 'business'; business: BusinessIntelligence }
  | { kind: 'intelligence'; section: 'tips'; recommendations: Recommendation[] };
