import { useRouter } from 'expo-router';
import { useState } from 'react';

import { BusinessCard, BusinessFeedback, BusinessLine, BusinessPage, BusinessRow, BusinessSelect, payKeys, periodKeys, useBusinessFormat, useBusinessRead } from '@/components/BusinessUI';
import { PrimaryButton, SecondaryButton } from '@/components/ui/buttons';
import { TextInput } from '@/components/ui/fields';
import { useApp } from '@/context/AppContext';
import type { BillSummary, Period, ShopScope } from '@/types/operations';

export default function BillingScreen() {
  const { activeShop } = useApp();
  return activeShop ? <Bills key={activeShop.id} shop={activeShop} /> : null;
}

function Bills({ shop }: { shop: ShopScope }) {
  const router = useRouter();
  const { t, money, time, number } = useBusinessFormat();
  const { dashboard, refreshDashboard } = useApp();
  const [q, setQuery] = useState('');
  const [period, setPeriod] = useState<Period>('all');
  const [offset, setOffset] = useState(0);
  const { result, error, retry } = useBusinessRead<BillSummary[]>(shop, 'sales', { q, period, offset: String(offset) });
  return (
    <BusinessPage title={t('billing.title')} onRefresh={() => { retry(); void refreshDashboard(); }} refreshing={!result && !error}>
      <PrimaryButton label={t('billing.create')} icon="add-outline" onPress={() => router.push('/bill-create')} />
      {dashboard?.shop.id === shop.id && <BusinessCard tone="success">
        <BusinessLine label={t('dashboard.sales')} value={money(dashboard.today_sales_paise)} />
        <BusinessLine label={t('ops.billsToday')} value={number(dashboard.today_bill_count)} />
      </BusinessCard>}
      <TextInput label={t('ops.findBill')} value={q} onChangeText={(value) => { setQuery(value); setOffset(0); }} maxLength={100} />
      <BusinessSelect label={t('ops.period')} keys={periodKeys} value={period} onChange={(value) => { setPeriod(value); setOffset(0); }} />
      {(!result?.length || error) && <BusinessFeedback error={error} retry={retry} empty={!!result} />}
      {result?.map((bill) => <BusinessRow key={bill.id} icon="receipt-outline" tone="success"
        title={bill.bill_number} detail={`${time(bill.occurred_at)} · ${t(bill.payment_method ? payKeys[bill.payment_method] : 'ops.paymentUnknown')}`}
        value={money(bill.total_paise)} onPress={() => router.push({ pathname: '/receipt', params: { id: bill.id } })} />)}
      {offset > 0 && <SecondaryButton label={t('ops.previous')} onPress={() => setOffset(offset - 50)} />}
      {result?.length === 50 && <SecondaryButton label={t('ops.next')} onPress={() => setOffset(offset + 50)} />}
    </BusinessPage>
  );
}
