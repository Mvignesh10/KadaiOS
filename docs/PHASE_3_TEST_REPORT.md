# KadaiOS Phase 3 final verification

Verification date is 29 November 2026. The review used the Phase 1 and 2 reports, the previous Phase 3 results, and the current parser, conversation service, SQLite write path, Expo interface, and speech adapters.

## Final counts

| Check group | Passed | Failed | Executed |
| --- | ---: | ---: | ---: |
| Backend cases | 175 | 0 | 175 |
| Chrome app scenarios | 9 | 0 | 9 |
| Native adapter checks with test doubles | 3 | 0 | 3 |
| Browser transcription probes | 0 | 2 | 2 |
| Browser English synthesis-start probes | 2 | 0 | 2 |
| Frontend, bundle and Expo config checks | 6 | 0 | 6 |
| Docker startup and restart persistence | 3 | 0 | 3 |
| Total | 198 | 2 | 200 |

The totals count each check once. The 175 passing backend cases were also repeated in Docker. Seven acceptance checks remain pending, covering physical Expo Go, the Android development-build microphone, Android speech playback, audible browser playback and actual voices for the five other locales, TalkBack, system font scaling, and hardware Back.

## Backend and text parser

| Suite | Passed | Failed | Total |
| --- | ---: | ---: | ---: |
| Phase 1 regressions | 13 | 0 | 13 |
| Phase 2 regressions | 8 | 0 | 8 |
| Phase 3 parser, numeric and integration cases | 154 | 0 | 154 |
| Backend total | 175 | 0 | 175 |

The backend suite passed on Windows and repeated with the same result inside the isolated Docker backend. Both runs emitted one Starlette/AnyIO deprecation warning. The first Windows invocation hit a permission error in pytest's shared temporary directory. Giving pytest a fresh per-run temporary directory resolved the setup errors.

### Multilingual transcript dataset

The counts combine the 120 existing vocabulary cases and 12 held-out cases. They measure parsing of supplied text, including code-switching and regional Tamil examples. Speech recognition probes are recorded below.

| Language | Vocabulary | Held-out | Passed | Failed | Total |
| --- | ---: | ---: | ---: | ---: | ---: |
| Tamil | 40 | 3 | 43 | 0 | 43 |
| Tanglish | 20 | 2 | 22 | 0 | 22 |
| English | 20 | 3 | 23 | 0 | 23 |
| Malayalam | 10 | 1 | 11 | 0 | 11 |
| Telugu | 10 | 1 | 11 | 0 | 11 |
| Kannada | 10 | 1 | 11 | 0 | 11 |
| Hindi | 10 | 1 | 11 | 0 | 11 |
| Total | 120 | 12 | 132 | 0 | 132 |

The suite also passed multilingual digits and number words, exact decimals, fractional units and conversions, and rejection of fractional packets and incompatible units. The samples cover documented vocabulary. Accent and dialect recognition require speech testing.

## Required ₹60 end-to-end bill

The FastAPI tests used a fresh SQLite database for each case. The fictional Murugan Stores fixture had exactly three Milk packets at ₹30 and eight Bread packets at ₹40.

| Command | Observed result |
| --- | --- |
| ரெண்டு பால் பாக்கெட், ஒரு பிரெட் பில் போடு. | ₹100 draft with both products. The assistant asked for payment and issued no confirmation token. |
| Bread வேண்டாம். | ₹60 draft with only two Milk packets. The assistant still asked for payment. |
| Cash. | ₹60 Cash review with a confirmation token. Sales and receipts remained at baseline. |
| சரி, பில் போடு. | Exactly one ₹60 sale was saved. |

Milk changed from 3 to 1 and Bread remained at 8. The sale recorded a single Milk stock movement for −2 packets. Sales, cash receipts, and the dashboard's sales and received totals each increased by ₹60. Transaction history contained the sale once, the receipt endpoint returned the saved receipt, and the same confirmation event and action returned the same result on retry. Chrome repeated the flow on the isolated stack, recovered the original receipt after a dropped confirmation response, displayed the receipt, and returned to Home.

A separate test injected a SQLite failure during the second sale item. The transaction rolled back, the money summary and both stock counts stayed at baseline, and retrying the event after removing the fault saved the bill once.

### Bug fixed

When multiple bill products lacked quantities, the draft retained only the last product awaiting clarification. This could leave an earlier product off the reviewed bill. The draft now retains unresolved products in request order and asks for each quantity before offering confirmation. Existing saved drafts with a single unresolved product still load. A new regression reproduced the problem before the fix and passed afterward.

## Functional and safety coverage

