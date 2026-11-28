import { useRouter } from 'expo-router';

import { InformationPage } from '@/components/InformationPage';
import { PrimaryButton } from '@/components/ui/buttons';
import { ui } from '@/components/ui/shared';
import { Text } from '@/components/ui/text';
import { useCopy } from '@/locales';
import { Typography } from '@/theme/typography';

export default function NotFoundScreen() {
  const router = useRouter();
  const t = useCopy();
  return (
    <InformationPage title={t('route.unavailable')}>
      <Text style={[Typography.body, ui.muted]}>{t('route.unavailableNote')}</Text>
      <PrimaryButton label={t('route.openApp')} icon="home-outline" onPress={() => router.replace('/')} />
    </InformationPage>
  );
}
