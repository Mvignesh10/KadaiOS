import { Image } from 'expo-image';
import { useState, type ReactNode } from 'react';
import { Platform, ScrollView, StyleSheet, View, useWindowDimensions } from 'react-native';
import { Text } from '@/components/ui/text';
import { SafeAreaView } from 'react-native-safe-area-context';

import { SUPPORTED_LANGUAGES } from '@/constants/languages';
import { i18n } from '@/locales';
import { Features, type FeatureKey } from '@/theme/features';
import { BrandColors, Colors, Radius, Spacing } from '@/theme/tokens';
import { Typography } from '@/theme/typography';
import type { LanguageCode } from '@/types/api';

import { IconButton, PrimaryButton, SecondaryButton } from './ui/buttons';
import { BusinessSummaryCard, FeatureCard, LanguageCard, ProductCard } from './ui/cards';
import { AlertCard, ConfirmationModal, EmptyState, ErrorState, LoadingState, StatusIndicator } from './ui/feedback';
import { SelectInput, TextInput } from './ui/fields';
import { AppLogo, BottomNavigation, ScreenHeader, type Destination } from './ui/navigation';
import { ui } from './ui/shared';
import { VoiceButton, type VoiceState } from './ui/VoiceButton';

const voiceStates: VoiceState[] = ['idle', 'listening', 'processing', 'speaking', 'success', 'error', 'unavailable'];
const shopTypes = [
  { value: 'grocery', label: 'Grocery shop' },
  { value: 'stall', label: 'Street stall' },
  { value: 'other', label: 'Other small business' },
];
const swatches = [
  ['Market Green', BrandColors.marketGreen],
  ['Turmeric Yellow', BrandColors.turmericYellow],
  ['Sunset Orange', BrandColors.sunsetOrange],
  ['Sky Blue', BrandColors.skyBlue],
  ['Lotus Purple', BrandColors.lotusPurple],
  ['Warm Cream', BrandColors.warmCream],
  ['Fresh Green', BrandColors.freshGreen],
  ['Soft Coral', BrandColors.softCoral],
  ['White', BrandColors.white],
];
const illustration = require('../../assets/illustrations/neighbourhood-shop.svg');

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <View style={styles.section}>
      <Text accessibilityRole="header" aria-level={2} style={[Typography.screen, ui.ink]}>{title}</Text>
      {children}
    </View>
  );
}

