import { Redirect, useFocusEffect, useRouter } from 'expo-router';
import { useCallback, useRef, useState } from 'react';
import { Pressable, ScrollView, StyleSheet, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { SessionAction } from '@/components/SessionAction';
import { SecondaryButton } from '@/components/ui/buttons';
import { LanguageCard } from '@/components/ui/cards';
import { LoadingState, StatusIndicator } from '@/components/ui/feedback';
import { ScreenHeader } from '@/components/ui/navigation';
import { Icon, ui } from '@/components/ui/shared';
import { Text } from '@/components/ui/text';
import { applicationVersion } from '@/constants/application';
import { shopCategoryKey } from '@/constants/business-categories';
import { SUPPORTED_LANGUAGES } from '@/constants/languages';
import { useAccessibilityPreferences } from '@/context/AccessibilityPreferences';
import { useApp } from '@/context/AppContext';
import { useCopy, type CopyKey } from '@/locales';
import { Colors, Radius, Spacing, Touch } from '@/theme/tokens';
import { Typography } from '@/theme/typography';
import type { LanguageCode } from '@/types/api';

function SectionTitle({ children }: { children: string }) {
  return <Text role="heading" style={[Typography.card, ui.ink]}>{children}</Text>;
}

function PreferenceSwitch({ label, detail, checked, disabled, onPress }: {
  label: string; detail: string; checked: boolean; disabled: boolean; onPress: () => void;
}) {
  return (
    <Pressable accessibilityRole="switch" accessibilityLabel={label} accessibilityHint={detail}
      aria-checked={checked} aria-disabled={disabled} disabled={disabled} onPress={onPress}
      style={({ pressed }) => [styles.choice, checked && styles.choiceActive, pressed && ui.pressed]}>
      <View style={ui.copy}>
        <Text style={[Typography.button, ui.ink]}>{label}</Text>
        <Text style={[Typography.caption, ui.muted]}>{detail}</Text>
      </View>
      <Icon name={checked ? 'checkmark-circle' : 'ellipse-outline'} color={checked ? Colors.primary : Colors.secondaryText} />
    </Pressable>
  );
}

export default function SettingsScreen() {
  const router = useRouter();
  const t = useCopy();
  const {
    account, activeShop, canEnterWorkspace, demoShopId, demoShops, preferredLanguage, health, checkingHealth,
    initializing, refreshHealth, selectLanguage, enterDemoShop,
  } = useApp();
  const { ready, largeText, reduceAnimations, setPreference } = useAccessibilityPreferences();
  const pending = useRef(false);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<{ key: CopyKey; failed?: boolean }>();
  const category = activeShop && shopCategoryKey(activeShop.business_category);
  const businessPreferences = account?.preferences;

  useFocusEffect(useCallback(() => {
    if (canEnterWorkspace) void refreshHealth();
  }, [canEnterWorkspace, refreshHealth]));

  if (initializing) return <LoadingState label={t('common.loading')} />;
  if (!canEnterWorkspace) return <Redirect href="/" />;

  async function update(action: () => Promise<void>, failure: CopyKey, success?: CopyKey) {
    if (pending.current) return;
    pending.current = true;
    setBusy(true);
    setMessage(undefined);
    try {
      await action();
      if (success) setMessage({ key: success });
    } catch {
      setMessage({ key: failure, failed: true });
    } finally {
      pending.current = false;
      setBusy(false);
    }
  }

  const changeLanguage = (code: LanguageCode) => void update(() => selectLanguage(code), 'error.language', 'language.changed');
  const back = () => router.canGoBack() ? router.back() : router.replace('/(tabs)/more');
  const mode = t(account ? 'common.registered' : 'common.demo');

  return (
    <SafeAreaView style={styles.screen}>
      <ScrollView contentContainerStyle={styles.content}>
        <ScreenHeader title={t('settings.title')} description={t('settings.subtitle')} onBack={back} backLabel={t('common.back')} />
        {message && <StatusIndicator label={t(message.key)} tone={message.failed ? 'error' : 'success'} announce />}
        {activeShop && (
          <View style={[ui.card, styles.profile]}>
            <SectionTitle>{t('settings.profile')}</SectionTitle>
            <Text style={[Typography.button, ui.ink]}>{activeShop.shop_name}</Text>
            <Text style={[Typography.body, ui.muted]}>{activeShop.owner_name} · {activeShop.location}</Text>
            <Text style={[Typography.body, ui.ink]}>{category ? t(category) : activeShop.business_category}</Text>
            {businessPreferences && (
              <>
                <Text style={[Typography.body, ui.ink]}>
                  {t('settings.hours', { opens: businessPreferences.opens_at ?? t('settings.notSet'),
                    closes: businessPreferences.closes_at ?? t('settings.notSet') })}
                </Text>
                <Text style={[Typography.body, ui.ink]}>
                  {t(businessPreferences.neighbourhood_collaboration ? 'settings.collabOn' : 'settings.collabOff')}
                </Text>
                <SecondaryButton label={t('profile.edit')} icon="create-outline" onPress={() => router.navigate('/setup?edit=profile')} />
                <SecondaryButton label={t('prefs.title')} icon="options-outline" onPress={() => router.navigate('/setup?edit=preferences')} />
              </>
            )}
          </View>
        )}
        <View style={ui.card}>
          <SectionTitle>{t('settings.language')}</SectionTitle>
          <View accessibilityRole="radiogroup" accessibilityLabel={t('settings.language')} style={styles.languages}>
            {SUPPORTED_LANGUAGES.map((option) => (
              <LanguageCard key={option.code} name={option.name} nativeName={option.nativeName}
                language={option.locale} surface={option.surface} selected={option.code === preferredLanguage}
                disabled={busy} onPress={() => changeLanguage(option.code)} />
            ))}
          </View>
          <SecondaryButton label={t('settings.picker')} icon="language-outline" onPress={() => router.navigate('/language?from=settings')} />
        </View>
        <View style={ui.card}>
          <SectionTitle>{t('settings.accessibility')}</SectionTitle>
          <PreferenceSwitch label={t('settings.largerText')} detail={t('settings.largerTextHint')}
            checked={largeText} disabled={!ready || busy}
            onPress={() => void update(() => setPreference('largeText', !largeText), 'settings.accessibilityError')} />
          <PreferenceSwitch label={t('settings.reduceAnimations')} detail={t('settings.reduceAnimationsHint')}
            checked={reduceAnimations} disabled={!ready || busy}
            onPress={() => void update(() => setPreference('reduceAnimations', !reduceAnimations), 'settings.accessibilityError')} />
        </View>
        <View style={ui.card}>
          <SectionTitle>{t('voice.title')}</SectionTitle>
          <StatusIndicator label={t('voice.unavailable')} tone="warning" />
          <Text style={[Typography.body, ui.muted]}>{t('settings.voicePlan')}</Text>
        </View>
        {!account && (
          <View style={ui.card}>
            <SectionTitle>{t('settings.switch')}</SectionTitle>
            {demoShops.map((shop) => (
              <SecondaryButton key={shop.id} label={shop.shop_name}
                icon={shop.id === demoShopId ? 'checkmark-circle-outline' : 'storefront-outline'}
                disabled={busy || shop.id === demoShopId}
                onPress={() => void update(() => enterDemoShop(shop.id), 'error.shopSwitch', 'settings.switched')} />
            ))}
            <SecondaryButton label={t('auth.register')} icon="person-add-outline" onPress={() => router.navigate('/setup')} />
            <SecondaryButton label={t('auth.login')} icon="log-in-outline" onPress={() => router.navigate('/setup?mode=login')} />
          </View>
        )}
        <View style={ui.card}>
          <SectionTitle>{t('settings.status')}</SectionTitle>
          <Text style={[Typography.body, ui.ink]}>{t('settings.connection')}</Text>
          <StatusIndicator label={t(checkingHealth ? 'dashboard.checking' : health ? 'dashboard.connected' : 'settings.disconnected')}
            tone={checkingHealth ? 'neutral' : health ? 'success' : 'error'} announce />
          <SecondaryButton label={t('common.refresh')} icon="refresh-outline" loading={checkingHealth} onPress={() => void refreshHealth()} />
          <Text style={[Typography.body, ui.ink]}>{t('settings.version', { version: applicationVersion })}</Text>
          <Text style={[Typography.body, ui.ink]}>{mode}</Text>
          <SecondaryButton label={t('about.title')} icon="information-circle-outline" onPress={() => router.navigate('/about')} />
        </View>
        <View style={ui.card}>
          <SectionTitle>{t('settings.account')}</SectionTitle>
          <SessionAction disabled={busy} />
          <SecondaryButton label={t('settings.welcome')} onPress={() => router.navigate('/welcome')} />
        </View>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: Colors.background },
  content: { padding: Spacing.md, paddingBottom: Spacing.xl, gap: Spacing.md },
  languages: { gap: Spacing.xs },
  profile: { backgroundColor: Colors.success.surface },
  choice: { ...ui.row, minHeight: Touch.min, padding: Spacing.sm, borderWidth: 1,
    borderColor: Colors.controlBorder, borderRadius: Radius.md },
  choiceActive: { backgroundColor: Colors.success.surface, borderColor: Colors.primary },
});
