import { BusinessFeedback, BusinessHeading, BusinessPage, useBusinessFormat, useBusinessRead } from '@/components/BusinessUI';
import { BusinessSummaryCard, TipCard } from '@/components/IntelligenceCards';
import { useApp } from '@/context/AppContext';
import type { BusinessIntelligence, Recommendation } from '@/types/intelligence';
import type { ShopScope } from '@/types/operations';

export default function SmartTips() {
  const { activeShop } = useApp();
  return activeShop && <Tips key={activeShop.id} shop={activeShop} />;
}

function Tips({ shop }: { shop: ShopScope }) {
  const { t } = useBusinessFormat();
  const data = useBusinessRead<{ business: BusinessIntelligence; recommendations: Recommendation[] }>(shop, 'intelligence/recommendations');
  return <BusinessPage title={t('feature.smartTips')} back onRefresh={data.retry} refreshing={!data.result && !data.error}>
    {!data.result || data.error ? <BusinessFeedback error={data.error} retry={data.retry} /> : <>
      <BusinessHeading>{t('intel.recommendations')}</BusinessHeading>
      {!data.result.recommendations.length && <BusinessFeedback empty />}
      {data.result.recommendations.map((tip) => <TipCard key={tip.id} tip={tip} />)}
      <BusinessSummaryCard data={data.result.business} detailed />
    </>}
  </BusinessPage>;
}
