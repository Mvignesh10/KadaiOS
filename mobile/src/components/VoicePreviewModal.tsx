import { Text } from '@/components/ui/text';

import { getLanguageOption } from '@/constants/languages';
import { languageTextProps, useCopy } from '@/locales';
import { Typography } from '@/theme/typography';
import type { LanguageCode } from '@/types/api';

import { PrimaryButton } from './ui/buttons';
import { Dialog, StatusIndicator } from './ui/feedback';
import { ui } from './ui/shared';

export function VoicePreviewModal({ visible, languageCode, onClose }: {
  visible: boolean;
  languageCode: LanguageCode;
  onClose: () => void;
}) {
  const t = useCopy();
  const language = getLanguageOption(languageCode);
  const localized = languageTextProps(language.locale);

  return (
    <Dialog visible={visible} title={t('voice.unavailable')} onClose={onClose} locale={language.locale}>
      <StatusIndicator label={t('module.phase3')} tone="warning" />
      <Text {...localized} style={[Typography.body, ui.ink]}>{t('voice.selected', { language: language.nativeName })}</Text>
      <Text {...localized} style={[Typography.body, ui.muted]}>{t('voice.future')}</Text>
      <PrimaryButton label={t('common.close')} onPress={onClose} />
    </Dialog>
  );
}
