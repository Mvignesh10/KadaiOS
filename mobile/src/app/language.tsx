import { Redirect, useLocalSearchParams, useRouter } from 'expo-router';
import { useRef, useState } from 'react';
import { ScrollView, StyleSheet, View } from 'react-native';
import { Text } from '@/components/ui/text';
import { SafeAreaView } from 'react-native-safe-area-context';

import { IconButton, PrimaryButton } from '@/components/ui/buttons';
import { LanguageCard } from '@/components/ui/cards';
import { AppLogo } from '@/components/ui/navigation';
import { ui } from '@/components/ui/shared';
import { getLanguageOption, SUPPORTED_LANGUAGES } from '@/constants/languages';
import { useApp } from '@/context/AppContext';
import { languageTextProps, useCopy } from '@/locales';
import { Colors, Spacing } from '@/theme/tokens';
import { Typography } from '@/theme/typography';
import type { LanguageCode } from '@/types/api';

export default function LanguageScreen() {
  const router = useRouter();
  const { from } = useLocalSearchParams<{ from?: string }>();
  const { preferredLanguage, selectLanguage, initializing, canEnterWorkspace } = useApp();
  const [choice, setChoice] = useState<LanguageCode>();
  const [saving, setSaving] = useState(false);
  const [failed, setFailed] = useState(false);
  const inFlight = useRef(false);
  const selected = choice ?? preferredLanguage;
  const t = useCopy(selected);
  const localized = languageTextProps(getLanguageOption(selected).locale);
  const fromSettings = from === 'settings';
  const fromDashboard = from === 'dashboard';
  const fromWorkspace = fromSettings || fromDashboard;
  const updatingLanguage = fromWorkspace || from === 'welcome';

  if (!initializing && fromWorkspace && !canEnterWorkspace) return <Redirect href="/" />;

  function goBack() {
    if (router.canGoBack()) router.back();
    else router.replace(fromDashboard ? '/(tabs)' : fromSettings ? '/settings' : '/welcome');
  }

  async function save() {
    if (inFlight.current) return;
    inFlight.current = true;
    setSaving(true);
    setFailed(false);
    try {
      await selectLanguage(selected);
      if (updatingLanguage) goBack();
      else router.push('/setup');
    } catch {
      setFailed(true);
    } finally {
      inFlight.current = false;
      setSaving(false);
    }
  }

  return (
    <SafeAreaView style={styles.screen} {...localized}>
      <ScrollView contentContainerStyle={styles.content}>
        <View style={ui.row}>
          <IconButton label={t('common.back')} icon="arrow-back" onPress={goBack} disabled={saving} />
          <AppLogo size={44} />
        </View>
        <View style={styles.intro}>
          <Text {...localized} accessibilityRole="header" aria-level={1} style={[Typography.display, styles.title]}>
            {t('language.title')}
          </Text>
          <Text {...localized} style={[Typography.body, ui.muted]}>{t('language.subtitle')}</Text>
        </View>
        <View accessibilityRole="radiogroup" accessibilityLabel={t('language.title')} style={styles.cards}>
          {SUPPORTED_LANGUAGES.map((option) => (
            <LanguageCard
              key={option.code}
              name={option.name}
              nativeName={option.nativeName}
              language={option.locale}
              character={option.character}
              surface={option.surface}
              selected={option.code === selected}
              disabled={saving || initializing}
              onPress={() => setChoice(option.code)}
            />
          ))}
        </View>
        {failed && <Text {...localized} aria-live="polite" style={[Typography.body, styles.error]}>{t('error.language')}</Text>}
        <PrimaryButton
          label={t(updatingLanguage ? 'common.saveLanguage' : 'common.continue')}
          icon={updatingLanguage ? 'checkmark' : 'arrow-forward'}
          disabled={initializing}
          loading={saving}
          onPress={() => void save()}
        />
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: Colors.background },
  content: { padding: Spacing.md, paddingBottom: Spacing.xl, gap: Spacing.md },
  intro: { gap: Spacing.xs },
  title: { color: Colors.primary },
  error: { color: Colors.error.text },
  cards: { gap: Spacing.sm },
});
