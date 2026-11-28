import { useLocalSearchParams, useRouter } from 'expo-router';

import { BusinessCard, BusinessFeedback, BusinessHeading, BusinessLine, BusinessPage, payKeys, useBusinessFormat, useBusinessRead } from '@/components/BusinessUI';
import { PrimaryButton, SecondaryButton } from '@/components/ui/buttons';
import { AppLogo } from '@/components/ui/navigation';
import { useApp } from '@/context/AppContext';
import type { Receipt, ShopScope } from '@/types/operations';

export default function ReceiptScreen() {
  const { activeShop } = useApp();
  const { id, saved } = useLocalSearchParams<{ id: string; saved?: string }>();
  return activeShop && id ? <BillReceipt shop={activeShop} key={`${activeShop.id}/${id}`} id={id} saved={saved === '1'} /> : null;
}

function BillReceipt({ shop, id, saved }: { shop: ShopScope; id: string; saved: boolean }) {
  const router = useRouter();
  const { t, money, time, number, unit } = useBusinessFormat();
  const { result, error, retry } = useBusinessRead<Receipt>(shop, `sales/${encodeURIComponent(id)}`);
  return (
    <BusinessPage title={t(saved && result ? 'ops.billSaved' : 'ops.receipt')} back>
      {!result ? <BusinessFeedback error={error} retry={retry} /> : <>
        <BusinessCard tone="success">
          <AppLogo />
          <BusinessHeading>{result.shop_name}</BusinessHeading>
          <BusinessLine label={t('ops.receipt')} value={result.bill_number} />
          <BusinessLine label={t('ops.date')} value={time(result.occurred_at)} />
        </BusinessCard>
        {result.items.map((line, index) => <BusinessCard key={`${line.product_id}/${index}`}>
          <BusinessHeading>{line.product_name}</BusinessHeading>
          <BusinessLine label={t('ops.quantity')} value={`${number(line.quantity_milli / 1000)} ${unit(line.unit)}`} />
          <BusinessLine label={t('ops.sellPrice')} value={money(line.unit_price_paise)} />
          <BusinessLine label={t('ops.lineTotal')} value={money(line.line_total_paise)} />
        </BusinessCard>)}
        <BusinessCard tone="success">
          <BusinessLine label={t('ops.total')} value={money(result.total_paise)} />
          <BusinessLine label={t('ops.payment')} value={t(result.payment_method ? payKeys[result.payment_method] : 'ops.paymentUnknown')} />
          {result.payment_method === 'credit' && <BusinessLine label={t('ops.outstanding')} value={money(result.outstanding_paise)} />}
          {result.payment_method && result.payment_method !== 'credit' && <BusinessLine label={t('ops.received')} value={money(result.received_paise)} />}
          {result.customer_name && <BusinessLine label={t('ops.customer')} value={result.customer_name} />}
        </BusinessCard>
        <PrimaryButton label={t('ops.anotherBill')} onPress={() => router.replace('/bill-create')} />
        <SecondaryButton label={t('ops.billHistory')} onPress={() => router.replace('/(tabs)/billing')} />
        <SecondaryButton label={t('ops.dashboard')} onPress={() => router.replace('/(tabs)')} />
      </>}
    </BusinessPage>
  );
}
