# Voice architecture

Speak sends a typed command, keyboard dictation, or a final microphone transcript to the existing FastAPI service. The Python parser uses language packs, exact decimal arithmetic, catalogue aliases and conversation context. It produces structured drafts, questions, and read-only results. The backend uses the same SQLite operations as manual billing, stock and money.

## Speech providers

| Platform | Recognition | Spoken replies |
| --- | --- | --- |
| Browser | `SpeechRecognition` or `webkitSpeechRecognition` on a secure context such as HTTPS or localhost. The actual service and locales depend on the browser. | Browser `speechSynthesis`, using a voice for the selected language. |
| Expo Go | Type commands or use the keyboard microphone where the keyboard supports dictation. | SDK 58 `expo-speech` uses installed device voices. |
| Android development build | `expo-speech-recognition` 58.0.1 loads the Android recognition service at runtime. The app checks that the module and recognizer are available before starting. | SDK 58 `expo-speech` uses installed device voices. |

The browser requests access when the user taps the microphone. The development build requests permission at the same point through the native provider. The app displays interim text and sends at most one final command per capture. Changing screens or sending a command stops active capture. Replies can be muted, replayed or stopped. A missing voice keeps the response readable. Recognition language errors fall back to the command field. Recognition locale availability is provider-specific, and the six text locales are available independently of microphone support.

The browser, Android service or keyboard may process audio externally. KadaiOS receives text and does not collect audio files. The backend stores expiring structured drafts and request fingerprints, plus confirmed business records and deliberately saved aliases or descriptions. It does not store full command transcripts. Typed commands and the deterministic parser work without an external AI provider. They require a connection to the shop backend. Neither Sarvam nor Whisper is enabled in this prototype.

## API and write safety

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/api/voice/capabilities` | Lists text locales and provider categories. Devices determine microphone and voice availability. |
| POST | `/api/voice/interpret` | Takes a transcript or an offered product choice, `locale`, `conversation_id` and `event_id`. Returns localized feedback, a structured card, and any required clarification or pending action. A recognized confirmation also needs the current `action_id`. |
| POST | `/api/voice/confirm` | Confirms a reviewed `action_id` in the same authorized conversation. |
| POST | `/api/voice/cancel` | Clears the draft and pending action. |
| GET, POST | `/api/products/{product_id}/aliases` | Lists shop nicknames or proposes one for confirmation. |
| DELETE | `/api/products/{product_id}/aliases/{alias_id}` | Removes a shop's approved nickname after a manual confirmation. |

All shop routes use `shop_id` and the existing account session or a shop-specific demo session. Drafts and event deduplication are scoped to the shop, authenticated session, and conversation. Reviews expire after eight minutes. Conversation state expires after 20 minutes of inactivity. Expired rows are pruned on subsequent activity. Changing shops creates a new conversation and clears the previous visible draft. Logout invalidates the account token.

Billing prices, fixed-precision quantities, batch eligibility, payment method and ownership are validated by the Phase 2 services. Transcripts never supply SQL or prices. The exact draft must be reviewed before it can be committed. A changed price issues a new review. Retrying the same event or confirmation after a lost response returns the original result within the conversation window. SQLite operation receipts and the atomic write path protect against a duplicate sale.

## Windows and Expo Go

Stop the previous Metro process. From the repository root run:

```powershell
docker compose up --build -d
cd mobile
npx.cmd expo start --go --lan --clear
```

The existing Git-ignored `mobile/.env.local` contains the laptop LAN URL. For setup on a different network set `EXPO_PUBLIC_API_URL=http://<laptop Wi-Fi IPv4>:8000` there. Check that `http://<laptop Wi-Fi IPv4>:8000/api/health` opens on the Android phone, then scan the Metro QR code in Expo Go. Tap **Try Demo Shop**, open **Speak**, and type or use the keyboard's microphone. Check replies using the phone's installed voices.

For the optional in-app microphone development build, install the Android SDK and a supported JDK, enable USB debugging, and connect the phone. Run these commands from `mobile`:

```powershell
npx.cmd expo install expo-dev-client
npx.cmd expo run:android --device
```

The first run generates and builds the Android project from the Expo config. The development app uses package ID `com.kadaios.prototype`. For subsequent starts open it from the phone and run:

```powershell
npx.cmd expo start --dev-client --lan --clear
```

[Expo Speech SDK 58](https://docs.expo.dev/versions/v58.0.0/sdk/speech/) · [Expo Speech Recognition](https://github.com/jamsch/expo-speech-recognition) · [Web Speech API](https://webaudio.github.io/web-speech-api/)
