import { Image } from 'expo-image';
import { Redirect } from 'expo-router';
import { StatusBar } from 'expo-status-bar';
import { ScrollView, StyleSheet } from 'react-native';
import { Text } from '@/components/ui/text';
import { SafeAreaView } from 'react-native-safe-area-context';

import { useApp } from '@/context/AppContext';
import { languageTextProps, useCopy } from '@/locales';
import { BrandColors, Spacing } from '@/theme/tokens';
import { Typography } from '@/theme/typography';

const splashArtwork = require('../../assets/branding/splash-logo.png');
const tamil = languageTextProps('ta-IN');

export default function EntryIndex() {
  const { initializing, account, demoShopId, preferredLanguage } = useApp();
  const t = useCopy();
  const inTamil = useCopy('ta');

  if (!initializing) {
    if (account) return <Redirect href={account.profile && account.preferences ? '/(tabs)' : '/setup'} />;
    return <Redirect href={demoShopId ? '/(tabs)' : '/welcome'} />;
  }

  return (
    <SafeAreaView style={styles.screen}>
      <StatusBar style="light" />
      <ScrollView contentContainerStyle={styles.content} aria-busy>
        <Image source={splashArtwork} style={styles.artwork} contentFit="contain" accessible={false} />
        <Text style={[Typography.display, styles.copy]}>KadaiOS</Text>
        <Text style={[Typography.body, styles.copy]}>{t('welcome.tagline')}</Text>
        {preferredLanguage !== 'ta' && <Text {...tamil} style={[Typography.body, styles.copy]}>{inTamil('welcome.tagline')}</Text>}
        <Text aria-live="polite" style={[Typography.caption, styles.opening]}>{t('welcome.opening')}</Text>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: BrandColors.marketGreen },
  content: {
    flexGrow: 1, alignItems: 'center', justifyContent: 'center', padding: Spacing.lg, gap: Spacing.xs,
  },
  artwork: { width: 152, height: 152 },
  copy: { color: BrandColors.warmCream, textAlign: 'center' },
  opening: { color: BrandColors.freshGreen, textAlign: 'center', marginTop: Spacing.md },
});
