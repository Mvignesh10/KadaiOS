import { Ionicons } from '@expo/vector-icons';
import { StyleSheet } from 'react-native';

import type { IconName } from '@/theme/features';
import { Colors, Radius, Spacing } from '@/theme/tokens';

export function Icon({ name, color = Colors.primary, size = 22 }: {
  name: IconName;
  color?: string;
  size?: number;
}) {
  return <Ionicons name={name} color={color} size={size} aria-hidden importantForAccessibility="no" />;
}

export const ui = StyleSheet.create({
  card: {
    backgroundColor: Colors.surface,
    borderColor: Colors.border,
    borderWidth: 1,
    borderRadius: Radius.lg,
    padding: Spacing.md,
    gap: Spacing.sm,
  },
  row: { flexDirection: 'row', alignItems: 'center', gap: Spacing.sm },
  copy: { flex: 1, minWidth: 0 },
  ink: { color: Colors.text },
  muted: { color: Colors.secondaryText },
  pressed: { opacity: 0.8 },
  focus: { outlineColor: Colors.focus, outlineWidth: 2, outlineStyle: 'solid', outlineOffset: 2 },
});
