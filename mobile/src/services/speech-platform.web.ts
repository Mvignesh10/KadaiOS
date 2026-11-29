import { compatibleVoice, speechError, type Recognition, type RecognitionEvents, type SynthesisEvents } from './speech-types';

interface BrowserResult {
  isFinal: boolean;
  0: { transcript: string };
}

interface BrowserRecognizer {
  lang: string;
  continuous: boolean;
  interimResults: boolean;
  maxAlternatives: number;
  onstart: (() => void) | null;
  onend: (() => void) | null;
  onnomatch: (() => void) | null;
  onerror: ((event: { error: string }) => void) | null;
  onresult: ((event: { resultIndex: number; results: ArrayLike<BrowserResult> }) => void) | null;
  start(): void;
  stop(): void;
  abort(): void;
}

function constructorForBrowser() {
  if (typeof window === 'undefined' || !window.isSecureContext) return undefined;
  const browser = window as typeof window & {
    SpeechRecognition?: new () => BrowserRecognizer;
    webkitSpeechRecognition?: new () => BrowserRecognizer;
  };
  return browser.SpeechRecognition ?? browser.webkitSpeechRecognition;
}

export function recognitionAvailable() {
  return !!constructorForBrowser();
}

export function createRecognition(events: RecognitionEvents): Recognition | null {
  const Provider = constructorForBrowser();
  if (!Provider) return null;
  const recognition = new Provider();
  recognition.continuous = false;
  recognition.interimResults = true;
  recognition.maxAlternatives = 1;
  recognition.onstart = events.onStart;
  recognition.onend = events.onEnd;
  recognition.onnomatch = () => events.onError('noSpeech');
  recognition.onerror = (event) => events.onError(speechError(event.error));
  recognition.onresult = ({ resultIndex, results }) => {
    for (let i = resultIndex; i < results.length; i += 1) {
      events.onResult(results[i][0].transcript, results[i].isFinal);
    }
  };
  return {
    async start(locale) {
      // Starting in the click handler lets the browser present its own microphone prompt.
      recognition.lang = locale;
      recognition.start();
    },
    stop() { recognition.stop(); },
    cancel() {
      recognition.onstart = recognition.onresult = recognition.onerror = recognition.onend = recognition.onnomatch = null;
      recognition.abort();
    },
  };
}

let speechRequest = 0;

export function stopSynthesis() {
  speechRequest += 1;
  if (typeof window !== 'undefined') window.speechSynthesis?.cancel();
}

async function installedVoices(engine: SpeechSynthesis) {
  const existing = engine.getVoices();
  if (existing.length) return existing;
  return new Promise<SpeechSynthesisVoice[]>((resolve) => {
    const finish = () => {
      clearTimeout(timer);
      engine.removeEventListener('voiceschanged', finish);
      resolve(engine.getVoices());
    };
    const timer = setTimeout(finish, 1200);
    engine.addEventListener('voiceschanged', finish, { once: true });
  });
}

export async function speakText(text: string, locale: string, events: SynthesisEvents) {
  const engine = typeof window === 'undefined' ? undefined : window.speechSynthesis;
  if (!engine || typeof SpeechSynthesisUtterance === 'undefined') return events.onError('unavailable');
  const request = ++speechRequest;
  const voices = await installedVoices(engine);
  if (request !== speechRequest) return;
  const voice = compatibleVoice(voices, locale, (candidate) => candidate.lang);
  if (!voice) return events.onError('language');
  const utterance = new SpeechSynthesisUtterance(text);
  utterance.lang = voice.lang;
  utterance.voice = voice;
  utterance.rate = 0.95;
  utterance.onstart = () => { if (request === speechRequest) events.onStart(); };
  utterance.onend = () => { if (request === speechRequest) events.onEnd(); };
  utterance.onerror = () => { if (request === speechRequest) events.onError('service'); };
  engine.cancel();
  engine.speak(utterance);
}
