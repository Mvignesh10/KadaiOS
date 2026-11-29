import type { IntelligenceOverview } from './intelligence';

export type LanguageCode = 'ta' | 'en' | 'ml' | 'te' | 'kn' | 'hi';

export interface HealthStatus {
  status: string;
  database: string;
  shops_count: number;
  products_count: number;
  public_demo?: boolean;
}

export interface Shop {
  id: number;
  shop_name: string;
  owner_name: string;
  business_category: string;
  location: string;
  preferred_language: LanguageCode;
  is_demo: boolean;
  created_at: string;
}

export interface CreateShopPayload {
  shop_name: string;
  owner_name: string;
  business_category: string;
  location: string;
  preferred_language: LanguageCode;
  set_active?: boolean;
}

export interface Account {
  user: { id: number; owner_name: string };
  profile: Shop | null;
  preferences: BusinessPreferences | null;
}

export interface BusinessPreferences {
  preferred_language: LanguageCode;
  opens_at: string | null;
  closes_at: string | null;
  neighbourhood_collaboration: boolean;
}

export interface Credentials {
  mobile: string;
  password: string;
}

export interface Product {
  id: number;
  shop_id: number;
  name: string;
  category: string;
  unit: string;
  quantity: number;
  purchase_price: number;
  selling_price: number;
  stock_threshold: number;
  expiry_date: string | null;
  is_low_stock: boolean;
}

export interface InventoryItem {
  product_id: number;
  shop_id: number;
  name: string;
  category: string;
  unit: string;
  barcode: string | null;
  created_at: string;
  purchase_price_paise: number;
  selling_price_paise: number;
  quantity_milli: number;
  available_quantity_milli: number;
  expired_quantity_milli: number;
  low_stock_threshold_milli: number;
  updated_at: string;
  next_expiry_date: string | null;
  is_low_stock: boolean;
  is_near_expiry: boolean;
  archived_at: string | null;
  localized_names: Partial<Record<LanguageCode, string>>;
}

export interface InventoryBatch {
  id: number;
  shop_id: number;
  product_id: number;
  quantity_milli: number;
  purchase_date: string;
  expiry_date: string | null;
  is_expired: boolean;
  purchase_price_paise: number | null;
}

export interface Transaction {
  id: number;
  kind: 'sale' | 'expense' | 'income';
  title: string;
  occurred_at: string;
  amount_paise: number;
}

export interface ActivityItem {
  id: number;
  shop_id: number;
  activity_type: string;
  title: string;
  amount: number | null;
  created_at: string;
}

export interface DashboardProduct {
  id: number;
  name: string;
  unit: string;
  localized_names: Partial<Record<LanguageCode, string>>;
}

export interface DashboardAlert {
  kind: 'out_of_stock' | 'low_stock' | 'near_expiry' | 'expired';
  product: DashboardProduct;
  quantity_milli: number | null;
  days_until_expiry: number | null;
}

export interface DashboardEvent {
  id: number;
  kind: 'sale' | 'expense' | 'income' | 'stock_in' | 'stock_out';
  occurred_at: string;
  title: string | null;
  amount_paise: number | null;
  product: DashboardProduct | null;
  quantity_milli: number | null;
  movement: 'opening' | 'purchase' | 'sale' | 'adjustment' | null;
}

export interface DashboardData {
  intelligence?: IntelligenceOverview;
  shop: Shop;
  shop_name: string;
  business_date: string;
  language_code: LanguageCode;
  language_name: string;
  today_sales: number;
  today_expenses: number;
  today_sales_paise: number;
  today_expenses_paise: number;
  today_received_paise: number;
  outstanding_paise: number;
  today_net_flow_paise: number;
  today_bill_count: number;
  product_count: number;
  available_product_count: number;
  low_stock_count: number;
  out_of_stock_count: number;
  near_expiry_count: number;
  low_stock_alerts: Product[];
  recent_activity: ActivityItem[];
  recent_transactions: Transaction[];
  alerts: DashboardAlert[];
  recent_events: DashboardEvent[];
}

export interface Preferences {
  active_shop_id: number | null;
  preferred_language: LanguageCode;
  preferred_language_name: string;
  onboarding_completed: boolean;
  updated_at: string;
}

export interface PreferencesUpdatePayload {
  active_shop_id?: number;
  preferred_language?: LanguageCode;
  onboarding_completed?: boolean;
}
