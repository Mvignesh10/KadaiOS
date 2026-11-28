import React from 'react';
import { SafeAreaView } from 'react-native-safe-area-context';

import { ModulePlaceholder } from '@/components/ModulePlaceholder';
import { useCopy } from '@/locales';
import { Palette } from '@/theme/tokens';

export default function BillingPlaceholderScreen() {
  const t = useCopy();
  return (
    <SafeAreaView style={{ flex: 1, backgroundColor: Palette.background }} edges={['top']}>
      <ModulePlaceholder
        title={t('billing.title')}
        phaseLabel={t('module.phase2')}
        icon="receipt-outline"
        description={t('billing.description')}
        plannedCapabilities={[t('billing.create'), t('billing.payment'), t('billing.ledger')]}
        phaseOneNote={t('billing.note')}
      />
    </SafeAreaView>
  );
}
