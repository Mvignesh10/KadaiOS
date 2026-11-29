import { useState } from 'react';

import { BusinessFeedback, BusinessPage, operationError, useBusinessFormat, useBusinessRead } from '@/components/BusinessUI';
import { TipCard } from '@/components/IntelligenceCards';
import { SecondaryButton } from '@/components/ui/buttons';
import { StatusIndicator } from '@/components/ui/feedback';
import { useApp } from '@/context/AppContext';
import type { CopyKey } from '@/locales';
import { businessWrite } from '@/services/api';
import type { Recommendation } from '@/types/intelligence';
import type { ShopScope } from '@/types/operations';

export default function NotificationScreen() {
  const { activeShop } = useApp();
  return activeShop && <Notifications key={activeShop.id} shop={activeShop} />;
}

function Notifications({ shop }: { shop: ShopScope }) {
  const { t } = useBusinessFormat();
  const data = useBusinessRead<(Recommendation & { read: boolean })[]>(shop, 'intelligence/notifications');
  const [busy, setBusy] = useState<string>();
  const [error, setError] = useState<CopyKey>();
  const read = async (id: string) => {
    setBusy(id);
    setError(undefined);
    try {
      await businessWrite(shop, `intelligence/notifications/${encodeURIComponent(id)}/read`);
      data.retry();
    } catch (failure) {
      setError(operationError(failure));
    } finally {
      setBusy(undefined);
    }
  };
  return <BusinessPage title={t('intel.notifications')} back onRefresh={data.retry} refreshing={!data.result && !data.error}>
    {error && <BusinessFeedback error={error} />}
    {(!data.result?.length || data.error) && <BusinessFeedback error={data.error} retry={data.retry} empty={!!data.result} />}
    {data.result?.map((tip) => <TipCard key={tip.id} tip={tip} footer={tip.read
      ? <StatusIndicator label={t('intel.read')} tone="neutral" />
      : <SecondaryButton label={t('intel.markRead')} loading={busy === tip.id} disabled={!!busy} onPress={() => void read(tip.id)} />} />)}
  </BusinessPage>;
}
