# KadaiOS localization

## Supported languages

| Language | Name in its own script | Storage code | India locale |
| --- | --- | --- | --- |
| Tamil | தமிழ் | `ta` | `ta-IN` |
| English | English | `en` | `en-IN` |
| Malayalam | മലയാളം | `ml` | `ml-IN` |
| Telugu | తెలుగు | `te` | `te-IN` |
| Kannada | ಕನ್ನಡ | `kn` | `kn-IN` |
| Hindi | हिन्दी | `hi` | `hi-IN` |

The short codes are used in AsyncStorage and the existing API. The India locales are available in `mobile/src/constants/languages.ts` for text language tags, formatting, and future speech integrations.

## Choosing and saving a language

A fresh installation starts in English. **Get Started** opens the picker. Selecting a card previews the picker in that language. **Continue** saves the choice on the device, updates the app, and opens account onboarding. The back action leaves any unconfirmed choice unsaved.

Change the language later in **Settings** using the quick choices or the full picker. The app restores `kadaios.preferred_language` from AsyncStorage at startup. In Expo Web, the preference is stored for the browser and site origin. Signed-in language changes also update the user’s own business record when the API is reachable. The locally stored choice controls the interface, and guests retain their own device language while viewing the demo.

Translations are bundled with the app and the picker can save a choice without the shop API. On Web, the page and asset bundle must already be available from the local preview or browser cache. Shop data and the seeded demo still use the existing backend.

## Translation resources

The six JSON files in `mobile/locales/` are loaded by i18next and react-i18next. Keys are literal strings such as `dashboard.sales`. The typed `useCopy()` hook subscribes to language changes. Pass a short language code to preview copy in that language without changing the saved choice.

1. Add the key to `en.json` with a short, plain-language message.
2. Add the same key to the other five files. Preserve any interpolation variables such as `{{count}}` and `{{shop}}`.
3. Use the key through `useCopy()` in the component.
4. From `mobile/`, run `npm run check:locales`. The check reports missing, extra, or empty entries and mismatched variables. It also exercises the English fallback for a missing and an empty translation.

Use the system script fallback and the design system’s scalable text styles. The Web typography also lists locally available Noto script fonts and Nirmala UI. Check line wrapping on narrow screens before marking a screen ready.

## Regional Tamil and future voice work

Tamil interface copy uses one conversational glossary. Future speech work can use the `ta-IN` locale as a base and model Chennai, Madurai, Kongu or Coimbatore, and Nellai or Tirunelveli speech separately. Keep Tanglish, Tamil–English code mixing, personal product nicknames, and business intent processing in the speech layer. That layer can normalize input to stable business terms while interface keys stay the same.

## Known limitations

- Native-speaker review is pending for Tamil, Malayalam, Telugu, Kannada, and Hindi, including local shop vocabulary and readability.
- Shop names, product names, and activity descriptions are business records and retain their stored text.
- The branded welcome includes the Tamil tagline alongside the active language where applicable. Development-only galleries retain their existing sample copy.
- Native rendering, Android system font scaling, and TalkBack remain pending on a physical Android device during final testing.
