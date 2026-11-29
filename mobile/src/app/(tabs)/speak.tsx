import { VoiceAssistant } from '@/components/VoiceAssistant';
import { useApp } from '@/context/AppContext';

export default function SpeakScreen() {
  const { activeShop, preferredLanguage, account } = useApp();
  return activeShop ? <VoiceAssistant key={`${activeShop.id}/${account?.user.id ?? 'demo'}/${preferredLanguage}`}
    shop={activeShop} defaultLanguage={preferredLanguage} /> : null;
}
