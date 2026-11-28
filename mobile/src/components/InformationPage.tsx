import { useRouter } from 'expo-router';
import type { ReactNode } from 'react';
import { ScrollView, StyleSheet } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { useApp } from '@/context/AppContext';
import { useCopy } from '@/locales';
import { Colors, Spacing } from '@/theme/tokens';

import { ScreenHeader } from './ui/navigation';

export function InformationPage({ title, children }: { title: string; children: ReactNode }) {
  const router = useRouter();
  const t = useCopy();
  const { canEnterWorkspace } = useApp();
  const back = () => router.canGoBack() ? router.back() : router.replace(canEnterWorkspace ? '/(tabs)/more' : '/');
  return (
    <SafeAreaView style={styles.screen}>
      <ScrollView contentContainerStyle={styles.content}>
        <ScreenHeader title={title} onBack={back} backLabel={t('common.back')} />
        {children}
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: Colors.background },
  content: { padding: Spacing.md, paddingBottom: Spacing.xl, gap: Spacing.md },
});
