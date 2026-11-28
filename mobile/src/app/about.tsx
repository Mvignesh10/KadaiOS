import { View } from 'react-native';

import { InformationPage } from '@/components/InformationPage';
import { StatusIndicator } from '@/components/ui/feedback';
import { AppLogo } from '@/components/ui/navigation';
import { ui } from '@/components/ui/shared';
import { Text } from '@/components/ui/text';
import { applicationVersion } from '@/constants/application';
import { languageTextProps, useCopy } from '@/locales';
import { Typography } from '@/theme/typography';

export default function AboutScreen() {
  const t = useCopy();
  const english = useCopy('en');
  const tamil = useCopy('ta');
  return (
    <InformationPage title={t('about.title')}>
      <View style={ui.card}>
        <AppLogo size={64} />
        <StatusIndicator label={t('settings.version', { version: applicationVersion })} tone="info" />
        <Text {...languageTextProps('en-IN')} style={[Typography.card, ui.ink]}>{english('welcome.tagline')}</Text>
        <Text {...languageTextProps('ta-IN')} style={[Typography.card, ui.ink]}>{tamil('welcome.tagline')}</Text>
        <Text style={[Typography.body, ui.muted]}>{t('about.description')}</Text>
        <Text style={[Typography.button, ui.ink]}>{t('about.hackathon')}</Text>
      </View>
      <View style={ui.card}>
        <Text role="heading" style={[Typography.card, ui.ink]}>{t('help.future')}</Text>
        <Text style={[Typography.body, ui.muted]}>{t('about.future')}</Text>
      </View>
    </InformationPage>
  );
}
