import { Image } from 'expo-image';
import { useFocusEffect, useRouter } from 'expo-router';
import { IntelligenceHighlights } from '@/components/IntelligenceCards';
import { useCallback, useState } from 'react';
import { Platform, RefreshControl, ScrollView, StyleSheet, useWindowDimensions, View } from 'react-native';
import { Text } from '@/components/ui/text';
import { SafeAreaView } from 'react-native-safe-area-context';

import { DashboardActivity, DashboardAlerts, dashboardCurrency } from '@/components/DashboardRecords';
import { IconButton, SecondaryButton } from '@/components/ui/buttons';
import { FeatureCard } from '@/components/ui/cards';
import { Dialog, ErrorState, LoadingState, StatusIndicator } from '@/components/ui/feedback';
import { AppLogo } from '@/components/ui/navigation';
import { Icon, ui } from '@/components/ui/shared';
import { VoiceButton } from '@/components/ui/VoiceButton';
import { dashboardTools, toolDestination } from '@/constants/dashboard-tools';
import { getLanguageOption } from '@/constants/languages';
import { useEffectiveFontScale } from '@/context/AccessibilityPreferences';
import { useApp } from '@/context/AppContext';
import { languageTextProps, useCopy, type CopyKey } from '@/locales';
import type { IconName } from '@/theme/features';
import { BrandColors, Colors, Radius, Spacing } from '@/theme/tokens';
import { Typography } from '@/theme/typography';
import type { DashboardData, LanguageCode } from '@/types/api';

const shopArt = require('../../../assets/illustrations/neighbourhood-shop.svg');
const alertOrder = ['out_of_stock', 'expired', 'low_stock', 'near_expiry'] as const;
const commands = ['dashboard.commandBill', 'dashboard.commandStock', 'dashboard.commandSales'] as const;

function SectionTitle({ children }: { children: string }) {
  return <Text role="heading" aria-level={2} style={[Typography.screen, ui.ink]}>{children}</Text>;
}

function Overview({ data, language, singleColumn }: {
  data: DashboardData; language: LanguageCode; singleColumn: boolean;
}) {
  const t = useCopy(language);
  const money = dashboardCurrency(language);
  const number = new Intl.NumberFormat(getLanguageOption(language).locale);
  const metrics: { label: CopyKey; value: string; icon: IconName; tone: 'success' | 'error' | 'warning' | 'info' | 'purple' | 'peach' }[] = [
    { label: 'dashboard.sales', value: money.format(data.today_sales_paise / 100), icon: 'receipt-outline', tone: 'success' },
    { label: 'dashboard.expenses', value: money.format(data.today_expenses_paise / 100), icon: 'wallet-outline', tone: 'error' },
    { label: 'ops.receivedToday', value: money.format(data.today_received_paise / 100), icon: 'cash-outline', tone: 'purple' },
    { label: 'ops.netFlow', value: money.format(data.today_net_flow_paise / 100), icon: 'swap-vertical-outline', tone: 'purple' },
    { label: 'ops.outstanding', value: money.format(data.outstanding_paise / 100), icon: 'time-outline', tone: 'peach' },
    { label: 'ops.products', value: number.format(data.product_count), icon: 'cube-outline', tone: 'info' },
    { label: 'dashboard.lowStock', value: number.format(data.low_stock_count), icon: 'warning-outline', tone: 'warning' },
    { label: 'attention.out', value: number.format(data.out_of_stock_count), icon: 'cube-outline', tone: 'error' },
    { label: 'attention.near', value: number.format(data.near_expiry_count), icon: 'calendar-outline', tone: 'peach' },
  ];
  const tones = { ...Colors, purple: { surface: '#EEE4FF', text: '#533689' }, peach: { surface: '#FFE8DC', text: '#7B3418' } };
  return (
    <View style={styles.section}>
      <SectionTitle>{t('dashboard.title')}</SectionTitle>
      <View style={styles.grid}>
        {metrics.map(({ label, value, icon, tone }) => (
          <View key={label} style={[
            styles.cell, singleColumn && styles.wideCell, styles.metric, { backgroundColor: tones[tone].surface },
          ]}>
            <Icon name={icon} color={tones[tone].text} size={20} />
            <Text style={[Typography.financial, styles.metricValue, { color: tones[tone].text }]}>{value}</Text>
            <Text style={[Typography.caption, { color: tones[tone].text }]}>{t(label)}</Text>
          </View>
        ))}
      </View>
    </View>
  );
}

