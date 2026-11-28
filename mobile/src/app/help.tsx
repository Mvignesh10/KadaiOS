import { View } from 'react-native';

import { InformationPage } from '@/components/InformationPage';
import { ui } from '@/components/ui/shared';
import { Text } from '@/components/ui/text';
import { useCopy } from '@/locales';
import { Typography } from '@/theme/typography';

const topics = ['navigation', 'language', 'demo', 'current', 'future'] as const;

export default function HelpScreen() {
  const t = useCopy();
  return (
    <InformationPage title={t('help.title')}>
      {topics.map((topic) => (
        <View key={topic} style={ui.card}>
          <Text role="heading" style={[Typography.card, ui.ink]}>{t(`help.${topic}`)}</Text>
          <Text style={[Typography.body, ui.muted]}>{t(`help.${topic}Description`)}</Text>
        </View>
      ))}
    </InformationPage>
  );
}
