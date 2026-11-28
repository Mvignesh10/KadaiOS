import { useRouter } from 'expo-router';

import { BusinessTransactions } from '@/components/BusinessTransactions';
import { BusinessCard, BusinessFeedback, BusinessHeading, BusinessLine, BusinessPage, useBusinessFormat, useBusinessRead } from '@/components/BusinessUI';
import { PrimaryButton, SecondaryButton } from '@/components/ui/buttons';
import { useApp } from '@/context/AppContext';
import type { MoneySummary, ShopScope } from '@/types/operations';

export default function MoneyScreen() {
  const { activeShop } = useApp();
  return activeShop ? <Money key={activeShop.id} shop={activeShop} /> : null;
}

function Money({ shop }: { shop: ShopScope }) {
  const router = useRouter();
  const { t, money } = useBusinessFormat();
  const { result, error, retry } = useBusinessRead<MoneySummary>(shop, 'money/summary');
  return (
    <BusinessPage title={t('tool.money')} back onRefresh={retry} refreshing={!result && !error}>
      {(!result || error) && <BusinessFeedback error={error} retry={retry} />}
      {result && <>
        <BusinessCard tone="success">
          <BusinessLine label={t('ops.receivedToday')} value={money(result.received_paise)} />
          <BusinessLine label={t('ops.spentToday')} value={money(result.spent_paise)} />
          <BusinessLine label={t('ops.netFlow')} value={money(result.net_flow_paise)} />
        </BusinessCard>
        <BusinessCard tone="info">
          <BusinessLine label={t('dashboard.sales')} value={money(result.sales_paise)} />
          <BusinessLine label={t('ops.incomeToday')} value={money(result.other_income_paise)} />
          <BusinessLine label={t('ops.outstanding')} value={money(result.outstanding_paise)} />
        </BusinessCard>
      </>}
      <PrimaryButton label={t('ops.recordIncome')} icon="add-outline" onPress={() => router.push({ pathname: '/money-entry', params: { kind: 'income' } })} />
      <SecondaryButton label={t('ops.recordExpense')} icon="wallet-outline" onPress={() => router.push({ pathname: '/money-entry', params: { kind: 'expense' } })} />
      <SecondaryButton label={t('ops.viewHistory')} onPress={() => router.push('/transactions')} />
      {result && <>
        <BusinessHeading>{t('ops.recentMoney')}</BusinessHeading>
        {result.recent.length ? <BusinessTransactions entries={result.recent} /> : <BusinessFeedback empty />}
      </>}
    </BusinessPage>
  );
}
