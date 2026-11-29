import { useEffect, useRef, useState } from 'react';
import { Platform, StyleSheet, View } from 'react-native';

import { AssistantCard } from '@/components/AssistantCard';
import { BusinessCard, BusinessFeedback, BusinessHeading, BusinessPage, expenseKeys, operationError, payKeys } from '@/components/BusinessUI';
import { PrimaryButton, SecondaryButton } from '@/components/ui/buttons';
import { StatusIndicator } from '@/components/ui/feedback';
import { SelectInput, TextInput } from '@/components/ui/fields';
import { Text } from '@/components/ui/text';
import { VoiceButton } from '@/components/ui/VoiceButton';
import { useAssistantAudio } from '@/components/useAssistantAudio';
import { getLanguageOption, SUPPORTED_LANGUAGES } from '@/constants/languages';
import { useApp } from '@/context/AppContext';
import { languageTextProps, useCopy, type CopyKey } from '@/locales';
import { ApiError, businessWrite } from '@/services/api';
import type { SpeechError } from '@/services/speech-types';
import { Colors, Spacing } from '@/theme/tokens';
import { Typography } from '@/theme/typography';
import type { LanguageCode } from '@/types/api';
import type { ShopScope } from '@/types/operations';
import type { Alias, AssistantLocale, VoiceResponse } from '@/types/voice';

const examples = ['dashboard.commandBill', 'dashboard.commandStock', 'dashboard.commandSales'] as const;
const micErrors = {
  unavailable: 'assist.micUnavailable', permission: 'assist.denied', language: 'assist.languageUnavailable',
  noSpeech: 'assist.noSpeech', timeout: 'assist.timeout', service: 'assist.speechService',
} as const satisfies Record<SpeechError, CopyKey>;
const options = SUPPORTED_LANGUAGES.map((option) => ({ value: option.code, label: option.nativeName }));
const token = () => `kadai-${Date.now()}-${Math.random().toString(36).slice(2)}`;
type Request = {
  path: string;
  body: object;
  transcript?: string;
};

