import { useState } from 'react';
import { ActivityIndicator, Pressable, StyleSheet } from 'react-native';
import { Text } from '@/components/ui/text';

import type { IconName } from '@/theme/features';
import { Colors, Radius, Spacing, Touch } from '@/theme/tokens';
import { Typography } from '@/theme/typography';

import { Icon, ui } from './shared';

type ActionProps = {
  label: string;
  onPress: () => void;
  icon?: IconName;
  disabled?: boolean;
  loading?: boolean;
};

function ActionButton({ label, onPress, icon, disabled, loading, secondary }: ActionProps & {
  secondary?: boolean;
}) {
  const [focused, setFocused] = useState(false);
  const blocked = disabled || loading;
  const foreground = disabled ? Colors.disabled.text : secondary ? Colors.primary : Colors.onPrimary;

  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={label}
      aria-disabled={!!blocked}
      aria-busy={!!loading}
      disabled={blocked}
      onPress={onPress}
      onFocus={() => setFocused(true)}
      onBlur={() => setFocused(false)}
      style={({ pressed }) => [
        styles.action,
        secondary && styles.secondary,
        disabled && styles.disabled,
        focused && ui.focus,
        pressed && ui.pressed,
      ]}>
      {loading ? <ActivityIndicator color={foreground} aria-hidden /> : icon && <Icon name={icon} color={foreground} />}
      <Text style={[Typography.button, styles.actionLabel, { color: foreground }]}>{label}</Text>
    </Pressable>
  );
}

export function PrimaryButton(props: ActionProps) {
  return <ActionButton {...props} />;
}

export function SecondaryButton(props: ActionProps) {
  return <ActionButton {...props} secondary />;
}

export function IconButton({ label, icon, onPress, disabled, loading }: ActionProps & { icon: IconName }) {
  const [focused, setFocused] = useState(false);
  const blocked = disabled || loading;
  const color = disabled ? Colors.disabled.text : Colors.primary;

  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={label}
      aria-disabled={!!blocked}
      aria-busy={!!loading}
      disabled={blocked}
      onPress={onPress}
      onFocus={() => setFocused(true)}
      onBlur={() => setFocused(false)}
      style={({ pressed }) => [styles.icon, disabled && styles.disabled, focused && ui.focus, pressed && ui.pressed]}>
      {loading ? <ActivityIndicator color={color} aria-hidden /> : <Icon name={icon} color={color} />}
    </Pressable>
  );
}

const styles = StyleSheet.create({
  action: {
    minHeight: Touch.min,
    minWidth: Touch.min,
    maxWidth: '100%',
    flexDirection: 'row',
    justifyContent: 'center',
    alignItems: 'center',
    paddingVertical: Spacing.sm,
    paddingHorizontal: Spacing.md,
    gap: Spacing.sm,
    backgroundColor: Colors.primary,
    borderColor: Colors.primary,
    borderWidth: 1,
    borderRadius: Radius.md,
  },
  secondary: { backgroundColor: Colors.surface, borderColor: Colors.primary },
  disabled: { backgroundColor: Colors.disabled.surface, borderColor: Colors.border },
  actionLabel: { flexShrink: 1, textAlign: 'center' },
  icon: {
    width: Touch.min,
    height: Touch.min,
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: Colors.surface,
    borderColor: Colors.controlBorder,
    borderWidth: 1,
    borderRadius: Radius.md,
  },
});