export default function DashboardScreen() {
  const router = useRouter();
  const { width } = useWindowDimensions();
  const fontScale = useEffectiveFontScale();
  const {
    account, dashboard, demoShops, demoShopId, enterDemoShop, error, loadingDashboard, preferredLanguage, refreshDashboard,
  } = useApp();
  const t = useCopy(preferredLanguage);
  const language = getLanguageOption(preferredLanguage);
  const localized = languageTextProps(language.locale);
  const data = dashboard?.shop.id === (account?.profile?.id ?? demoShopId) ? dashboard : null;
  const shop = account?.profile ?? data?.shop ?? demoShops.find((item) => item.id === demoShopId);
  const number = new Intl.NumberFormat(language.locale);
  const money = dashboardCurrency(preferredLanguage);
  const compact = Math.min(width, Platform.OS === 'web' ? 460 : width) / fontScale < 305;
  const [dialog, setDialog] = useState<'alerts' | 'shops'>();
  const [switching, setSwitching] = useState<number>();
  const [switchFailed, setSwitchFailed] = useState(false);
  const refresh = () => void refreshDashboard();

  useFocusEffect(useCallback(() => {
    void refreshDashboard();
  }, [refreshDashboard]));

  const alerts = data ? alertOrder.flatMap((kind) => data.alerts.filter((item) => item.kind === kind)) : [];
  const notificationCount = data?.intelligence?.notification_count ?? alerts.length;
  const topAlerts = alertOrder.flatMap((kind) => alerts.find((item) => item.kind === kind) ?? []);
  const checking = loadingDashboard || (!data && !error);
  const connected = data && !error;
  const closeDialog = () => { if (!switching) setDialog(undefined); };

  async function switchShop(id: number) {
    setSwitching(id);
    setSwitchFailed(false);
    try {
      await enterDemoShop(id);
      setDialog(undefined);
    } catch {
      setSwitchFailed(true);
    } finally {
      setSwitching(undefined);
    }
  }

  return (
    <SafeAreaView style={styles.screen} edges={['top', 'left', 'right']} {...localized}>
      <ScrollView contentContainerStyle={styles.content}
        refreshControl={Platform.OS !== 'web' ? (
          <RefreshControl refreshing={loadingDashboard} onRefresh={refresh} tintColor={Colors.primary} colors={[Colors.primary]} />
        ) : undefined}>
        <View style={styles.header}>
          <View style={styles.headerRow}>
            <View style={styles.logo}><AppLogo size={40} /></View>
            <View style={styles.headerActions}>
              <IconButton label={t('common.refresh')} icon="refresh-outline" onPress={refresh}
                loading={loadingDashboard} disabled={!!switching} />
              <View>
                <IconButton label={t('dashboard.notifications', { count: number.format(notificationCount) })}
                  icon={notificationCount ? 'notifications' : 'notifications-outline'}
                  onPress={() => router.push('/notifications')} disabled={!data || !!switching} />
                {notificationCount > 0 && <View pointerEvents="none" aria-hidden style={styles.notificationDot} />}
              </View>
              <IconButton label={t('settings.title')} icon="settings-outline" onPress={() => router.navigate('/settings')} />
            </View>
          </View>
          <Text role="heading" aria-level={1} style={[Typography.screen, styles.shopName]}>
            {shop?.shop_name ?? t('dashboard.title')}
          </Text>
          <View style={styles.controls}>
            <SecondaryButton label={t('dashboard.language', { language: language.nativeName })}
              icon="language-outline" onPress={() => router.push('/language?from=dashboard')} />
            {!account && demoShopId && <SecondaryButton label={t('dashboard.switchDemo')}
              icon="storefront-outline" onPress={() => { setSwitchFailed(false); setDialog('shops'); }} />}
          </View>
          <View style={styles.statuses}>
            <StatusIndicator label={t(checking ? 'dashboard.checking' : connected ? 'dashboard.connected' : 'settings.disconnected')}
              tone={checking ? 'neutral' : connected ? 'success' : 'error'} announce />
            {!account && !!demoShopId && <StatusIndicator label={t('dashboard.simulated')} tone="warning" />}
          </View>
        </View>

        {error && <ErrorState title={t('dashboard.loadError')}
          message={t(data ? 'dashboard.stale' : 'error.connection')}
          retryLabel={t('dashboard.retry')} onRetry={loadingDashboard ? undefined : refresh} />}
        {!data && !error && <LoadingState label={t('dashboard.loading')} />}
        {data && (
          <View style={styles.sections}>
            <View style={[styles.greeting, compact && styles.greetingCompact]}>
              <View style={styles.greetingCopy}>
                <Text role="heading" aria-level={2} style={[Typography.screen, styles.onGreen]}>
                  {data.shop.owner_name.trim()
                    ? t('dashboard.greetName', { name: data.shop.owner_name }) : t('dashboard.greet')}
                </Text>
                <Text style={[Typography.body, styles.onGreen]}>{t('dashboard.greetPrompt')}</Text>
                <View style={styles.salesHero}>
                  <Text style={[Typography.caption, styles.onGreen]}>{t('dashboard.sales')}</Text>
                  <Text style={[Typography.financial, styles.salesFigure]}>{money.format(data.today_sales_paise / 100)}</Text>
                </View>
              </View>
              <Image source={shopArt} contentFit="contain" accessible={false}
                style={[styles.art, compact && styles.artCompact]} />
            </View>

            <View style={[ui.card, styles.voicePanel]}>
              <View style={[styles.voiceHeading, compact && styles.voiceCompact]}>
                <View style={styles.voiceCopy}>
                  <SectionTitle>{t('voice.title')}</SectionTitle>
                  <Text style={[Typography.body, ui.muted]}>{t('dashboard.voiceInstruction')}</Text>
                </View>
                <VoiceButton diameter={92} label={t('nav.speak')} accessibilityHint={t('assist.commandHint')}
                  onPress={() => router.navigate('/(tabs)/speak')} />
              </View>
              <View style={styles.commands}>
                <Text style={[Typography.caption, styles.commandLabel]}>{t('dashboard.voiceExamples')}</Text>
                {commands.map((key) => <Text key={key} style={[Typography.body, ui.ink]}>{t(key)}</Text>)}
              </View>
            </View>

            <Overview data={data} language={preferredLanguage} singleColumn={compact} />

            <View style={styles.section}>
              <SectionTitle>{t('dashboard.tools')}</SectionTitle>
              <View style={styles.grid}>
                {dashboardTools.map((tool) => (
                  <View key={tool.feature} style={[styles.cell, compact && styles.wideCell]}>
                    <FeatureCard feature={tool.feature} label={t(tool.title)} description={t(tool.description)}
                      onPress={() => router.navigate(toolDestination(tool))} />
                  </View>
                ))}
              </View>
            </View>

            <View style={styles.section}>
              <SectionTitle>{t('attention.title')}</SectionTitle>
              {data.intelligence && <IntelligenceHighlights summary={data.intelligence} />}
              <DashboardAlerts alerts={topAlerts} language={preferredLanguage} />
              {alerts.length > topAlerts.length &&
                <SecondaryButton label={t('attention.viewAll', { count: number.format(alerts.length) })}
                  icon="notifications-outline" onPress={() => setDialog('alerts')} />}
            </View>
            <View style={styles.section}>
              <SectionTitle>{t('dashboard.activity')}</SectionTitle>
              <DashboardActivity events={data.recent_events} language={preferredLanguage} demo={data.shop.is_demo} />
              <SecondaryButton label={t('ops.viewHistory')} icon="time-outline" onPress={() => router.push('/transactions')} />
            </View>
          </View>
        )}
      </ScrollView>

      <Dialog visible={dialog === 'alerts'} title={t('attention.title')} locale={language.locale} onClose={closeDialog}>
        <SecondaryButton label={t('common.close')} onPress={closeDialog} />
        <DashboardAlerts alerts={alerts} language={preferredLanguage} />
      </Dialog>
      <Dialog visible={dialog === 'shops'} title={t('dashboard.switchDemo')} locale={language.locale} onClose={closeDialog}>
        <Text style={[Typography.body, ui.muted]}>{t('dashboard.switchNote')}</Text>
        {demoShops.map((item) => {
          const active = item.id === demoShopId;
          const shopLanguage = getLanguageOption(item.preferred_language);
          return <SecondaryButton key={item.id}
            label={t('dashboard.demoOption', { shop: item.shop_name, language: shopLanguage.nativeName,
              active: active ? ` · ${t('common.active')}` : '' })}
            icon={active ? 'checkmark-circle-outline' : 'storefront-outline'}
            onPress={() => void switchShop(item.id)} disabled={active || switching !== undefined}
            loading={switching === item.id} />;
        })}
        {switchFailed && <StatusIndicator label={t('error.shopSwitch')} tone="error" announce />}
        <SecondaryButton label={t('common.close')} onPress={closeDialog} disabled={!!switching} />
      </Dialog>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: Colors.background },
  content: { padding: Spacing.md, paddingBottom: Spacing.xl, gap: Spacing.md },
  header: { gap: Spacing.sm },
  headerRow: {
    flexDirection: 'row', flexWrap: 'wrap', justifyContent: 'space-between', alignItems: 'center', gap: Spacing.xs,
  },
  headerActions: { flexDirection: 'row', gap: Spacing.xs },
  logo: { flexShrink: 1, minWidth: 104 },
  notificationDot: {
    position: 'absolute', width: 11, height: 11, borderRadius: Radius.pill, right: 6, top: 6,
    borderWidth: 1, borderColor: Colors.surface, backgroundColor: BrandColors.sunsetOrange,
  },
  shopName: { color: Colors.primary },
  controls: { flexDirection: 'row', flexWrap: 'wrap', gap: Spacing.xs },
  statuses: { flexDirection: 'row', flexWrap: 'wrap', gap: Spacing.xs },
  sections: { gap: Spacing.lg },
  section: { gap: Spacing.sm },
  greeting: {
    backgroundColor: Colors.primary, borderRadius: Radius.lg, padding: Spacing.md,
    flexDirection: 'row', alignItems: 'center', gap: Spacing.sm,
  },
  greetingCompact: { flexDirection: 'column', alignItems: 'stretch' },
  greetingCopy: { flex: 1, minWidth: 0, gap: Spacing.xs },
  onGreen: { color: BrandColors.warmCream },
  salesHero: { marginTop: Spacing.sm },
  salesFigure: { color: BrandColors.turmericYellow },
  art: { width: '39%', maxWidth: 156, height: 104 },
  artCompact: { width: '100%', maxWidth: 205, height: 90, alignSelf: 'center' },
  voicePanel: { backgroundColor: BrandColors.freshGreen },
  voiceHeading: { flexDirection: 'row', gap: Spacing.xs, alignItems: 'center' },
  voiceCompact: { flexDirection: 'column', alignItems: 'stretch' },
  voiceCopy: { flex: 1, minWidth: 0, gap: Spacing.xs },
  commands: { borderTopColor: '#A9CAAD', borderTopWidth: 1, paddingTop: Spacing.sm, gap: Spacing.xs },
  commandLabel: { color: Colors.primary },
  grid: { flexDirection: 'row', flexWrap: 'wrap', justifyContent: 'space-between', rowGap: Spacing.sm },
  cell: { flexBasis: '48.5%', minWidth: 0, flexShrink: 0 },
  wideCell: { flexBasis: '100%' },
  metric: { borderRadius: Radius.md, padding: Spacing.sm, gap: Spacing.xs, alignItems: 'flex-start' },
  metricValue: { fontSize: 26, maxWidth: '100%' },
});
