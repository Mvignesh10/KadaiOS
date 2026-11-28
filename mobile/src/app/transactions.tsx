import { useState } from 'react';

import { BusinessTransactions } from '@/components/BusinessTransactions';
import { BusinessFeedback, BusinessPage, BusinessSelect, periodKeys, transactionKeys, useBusinessRead } from '@/components/BusinessUI';
import { SecondaryButton } from '@/components/ui/buttons';
import { useApp } from '@/context/AppContext';
import { useCopy } from '@/locales';
import type { BusinessTransaction, Period, ShopScope, TransactionKind } from '@/types/operations';

export default function TransactionsScreen() {
  const { activeShop } = useApp();
  return activeShop ? <Transactions key={activeShop.id} shop={activeShop} /> : null;
}

function Transactions({ shop }: { shop: ShopScope }) {
  const t = useCopy();
  const [kind, setKind] = useState<TransactionKind>('all');
  const [period, setPeriod] = useState<Period>('all');
  const [offset, setOffset] = useState(0);
  const { result, error, retry } = useBusinessRead<BusinessTransaction[]>(shop, 'transactions', { kind, period, offset: String(offset) });
  return (
    <BusinessPage title={t('ops.history')} back onRefresh={retry} refreshing={!result && !error}>
      <BusinessSelect label={t('ops.type')} keys={transactionKeys} value={kind} onChange={(value) => { setKind(value); setOffset(0); }} />
      <BusinessSelect label={t('ops.period')} keys={periodKeys} value={period} onChange={(value) => { setPeriod(value); setOffset(0); }} />
      {(!result?.length || error) && <BusinessFeedback error={error} retry={retry} empty={!!result} />}
      {result && <BusinessTransactions entries={result} />}
      {offset > 0 && <SecondaryButton label={t('ops.previous')} onPress={() => setOffset(offset - 50)} />}
      {result?.length === 50 && <SecondaryButton label={t('ops.next')} onPress={() => setOffset(offset + 50)} />}
    </BusinessPage>
  );
}
