import { useState } from 'react';

import { BusinessCard, BusinessFeedback, BusinessPage, BusinessSelect, useBusinessFormat, useBusinessRead } from '@/components/BusinessUI';
import { ExpiryCard, ExpiryOverview } from '@/components/IntelligenceCards';
import { useApp } from '@/context/AppContext';
import type { ExpiryBatch, ExpirySummary } from '@/types/intelligence';
import type { ShopScope } from '@/types/operations';

const filters = {
  warnings: 'intel.allWarnings', expired: 'attention.expired', today: 'ops.today',
  three: 'intel.nextThree', seven: 'intel.nextSeven', all: 'ops.all',
} as const;

export default function SaveProducts() {
  const { activeShop } = useApp();
  return activeShop && <Rescue key={activeShop.id} shop={activeShop} />;
}

function Rescue({ shop }: { shop: ShopScope }) {
  const { t } = useBusinessFormat();
  const [filter, setFilter] = useState<keyof typeof filters>('warnings');
  const data = useBusinessRead<{ summary: ExpirySummary; batches: ExpiryBatch[] }>(shop, 'intelligence/expiry');
  const rows = data.result?.batches.filter((batch) => {
    const days = batch.days_until_expiry;
    if (filter === 'all') return true;
    if (filter === 'warnings') return batch.action !== null;
    if (filter === 'expired') return batch.state === 'expired';
    return days !== null && days >= 0 && days <= (filter === 'today' ? 0 : filter === 'three' ? 3 : 7);
  });
  return <BusinessPage title={t('feature.saveProducts')} back onRefresh={data.retry} refreshing={!data.result && !data.error}>
    {!data.result || data.error ? <BusinessFeedback error={data.error} retry={data.retry} /> : <>
      <BusinessCard tone="warning"><ExpiryOverview summary={data.result.summary} /></BusinessCard>
      <BusinessSelect label={t('ops.status')} keys={filters} value={filter} onChange={setFilter} />
      {!rows?.length && <BusinessFeedback empty />}
      {rows?.map((batch) => <ExpiryCard key={batch.batch_id} batch={batch} />)}
    </>}
  </BusinessPage>;
}
