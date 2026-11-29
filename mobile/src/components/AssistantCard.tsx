import { useRouter } from 'expo-router';
import { useState } from 'react';

import { BusinessTransactions } from '@/components/BusinessTransactions';
import { IntelligenceReply } from '@/components/IntelligenceCards';
import {
  BusinessCard, BusinessFeedback, BusinessHeading, BusinessLine, expenseKeys, lookup, payKeys, useBusinessFormat,
} from '@/components/BusinessUI';
import { PrimaryButton, SecondaryButton } from '@/components/ui/buttons';
import { TextInput } from '@/components/ui/fields';
import type { LanguageCode } from '@/types/api';
import type { VoiceCard } from '@/types/voice';

export function AssistantCard({ card, language, busy, select, teach, remove }: {
  card: VoiceCard; language: LanguageCode; busy: boolean;
  select: (product: number) => void;
  teach: (product: number, alias: string) => void;
  remove: (product: number, alias: number) => void;
}) {
  const router = useRouter();
  const { t, money, number, unit, date } = useBusinessFormat(language);
  const [nickname, setNickname] = useState('');
  const [removing, setRemoving] = useState<number>();
  const qty = (amount: number, code: string) => `${number(amount / 1000)} ${unit(code)}`;

  if (card.kind === 'intelligence') return <IntelligenceReply card={card} language={language} />;
  if (card.kind === 'choices') {
    return <BusinessCard tone="info">
      {card.products.map((product) =>
        <SecondaryButton key={product.id} label={product.name} disabled={busy} onPress={() => select(product.id)} />)}
    </BusinessCard>;
  }
  if (card.kind === 'bill') {
    return <BusinessCard tone="info">
      <BusinessHeading>{t('ops.billPreview')}</BusinessHeading>
      {card.items.map((item) =>
        <BusinessLine key={item.product_id} label={`${item.display_name} · ${qty(item.quantity_milli, item.unit)}`}
          value={`${money(item.unit_price_paise)} × ${number(item.quantity_milli / 1000)} = ${money(item.line_total_paise)}`} />)}
      <BusinessLine label={t('ops.total')} value={money(card.total_paise)} />
      {card.payment_method && <BusinessLine label={t('ops.payment')} value={t(payKeys[card.payment_method])} />}
    </BusinessCard>;
  }
  if (card.kind === 'stock') {
    if (!card.products.length) return <BusinessFeedback empty />;
    return <BusinessCard tone="info">
      {card.products.map((product) => <BusinessCard key={product.product_id}>
        <BusinessLine label={product.name} value={qty(product.available_quantity_milli, product.unit)} />
        {product.is_low_stock && <BusinessLine label={t(product.available_quantity_milli ? 'attention.low' : 'attention.out')} value="" />}
        {product.is_near_expiry && product.next_expiry_date && <BusinessLine label={t('attention.near')} value={date(product.next_expiry_date)} />}
      </BusinessCard>)}
    </BusinessCard>;
  }
  if (card.kind === 'stock_add') {
    return <BusinessCard tone="info">
      <BusinessHeading>{card.product.name}</BusinessHeading>
      <BusinessLine label={t('ops.quantity')} value={qty(card.quantity_milli, card.product.unit)} />
      <BusinessLine label={t('ops.purchaseDate')} value={date(card.purchase_date)} />
    </BusinessCard>;
  }
  if (card.kind === 'expense' || card.kind === 'income') {
    const category = card.category && lookup(expenseKeys, card.category);
    return <BusinessCard tone={card.kind === 'expense' ? 'warning' : 'success'}>
      <BusinessHeading>{t(card.kind === 'expense' ? 'ops.recordExpense' : 'ops.recordIncome')}</BusinessHeading>
      <BusinessLine label={t('ops.amount')} value={money(card.amount_paise)} />
      {!!category && <BusinessLine label={t('ops.category')} value={t(category)} />}
      {card.description && <BusinessLine label={t('ops.description')} value={card.description} />}
      <BusinessLine label={t('ops.date')} value={date(card.transaction_date)} />
      <BusinessLine label={t('ops.payment')} value={t(payKeys[card.payment_method])} />
    </BusinessCard>;
  }
  if (card.kind === 'summary') {
    return <BusinessCard tone="success">
      <BusinessLine label={t('dashboard.sales')} value={money(card.sales_paise)} />
      <BusinessLine label={t('ops.receivedToday')} value={money(card.received_paise)} />
      <BusinessLine label={t('ops.spentToday')} value={money(card.spent_paise)} />
      <BusinessLine label={t('ops.billsToday')} value={number(card.bill_count)} />
      <BusinessLine label={t('ops.outstanding')} value={money(card.outstanding_paise)} />
      <BusinessLine label={t('ops.netFlow')} value={money(card.net_flow_paise)} />
    </BusinessCard>;
  }
  if (card.kind === 'history') {
    return card.entries.length ? <BusinessTransactions entries={card.entries} /> : <BusinessFeedback empty />;
  }
  if (card.kind === 'receipt') {
    return <BusinessCard tone="success">
      <BusinessLine label={t('ops.receipt')} value={card.receipt.bill_number} />
      <BusinessLine label={t('ops.total')} value={money(card.receipt.total_paise)} />
      {card.stocks?.map((product) =>
        <BusinessLine key={product.product_id} label={product.name} value={qty(product.available_quantity_milli, product.unit)} />)}
      <PrimaryButton label={t('assist.openReceipt')} disabled={busy}
        onPress={() => router.push({ pathname: '/receipt', params: { id: card.receipt.id } })} />
    </BusinessCard>;
  }
  if (card.kind === 'alias') {
    return <BusinessCard tone="info"><BusinessLine label={card.product.name} value={card.alias} /></BusinessCard>;
  }
  if (card.kind === 'aliases') {
    return <BusinessCard tone="info">
      <BusinessHeading>{card.product.name}</BusinessHeading>
      {card.aliases.map((entry) => <BusinessCard key={entry.id}>
        <BusinessHeading>{entry.alias}</BusinessHeading>
        <SecondaryButton label={t(removing === entry.id ? 'assist.removeNickname' : 'ops.remove')}
          disabled={busy} onPress={() => {
            if (removing === entry.id) { remove(card.product.product_id, entry.id); setRemoving(undefined); }
            else setRemoving(entry.id);
          }} />
        {removing === entry.id && <SecondaryButton label={t('ops.cancel')} onPress={() => setRemoving(undefined)} />}
      </BusinessCard>)}
      <TextInput label={t('assist.nickname')} value={nickname} onChangeText={setNickname} maxLength={72} editable={!busy} />
      <SecondaryButton label={t('assist.teach')} disabled={busy || nickname.trim().length < 2}
        onPress={() => { teach(card.product.product_id, nickname.trim()); setNickname(''); }} />
    </BusinessCard>;
  }
  return null;
}
