// Browser Web Speech, with a visible editable-text handoff and no automatic submission.
export default function ({parentElement, data, setTriggerValue}) {
  const panel = parentElement.querySelector('.panel');
  const start = parentElement.querySelector('[data-start]');
  const micLabel = parentElement.querySelector('[data-mic-label]');
  const play = parentElement.querySelector('[data-play]');
  const stop = parentElement.querySelector('[data-stop]');
  const status = parentElement.querySelector('[role="status"]');
  const Recognizer = window.isSecureContext && (window.SpeechRecognition || window.webkitSpeechRecognition);
  const engine = window.speechSynthesis;
  const synth = engine && window.SpeechSynthesisUtterance;
  let recognition;
  let timer;

  panel.dataset.home = String(data.home);
  function view(state, message, buttonLabel = data.start) {
    panel.dataset.state = state;
    status.textContent = message;
    start.setAttribute('aria-label', buttonLabel);
    micLabel.textContent = buttonLabel;
  }
  view(Recognizer ? 'idle' : 'error', Recognizer ? '' : data.unavailable);
  start.disabled = !Recognizer;
  play.textContent = data.play;
  stop.textContent = data.stop;
  play.hidden = stop.hidden = !data.reply;
  const idle = () => {
    clearTimeout(timer);
    recognition = undefined;
    start.setAttribute('aria-label', data.start);
    micLabel.textContent = data.start;
  };

  start.onclick = () => {
    if (recognition) {
      view('processing', data.transcribing, data.finish);
      try {
        recognition.stop();
      } catch {
        recognition.abort();
        view('error', data.service);
        idle();
      }
      return;
    }
    try {
      let settled = false;
      const current = new Recognizer();
      const fail = message => {
        if (settled) return;
        settled = true;
        view('error', message);
        idle();
      };
      recognition = current;
      current.lang = data.locale;
      current.continuous = false;
      current.interimResults = false;
      current.onstart = () => { if (!settled) view('listening', data.listening, data.finish); };
      current.onspeechend = () => { if (!settled) view('processing', data.transcribing, data.finish); };
      current.onresult = ({results, resultIndex}) => {
        const transcript = Array.from(results).slice(resultIndex).filter(result => result.isFinal)
          .map(result => result[0].transcript).join(' ').trim();
        if (!settled && transcript) {
          settled = true;
          view('idle', transcript);
          idle();
          setTriggerValue('transcript', transcript.slice(0, 500));
        }
      };
      current.onnomatch = current.onend = () => fail(data.noSpeech);
      current.onerror = ({error}) => {
        const messages = {
          'not-allowed': data.denied, 'service-not-allowed': data.denied, 'no-speech': data.noSpeech,
          'language-not-supported': data.languageUnavailable,
        };
        fail(messages[error] ?? data.service);
      };
      view('opening', data.starting, data.finish);
      timer = setTimeout(() => {
        fail(data.timeout);
        current.abort();
      }, 15000);
      // Starting inside the tap keeps the browser's user gesture and permission prompt.
      current.start();
    } catch {
      view('error', data.service);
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
      recognition.onstart = recognition.onspeechend = null;
      recognition.onresult = recognition.onerror = recognition.onend = recognition.onnomatch = null;
      recognition.abort();
    }
    if (data.reply) engine?.cancel();
    start.onclick = play.onclick = stop.onclick = null;
  };
}
