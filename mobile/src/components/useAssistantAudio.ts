import { useFocusEffect } from 'expo-router';
import { useCallback, useRef, useState } from 'react';
import { AppState } from 'react-native';

import { createRecognition, recognitionAvailable, speakText, stopSynthesis } from '@/services/speech-platform';
import type { Recognition, SpeechError } from '@/services/speech-types';

type Capture = {
  provider?: Recognition;
  timer?: ReturnType<typeof setTimeout>;
  final?: string;
};

export function useAssistantAudio() {
  const capture = useRef<Capture | null>(null);
  const active = useRef(false);
  const [listening, setListening] = useState(false);
  const [starting, setStarting] = useState(false);
  const [speaking, setSpeaking] = useState(false);
  const [interim, setInterim] = useState('');
  const [error, setError] = useState<SpeechError>();
  const [synthesisError, setSynthesisError] = useState<SpeechError>();
  const [available, setAvailable] = useState(recognitionAvailable);

  const reset = useCallback((abort: boolean) => {
    const current = capture.current;
    capture.current = null;
    if (current?.timer) clearTimeout(current.timer);
    if (abort) current?.provider?.cancel();
    setStarting(false);
    setListening(false);
    setInterim('');
  }, []);
  const stopVoice = useCallback(() => {
    stopSynthesis();
    setSpeaking(false);
  }, []);
  const stopAll = useCallback(() => {
    reset(true);
    stopVoice();
  }, [reset, stopVoice]);

  useFocusEffect(useCallback(() => {
    active.current = true;
    setAvailable(recognitionAvailable());
    const listener = AppState.addEventListener('change', (state) => {
      active.current = state === 'active';
      if (state !== 'active') stopAll();
    });
    return () => {
      active.current = false;
      listener.remove();
      stopAll();
    };
  }, [stopAll]));

  const start = async (locale: string, onFinal: (text: string) => void) => {
    if (!active.current || capture.current) return;
    stopVoice();
    setError(undefined);
    const session: Capture = {};
    capture.current = session;
    setStarting(true);
    const fail = (error: SpeechError) => {
      if (capture.current !== session) return;
      reset(true);
      setError(error);
    };
    try {
      const provider = createRecognition({
        onStart: () => {
          if (capture.current !== session) return;
          setStarting(false);
          setListening(true);
        },
        onResult: (text, final) => {
          if (capture.current !== session) return;
          if (final && !session.final) session.final = text.trim().slice(0, 500);
          setInterim(text.trim());
        },
        onEnd: () => {
          if (capture.current !== session) return;
          reset(false);
          if (session.final) onFinal(session.final);
          else setError('noSpeech');
        },
        onError: fail,
      });
      if (!provider) return fail('unavailable');
      session.provider = provider;
      session.timer = setTimeout(() => fail('timeout'), 18_000);
      await provider.start(locale);
    } catch {
      fail('service');
    }
  };
  const finish = () => capture.current?.provider?.stop();
  const play = (message: string, locale: string) => {
    if (!active.current) return;
    reset(true);
    setSynthesisError(undefined);
    void speakText(message, locale, {
      onStart: () => setSpeaking(true),
      onEnd: () => setSpeaking(false),
      onError: (issue) => { setSpeaking(false); setSynthesisError(issue); },
    }).catch(() => { setSpeaking(false); setSynthesisError('service'); });
  };
  return { available, listening, starting, speaking, interim, error, synthesisError, start, finish, stopAll, stopVoice, play };
}
