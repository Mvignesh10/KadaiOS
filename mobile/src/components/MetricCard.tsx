import { Ionicons } from '@expo/vector-icons';
import React from 'react';
import { StyleSheet, View } from 'react-native';
import { Text } from '@/components/ui/text';

import { Palette, Radius, Spacing } from '@/theme/tokens';

interface MetricCardProps {
  label: string;
  value: string;
  subtitle?: string;
  icon: keyof typeof Ionicons.glyphMap;
  tone?: 'primary' | 'secondary' | 'warning' | 'error';
}

const TONE_MAP = {
  primary: { iconBg: Palette.primaryLight, iconColor: Palette.primary, valueColor: Palette.textPrimary },
  secondary: { iconBg: Palette.secondaryLight, iconColor: Palette.secondary, valueColor: Palette.primary },
  warning: { iconBg: Palette.warningLight, iconColor: Palette.warning, valueColor: Palette.warning },
  error: { iconBg: Palette.errorLight, iconColor: Palette.error, valueColor: Palette.error },
};

export function MetricCard({
  label,
  value,
  subtitle,
  icon,
  tone = 'primary',
}: MetricCardProps) {
  const styleSet = TONE_MAP[tone];
  return (
    <View style={styles.card}>
      <View style={styles.topRow}>
        <View style={[styles.iconWrap, { backgroundColor: styleSet.iconBg }]}>
          <Ionicons name={icon} size={20} color={styleSet.iconColor} />
        </View>
        <Text style={styles.label}>
          {label}
        </Text>
      </View>
      <Text style={[styles.value, { color: styleSet.valueColor }]}>
        {value}
      </Text>
      {subtitle ? (
        <Text style={styles.subtitle}>
          {subtitle}
        </Text>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    flex: 1,
    minWidth: '46%',
    backgroundColor: Palette.surface,
    borderRadius: Radius.md,
    padding: Spacing.md,
    borderWidth: 1,
    borderColor: Palette.border,
    gap: 8,
  },
  topRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
  },
  iconWrap: {
    width: 34,
    height: 34,
    borderRadius: Radius.sm,
    alignItems: 'center',
    justifyContent: 'center',
  },
  label: {
    flex: 1,
    minWidth: 0,
    fontSize: 13,
    fontWeight: '600',
    color: Palette.textSecondary,
  },
  value: {
    fontSize: 22,
    fontWeight: '800',
    letterSpacing: -0.4,
  },
  subtitle: {
    fontSize: 12,
    color: Palette.textMuted,
    fontWeight: '500',
  },
});