| Area | Result |
| --- | --- |
| Voice assistant interface | Chrome rendered Speak and the command reply. The send action was reachable at 320 × 600. Browser event checks covered interim text, selected locale and duplicate final callbacks. |
| Typed fallback and failure handling | Chrome submitted commands to FastAPI with the recognition constructor missing, after an injected permission event, and after denying permission through the browser itself. A dropped backend request showed a connection error and retried the original event. |
| Context, products and aliases | The backend verified exact and ambiguous matches, misspellings that require a selection, missing products, approved nickname storage and reuse in another conversation, listing, and removal. It also verified corrections, adding more, clarifications and cancellation. The approved nickname resolved correctly in a new session after a restart of the isolated backend. |
| Stock, money and summaries | Confirmed stock additions, expenses and other income passed. Six localized sales replies rendered in Chrome. Backend tests verified summary amounts and transaction history. |
| Unsafe or invalid writes | Insufficient stock, expired stock, invalid and ambiguous quantities, conflicting payment methods, missing products, stale and unauthorized confirmations, concurrent oversell protection, repeated events and confirmation retries passed. Cancelling left stock, money totals and transaction history at baseline. |
| Shop and session isolation | API tests rejected confirmation from another shop or session and after logout. Chrome switched from Murugan Stores to Raja Stores and cleared the old draft. |
| Native adapter and Expo Go | Three adapter checks exercised an absent optional native module, an unavailable device recognizer, and permission denial and granted locale dispatch using a test double. Android bundle export, Expo config introspection and SDK package compatibility passed. Physical Expo Go launch, typing, dictation, and development-build recognition remain pending for Phase 3. |
| Chrome and Edge microphone probes | Both browsers opened fake audio capture and detected speech from a generated English WAV. Chrome ended without a final result. Edge returned an empty final transcript. Typed fallback reached the real stock API in both. |
| Speech synthesis | Chrome and Edge emitted a real synthesis start event for an English reply with an installed English voice. With six simulated installed voices, Chrome passed locale and reply text dispatch and showed the missing-voice message when no matching voice was supplied. Audible playback, installed voices for the five other locales and Android TTS remain pending. |
| Frontend checks | TypeScript, direct ESLint with Expo's flat config, Expo compatibility, Android export, Android config introspection, and the existing locale check passed. All six catalogues have 437 matching keys and passed interpolation and fallback checks. There is no committed frontend test runner. Browser scenarios exercised the built app against FastAPI. |

## Docker verification

The main KadaiOS project passed `docker compose -p kadaios up -d --no-recreate --no-build --wait`. Chrome rendered the real Welcome screen at `http://localhost:3000` and showed **Try Demo Shop**. Its proxied health endpoint reported three shops and 73 inventory rows, and its capabilities endpoint returned all six text locales.

A separate project, `kadaios-phase3verify-20261129`, built the current source and started a fresh SQLite volume with three seeded demo shops. Its web and API ports were `13000` and `18000` on loopback. The fixture and browser writes used that isolated volume. The nickname, receipt and adjusted Milk stock persisted through an isolated backend restart. The root `.env` file was absent, Compose's `.env` loading was disabled, and the Docker build contexts exclude `.env` files. The stack and typed assistant ran without mandatory OpenAI, Google, Sarvam or other API keys. Browser and device speech providers may use their own external services.

The main stock data, pre-existing temporary KadaiOS stacks, and other Docker projects were left in place. No Docker cleanup or volume deletion was performed.

## Physical Android verification

If the normal KadaiOS backend is already running, keep it running. Otherwise start it from the repository root. On a phone connected to the same Wi-Fi, open the existing LAN API URL with `/api/health` appended and check for `"status":"ok"`.

```powershell
docker compose up -d
cd mobile
npm.cmd ci
npx.cmd expo start --go --lan --clear
```

Keep the existing Git-ignored `mobile/.env.local` for the working network. When testing on a different network, use `ipconfig` and set `EXPO_PUBLIC_API_URL` in that file to `http://<laptop Wi-Fi IPv4>:8000`. Scan the Metro QR code in Expo Go. Tap **Try Demo Shop → Speak**. Type a command, test the keyboard's dictation, edit the transcript, submit it, and play a reply. Check stock, a fictional bill, and the receipt.

The in-app Android microphone requires a development build containing `expo-speech-recognition`. From `mobile`, with a supported JDK and Android SDK installed and a connected USB-debugging device, use these commands.

```powershell
npx.cmd expo install expo-dev-client
npx.cmd expo run:android --device
```

For later sessions with that build, run `npx.cmd expo start --dev-client --lan --clear`. Test permission denial first, then grant microphone access and verify a real final transcript. Check the missing recognizer and voice messages where the device permits it.

## Handoff

The typed demo and billing safeguards are ready for GitHub review. Verify a successful microphone transcript, physical Android Expo Go and development-build flows, spoken audio and locale availability, and Android accessibility before starting Phase 4. Physical Android microphone recognition, TalkBack, system font scaling, and hardware Back were not performed in this pass.

Prepared commit message is **feat: implement and verify KadaiOS Phase 3 multilingual voice intelligence**. No commit or push was made.

