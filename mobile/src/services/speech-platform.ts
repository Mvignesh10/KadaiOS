import { requireOptionalNativeModule } from 'expo';

import { compatibleVoice, speechError, type Recognition, type RecognitionEvents, type SynthesisEvents } from './speech-types';

type NativeRecognizer = typeof import('expo-speech-recognition').ExpoSpeechRecognitionModule;

function recognizer() {
  try {
    return requireOptionalNativeModule<NativeRecognizer>('ExpoSpeechRecognition');
  } catch {
    return null;
  }
}

export function recognitionAvailable() {
  try {
    return recognizer()?.isRecognitionAvailable() ?? false;
  } catch {
    return false;
  }
}

export function createRecognition(events: RecognitionEvents): Recognition | null {
  const module = recognizer();
  if (!module || !recognitionAvailable()) return null;
  let active = true;
  const detach = () => subscriptions.forEach((subscription) => subscription.remove());
  const subscriptions = [
    module.addListener('start', () => { if (active) events.onStart(); }),
    module.addListener('result', ({ results, isFinal }) => {
      if (active && results[0]?.transcript) events.onResult(results[0].transcript, isFinal);
    }),
    module.addListener('nomatch', () => { if (active) events.onError('noSpeech'); }),
    module.addListener('error', ({ error }) => { if (active) events.onError(speechError(error)); }),
    module.addListener('end', () => {
      detach();
      if (active) events.onEnd();
      active = false;
    }),
  ];
  return {
    async start(locale) {
      if (!(await module.requestPermissionsAsync()).granted) {
        if (active) events.onError('permission');
        return;
      }
      if (!active) return;
      module.start({ lang: locale, interimResults: true, continuous: false, maxAlternatives: 1 });
    },
    stop() { if (active) module.stop(); },
    cancel() {
      if (!active) return;
      active = false;
      detach();
      module.abort();
    },
  };
}

let speechRequest = 0;

export function stopSynthesis() {
  speechRequest += 1;
  void import('expo-speech').then((speech) => speech.stop()).catch(() => {});
}

export async function speakText(text: string, locale: string, events: SynthesisEvents) {
  const request = ++speechRequest;
  try {
    const speech = await import('expo-speech');
    const voices = await speech.getAvailableVoicesAsync();
    if (request !== speechRequest) return;
    const voice = compatibleVoice(voices, locale, (candidate) => candidate.language);
    if (!voice) return events.onError('language');
    await speech.stop();
    if (request !== speechRequest) return;
    speech.speak(text, {
      language: voice.language, voice: voice.identifier, rate: 0.95,
      onStart: () => { if (speechRequest === request) events.onStart(); },
      onDone: () => { if (speechRequest === request) events.onEnd(); },
      onStopped: () => { if (speechRequest === request) events.onEnd(); },
      onError: () => { if (speechRequest === request) events.onError('service'); },
    });
  } catch {
    if (speechRequest === request) events.onError('unavailable');
  }
}