export function VoiceAssistant({ shop, defaultLanguage }: { shop: ShopScope; defaultLanguage: LanguageCode }) {
  const { refreshDashboard } = useApp();
  const [language, setLanguage] = useState(defaultLanguage);
  const t = useCopy(language);
  const { locale } = getLanguageOption(language);
  const [conversation] = useState(token);
  const [command, setCommand] = useState('');
  const [transcript, setTranscript] = useState('');
  const [result, setResult] = useState<VoiceResponse>();
  const [voiceOutput, setVoiceOutput] = useState(true);
  const [fault, setFault] = useState<CopyKey>();
  const [retry, setRetry] = useState<Request>();
  const [busy, setBusy] = useState(false);
  const [editing, setEditing] = useState(false);
  const sending = useRef(false);
  const mounted = useRef(true);
  const active = useRef<{ shop: ShopScope; locale: AssistantLocale } | null>(null);
  const audio = useAssistantAudio();

  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
      const current = active.current;
      if (current) void businessWrite(current.shop, 'voice/cancel', {
        conversation_id: conversation, event_id: token(), locale: current.locale,
      }).catch(() => {});
    };
  }, [conversation]);

  const apply = (response: VoiceResponse) => {
    setResult(response);
    setEditing(false);
    if (response.status === 'saved') void refreshDashboard();
    if (voiceOutput) audio.play(response.message, response.locale);
  };
  const send = async (request: Request) => {
    if (sending.current) return;
    sending.current = true;
    audio.stopAll();
    setBusy(true);
    setFault(undefined);
    setRetry(undefined);
    active.current = { shop, locale };
    if (request.transcript !== undefined) setTranscript(request.transcript);
    try {
      const response = await businessWrite<VoiceResponse>(shop, request.path, request.body);
      if (mounted.current) apply(response);
    } catch (error) {
      if (mounted.current) {
        setFault(operationError(error));
        if (error instanceof ApiError && (error.isConnectionError || error.status >= 500)) setRetry(request);
      }
    } finally {
      sending.current = false;
      if (mounted.current) setBusy(false);
    }
  };
  const turn = (path: string, body: object, shown?: string) => {
    if (retry) return;
    void send({ path, transcript: shown, body: { conversation_id: conversation, event_id: token(), locale, ...body } });
  };
  const sendText = (value: string, shown = value) => {
    const clean = value.trim();
    if (!clean) return;
    setCommand('');
    turn('voice/interpret', { transcript: clean, action_id: editing ? null : result?.pending_action_id }, shown.trim());
  };
  const remove = async (product: number, alias: number) => {
    if (sending.current || result?.card?.kind !== 'aliases') return;
    sending.current = true;
    setBusy(true);
    setFault(undefined);
    const current = result.card;
    try {
      await businessWrite(shop, `products/${product}/aliases/${alias}`, undefined, 'DELETE');
      const aliases = await businessWrite<Alias[]>(shop, `products/${product}/aliases`, undefined, 'GET');
      if (mounted.current) setResult({ ...result, card: { ...current, aliases } });
    } catch (error) {
      if (mounted.current) setFault(operationError(error));
    } finally {
      sending.current = false;
      if (mounted.current) setBusy(false);
    }
  };
  const waiting = busy || !!retry || audio.starting || audio.listening;
  const micLabel = audio.listening ? t('assist.stopMic') : audio.starting ? t('assist.starting') : t('assist.startMic');
  const showCancel = result && !['saved', 'cancelled', 'answer'].includes(result.status);
  const showPayment = result?.required === 'bill_payment' || result?.required === 'money_payment';
  const spoken = result ? languageTextProps(result.locale) : languageTextProps(locale);
  const nextStep = result?.required === 'quantity' ? t('ops.quantity') : t('assist.command');
  return <BusinessPage title={t('voice.title')}>
    <View {...languageTextProps(locale)} style={styles.content}>
      <BusinessCard tone="success">
        <SelectInput label={t('assist.language')} options={options} value={language} closeLabel={t('common.close')}
          disabled={waiting} onChange={(next) => { audio.stopAll(); setLanguage(getLanguageOption(next).code); }} />
        <View style={styles.microphone}>
          <VoiceButton diameter={100} label={audio.available ? micLabel : t('assist.micUnavailable')}
            state={!audio.available ? 'unavailable' : audio.listening ? 'listening' : audio.speaking ? 'speaking' : busy || audio.starting ? 'processing' : 'idle'}
            disabled={busy || !!retry || audio.starting}
            accessibilityHint={t('assist.privacy')}
            onPress={() => {
              if (audio.listening) audio.finish();
              else void audio.start(locale, (text) => sendText(text));
            }} />
        </View>
        {!audio.available && <Text style={styles.muted}>{t(Platform.OS === 'web' ? 'assist.webFallback' : 'assist.nativeFallback')}</Text>}
        {audio.available && <Text style={styles.muted}>{t('assist.privacy')}</Text>}
        {audio.error && <StatusIndicator label={t(micErrors[audio.error])} tone="warning" announce />}
        {audio.interim ? <Text style={styles.transcript}>{audio.interim}</Text> : null}
        <SecondaryButton label={t(voiceOutput ? 'assist.mute' : 'assist.unmute')} onPress={() => {
          if (voiceOutput) audio.stopVoice();
          setVoiceOutput(!voiceOutput);
        }} icon={voiceOutput ? 'volume-mute-outline' : 'volume-high-outline'} />
      </BusinessCard>

      {transcript ? <BusinessCard><BusinessLineContent heading={t('assist.heard')} text={transcript} lang={locale} /></BusinessCard> : null}
      {busy && <StatusIndicator label={t('assist.processing')} tone="info" announce />}
      {fault && <BusinessFeedback error={fault} />}
      {retry && <PrimaryButton label={t('assist.retry')} onPress={() => void send(retry)} loading={busy} />}
      {result && <>
        <BusinessCard tone={result.status === 'error' ? 'error' : result.status === 'saved' ? 'success' : 'info'}>
          <View aria-live="polite">
            <Text {...spoken} style={styles.response}>{result.message}</Text>
          </View>
          <SecondaryButton label={t(audio.speaking ? 'assist.stopVoice' : 'assist.replay')}
            icon={audio.speaking ? 'stop-outline' : 'volume-high-outline'}
            disabled={waiting} onPress={() => {
              if (audio.speaking) audio.stopVoice();
              else audio.play(result.message, result.locale);
            }} />
          {audio.synthesisError && <Text style={styles.muted}>{t(
            audio.synthesisError === 'language' ? 'assist.noVoice' : 'assist.outputUnavailable',
          )}</Text>}
        </BusinessCard>
        {result.card && <AssistantCard key={result.card.kind} card={result.card} language={language} busy={waiting}
          select={(id) => turn('voice/interpret', { selected_product_id: id })}
          teach={(id, alias) => turn(`products/${id}/aliases`, { alias })}
          remove={(id, alias) => void remove(id, alias)} />}
        {showPayment && <View style={styles.buttons}>
          {(result.required === 'bill_payment' ? ['cash', 'upi', 'credit'] as const : ['cash', 'upi'] as const).map((method) =>
            <SecondaryButton key={method} label={t(payKeys[method])} disabled={waiting}
              onPress={() => sendText(method, t(payKeys[method]))} />)}
        </View>}
        {result.required === 'purchase_date' && <SecondaryButton label={t('ops.today')} disabled={waiting}
          onPress={() => sendText('today', t('ops.today'))} />}
        {result.required === 'category' && <View style={styles.buttons}>
          {Object.entries(expenseKeys).map(([category, label]) =>
            <SecondaryButton key={category} label={t(label)} onPress={() => sendText(category, t(label))} disabled={waiting} />)}
        </View>}
        {result.pending_action_id && !editing && <>
          <PrimaryButton label={t(result.card?.kind === 'bill' ? 'ops.confirmBill' : 'ops.confirm')}
            icon="checkmark-outline" disabled={waiting} onPress={() => turn('voice/confirm', { action_id: result.pending_action_id })} />
          {result.card?.kind === 'bill' && <SecondaryButton label={t('ops.editBill')} disabled={waiting}
            onPress={() => { setEditing(true); setCommand(''); }} />}
        </>}
        {showCancel && <SecondaryButton label={t('ops.cancel')} disabled={waiting}
          onPress={() => turn('voice/cancel', { action_id: result.pending_action_id })} />}
      </>}
      <BusinessCard>
        {editing && <Text style={styles.muted}>{t('assist.editHint')}</Text>}
        <TextInput label={nextStep} placeholder={t('assist.commandHint')} multiline value={command}
          maxLength={500} onChangeText={setCommand} editable={!waiting} />
        <PrimaryButton label={t('assist.send')} icon="send-outline" disabled={!command.trim() || waiting}
          onPress={() => sendText(command)} />
      </BusinessCard>
      {!result && <BusinessCard>
        <BusinessHeading>{t('dashboard.voiceExamples')}</BusinessHeading>
        {examples.map((key) => <SecondaryButton key={key} label={t(key)} disabled={waiting} onPress={() => setCommand(t(key))} />)}
        <Text style={styles.muted}>{t('assist.aliasExample')}</Text>
      </BusinessCard>}
    </View>
  </BusinessPage>;
}

function BusinessLineContent({ heading, text, lang }: { heading: string; text: string; lang: string }) {
  return <><Text style={styles.muted}>{heading}</Text><Text {...languageTextProps(lang)} style={styles.transcript}>{text}</Text></>;
}

const styles = StyleSheet.create({
  content: { gap: Spacing.sm },
  microphone: { alignItems: 'center' },
  buttons: { flexDirection: 'row', flexWrap: 'wrap', gap: Spacing.xs },
  muted: { ...Typography.body, color: Colors.secondaryText },
  transcript: { ...Typography.body, color: Colors.text },
  response: { ...Typography.card, color: Colors.text },
});
