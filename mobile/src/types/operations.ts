import type { InventoryBatch, InventoryItem } from './api';

export type ShopScope = { id: number; is_demo: boolean };
export type Payment = 'cash' | 'upi' | 'credit';
export type Period = 'all' | 'today' | 'week';
export type TransactionKind = 'all' | 'sale' | 'income' | 'expense' | 'inventory';
export type MovementKind = 'opening' | 'purchase' | 'sale' | 'adjustment';
export type AdjustmentReason = 'damage' | 'expired' | 'missing' | 'recount' | 'other';

export interface StockMovement {
  id: number;
  kind: MovementKind;
  reason: AdjustmentReason | null;
  occurred_at: string;
  quantity_delta_milli: number;
  previous_quantity_milli: number | null;
  updated_quantity_milli: number | null;
}

export interface ProductDetails {
  product: InventoryItem;
  batches: InventoryBatch[];
  movements: StockMovement[];
}

export interface BillDraft {
  items: { product_id: number; quantity_milli: number }[];
  payment_method: Payment;
  customer_name: string | null;
}

export interface BillLine {
  product_id: number;
  product_name: string;
  unit: string;
  quantity_milli: number;
  unit_price_paise: number;
  line_total_paise: number;
}

export interface BillQuote {
  items: BillLine[];
  total_paise: number;
  payment_method: Payment;
  customer_name: string | null;
  quote: string;
}

export interface BillSummary {
  id: number;
  description: string;
  occurred_at: string;
  bill_number: string;
  payment_method: Payment | null;
  customer_name: string | null;
  total_paise: number;
}

export interface Receipt extends BillSummary {
  shop_name: string;
  items: BillLine[];
  received_paise: number;
  outstanding_paise: number;
}

export interface BusinessTransaction {
  id: number;
  kind: Exclude<TransactionKind, 'all'>;
  title: string;
  occurred_at: string;
  payment_method: Payment | null;
  amount_paise: number | null;
  quantity_milli: number | null;
  unit: string | null;
  subtype: string | null;
}

export interface MoneySummary {
  business_date: string;
  sales_paise: number;
  received_paise: number;
  spent_paise: number;
  outstanding_paise: number;
  other_income_paise: number;
  net_flow_paise: number;
  recent: BusinessTransaction[];
}
