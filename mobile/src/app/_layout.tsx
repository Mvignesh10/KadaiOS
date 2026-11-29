import { Stack } from 'expo-router';
import * as SplashScreen from 'expo-splash-screen';
import { StatusBar } from 'expo-status-bar';
import { useRef } from 'react';
import { Platform, StyleSheet, View } from 'react-native';
import { SafeAreaProvider } from 'react-native-safe-area-context';

import { getLanguageOption } from '@/constants/languages';
import { AppProvider, useApp } from '@/context/AppContext';
import { AccessibilityPreferencesProvider, useAccessibilityPreferences } from '@/context/AccessibilityPreferences';
import { languageTextProps } from '@/locales';
import { Palette } from '@/theme/tokens';

export const unstable_settings = { anchor: 'index' };

if (Platform.OS !== 'web') {
  void SplashScreen.preventAutoHideAsync().catch(() => {});
}

export default function RootLayout() {
  const splashHidden = useRef(false);

  const onRootLayout = () => {
    if (splashHidden.current) return;
    splashHidden.current = true;
    SplashScreen.hide();
  };

  return (
    <SafeAreaProvider>
      <AccessibilityPreferencesProvider>
        <AppProvider>
          <StatusBar style="dark" />
          <View style={styles.outerShell} onLayout={Platform.OS === 'web' ? undefined : onRootLayout}>
            <AppNavigator />
          </View>
        </AppProvider>
      </AccessibilityPreferencesProvider>
    </SafeAreaProvider>
  );
}

function AppNavigator() {
  const { preferredLanguage, initializing, canEnterWorkspace } = useApp();
  const { reduceMotion } = useAccessibilityPreferences();
  return (
    <View style={styles.mobileFrame} {...languageTextProps(getLanguageOption(preferredLanguage).locale)}>
      <Stack screenOptions={{
        headerShown: false,
        contentStyle: { backgroundColor: Palette.background },
        animation: reduceMotion ? 'none' : 'fade',
      }}>
        <Stack.Screen name="index" options={{ animation: 'none' }} />
        <Stack.Screen name="welcome" options={{ animation: 'none' }} />
        <Stack.Screen name="language" />
        <Stack.Screen name="setup" />
        <Stack.Protected guard={initializing || canEnterWorkspace}>
          <Stack.Screen name="(tabs)" />
          <Stack.Screen name="settings" />
          <Stack.Screen name="rescue" />
          <Stack.Screen name="stock-warnings" />
          <Stack.Screen name="smart-tips" />
          <Stack.Screen name="notifications" />
          <Stack.Screen name="tool/[feature]" />
          <Stack.Screen name="product" />
          <Stack.Screen name="product-form" />
          <Stack.Screen name="stock-change" />
          <Stack.Screen name="bill-create" />
          <Stack.Screen name="receipt" />
          <Stack.Screen name="money" />
          <Stack.Screen name="money-entry" />
          <Stack.Screen name="transactions" />
        </Stack.Protected>
      </Stack>
    </View>
  );
}

const styles = StyleSheet.create({
  outerShell: {
    flex: 1,
    backgroundColor: Platform.OS === 'web' ? Palette.webCanvas : Palette.background,
    alignItems: 'center',
  },
  mobileFrame: {
    flex: 1,
    width: '100%',
    maxWidth: Platform.OS === 'web' ? 460 : undefined,
    backgroundColor: Palette.background,
    ...(Platform.OS === 'web'
      ? {
          borderLeftWidth: 1,
          borderRightWidth: 1,
          borderColor: Palette.border,
        }
      : {}),
  },
});
