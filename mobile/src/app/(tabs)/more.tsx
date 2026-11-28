import { useRouter } from 'expo-router';
import { ScrollView, StyleSheet, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { SessionAction } from '@/components/SessionAction';
import { SecondaryButton } from '@/components/ui/buttons';
import { FeatureCard } from '@/components/ui/cards';
import { StatusIndicator } from '@/components/ui/feedback';
import { ScreenHeader } from '@/components/ui/navigation';
import { Icon, ui } from '@/components/ui/shared';
import { Text } from '@/components/ui/text';
import { shopCategoryKey } from '@/constants/business-categories';
import { dashboardTools, toolDestination } from '@/constants/dashboard-tools';
import { useApp } from '@/context/AppContext';
import { useCopy } from '@/locales';
import { Colors, Radius, Spacing } from '@/theme/tokens';
import { Typography } from '@/theme/typography';

export default function MoreScreen() {
  const router = useRouter();
  const t = useCopy();
  const { account, activeShop } = useApp();
  const category = activeShop && shopCategoryKey(activeShop.business_category);

  return (
    <SafeAreaView style={styles.screen} edges={['top', 'left', 'right']}>
      <ScrollView contentContainerStyle={styles.content}>
        <ScreenHeader title={t('nav.more')} />
        <View style={[ui.card, styles.profile]}>
          <View style={[ui.row, styles.profileTop]}>
            <View style={styles.shopIcon}><Icon name="storefront-outline" size={24} /></View>
            <View style={ui.copy}>
              <Text style={[Typography.card, ui.ink]}>{activeShop?.shop_name ?? t('settings.profile')}</Text>
              {activeShop && <Text style={[Typography.body, ui.muted]}>{category ? t(category) : activeShop.business_category}</Text>}
            </View>
          </View>
          <StatusIndicator label={t(account ? 'common.registered' : 'dashboard.simulated')} tone={account ? 'success' : 'warning'} />
          <SecondaryButton label={t('settings.profile')} icon="id-card-outline" onPress={() => router.navigate('/settings')} />
        </View>
        <View style={[ui.card, styles.links]}>
          <SecondaryButton label={t('settings.title')} icon="settings-outline" onPress={() => router.navigate('/settings')} />
          <SecondaryButton label={t('help.title')} icon="help-circle-outline" onPress={() => router.navigate('/help')} />
          <SecondaryButton label={t('about.title')} icon="information-circle-outline" onPress={() => router.navigate('/about')} />
        </View>
        <View style={styles.tools}>
          <Text role="heading" style={[Typography.card, ui.ink]}>{t('dashboard.tools')}</Text>
          {dashboardTools.filter(({ feature }) => feature !== 'billing' && feature !== 'inventory').map((tool) => (
            <FeatureCard key={tool.feature} feature={tool.feature} label={t(tool.title)} description={t(tool.description)}
              onPress={() => router.navigate(toolDestination(tool))} />
          ))}
        </View>
        <View style={ui.card}><SessionAction /></View>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: Colors.background },
  content: { padding: Spacing.md, paddingBottom: Spacing.xl, gap: Spacing.md },
  profile: { backgroundColor: Colors.success.surface },
  profileTop: { alignItems: 'flex-start' },
  shopIcon: { padding: Spacing.sm, backgroundColor: Colors.surface, borderRadius: Radius.md },
  links: { backgroundColor: Colors.info.surface },
  tools: { gap: Spacing.sm },
});