export function DesignSystemPreview() {
  const { width, fontScale } = useWindowDimensions();
  const stacked = width < 300 || fontScale > 1.3;
  const [destination, setDestination] = useState<Exclude<Destination, 'speak'>>('home');
  const [language, setLanguage] = useState<LanguageCode>('ta');
  const [shopName, setShopName] = useState('Lakshmi Provision Mart');
  const [shopType, setShopType] = useState<string | null>('grocery');
  const [contactName, setContactName] = useState('');
  const [confirmation, setConfirmation] = useState(false);
  const [voiceMessage, setVoiceMessage] = useState('Speak is available to try as a visual sample.');
  const [formMessage, setFormMessage] = useState('Changes stay in this preview.');
  const [retryMessage, setRetryMessage] = useState('');

  const previewSpeak = () => setVoiceMessage('Speak selected. This is a visual preview.');
  const dismissConfirmation = () => setConfirmation(false);
  const resetForm = () => {
    setShopName('Lakshmi Provision Mart');
    setShopType('grocery');
    setContactName('');
    setFormMessage('Example reset.');
  };

  return (
    <SafeAreaView style={styles.page}>
      <ScrollView contentContainerStyle={styles.content} keyboardShouldPersistTaps="handled">
        <View style={styles.brandHeader}>
          <AppLogo />
          <StatusIndicator label="Development preview" tone="neutral" />
        </View>
        <View style={styles.hero}>
          <Text accessibilityRole="header" aria-level={1} style={[Typography.display, styles.heroText]}>Design system</Text>
          <Text style={[Typography.body, styles.heroText]}>Your shop. Your voice.</Text>
          <Image
            source={illustration}
            contentFit="contain"
            style={styles.illustration}
            accessible={false}
          />
        </View>
        <Text style={[Typography.body, ui.muted]}>
          Component examples use illustrative data. Voice states are visual samples.
        </Text>
        <Section title="Voice & navigation">
          <View style={[ui.card, styles.voicePanel]}>
            {voiceStates.map((state) => (
              <View key={state} style={[styles.voiceCell, stacked && styles.fullWidth]}>
                <VoiceButton state={state} onPress={state === 'idle' ? previewSpeak : undefined} />
              </View>
            ))}
          </View>
          <BottomNavigation selected={destination}
            onSelect={(selected) => selected === 'speak' ? previewSpeak() : setDestination(selected)}
            label="Example navigation" />
          <Text aria-live="polite" style={[Typography.caption, ui.muted]}>{voiceMessage}</Text>
        </Section>

        <Section title="Feature tiles">
          <View style={styles.grid}>
            {(Object.keys(Features) as FeatureKey[]).map((feature) => (
              <View key={feature} style={[styles.gridCell, stacked && styles.fullWidth]}>
                <FeatureCard feature={feature} />
              </View>
            ))}
          </View>
        </Section>

        <Section title="Business cards">
          <BusinessSummaryCard label="Today's sales" value="₹2,450" detail="Example total from 18 bills" icon="receipt-outline" />
          <ProductCard name="Ponni rice" detail="1 kg pouch" stockLabel="Low stock · 3 left" lowStock />
          <AlertCard title="Stock running low" message="Only 3 pouches of Ponni rice are left." />
        </Section>

        <Section title="Inputs & buttons">
          <View style={ui.card}>
            <ScreenHeader title="Shop details" />
            <TextInput label="Shop name" value={shopName} onChangeText={setShopName} />
            <SelectInput label="Shop type" value={shopType} options={shopTypes} onChange={setShopType} />
            <TextInput
              label="Contact name"
              value={contactName}
              onChangeText={setContactName}
              placeholder="Enter a name"
              error={contactName.trim() ? undefined : 'Enter a contact name to continue.'}
            />
            <PrimaryButton label="Preview confirmation" icon="checkmark-outline" onPress={() => setConfirmation(true)} />
            <SecondaryButton label="Reset example" onPress={resetForm} />
            <View style={ui.row}>
              <IconButton label="Clear shop name" icon="close-outline" onPress={() => setShopName('')} />
              <Text style={[Typography.body, ui.copy, ui.muted]}>Clear shop name</Text>
            </View>
            <PrimaryButton label="Saving sample…" onPress={() => {}} loading />
            <SecondaryButton label="Unavailable action" onPress={() => {}} disabled />
            <Text aria-live="polite" style={[Typography.caption, ui.muted]}>{formMessage}</Text>
          </View>
        </Section>

        <Section title="Language & typography">
          <View style={ui.card}>
            <Text style={[Typography.display, ui.ink]}>Main heading</Text>
            <ScreenHeader title="Screen heading" />
            <Text style={[Typography.card, ui.ink]}>Card heading</Text>
            <Text style={[Typography.body, ui.muted]}>Body text for everyday shop tasks.</Text>
          </View>
          <View accessibilityRole="radiogroup" accessibilityLabel="Preview language" style={styles.section}>
            {SUPPORTED_LANGUAGES.map((option) => (
              <LanguageCard
                key={option.code}
                name={option.name}
                nativeName={option.nativeName}
                language={option.code}
                sample={i18n.getFixedT(option.code)('dashboard.title')}
                selected={language === option.code}
                onPress={() => setLanguage(option.code)}
              />
            ))}
          </View>
        </Section>

        <Section title="Feedback states">
          <StatusIndicator label="Stock count updated" tone="success" />
          <LoadingState label="Loading sample products…" />
          <EmptyState title="No items yet" message="Items will appear here as you add them." />
          <ErrorState message="The sample list could not be loaded." onRetry={() => setRetryMessage('Retry selected for the example list.')} />
          <Text aria-live="polite" style={[Typography.caption, ui.muted]}>{retryMessage}</Text>
        </Section>

        <Section title="Brand palette">
          <View style={styles.grid}>
            {swatches.map(([name, color]) => (
              <View key={name} style={[styles.gridCell, stacked && styles.fullWidth]}>
                <View style={[ui.card, styles.swatch]}>
                  <View style={[styles.swatchColor, { backgroundColor: color }]} />
                  <View style={styles.swatchCopy}>
                    <Text style={[Typography.caption, ui.ink]}>{name}</Text>
                    <Text style={[Typography.caption, ui.muted]}>{color}</Text>
                  </View>
                </View>
              </View>
            ))}
          </View>
        </Section>
      </ScrollView>

      <ConfirmationModal
        visible={confirmation}
        title="Confirm sample"
        message="This confirmation uses example data for the component preview."
        confirmLabel="Confirm sample"
        onCancel={dismissConfirmation}
        onConfirm={() => { dismissConfirmation(); setFormMessage('Sample confirmed.'); }}
      />
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  page: { flex: 1, backgroundColor: Colors.background },
  content: { padding: Spacing.md, paddingBottom: Spacing.xl, gap: Spacing.lg },
  brandHeader: { flexDirection: 'row', flexWrap: 'wrap', justifyContent: 'space-between', alignItems: 'center', gap: Spacing.sm },
  hero: { padding: Spacing.lg, paddingBottom: Spacing.sm, gap: Spacing.xs, borderRadius: Radius.lg, backgroundColor: Colors.primary },
  heroText: { color: BrandColors.warmCream },
  illustration: { width: '100%', height: 130 },
  section: { gap: Spacing.sm },
  grid: { flexDirection: 'row', flexWrap: 'wrap', gap: Spacing.sm },
  gridCell: { flexBasis: '45%', flexGrow: 1, minWidth: 0 },
  fullWidth: { flexBasis: '100%' },
  voicePanel: { flexDirection: 'row', flexWrap: 'wrap', alignItems: 'flex-start', justifyContent: 'center', padding: Spacing.sm },
  voiceCell: { flexBasis: '29%', flexGrow: 1, minWidth: 84 },
  swatch: { flex: 1, padding: 0, gap: 0, overflow: 'hidden', borderRadius: Radius.md },
  swatchColor: { height: 34, borderBottomColor: Colors.border, borderBottomWidth: 1 },
  swatchCopy: { padding: Spacing.sm, gap: 2, ...(Platform.OS === 'web' ? { overflowWrap: 'anywhere' as const } : {}) },
});
