import type { ReactNode } from 'react';
import { useId } from 'react';
import { ActivityIndicator, Modal, ScrollView, StyleSheet, View } from 'react-native';
import { Text } from '@/components/ui/text';

import { Colors, Radius, Spacing } from '@/theme/tokens';
import { Typography } from '@/theme/typography';
import { languageTextProps } from '@/locales';

import { PrimaryButton, SecondaryButton } from './buttons';
import { Icon, ui } from './shared';

const statusIcons = {
  success: 'checkmark-circle-outline',
  warning: 'warning-outline',
  error: 'alert-circle-outline',
  info: 'information-circle-outline',
  neutral: 'remove-circle-outline',
} as const;

type StatusTone = keyof typeof statusIcons;

export function StatusIndicator({ label, tone = 'neutral', announce = false }: {
  label: string;
  tone?: StatusTone;
  announce?: boolean;
}) {
  const { surface, text } = Colors[tone];
  return (
    <View style={[ui.row, styles.pill, { backgroundColor: surface }]} aria-live={announce ? 'polite' : undefined}>
      <Icon name={statusIcons[tone]} color={text} size={18} />
      <Text style={[Typography.caption, styles.wrap, { color: text }]}>{label}</Text>
    </View>
  );
}

export function AlertCard({ title, message, tone = 'warning', action, announce = false }: {
  title: string;
  message?: string;
  tone?: StatusTone;
  action?: { label: string; onPress: () => void };
  announce?: boolean;
}) {
  const { surface, text } = Colors[tone];
  return (
    <View style={[ui.card, { backgroundColor: surface }]} aria-live={announce ? 'polite' : undefined}>
      <View style={ui.row}>
        <Icon name={statusIcons[tone]} color={text} />
        <Text role="heading" style={[Typography.card, styles.wrap, { color: text }]}>{title}</Text>
      </View>
      <Text style={[Typography.body, { color: text }]}>{message}</Text>
      {action && <SecondaryButton {...action} />}
    </View>
  );
}

export function LoadingState({ label = 'Loading…' }: { label?: string }) {
  return (
    <View style={[ui.card, ui.row]} aria-live="polite" aria-busy>
      <ActivityIndicator color={Colors.primary} aria-hidden />
      <Text style={[Typography.body, ui.copy, ui.ink]}>{label}</Text>
    </View>
  );
}

export function EmptyState({ title, message, action }: {
  title: string;
  message?: string;
  action?: { label: string; onPress: () => void };
}) {
  return (
    <View style={ui.card}>
      <Icon name="basket-outline" size={28} />
      <Text role="heading" style={[Typography.card, ui.ink]}>{title}</Text>
      {message && <Text style={[Typography.body, ui.muted]}>{message}</Text>}
      {action && <SecondaryButton {...action} />}
    </View>
  );
}

export function ErrorState({ title = 'Something went wrong', message, onRetry, retryLabel = 'Try again' }: {
  title?: string;
  message: string;
  onRetry?: () => void;
  retryLabel?: string;
}) {
  return (
    <AlertCard
      title={title}
      message={message}
      tone="error"
      announce
      action={onRetry ? { label: retryLabel, onPress: onRetry } : undefined}
    />
  );
}

export function Dialog({ visible, title, onClose, children, locale }: {
  visible: boolean;
  title: string;
  onClose: () => void;
  children: ReactNode;
  locale?: string;
}) {
  const titleId = useId();
  return (
    <Modal transparent animationType="none" visible={visible} onRequestClose={onClose} aria-labelledby={titleId}>
      <View style={styles.scrim}>
        <View accessibilityViewIsModal {...(locale ? languageTextProps(locale) : {})} style={styles.dialog}>
          <ScrollView keyboardShouldPersistTaps="handled" contentContainerStyle={styles.dialogContent}>
            <Text nativeID={titleId} role="heading" style={[Typography.screen, ui.ink]}>{title}</Text>
            {children}
          </ScrollView>
        </View>
      </View>
    </Modal>
  );
}

export function ConfirmationModal({
  visible, title, message, onCancel, onConfirm, confirmLabel, cancelLabel = 'Cancel', loading = false,
}: {
  visible: boolean;
  title: string;
  message: string;
  onCancel: () => void;
  onConfirm: () => void;
  confirmLabel: string;
  cancelLabel?: string;
  loading?: boolean;
}) {
  return (
    <Dialog visible={visible} title={title} onClose={loading ? () => {} : onCancel}>
      {message && <Text style={[Typography.body, ui.muted]}>{message}</Text>}
      <View style={styles.dialogActions}>
        <PrimaryButton label={confirmLabel} onPress={onConfirm} loading={loading} />
        <SecondaryButton label={cancelLabel} onPress={onCancel} disabled={loading} />
      </View>
    </Dialog>
  );
}

const styles = StyleSheet.create({
  pill: {
    alignSelf: 'flex-start', maxWidth: '100%', paddingHorizontal: Spacing.sm,
    paddingVertical: Spacing.xs, borderRadius: Radius.pill, gap: Spacing.xs,
  },
  wrap: { flexShrink: 1 },
  scrim: { flex: 1, backgroundColor: Colors.scrim, padding: Spacing.md, justifyContent: 'center', alignItems: 'center' },
  dialog: { maxHeight: '90%', maxWidth: 420, width: '100%', backgroundColor: Colors.surface, borderRadius: Radius.lg },
  dialogContent: { padding: Spacing.lg, gap: Spacing.md },
  dialogActions: { gap: Spacing.sm },
});
