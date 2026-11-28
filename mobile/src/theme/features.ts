import type { Ionicons } from '@expo/vector-icons';

import { BrandColors, Colors } from './tokens';

export type IconName = keyof typeof Ionicons.glyphMap;

type FeatureAppearance = {
  label: string;
  icon: IconName;
  secondaryIcon?: IconName;
  accent: string;
  surface: string;
  ink: string;
};

export const Features = {
  billing: { label: 'My Bills', icon: 'receipt-outline', accent: BrandColors.sunsetOrange, surface: '#FFE8DC', ink: '#7B3418' },
  inventory: { label: 'My Stock', icon: 'cube-outline', accent: BrandColors.skyBlue, surface: Colors.info.surface, ink: Colors.info.text },
  cashFlow: { label: 'My Money', icon: 'wallet-outline', accent: '#D95F59', surface: BrandColors.softCoral, ink: Colors.error.text },
  voice: { label: 'Speak', icon: 'mic-outline', accent: BrandColors.turmericYellow, surface: BrandColors.turmericYellow, ink: BrandColors.marketGreen },
  stockout: { label: 'Stock Warnings', icon: 'warning-outline', accent: '#DE971C', surface: Colors.warning.surface, ink: Colors.warning.text },
  neighbourhood: { label: 'Nearby Shops', icon: 'storefront-outline', accent: BrandColors.marketGreen, surface: BrandColors.freshGreen, ink: Colors.success.text },
  expiryRescue: { label: 'Save Products', icon: 'calendar-outline', accent: '#E98A68', surface: '#FFEADB', ink: '#763720' },
  bulkPurchasing: { label: 'Buy Together', icon: 'basket-outline', accent: '#238E84', surface: '#D9F3ED', ink: '#145650' },
  intelligence: { label: 'Smart Tips', icon: 'trending-up-outline', accent: BrandColors.lotusPurple, surface: '#EEE4FF', ink: '#533689' },
  offlineSync: { label: 'Offline Updates', icon: 'cloud-offline-outline', accent: '#738BA0', surface: Colors.neutral.surface, ink: Colors.neutral.text },
  basicPhone: { label: 'Call or Text', icon: 'call-outline', secondaryIcon: 'chatbox-ellipses-outline', accent: '#6E8090', surface: '#EBEFF4', ink: '#425362' },
} as const satisfies Record<string, FeatureAppearance>;

export type FeatureKey = keyof typeof Features;
