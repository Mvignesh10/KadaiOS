import { Pressable, StyleSheet, View } from 'react-native';
import { Text } from '@/components/ui/text';

import { Features, type FeatureKey, type IconName } from '@/theme/features';
import { Colors, Radius, Spacing, Touch } from '@/theme/tokens';
import { Typography } from '@/theme/typography';

import { StatusIndicator } from './feedback';
import { Icon, ui } from './shared';

export function FeatureCard({ feature, label, description, onPress }: {
  feature: FeatureKey;
  label?: string;
  description?: string;
  onPress?: () => void;
}) {
  const appearance = Features[feature];
  const name = label ?? appearance.label;
  const style = [ui.card, styles.feature, { backgroundColor: appearance.surface, borderLeftColor: appearance.accent }];
  const content = (
    <>
      <View style={[ui.row, styles.featureIcons]}>
        <View style={onPress && styles.featureIcon}>
          <Icon name={appearance.icon} size={24} color={appearance.ink} />
        </View>
        {'secondaryIcon' in appearance && <Icon name={appearance.secondaryIcon} size={22} color={appearance.ink} />}
        {onPress && <Icon name="chevron-forward" size={18} color={appearance.ink} />}
      </View>
      <View style={styles.featureCopy}>
        <Text style={[Typography.button, { color: appearance.ink }]}>{name}</Text>
        {description && <Text style={[Typography.caption, styles.featureDescription, { color: appearance.ink }]}>{description}</Text>}
      </View>
    </>
  );
  return onPress ? (
    <Pressable accessibilityRole="button" accessibilityLabel={name} accessibilityHint={description}
      onPress={onPress} style={({ pressed }) => [style, pressed && ui.pressed]}>
      {content}
    </Pressable>
  ) : (
    <View style={style}>{content}</View>
  );
}

export function BusinessSummaryCard({ label, value, detail, icon = 'wallet-outline' }: {
  label: string;
  value: string;
  detail?: string;
  icon?: IconName;
}) {
  return (
    <View style={[ui.card, styles.summary]}>
      <View style={ui.row}>
        <Icon name={icon} color={Colors.success.text} />
        <Text style={[Typography.card, ui.copy, ui.ink]}>{label}</Text>
      </View>
      <Text style={[Typography.financial, styles.amount]}>{value}</Text>
      {detail && <Text style={[Typography.body, ui.muted]}>{detail}</Text>}
    </View>
  );
}

export function ProductCard({ name, detail, stockLabel, lowStock = false }: {
  name: string;
  detail?: string;
  stockLabel?: string;
  lowStock?: boolean;
}) {
  return (
    <View style={ui.card}>
      <View style={ui.row}>
        <View style={styles.productIcon}><Icon name="cube-outline" color={Colors.info.text} /></View>
        <View style={ui.copy}>
          <Text style={[Typography.card, ui.ink]}>{name}</Text>
          {detail && <Text style={[Typography.body, ui.muted]}>{detail}</Text>}
        </View>
      </View>
      {stockLabel && <StatusIndicator label={stockLabel} tone={lowStock ? 'warning' : 'success'} />}
    </View>
  );
}

export function LanguageCard({ name, nativeName, language, sample, character, surface, selected, onPress, disabled }: {
  name: string;
  nativeName: string;
  language: string;
  sample?: string;
  character?: string;
  surface?: string;
  selected: boolean;
  onPress: () => void;
  disabled?: boolean;
}) {
  const localized = {
    accessibilityLanguage: language,
    // React Native Web forwards lang to the underlying text element.
    lang: language,
  };

  return (
    <Pressable
      accessibilityRole="radio"
      aria-checked={selected}
      aria-disabled={disabled}
      disabled={disabled}
      onPress={onPress}
      style={({ pressed }) => [
        ui.card, ui.row, styles.language, selected && styles.selected,
        surface && { backgroundColor: surface }, disabled && styles.disabled, pressed && ui.pressed,
      ]}>
      {character && (
        <View style={styles.character}>
          <Text {...localized} aria-hidden style={[Typography.screen, styles.characterInk]}>{character}</Text>
        </View>
      )}
      <View style={ui.copy}>
        <Text {...localized} style={[Typography.card, ui.ink]}>{nativeName}</Text>
        {name !== nativeName && <Text style={[Typography.caption, ui.muted]}>{name}</Text>}
        {sample && <Text {...localized} style={[Typography.body, ui.muted]}>{sample}</Text>}
      </View>
      <Icon name={selected ? 'checkmark-circle' : 'ellipse-outline'} />
    </Pressable>
  );
}

const styles = StyleSheet.create({
  feature: { flex: 1, minHeight: Touch.min, minWidth: 0, justifyContent: 'space-between', borderWidth: 0, borderLeftWidth: 4 },
  featureIcons: { justifyContent: 'space-between' },
  featureCopy: { gap: Spacing.xs },
  featureIcon: {
    borderRadius: Radius.sm, padding: Spacing.sm, backgroundColor: 'rgba(255,255,255,0.58)',
  },
  featureDescription: { fontWeight: '400' },
  summary: { backgroundColor: Colors.success.surface },
  amount: { color: Colors.success.text },
  productIcon: {
    width: Touch.min, height: Touch.min, alignItems: 'center', justifyContent: 'center',
    borderRadius: Radius.sm, backgroundColor: Colors.info.surface,
  },
  language: { minHeight: Touch.min, borderColor: Colors.controlBorder, paddingVertical: Spacing.sm },
  selected: { borderColor: Colors.primary, backgroundColor: Colors.success.surface },
  character: { minWidth: Touch.min, paddingHorizontal: Spacing.xs, paddingVertical: Spacing.xs, alignItems: 'center', backgroundColor: Colors.surface, borderRadius: Radius.sm },
  characterInk: { color: Colors.primary },
  disabled: { backgroundColor: Colors.disabled.surface },
});
