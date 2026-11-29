import { Image } from 'expo-image';
import { useRouter } from 'expo-router';
import { useRef, useState } from 'react';
import { ScrollView, StyleSheet, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { PrimaryButton, SecondaryButton } from '@/components/ui/buttons';
import { AlertCard } from '@/components/ui/feedback';
import { AppLogo } from '@/components/ui/navigation';
import { Icon, ui } from '@/components/ui/shared';
import { Text } from '@/components/ui/text';
import { getLanguageOption } from '@/constants/languages';
import { useApp } from '@/context/AppContext';
import { languageTextProps, useCopy } from '@/locales';
import { Features } from '@/theme/features';
import { BrandColors, Colors, Radius, Spacing } from '@/theme/tokens';
import { Typography } from '@/theme/typography';

const illustration = require('../../assets/illustrations/welcome-shopkeeper.svg');
const benefits = [
  { copyKey: 'speak', ...Features.voice },
  { copyKey: 'billsAndStock', ...Features.billing },
  { copyKey: 'grow', ...Features.intelligence },
] as const;

export default function WelcomeScreen() {
  const router = useRouter();
  const { account, initializing, enterDemoShop, preferredLanguage, publicDemo } = useApp();
  const t = useCopy();
  const language = getLanguageOption(preferredLanguage);
  const secondLanguage = getLanguageOption(preferredLanguage === 'ta' ? 'en' : 'ta');
  const translateTagline = useCopy(secondLanguage.code);
  const demoInProgress = useRef(false);
  const [enteringDemo, setEnteringDemo] = useState(false);
  const [demoFailed, setDemoFailed] = useState(false);

  async function openDemo() {
    if (demoInProgress.current) return;
    demoInProgress.current = true;
    setEnteringDemo(true);
    setDemoFailed(false);
    try {
      await enterDemoShop();
      router.push('/(tabs)');
    } catch {
      setDemoFailed(true);
    } finally {
      demoInProgress.current = false;
      setEnteringDemo(false);
    }
  }

  return (
    <SafeAreaView style={styles.screen}>
      <ScrollView contentContainerStyle={styles.content}>
        <View style={styles.brand}>
          <View style={styles.brandHeader}>
            <AppLogo size={48} />
            <SecondaryButton
              label={t('dashboard.language', { language: language.nativeName })}
              icon="language-outline"
              disabled={initializing || enteringDemo}
              onPress={() => router.push('/language?from=welcome')}
            />
          </View>
          <View style={styles.taglines}>
            <Text {...languageTextProps(language.locale)} style={[Typography.body, styles.tagline]}>
              {t('welcome.tagline')}
            </Text>
            <Text {...languageTextProps(secondLanguage.locale)} style={[Typography.body, styles.tagline]}>
              {translateTagline('welcome.tagline')}
            </Text>
          </View>
        </View>

        <View style={styles.intro}>
          <Text accessibilityRole="header" aria-level={1} style={[Typography.display, styles.heroTitle]}>
            {t('welcome.headline')}
          </Text>
          <Text style={[Typography.body, ui.muted]}>{t('welcome.description')}</Text>
        </View>

        <View style={styles.illustrationFrame}>
          <Image source={illustration} style={styles.illustration} contentFit="contain" accessible={false} />
        </View>

        <View style={styles.benefits}>
          <Text accessibilityRole="header" aria-level={2} style={[Typography.card, ui.ink]}>
            {t('welcome.benefits')}
          </Text>
          {benefits.map((benefit) => (
            <View key={benefit.copyKey} style={[ui.row, styles.benefit, { backgroundColor: benefit.surface }]}>
              <Icon name={benefit.icon} color={benefit.ink} size={21} />
              <Text style={[Typography.body, ui.copy, { color: benefit.ink }]}>
                {t(`welcome.${benefit.copyKey}`)}
              </Text>
            </View>
          ))}
        </View>

        <View style={styles.actions}>
          {demoFailed && <AlertCard title={t('error.demoTitle')} message={t('error.demo')} tone="error" announce />}
          {publicDemo ? (
            <PrimaryButton label={t('welcome.tryDemo')} icon="play-circle-outline" disabled={initializing} loading={enteringDemo} onPress={() => void openDemo()} />
          ) : account ? (
            <PrimaryButton
              label={t(account.preferences ? 'onboard.open' : 'onboard.resume')}
              icon="arrow-forward"
              onPress={() => router.push(account.preferences ? '/(tabs)' : '/setup')}
            />
          ) : (
            <>
              <PrimaryButton label={t('welcome.start')} icon="arrow-forward" disabled={enteringDemo || initializing} onPress={() => router.push('/language')} />
              <SecondaryButton label={t('welcome.tryDemo')} icon="play-circle-outline" disabled={initializing} loading={enteringDemo} onPress={() => void openDemo()} />
              <SecondaryButton label={t('auth.login')} icon="log-in-outline" disabled={initializing || enteringDemo} onPress={() => router.push('/setup?mode=login')} />
            </>
          )}
        </View>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: Colors.background },
  content: { padding: Spacing.md, paddingBottom: Spacing.lg, gap: Spacing.md },
  brand: { gap: Spacing.sm },
  brandHeader: {
    flexDirection: 'row', flexWrap: 'wrap', alignItems: 'center',
    justifyContent: 'space-between', gap: Spacing.sm,
  },
  taglines: { gap: Spacing.xs },
  tagline: { color: Colors.primary },
  intro: { gap: Spacing.xs },
  heroTitle: { color: Colors.primary },
  illustrationFrame: {
    borderRadius: Radius.lg, overflow: 'hidden', backgroundColor: BrandColors.turmericYellow,
  },
  illustration: { width: '100%', aspectRatio: 384 / 204 },
  benefits: { gap: Spacing.xs },
  benefit: { paddingVertical: Spacing.xs, paddingHorizontal: Spacing.sm, borderRadius: Radius.sm },
  actions: { gap: Spacing.sm },
});
