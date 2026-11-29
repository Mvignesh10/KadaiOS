import type { InventoryItem, LanguageCode } from './api';
import type { IntelligenceCard } from './intelligence';
import type { BillLine, BusinessTransaction, MoneySummary, Payment, Receipt } from './operations';

export type AssistantLocale = `${LanguageCode}-IN`;
export type VoicePrompt = 'product' | 'quantity' | 'choice' | 'bill_payment' | 'money_payment' | 'category'
  | 'purchase_date' | 'amount' | 'description';

export interface Alias {
  id: number;
  alias: string;
  language: LanguageCode;
  created_at: string | null;
}

type Stock = Pick<InventoryItem, 'product_id' | 'name' | 'unit' | 'available_quantity_milli' | 'is_low_stock' | 'next_expiry_date' | 'is_near_expiry'>;
type Summary = Omit<MoneySummary, 'recent'> & { bill_count: number };

export type VoiceCard =
  | IntelligenceCard
  | { kind: 'bill'; items: (BillLine & { display_name: string })[]; total_paise: number; payment_method: Payment | null }
  | { kind: 'choices'; products: { id: number; name: string }[] }
  | { kind: 'stock'; products: Stock[] }
  | { kind: 'stock_add'; product: Stock; quantity_milli: number; purchase_date: string }
  | ({ kind: 'expense' | 'income'; amount_paise: number; payment_method: Payment; transaction_date: string; description?: string; category?: string })
  | ({ kind: 'summary' } & Summary)
  | { kind: 'history'; entries: BusinessTransaction[] }
  | { kind: 'receipt'; receipt: Receipt; stocks?: Stock[] }
  | { kind: 'alias'; alias: string; product: Stock }
  | { kind: 'aliases'; aliases: Alias[]; product: Stock };

export interface VoiceResponse {
  intent: string;
  status: 'answer' | 'clarify' | 'review' | 'saved' | 'cancelled' | 'error';
  locale: AssistantLocale;
  message: string;
  message_code: string;
  card: VoiceCard | null;
  required: VoicePrompt | null;
  pending_action_id: string | null;
  confirmation_required: boolean;
  error: string | null;
}
