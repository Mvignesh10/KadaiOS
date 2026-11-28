import { useState } from 'react';
import { ScrollView, StyleSheet, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { VoicePreviewModal } from '@/components/VoicePreviewModal';
import { StatusIndicator } from '@/components/ui/feedback';
import { ScreenHeader } from '@/components/ui/navigation';
import { ui } from '@/components/ui/shared';
import { Text } from '@/components/ui/text';
import { VoiceButton } from '@/components/ui/VoiceButton';
import { useApp } from '@/context/AppContext';
import { useCopy } from '@/locales';
import { Colors, Spacing } from '@/theme/tokens';
import { Typography } from '@/theme/typography';

const commands = ['dashboard.commandBill', 'dashboard.commandStock', 'dashboard.commandSales'] as const;

export default function SpeakScreen() {
  const t = useCopy();
  const { preferredLanguage } = useApp();
  const [preview, setPreview] = useState(false);

  return (
    <SafeAreaView style={styles.screen} edges={['top', 'left', 'right']}>
      <ScrollView contentContainerStyle={styles.content}>
        <ScreenHeader title={t('voice.title')} description={t('voice.unavailable')} />
        <View style={[ui.card, styles.voice]}>
          <StatusIndicator label={t('module.phase3')} tone="warning" />
          <VoiceButton diameter={92} label={t('voice.preview')} onPress={() => setPreview(true)} />
          <Text style={[Typography.body, ui.muted]}>{t('voice.future')}</Text>
        </View>
        <View style={ui.card}>
          <Text role="heading" style={[Typography.card, ui.ink]}>{t('dashboard.voiceExamples')}</Text>
          {commands.map((key) => <Text key={key} style={[Typography.body, ui.ink]}>{t(key)}</Text>)}
        </View>
      </ScrollView>
      <VoicePreviewModal visible={preview} languageCode={preferredLanguage} onClose={() => setPreview(false)} />
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: Colors.background },
  content: { padding: Spacing.md, paddingBottom: Spacing.xl, gap: Spacing.md },
  voice: { backgroundColor: Colors.success.surface },
});
