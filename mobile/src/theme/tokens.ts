export const Palette = {
  primary: '#174D38',
  primaryDark: '#0F3727',
  primaryLight: '#E7F1EC',
  secondary: '#2C8B61',
  secondaryLight: '#DDF3E8',
  background: '#F5F7F1',
  surface: '#FFFFFF',
  surfaceMuted: '#EEF2EA',
  warning: '#D97706',
  warningLight: '#FEF3C7',
  error: '#DC3545',
  errorLight: '#FEE2E2',
  textPrimary: '#13261D',
  textSecondary: '#4A6155',
  textMuted: '#73877C',
  border: '#DCE5DA',
  webCanvas: '#E6ECE2',
} as const;

export const BrandColors = {
  marketGreen: '#115E48',
  turmericYellow: '#FFCB47',
  sunsetOrange: '#FF8652',
  skyBlue: '#3979D6',
  lotusPurple: '#8964C8',
  warmCream: '#FFF8E9',
  freshGreen: '#DDF3DD',
  softCoral: '#FFE1DC',
  white: '#FFFFFF',
} as const;

export const Colors = {
  background: BrandColors.warmCream,
  surface: BrandColors.white,
  text: '#172B23',
  secondaryText: '#40584E',
  primary: BrandColors.marketGreen,
  onPrimary: BrandColors.white,
  border: '#CEDCD2',
  controlBorder: '#76897F',
  focus: BrandColors.marketGreen,
  success: { surface: BrandColors.freshGreen, text: '#1A5735' },
  warning: { surface: '#FFF0C4', text: '#6E4108' },
  error: { surface: BrandColors.softCoral, text: '#8A2826' },
  info: { surface: '#E3EEFF', text: '#214D8E' },
  neutral: { surface: '#EAF0F4', text: '#425362' },
  disabled: { surface: '#E8EDEA', text: '#4E6158' },
  scrim: 'rgba(16,40,31,0.68)',
} as const;

export const Touch = { min: 48, voice: 72 } as const;

export const Spacing = {
  xs: 6,
  sm: 10,
  md: 16,
  lg: 22,
  xl: 28,
} as const;

export const Radius = {
  sm: 10,
  md: 16,
  lg: 22,
  pill: 999,
} as const;
