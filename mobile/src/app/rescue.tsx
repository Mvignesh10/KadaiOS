import React from 'react';
import { SafeAreaView } from 'react-native-safe-area-context';

import { ModulePlaceholder } from '@/components/ModulePlaceholder';
import { useCopy } from '@/locales';
import { Palette } from '@/theme/tokens';

export default function StockRescuePlaceholderScreen() {
  const t = useCopy();
  return (
    <SafeAreaView style={{ flex: 1, backgroundColor: Palette.background }}>
      <ModulePlaceholder
        title={t('rescue.title')}
        phaseLabel={t('module.phase3')}
        icon="shield-checkmark-outline"
        description={t('rescue.description')}
        plannedCapabilities={[t('feature.saveProducts'), t('feature.nearbyShops'), t('feature.buyTogether')]}
        phaseOneNote={t('rescue.note')}
      />
    </SafeAreaView>
  );
}
