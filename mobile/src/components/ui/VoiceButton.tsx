import { useEffect, useState } from 'react';
import { ActivityIndicator, Animated, Platform, Pressable, StyleSheet, View } from 'react-native';

import { useAccessibilityPreferences } from '@/context/AccessibilityPreferences';
import type { IconName } from '@/theme/features';
import { BrandColors, Colors, Radius, Spacing, Touch } from '@/theme/tokens';
import { Typography } from '@/theme/typography';

import { Icon, ui } from './shared';
import { Text } from './text';

const appearances = {
  idle: { label: 'Speak', icon: 'mic', surface: BrandColors.turmericYellow, ink: Colors.primary },
  listening: { label: 'Listening', icon: 'mic', surface: BrandColors.turmericYellow, ink: Colors.primary },
  processing: { label: 'Processing', icon: 'hourglass-outline', surface: Colors.info.surface, ink: Colors.info.text },
  speaking: { label: 'Speaking', icon: 'volume-high-outline', surface: Colors.neutral.surface, ink: Colors.neutral.text },
  success: { label: 'Success', icon: 'checkmark', surface: Colors.success.surface, ink: Colors.success.text },
  error: { label: 'Voice error', icon: 'alert-circle-outline', surface: Colors.error.surface, ink: Colors.error.text },
  unavailable: { label: 'Unavailable', icon: 'mic-off-outline', surface: Colors.disabled.surface, ink: Colors.disabled.text },
} as const satisfies Record<string, { label: string; icon: IconName; surface: string; ink: string }>;

export type VoiceState = keyof typeof appearances;

function usePulse(active: boolean) {
  const [opacity] = useState(() => new Animated.Value(0.75));
  const { reduceMotion } = useAccessibilityPreferences();

  useEffect(() => {
    opacity.setValue(0.75);
    if (!active || reduceMotion) return;
    const timing = { duration: 800, useNativeDriver: Platform.OS !== 'web', isInteraction: false };
    const animation = Animated.loop(Animated.sequence([
      Animated.timing(opacity, { ...timing, toValue: 0.2 }),
      Animated.timing(opacity, { ...timing, toValue: 0.75 }),
    ]));
    animation.start();
    return () => animation.stop();
  }, [active, opacity, reduceMotion]);

  return { opacity, reduceMotion };
}

export function VoiceButton({ state = 'idle', label, onPress, accessibilityHint, disabled = false, diameter = Touch.voice }: {
  state?: VoiceState;
  label?: string;
  onPress?: () => void;
  accessibilityHint?: string;
  disabled?: boolean;
  diameter?: number;
}) {
  const theme = appearances[state];
  const caption = label ?? theme.label;
  const busy = state === 'processing';
  const pulse = state === 'listening' || state === 'speaking';
  const blocked = disabled || busy || state === 'unavailable';
  const { opacity, reduceMotion } = usePulse(pulse);
  const content = (
    <>
      <View style={[styles.ringArea, { width: diameter + 8, height: diameter + 8 }]}>
        {pulse && <Animated.View style={[StyleSheet.absoluteFill, styles.ring, { opacity, borderColor: theme.ink }]} />}
        <View style={[styles.circle, {
          width: diameter, height: diameter, backgroundColor: disabled ? Colors.disabled.surface : theme.surface,
        }]}>
          {busy && !reduceMotion
            ? <ActivityIndicator color={theme.ink} aria-hidden />
            : <Icon name={theme.icon} color={disabled ? Colors.disabled.text : theme.ink} size={diameter >= 88 ? 38 : 30} />}
        </View>
      </View>
      <Text style={[Typography.button, styles.caption]}>{caption}</Text>
    </>
  );

  if (!onPress) return <View style={styles.control} aria-live="polite">{content}</View>;

  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={caption}
      accessibilityHint={accessibilityHint}
      aria-busy={busy}
      aria-disabled={blocked}
      disabled={blocked}
      onPress={onPress}
      style={({ pressed }) => [styles.control, pressed && ui.pressed]}>
      {content}
    </Pressable>
  );
}

const styles = StyleSheet.create({
  control: { alignItems: 'center', justifyContent: 'center', gap: Spacing.xs, padding: Spacing.xs, borderRadius: Radius.md },
  ringArea: { alignItems: 'center', justifyContent: 'center' },
  ring: { borderRadius: Radius.pill, borderWidth: 2 },
  circle: { borderRadius: Radius.pill, alignItems: 'center', justifyContent: 'center' },
  caption: { color: Colors.text, textAlign: 'center' },
});
