import { useId, useState } from 'react';
import {
  Pressable,
  StyleSheet,
  type TextInputProps,
  View,
} from 'react-native';

import { Colors, Radius, Spacing, Touch } from '@/theme/tokens';
import { Typography } from '@/theme/typography';

import { SecondaryButton } from './buttons';
import { Dialog } from './feedback';
import { Icon, ui } from './shared';
import { ScaledTextInput, Text } from './text';

export function TextInput({ label, hint, error, editable = true, ...props }: Omit<TextInputProps, 'style'> & {
  label: string;
  hint?: string;
  error?: string;
}) {
  const id = useId();
  const detailId = `${id}-detail`;
  const detail = error || hint;

  return (
    <View style={styles.field}>
      <Text style={[Typography.button, ui.ink]}>{label}</Text>
      <ScaledTextInput
        {...props}
        editable={editable}
        accessibilityLabel={props.accessibilityLabel ?? label}
        accessibilityHint={props.accessibilityHint ?? detail}
        accessibilityState={{ ...props.accessibilityState, disabled: !editable }}
        aria-disabled={!editable}
        aria-describedby={detail ? detailId : undefined}
        aria-invalid={error ? true : undefined}
        placeholderTextColor={Colors.secondaryText}
        underlineColorAndroid="transparent"
        style={[styles.control, styles.textInput, Typography.body, ui.ink, !editable && styles.disabled, !!error && styles.invalid]}
      />
      {detail && (
        <Text nativeID={detailId} aria-live={error ? 'polite' : undefined} style={[Typography.caption, error ? styles.errorText : ui.muted]}>
          {detail}
        </Text>
      )}
    </View>
  );
}

type Option = { value: string; label: string };

export function SelectInput({ label, options, value, onChange, disabled = false, placeholder = 'Choose an option', closeLabel = 'Cancel' }: {
  label: string;
  options: readonly Option[];
  value: string | null;
  onChange: (value: string) => void;
  disabled?: boolean;
  placeholder?: string;
  closeLabel?: string;
}) {
  const [open, setOpen] = useState(false);
  const valueId = useId();
  const blocked = disabled || options.length === 0;
  const visible = open && !blocked;
  const current = options.find((option) => option.value === value)?.label ?? placeholder;
  const close = () => setOpen(false);

  return (
    <View style={styles.field}>
      <Text style={[Typography.button, ui.ink]}>{label}</Text>
      <Pressable
        accessibilityRole="button"
        accessibilityLabel={label}
        accessibilityValue={{ text: current }}
        aria-describedby={valueId}
        aria-expanded={visible}
        aria-disabled={blocked}
        disabled={blocked}
        onPress={() => setOpen(true)}
        style={({ pressed }) => [styles.control, styles.option, blocked && styles.disabled, pressed && ui.pressed]}>
        <Text nativeID={valueId} style={[Typography.body, ui.copy, blocked ? styles.disabledText : ui.ink]}>{current}</Text>
        <Icon name="chevron-down" />
      </Pressable>
      {open && (
        <Dialog visible={visible} title={label} onClose={close}>
          <View accessibilityRole="radiogroup" accessibilityLabel={label} style={styles.options}>
            {options.map((option) => {
              const selected = value === option.value;
              return (
                <Pressable
                  key={option.value}
                  accessibilityRole="radio"
                  accessibilityLabel={option.label}
                  aria-checked={selected}
                  onPress={() => { close(); onChange(option.value); }}
                  style={({ pressed }) => [styles.control, styles.option, selected && styles.selected, pressed && ui.pressed]}>
                  <Text style={[Typography.body, ui.copy, ui.ink]}>{option.label}</Text>
                  <Icon name={selected ? 'checkmark-circle' : 'ellipse-outline'} />
                </Pressable>
              );
            })}
          </View>
          <SecondaryButton label={closeLabel} onPress={close} />
        </Dialog>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  field: { gap: Spacing.xs },
  control: {
    minHeight: Touch.min,
    borderColor: Colors.controlBorder,
    borderWidth: 1,
    borderRadius: Radius.md,
    backgroundColor: Colors.surface,
    paddingHorizontal: Spacing.sm,
  },
  textInput: { paddingVertical: Spacing.sm },
  option: { flexDirection: 'row', alignItems: 'center', gap: Spacing.sm, paddingVertical: Spacing.sm },
  options: { gap: Spacing.xs },
  selected: { backgroundColor: Colors.success.surface, borderColor: Colors.primary },
  disabled: { backgroundColor: Colors.disabled.surface },
  disabledText: { color: Colors.disabled.text },
  invalid: { borderColor: Colors.error.text },
  errorText: { color: Colors.error.text },
});
