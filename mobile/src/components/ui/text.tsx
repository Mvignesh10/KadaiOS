import {
  StyleSheet, Text as NativeText, TextInput as NativeTextInput,
  type StyleProp, type TextInputProps, type TextProps, type TextStyle,
} from 'react-native';

import { useAccessibilityPreferences } from '@/context/AccessibilityPreferences';

function useScaledStyle(style: StyleProp<TextStyle>): StyleProp<TextStyle> {
  const { textScale } = useAccessibilityPreferences();
  if (textScale === 1) return style;
  const { fontSize = 14, lineHeight } = StyleSheet.flatten(style) ?? {};
  return [style, { fontSize: Math.round(fontSize * textScale), lineHeight: lineHeight && Math.ceil(lineHeight * textScale) }];
}

export function Text({ style, ...props }: TextProps) {
  return <NativeText {...props} style={useScaledStyle(style)} />;
}

export function ScaledTextInput({ style, ...props }: TextInputProps) {
  return <NativeTextInput {...props} style={useScaledStyle(style)} />;
}
