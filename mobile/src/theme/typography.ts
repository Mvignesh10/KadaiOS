import { Platform, StyleSheet } from 'react-native';

const systemFont = Platform.OS === 'web'
  ? 'system-ui, "Noto Sans Tamil", "Noto Sans Malayalam", "Noto Sans Telugu", "Noto Sans Kannada", "Noto Sans Devanagari", "Nirmala UI", sans-serif'
  : undefined;

// Device font fallback supplies the appropriate script on Android and iOS.
const base = { fontFamily: systemFont, includeFontPadding: true };

export const Typography = StyleSheet.create({
  display: { ...base, fontSize: 32, fontWeight: '800' },
  screen: { ...base, fontSize: 24, fontWeight: '800' },
  card: { ...base, fontSize: 19, fontWeight: '700' },
  body: { ...base, fontSize: 16 },
  button: { ...base, fontSize: 16, fontWeight: '700' },
  financial: { ...base, fontSize: 32, fontWeight: '800', fontVariant: ['tabular-nums'] },
  caption: { ...base, fontSize: 14, fontWeight: '600' },
});
