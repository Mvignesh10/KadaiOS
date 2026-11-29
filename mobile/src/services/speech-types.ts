export type SpeechError = 'unavailable' | 'permission' | 'language' | 'noSpeech' | 'timeout' | 'service';

export interface RecognitionEvents {
  onStart: () => void;
  onResult: (text: string, final: boolean) => void;
  onEnd: () => void;
  onError: (error: SpeechError) => void;
}

export interface Recognition {
  start(locale: string): Promise<void>;
  stop(): void;
  cancel(): void;
}

export interface SynthesisEvents {
  onStart: () => void;
  onEnd: () => void;
  onError: (error: SpeechError) => void;
}

export function speechError(error: string): SpeechError {
  switch (error) {
    case 'not-allowed':
    case 'permission-denied': return 'permission';
    case 'language-not-supported':
    case 'language-unavailable': return 'language';
    case 'no-speech':
    case 'nomatch':
    case 'speech-timeout': return 'noSpeech';
    case 'audio-capture': return 'unavailable';
    default: return 'service';
  }
}

export function compatibleVoice<T>(voices: T[], locale: string, language: (voice: T) => string): T | undefined {
  const languageTag = (tag: string) => tag.toLowerCase().replaceAll('_', '-');
  const requested = languageTag(locale);
  return voices.find((voice) => languageTag(language(voice)) === requested)
    ?? voices.find((voice) => languageTag(language(voice)).split('-')[0] === requested.split('-')[0]);
}
