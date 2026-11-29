// Browser Web Speech, with a visible editable-text handoff and no automatic submission.
export default function ({parentElement, data, setTriggerValue}) {
  const start = parentElement.querySelector('[data-start]');
  const play = parentElement.querySelector('[data-play]');
  const stop = parentElement.querySelector('[data-stop]');
  const status = parentElement.querySelector('[role="status"]');
  const Recognizer = window.isSecureContext && (window.SpeechRecognition || window.webkitSpeechRecognition);
  const engine = window.speechSynthesis;
  const synth = engine && window.SpeechSynthesisUtterance;
  let recognition;
  let timer;

  start.textContent = data.start;
  start.disabled = !Recognizer;
  play.textContent = data.play;
  stop.textContent = data.stop;
  play.hidden = stop.hidden = !data.reply;
  if (!Recognizer) status.textContent = data.unavailable;

  const idle = () => {
    clearTimeout(timer);
    recognition = undefined;
    start.textContent = data.start;
  };

  start.onclick = () => {
    if (recognition) {
      recognition.stop();
      return;
    }
    let finished = false;
    recognition = new Recognizer();
    recognition.lang = data.locale;
    recognition.continuous = false;
    recognition.interimResults = true;
    recognition.onresult = ({results, resultIndex}) => {
      for (let index = resultIndex; index < results.length; index++) {
        const result = results[index];
        status.textContent = result[0].transcript;
        if (result.isFinal && !finished) {
          finished = true;
          setTriggerValue('transcript', result[0].transcript.slice(0, 500));
        }
      }
    };
    recognition.onnomatch = () => { status.textContent = data.noSpeech; };
    recognition.onend = idle;
    recognition.onerror = ({error}) => {
      status.textContent = ['not-allowed', 'service-not-allowed', 'audio-capture'].includes(error)
        ? data.denied : error === 'no-speech' ? data.noSpeech
        : error === 'language-not-supported' ? data.languageUnavailable : data.service;
      idle();
    };
    status.textContent = data.starting;
    start.textContent = data.finish;
    try {
      recognition.start();
      timer = setTimeout(() => {
        status.textContent = data.timeout;
        recognition?.abort();
      }, 15000);
    } catch {
      status.textContent = data.service;
      idle();
    }
  };

  play.onclick = () => {
    if (!synth) {
      status.textContent = data.outputUnavailable;
      return;
    }
    const voices = engine.getVoices();
    const locale = data.replyLocale.toLowerCase();
    const voice = voices.find(item => item.lang.toLowerCase() === locale)
      || voices.find(item => item.lang.toLowerCase().split('-')[0] === locale.split('-')[0]);
    if (!voice) {
      status.textContent = data.noVoice;
      return;
    }
    const utterance = new SpeechSynthesisUtterance(data.reply);
    utterance.lang = voice.lang;
    utterance.voice = voice;
    utterance.rate = 0.95;
    utterance.onerror = ({error}) => {
      if (error !== 'canceled' && error !== 'interrupted') status.textContent = data.outputUnavailable;
    };
    engine.cancel();
    engine.speak(utterance);
  };
  stop.onclick = () => engine?.cancel();

  return () => {
    clearTimeout(timer);
    if (recognition) {
      recognition.onresult = recognition.onerror = recognition.onend = recognition.onnomatch = null;
      recognition.abort();
    }
    if (data.reply) engine?.cancel();
    start.onclick = play.onclick = stop.onclick = null;
  };
}
