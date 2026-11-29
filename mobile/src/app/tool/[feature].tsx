import { Redirect, useLocalSearchParams } from 'expo-router';
import { SafeAreaView } from 'react-native-safe-area-context';

import { ModulePlaceholder } from '@/components/ModulePlaceholder';
import { LoadingState } from '@/components/ui/feedback';
import { dashboardTools } from '@/constants/dashboard-tools';
import { useApp } from '@/context/AppContext';
import { useCopy } from '@/locales';
import { Features } from '@/theme/features';
import { Colors } from '@/theme/tokens';

export default function PlannedToolScreen() {
  const { feature } = useLocalSearchParams<{ feature: string }>();
  const { initializing, account, demoShopId } = useApp();
  const t = useCopy();
  const tool = dashboardTools.find((item) => item.feature === feature && !('href' in item));

  if (initializing) return <LoadingState label={t('common.loading')} />;
  if (account && (!account.profile || !account.preferences)) return <Redirect href="/setup" />;
  if (!account && !demoShopId) return <Redirect href="/welcome" />;
  if (!tool) return <Redirect href="/(tabs)" />;

  return (
    <SafeAreaView style={{ flex: 1, backgroundColor: Colors.background }}>
      <ModulePlaceholder
        title={t(tool.title)}
        icon={Features[tool.feature].icon}
        phaseLabel={t('intel.plannedFinale')}
        description={t('tool.unavailable')}
        plannedCapabilities={[t(tool.description)]}
      />
    </SafeAreaView>
  );
}
