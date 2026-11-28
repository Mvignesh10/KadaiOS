import React from 'react';
import { SafeAreaView } from 'react-native-safe-area-context';

import { ModulePlaceholder } from '@/components/ModulePlaceholder';
import { useApp } from '@/context/AppContext';
import { useCopy } from '@/locales';
import { Palette } from '@/theme/tokens';

export default function InventoryPlaceholderScreen() {
  const t = useCopy();
  const { dashboard } = useApp();

  return (
    <SafeAreaView style={{ flex: 1, backgroundColor: Palette.background }} edges={['top']}>
      <ModulePlaceholder
        title={t('inventory.title')}
        phaseLabel={t('module.phase2')}
        icon="cube-outline"
        description={t('inventory.description')}
        plannedCapabilities={[t('inventory.check'), t('inventory.margin'), t('feature.stockWarnings')]}
        phaseOneNote={dashboard
          ? t('inventory.loaded', {
            shop: dashboard.shop.shop_name,
            products: dashboard.product_count,
            alerts: dashboard.low_stock_count,
          })
          : t('inventory.note')}
      />
    </SafeAreaView>
  );
}
