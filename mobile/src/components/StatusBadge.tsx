import React from 'react';
import { StyleSheet, View } from 'react-native';
import { Text } from '@/components/ui/text';

import { Palette, Radius } from '@/theme/tokens';

type BadgeTone = 'primary' | 'secondary' | 'warning' | 'error' | 'neutral';

interface StatusBadgeProps {
  label: string;
  tone?: BadgeTone;
}

const TONE_STYLES: Record<BadgeTone, { bg: string; text: string }> = {
  primary: { bg: Palette.primaryLight, text: Palette.primary },
  secondary: { bg: Palette.secondaryLight, text: Palette.primary },
  warning: { bg: Palette.warningLight, text: Palette.warning },
  error: { bg: Palette.errorLight, text: Palette.error },
  neutral: { bg: Palette.surfaceMuted, text: Palette.textSecondary },
};

export function StatusBadge({ label, tone = 'neutral' }: StatusBadgeProps) {
  const colors = TONE_STYLES[tone];
  return (
    <View style={[styles.badge, { backgroundColor: colors.bg }]}>
      <Text style={[styles.label, { color: colors.text }]}>{label}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  badge: {
    alignSelf: 'flex-start',
    maxWidth: '100%',
    flexShrink: 1,
    paddingHorizontal: 10,
    paddingVertical: 5,
    borderRadius: Radius.pill,
  },
  label: {
    fontSize: 12,
    fontWeight: '700',
    letterSpacing: 0.2,
  },
});
