import { useRouter } from 'expo-router';

import { BusinessRow, expenseKeys, lookup, movementKeys, payKeys, reasonKeys, transactionKeys, useBusinessFormat } from '@/components/BusinessUI';
import type { IconName } from '@/theme/features';
import type { BusinessTransaction } from '@/types/operations';

const appearance = {
  sale: { icon: 'receipt-outline', tone: 'success' },
  income: { icon: 'arrow-down-circle-outline', tone: 'success' },
  expense: { icon: 'wallet-outline', tone: 'error' },
  inventory: { icon: 'cube-outline', tone: 'info' },
} as const satisfies Record<BusinessTransaction['kind'], { icon: IconName; tone: 'success' | 'error' | 'info' }>;

export function BusinessTransactions({ entries }: { entries: BusinessTransaction[] }) {
  const router = useRouter();
  const { t, time, money, number, unit } = useBusinessFormat();
  return entries.map((entry) => {
    const { icon, tone } = appearance[entry.kind];
    const subtype = entry.subtype && lookup(entry.kind === 'expense' ? expenseKeys : { ...movementKeys, ...reasonKeys }, entry.subtype);
    const label = entry.kind === 'sale' && entry.payment_method === 'credit' ? 'ops.creditSale' : transactionKeys[entry.kind];
    const description = entry.title === 'Simulated counter sale' ? t('activity.demoSale')
      : entry.title === 'Simulated delivery expense' ? t('activity.demoExpense') : entry.title;
    const detail = [description, subtype ? t(subtype) : '', time(entry.occurred_at),
      entry.payment_method ? t(payKeys[entry.payment_method]) : ''].filter(Boolean).join(' · ');
    const value = entry.amount_paise !== null ? money(entry.amount_paise)
      : entry.quantity_milli !== null && entry.unit ? `${entry.quantity_milli > 0 ? '+' : ''}${number(entry.quantity_milli / 1000)} ${unit(entry.unit)}` : undefined;
    return <BusinessRow key={`${entry.kind}/${entry.id}`} title={t(label)} detail={detail} value={value} icon={icon} tone={tone}
      onPress={entry.kind === 'sale' ? () => router.push({ pathname: '/receipt', params: { id: entry.id } }) : undefined} />;
  });
}
