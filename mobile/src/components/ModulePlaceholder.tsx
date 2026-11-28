import { Ionicons } from '@expo/vector-icons';
import { useRouter } from 'expo-router';
import React from 'react';
import { Pressable, ScrollView, StyleSheet, View } from 'react-native';
import { Text } from '@/components/ui/text';

import { StatusBadge } from '@/components/StatusBadge';
import { useCopy } from '@/locales';
import { Palette, Radius, Spacing } from '@/theme/tokens';

interface ModulePlaceholderProps {
  title: string;
  phaseLabel: string;
  icon: keyof typeof Ionicons.glyphMap;
  description: string;
  plannedCapabilities: string[];
  phaseOneNote?: string;
}

export function ModulePlaceholder({
  title,
  phaseLabel,
  icon,
  description,
  plannedCapabilities,
  phaseOneNote,
}: ModulePlaceholderProps) {
  const router = useRouter();
  const t = useCopy();

  return (
    <ScrollView
      style={styles.container}
      contentContainerStyle={styles.content}
      showsVerticalScrollIndicator={false}>
      <View style={styles.heroCard}>
        <View style={styles.iconCircle}>
          <Ionicons name={icon} size={34} color={Palette.primary} />
        </View>
        <StatusBadge label={phaseLabel} tone="warning" />
        <Text style={styles.title}>{title}</Text>
        <Text style={styles.description}>{description}</Text>
      </View>

      <View style={styles.sectionCard}>
        <Text style={styles.sectionTitle}>{t('module.planned')}</Text>
        <View style={styles.list}>
          {plannedCapabilities.map((item) => (
            <View key={item} style={styles.listRow}>
              <Ionicons
                name="time-outline"
                size={18}
                color={Palette.secondary}
              />
              <Text style={styles.listText}>{item}</Text>
            </View>
          ))}
        </View>
      </View>

      {phaseOneNote ? (
        <View style={styles.infoCard}>
          <Ionicons
            name="information-circle-outline"
            size={20}
            color={Palette.primary}
          />
          <Text style={styles.infoText}>{phaseOneNote}</Text>
        </View>
      ) : null}

      <Pressable
        onPress={() => router.replace('/(tabs)')}
        style={({ pressed }) => [styles.backBtn, pressed && styles.pressed]}
        accessibilityRole="button"
        accessibilityLabel={t('module.home')}>
        <Ionicons name="home-outline" size={20} color={Palette.surface} aria-hidden />
        <Text style={styles.backBtnText}>{t('module.home')}</Text>
      </Pressable>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: Palette.background,
  },
  content: {
    padding: Spacing.md,
    paddingBottom: Spacing.xl,
    gap: Spacing.md,
  },
  heroCard: {
    backgroundColor: Palette.surface,
    borderRadius: Radius.lg,
    padding: Spacing.lg,
    borderWidth: 1,
    borderColor: Palette.border,
    alignItems: 'center',
    gap: 12,
  },
  iconCircle: {
    width: 68,
    height: 68,
    borderRadius: Radius.pill,
    backgroundColor: Palette.primaryLight,
    alignItems: 'center',
    justifyContent: 'center',
  },
  title: {
    fontSize: 22,
    fontWeight: '800',
    color: Palette.textPrimary,
    textAlign: 'center',
  },
  description: {
    fontSize: 15,
    lineHeight: 22,
    color: Palette.textSecondary,
    textAlign: 'center',
  },
  sectionCard: {
    backgroundColor: Palette.surface,
    borderRadius: Radius.md,
    padding: Spacing.md,
    borderWidth: 1,
    borderColor: Palette.border,
    gap: 12,
  },
  sectionTitle: {
    fontSize: 15,
    fontWeight: '700',
    color: Palette.textPrimary,
  },
  list: {
    gap: 10,
  },
  listRow: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    gap: 10,
  },
  listText: {
    flex: 1,
    fontSize: 14,
    lineHeight: 20,
    color: Palette.textSecondary,
  },
  infoCard: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    gap: 10,
    backgroundColor: Palette.primaryLight,
    borderRadius: Radius.md,
    padding: Spacing.md,
  },
  infoText: {
    flex: 1,
    fontSize: 13,
    lineHeight: 19,
    color: Palette.primary,
    fontWeight: '600',
  },
  backBtn: {
    minHeight: 54,
    borderRadius: Radius.md,
    backgroundColor: Palette.primary,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 8,
  },
  backBtnText: {
    color: Palette.surface,
    fontSize: 16,
    fontWeight: '700',
  },
  pressed: {
    opacity: 0.85,
  },
});
