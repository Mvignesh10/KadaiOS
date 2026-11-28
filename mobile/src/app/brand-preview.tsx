import { Image } from 'expo-image';
import { Redirect } from 'expo-router';
import { ScrollView, StyleSheet, View } from 'react-native';
import { Text } from '@/components/ui/text';
import { SafeAreaView } from 'react-native-safe-area-context';

const brand = {
  green: '#115E48',
  cream: '#FFF8E9',
  fresh: '#DDF3DD',
  coral: '#FFE1DC',
  white: '#FFFFFF',
};

const concepts = __DEV__
  ? [
      {
        name: 'A · Kirana Mic',
        source: require('../../assets/branding/concepts/a-kirana-mic.svg'),
        surface: brand.cream,
        meaning: 'A striped kirana awning frames a microphone built into the shop doorway.',
      },
      {
        name: 'B · Market Voice',
        source: require('../../assets/branding/concepts/b-market-voice.svg'),
        surface: brand.coral,
        meaning: 'The shopfront becomes a speech bubble, with a waveform at the counter.',
      },
      {
        name: 'C · Kadai K',
        source: require('../../assets/branding/concepts/c-kadai-k.svg'),
        surface: brand.fresh,
        meaning: 'An awning, a sound arc and a rising arrow form a K for everyday shop growth.',
      },
    ]
  : [];

const iconSizes = [48, 32, 24];

export default function BrandPreview() {
  if (!__DEV__) return <Redirect href="/" />;

  return (
    <SafeAreaView style={styles.page}>
      <ScrollView contentContainerStyle={styles.content}>
        <View style={styles.intro}>
          <Text accessibilityRole="header" style={styles.title}>KadaiOS brand preview</Text>
          <Text style={styles.tagline}>Your shop. Your voice.</Text>
          <Text accessibilityLanguage="ta" style={styles.tamil}>உங்க கடை. உங்க குரல்.</Text>
        </View>

        {concepts.map((concept) => (
          <View key={concept.name} style={styles.card}>
            <View style={[styles.lockup, { backgroundColor: concept.surface }]}>
              <Image
                accessible={false}
                source={concept.source}
                style={styles.heroIcon}
                contentFit="contain"
              />
              <Text style={styles.wordmark}>KadaiOS</Text>
            </View>
            <View style={styles.details}>
              <Text accessibilityRole="header" style={styles.conceptName}>{concept.name}</Text>
              <Text style={styles.meaning}>{concept.meaning}</Text>
              <View style={styles.samples}>
                {iconSizes.map((size) => (
                  <View key={size} style={styles.sample}>
                    <View style={styles.sampleFrame}>
                      <Image
                        accessible={false}
                        source={concept.source}
                        style={{ width: size, height: size }}
                        contentFit="contain"
                      />
                    </View>
                    <Text style={styles.sizeLabel}>{size} px</Text>
                  </View>
                ))}
              </View>
            </View>
          </View>
        ))}
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  page: { flex: 1, backgroundColor: brand.cream },
  content: { padding: 20, gap: 20 },
  intro: { paddingVertical: 12, gap: 5 },
  title: { color: brand.green, fontSize: 30, fontWeight: '800', letterSpacing: -0.8 },
  tagline: { color: brand.green, fontSize: 18, fontWeight: '600' },
  tamil: { color: brand.green, fontSize: 16 },
  card: { backgroundColor: brand.white, borderColor: brand.fresh, borderWidth: 1, borderRadius: 24, overflow: 'hidden' },
  lockup: { alignItems: 'center', padding: 24, gap: 10 },
  heroIcon: { width: 128, height: 128 },
  wordmark: { color: brand.green, fontSize: 38, fontWeight: '900', letterSpacing: -1.6 },
  details: { padding: 18, gap: 6 },
  conceptName: { color: brand.green, fontSize: 21, fontWeight: '800' },
  meaning: { color: brand.green, fontSize: 15, lineHeight: 22 },
  samples: { flexDirection: 'row', flexWrap: 'wrap', gap: 20, marginTop: 12 },
  sample: { alignItems: 'center', gap: 4 },
  sampleFrame: { height: 48, width: 48, alignItems: 'center', justifyContent: 'center' },
  sizeLabel: { color: brand.green, fontSize: 13, fontVariant: ['tabular-nums'] },
});
