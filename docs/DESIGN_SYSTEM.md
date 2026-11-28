# KadaiOS design system

KadaiOS uses familiar shop imagery, direct language, generous touch targets, and a prominent Speak action. The components are built for one-handed use on small Android phones and also run in Expo Web.

## Development preview

From `mobile/`, run `npm run web -- --port 3002` and open [the component gallery](http://localhost:3002/design-system). The gallery includes local examples for every component, all seven voice states, and all six supported languages. Controls update demonstration state in memory. The Expo release route redirects to the app entry. Docker serves the evaluation app on port 3000.

`AppLogo` and the design-system preview use the approved Round 2 logo at `assets/branding/icon.svg`. The complete launcher, splash, favicon, and presentation assets are listed in the [brand guidelines](BRAND_GUIDELINES.md).

## Colour and spacing

`mobile/src/theme/tokens.ts` exports the nine brand colours, semantic colours, spacing, corner radii, and target sizes. Warm Cream is the page background, White is the card surface, Market Green is the primary action, and Turmeric Yellow is the Speak action. Tinted surfaces pair with darker ink for warnings, errors, confirmation, information, and disabled controls.

| Use | Foreground | Background | Contrast |
| --- | --- | --- | --- |
| Main copy | `#172B23` | Warm Cream | 14.12:1 |
| Supporting copy | `#40584E` | White | 7.71:1 |
| Primary button | White | Market Green | 7.72:1 |
| Speak | Market Green | Turmeric Yellow | 5.11:1 |
| Success | `#1A5735` | Fresh Green | 7.30:1 |
| Warning | `#6E4108` | `#FFF0C4` | 7.64:1 |
| Error | `#8A2826` | Soft Coral | 7.07:1 |
| Information | `#214D8E` | `#E3EEFF` | 7.13:1 |
| Neutral | `#425362` | `#EAF0F4` | 6.91:1 |
| Disabled | `#4E6158` | `#E8EDEA` | 5.59:1 |
| Control boundary | `#76897F` | White / Warm Cream | 3.71:1 / 3.51:1 |

Use the full-contrast boundary on interactive fields. Use the lighter border on decorative surfaces. Keep colour accents paired with a visible label and a recognizable icon.

## Module appearance

Use `mobile/src/theme/features.ts` for feature labels, Ionicons names, colour accents, and tinted backgrounds. Supply localized display labels through the component props.

| Internal feature | Display label | Accent and icon |
| --- | --- | --- |
| Sales and Billing | My Bills | Sunset Orange, receipt |
| Inventory Management | My Stock | Sky Blue, product box |
| Expense and Cash Flow | My Money | Coral, wallet |
| AI Voice Assistant | Speak | Turmeric Yellow, microphone |
| Predictive Stockout Engine | Stock Warnings | Amber, warning |
| Neighbourhood Stock | Nearby Shops | Market Green, storefront |
| Expiry Rescue Engine | Save Products | Peach, calendar |
| Cooperative Bulk Purchasing | Buy Together | Teal, basket |
| Business Intelligence | Smart Tips | Lotus Purple, growth |
| Offline Synchronization | Offline Updates | Blue-grey, offline cloud |
| Basic-Phone Accessibility | Call or Text | Blue-grey, phone and SMS |

Use the shared Ionicons set for everyday actions. The gallery’s original storefront illustration is a local SVG in `mobile/assets/illustrations/`.

## Typography

`mobile/src/theme/typography.ts` defines 32 sp display and financial text, 24 sp screen headings, 19 sp card headings, 16 sp body and button text, and 14 sp captions. Financial values use tabular figures where the font supports them. Currency and quantity strings should be formatted for the user’s locale before they are passed to a component.

Native text uses the device’s system font and script fallback. Expo Web uses system fonts with locally available Noto script fonts and Nirmala UI in its fallback list. This supports Tamil, English, Malayalam, Telugu, Kannada, and Hindi on devices with compatible system fonts. The gallery labels script samples with their language codes. Fonts are resolved locally without a download.

## Components

The reusable components live under `mobile/src/components/ui/`.

| File | Components and use |
| --- | --- |
| `buttons.tsx` | `PrimaryButton`, `SecondaryButton`, `IconButton`. Use visible action labels or an accessible name for icon-only actions. Loading blocks repeat presses and exposes the busy state. |
| `VoiceButton.tsx` | `VoiceButton`. Accepts a visual state and an optional action. Use the label and hint props for localized actions and descriptions. |
| `cards.tsx` | `FeatureCard`, `BusinessSummaryCard`, `ProductCard`, `LanguageCard`. Pass formatted, user-facing content. Language cards expose the checked state. |
| `fields.tsx` | `TextInput`, `SelectInput`. Use a persistent label, concise hint or error, and natural-height controls. The select uses a scrollable dialog with labelled choices. |
| `navigation.tsx` | `ScreenHeader`, `AppLogo`, `BottomNavigation`. Navigation exposes callbacks for Home, Bills, Speak, Stock, and More. Speak is the central action. |
| `feedback.tsx` | `AlertCard`, `LoadingState`, `EmptyState`, `ErrorState`, `StatusIndicator`, `ConfirmationModal`. Keep feedback actionable and use polite announcements for changing status. |

## Voice and accessibility

- The idle voice button is a 72 dp turmeric-yellow circle with a Market Green microphone. Listening and speaking have an optional opacity pulse. Processing shows a spinner or a static hourglass under reduced motion. Success, error, and unavailable each have their own icon and visible label. These states describe presentation for future integrations.
- Give interactive controls at least 48 × 48 dp. Use minimum heights so text can grow. Let paragraphs, headings, labels, and card content wrap. Navigation can wrap at larger native font scales.
- Keep system font scaling enabled. Check Indian-script text with full character clusters and wrapped lines. Keep Android font padding for script marks.
- Use 4.5:1 contrast for normal text and 3:1 for meaningful control boundaries. Expose checked, disabled, expanded, and busy states to assistive technology. Keep focus visible and make confirmation dismissible with its Cancel action or the platform’s dismiss control.

## Verification

Chrome checks exercised the gallery at 360 px and 320 px, including a 200% text-size simulation at 320 px. The checks covered glyph rendering in all six languages, 48 × 48 minimum control sizes, reduced motion, form and navigation actions, confirmation and cancellation, and the release redirect. Android and iOS development bundles compiled. Native rendering, system font scaling, and TalkBack testing remain pending on a physical Android device. See [project status](../PROJECT_STATUS.md).
