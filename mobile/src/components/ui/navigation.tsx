import { Image, type ImageSource } from 'expo-image';
import { Platform, Pressable, StyleSheet, View } from 'react-native';

import { useEffectiveFontScale } from '@/context/AccessibilityPreferences';
import type { IconName } from '@/theme/features';
import { BrandColors, Colors, Radius, Spacing, Touch } from '@/theme/tokens';
import { Typography } from '@/theme/typography';

import { IconButton } from './buttons';
import { Icon, ui } from './shared';
import { Text } from './text';

const officialMark = require('../../../assets/branding/icon.svg');

export function AppLogo({ source = officialMark, name = 'KadaiOS', size = 44, showWordmark = true }: {
  source?: ImageSource | number;
  name?: string;
  size?: number;
  showWordmark?: boolean;
}) {
  return (
    <View style={ui.row}>
      <Image
        source={source}
        contentFit="contain"
        style={{ width: size, height: size }}
        accessible={!showWordmark}
        accessibilityLabel={showWordmark ? undefined : name}
      />
      {showWordmark && <Text style={[Typography.card, styles.wordmark]}>{name}</Text>}
    </View>
  );
}

export function ScreenHeader({ title, description, onBack, backLabel = 'Go back' }: {
  title: string;
  description?: string;
  onBack?: () => void;
  backLabel?: string;
}) {
  return (
    <View style={[ui.row, styles.header]}>
      {onBack && <IconButton label={backLabel} icon="arrow-back" onPress={onBack} />}
      <View style={ui.copy}>
        <Text role="heading" style={[Typography.screen, ui.ink]}>{title}</Text>
        {description && <Text style={[Typography.body, ui.muted]}>{description}</Text>}
      </View>
    </View>
  );
}

const destinations = [
  { key: 'home', label: 'Home', icon: 'home-outline' },
  { key: 'bills', label: 'Bills', icon: 'receipt-outline' },
  { key: 'speak', label: 'Speak', icon: 'mic' },
  { key: 'stock', label: 'Stock', icon: 'cube-outline' },
  { key: 'more', label: 'More', icon: 'ellipsis-horizontal-outline' },
] as const satisfies readonly { key: string; label: string; icon: IconName }[];

export type Destination = (typeof destinations)[number]['key'];

export function BottomNavigation({ selected, onSelect, labels, label = 'Main navigation' }: {
  selected: Destination;
  onSelect: (destination: Destination) => void;
  labels?: Partial<Record<Destination, string>>;
  label?: string;
}) {
  const fontScale = useEffectiveFontScale();
  const tabWidth = Math.max(Touch.min, Math.ceil(44 * fontScale));
  return (
    <View role="navigation" accessibilityLabel={label} style={styles.nav}>
      {destinations.map((item) => {
        const speak = item.key === 'speak';
        const destination = item.key;
        const active = selected === destination;
        const caption = labels?.[destination] ?? item.label;

        return (
          <Pressable
            key={destination}
            accessibilityRole="button"
            accessibilityLabel={caption}
            accessibilityState={Platform.OS === 'web' ? undefined : { selected: active }}
            aria-current={active ? 'page' : undefined}
            onPress={() => onSelect(destination)}
            style={({ pressed }) => [
              styles.destination, { flexBasis: tabWidth },
              active && styles.active, pressed && ui.pressed,
            ]}>
            <View style={speak ? styles.speak : styles.navIcon}>
              <Icon name={item.icon} size={speak ? 25 : 21} />
            </View>
            <Text style={[Typography.caption, styles.destinationLabel, active && styles.activeLabel]}>{caption}</Text>
          </Pressable>
        );
      })}
    </View>
  );
}

const styles = StyleSheet.create({
  wordmark: { color: Colors.primary, flexShrink: 1 },
  header: { alignItems: 'flex-start' },
  nav: {
    flexDirection: 'row', flexWrap: 'wrap', gap: 2, alignItems: 'stretch',
    backgroundColor: Colors.surface, borderColor: Colors.border, borderWidth: 1,
    borderRadius: Radius.md, padding: Spacing.xs,
  },
  destination: {
    flexGrow: 1, minWidth: Touch.min, minHeight: Touch.min, alignItems: 'center',
    justifyContent: 'center', borderRadius: Radius.sm, paddingVertical: Spacing.xs, paddingHorizontal: 2, gap: 3,
  },
  active: { backgroundColor: Colors.success.surface },
  navIcon: { minHeight: 30, justifyContent: 'center' },
  speak: { width: 42, height: 42, alignItems: 'center', justifyContent: 'center', backgroundColor: BrandColors.turmericYellow, borderRadius: Radius.pill },
  destinationLabel: { color: Colors.secondaryText, textAlign: 'center', maxWidth: '100%' },
  activeLabel: { color: Colors.primary, fontWeight: '800' },
});
