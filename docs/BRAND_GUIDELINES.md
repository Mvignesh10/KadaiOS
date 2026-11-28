# KadaiOS brand guidelines

## Brand identity

KadaiOS is a friendly, multilingual, voice-first shop companion for Indian kirana and grocery retailers, rural shopkeepers, and street vendors. The identity pairs familiar shopfront cues with a clear symbol for speaking. Market colours and rounded forms draw on neighbourhood shop signs and awnings. Use direct, conversational language and familiar shop terms.

## Taglines

- English — **Your shop. Your voice.**
- Tamil — **உங்க கடை. உங்க குரல்.**

## Official Round 2 logo

The approved KadaiOS mark is the existing Market Green tile with a striped neighbourhood storefront, microphone doorway, sound waves, and a turmeric sparkle. The storefront represents the local shop, and the microphone and waves represent voice interaction.

<img src="../mobile/assets/branding/icon.svg" width="128" alt="KadaiOS storefront and microphone logo">

| Asset | Editable SVG | PNG |
| --- | --- | --- |
| Primary stacked logo | [SVG](../mobile/assets/branding/logo-primary.svg) | [Transparent PNG](../mobile/assets/branding/logo-primary.png) |
| Standalone brand icon | [SVG](../mobile/assets/branding/icon.svg) | [Transparent PNG](../mobile/assets/branding/icon-512.png) |
| Horizontal lockup | [SVG](../mobile/assets/branding/logo-horizontal.svg) | [Transparent PNG](../mobile/assets/branding/logo-horizontal.png) |
| Wordmark | [SVG](../mobile/assets/branding/wordmark.svg) | [Transparent PNG](../mobile/assets/branding/wordmark.png) |
| Light and dark variants | [Light SVG](../mobile/assets/branding/icon-light.svg), [dark SVG](../mobile/assets/branding/icon-dark.svg) | [Light PNG](../mobile/assets/branding/icon-light-256.png), [dark PNG](../mobile/assets/branding/icon-dark-256.png) |
| Android launcher icon | [SVG](../mobile/assets/branding/icon-android-1024.svg) | [1024 px PNG](../mobile/assets/branding/android-icon-1024.png) |
| Android adaptive icon | [Foreground](../mobile/assets/branding/icon-adaptive-foreground.svg), [background](../mobile/assets/branding/android-adaptive-background.svg), [themed layer](../mobile/assets/branding/icon-adaptive-monochrome.svg) | [Foreground](../mobile/assets/branding/android-adaptive-foreground-1024.png), [background](../mobile/assets/branding/android-adaptive-background-1024.png), [themed layer](../mobile/assets/branding/android-adaptive-monochrome-1024.png) |
| Splash artwork | [SVG](../mobile/assets/branding/splash-logo.svg) | [Transparent PNG](../mobile/assets/branding/splash-logo.png) |
| Evaluation web favicon | [SVG](../mobile/assets/branding/favicon.svg) | [32 px PNG](../mobile/assets/branding/favicon-32.png), [48 px PNG](../mobile/assets/branding/favicon-48.png) |

Expo uses the checked-in PNGs for launcher icons, splash artwork, and the web favicon. To regenerate the exports, run `python mobile/assets/branding/generate_pngs.py --browser "<path-to-chrome-or-chromium>"` with locally installed Trebuchet MS or a compatible font and a Tamil-capable system font. Regeneration is separate from normal app and Docker startup.

## Concept archive

| A · Kirana Mic | B · Market Voice | C · Kadai K |
| --- | --- | --- |
| <img src="../mobile/assets/branding/concepts/a-kirana-mic.svg" width="128" alt="Green app tile with a striped shop awning and a microphone in the doorway"> | <img src="../mobile/assets/branding/concepts/b-market-voice.svg" width="128" alt="Orange app tile with a green speech bubble, striped awning and voice waveform"> | <img src="../mobile/assets/branding/concepts/c-kadai-k.svg" width="128" alt="Green app tile with a K made from an awning, a rising arrow and a sound arc"> |
| **KadaiOS** | **KadaiOS** | **KadaiOS** |
| A striped kirana awning frames a microphone built into the shop doorway. | The shopfront is also a speech bubble. The waveform takes the place of the shop counter. | An awning and shop post form the stem of the K. The upper arm rises into a growth arrow, with a sound arc beside it. |
| [Editable SVG](../mobile/assets/branding/concepts/a-kirana-mic.svg) | [Editable SVG](../mobile/assets/branding/concepts/b-market-voice.svg) | [Editable SVG](../mobile/assets/branding/concepts/c-kadai-k.svg) |

The development-only Expo screen at `/brand-preview` retains these earlier concepts with size samples at 128, 48, 32, and 24 px.

## Colour palette

| Colour | Hex | Role |
| --- | --- | --- |
| Market Green | `#115E48` | Primary logo colour and wordmark |
| Turmeric Yellow | `#FFCB47` | Primary logo accent and awning panels |
| Sunset Orange | `#FF8652` | Primary logo accent and high-energy fields |
| Sky Blue | `#3979D6` | Supporting illustration accent |
| Lotus Purple | `#8964C8` | Supporting illustration accent |
| Warm Cream | `#FFF8E9` | Warm background and light logo details |
| Fresh Green | `#DDF3DD` | Soft green background |
| Soft Coral | `#FFE1DC` | Soft coral background |
| White | `#FFFFFF` | Neutral surfaces |

## Logo usage

- Use the mark with the **KadaiOS** wordmark for first appearances in pitch decks, promotional materials, and screenshots. Keep the tagline as a separate text line for easy localisation.
- Use the square symbol alone for compact spaces. Review the icon at 24, 32, and 48 px against the intended surface before choosing a minimum size for the final logo.
- Leave at least one eighth of the icon width as clear space around the logo or lockup. Scale proportionally and keep the original geometry and colours. Use a plain background with a visible tile edge.

## Accessibility

- Market Green on Warm Cream has a contrast ratio of 7.30:1, on White 7.72:1, on Fresh Green 6.60:1, on Soft Coral 6.27:1, and on Turmeric Yellow 5.11:1. These pairs meet the 4.5:1 target for normal text. Use Sunset Orange, Sky Blue, and Lotus Purple for accents and verify the contrast of any text placed on them.
- Pair colour with a label or icon whenever colour conveys status. Keep the wordmark and taglines legible when enlarged. Use a Tamil-capable font and mark Tamil text with the `ta` language tag where supported.
- Give a standalone logo a concise accessible name such as “KadaiOS.” When a logo repeats adjacent accessible text, mark the image as decorative.
