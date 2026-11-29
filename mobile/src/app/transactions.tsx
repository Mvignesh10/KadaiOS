import { useState } from 'react';
import { useLocalSearchParams } from 'expo-router';

import { BusinessTransactions } from '@/components/BusinessTransactions';
import { BusinessFeedback, BusinessPage, BusinessSelect, periodKeys, transactionKeys, useBusinessRead } from '@/components/BusinessUI';
import { SecondaryButton } from '@/components/ui/buttons';
import { useApp } from '@/context/AppContext';
import { useCopy } from '@/locales';
import type { BusinessTransaction, Period, ShopScope, TransactionKind } from '@/types/operations';

export default function TransactionsScreen() {
  const { activeShop } = useApp();
  const { product } = useLocalSearchParams<{ product?: string }>();
  return activeShop ? <Transactions key={`${activeShop.id}/${product ?? ''}`} shop={activeShop} product={product} /> : null;
}

function Transactions({ shop, product }: { shop: ShopScope; product?: string }) {
  const t = useCopy();
  const [kind, setKind] = useState<TransactionKind>('all');
  const [period, setPeriod] = useState<Period>('all');
  const [offset, setOffset] = useState(0);
  const { result, error, retry } = useBusinessRead<BusinessTransaction[]>(shop, 'transactions', {
    kind: product ? 'sale' : kind, period, offset: String(offset), ...(product ? { product_id: product } : {}),
  });
  return (
    <BusinessPage title={t(product ? 'intel.salesHistory' : 'ops.history')} back onRefresh={retry} refreshing={!result && !error}>
      {!product && <BusinessSelect label={t('ops.type')} keys={transactionKeys} value={kind} onChange={(value) => { setKind(value); setOffset(0); }} />}
      <BusinessSelect label={t('ops.period')} keys={periodKeys} value={period} onChange={(value) => { setPeriod(value); setOffset(0); }} />
      {(!result?.length || error) && <BusinessFeedback error={error} retry={retry} empty={!!result} />}
      {result && <BusinessTransactions entries={result} />}
      {offset > 0 && <SecondaryButton label={t('ops.previous')} onPress={() => setOffset(offset - 50)} />}
      {result?.length === 50 && <SecondaryButton label={t('ops.next')} onPress={() => setOffset(offset + 50)} />}
    </BusinessPage>
  );
}
