# KadaiOS project status

## Round 2 prototype

Phase 1 passed its Docker and Web foundation checks. The project owner confirmed **Try Demo Shop** on physical Android, clearing the Phase 2 prerequisite. See the [Phase 1 test report](docs/PHASE_1_TEST_REPORT.md) for the verified results.

## Phase 4 intelligent business engines

Stock Warnings, Save Products, Smart Tips, Home and Notifications use the same shop-scoped SQLite calculations as the assistant. Phase 4 adds delivery assumptions and persistent notification read marks. New fictional demo databases receive 14 completed days of sales. The main preview is available on port 3000 with existing records retained. The 240 backend cases and six isolated Chrome scenarios passed, including the Tamil bill-to-forecast demo. Phase 6 can proceed when approved, with physical Android and microphone recognition still pending. [Phase 4 test report](docs/PHASE_4_TEST_REPORT.md)

## Phase 3 multilingual assistant

Speak uses the existing shop services for stock and money queries, bill drafts and corrections, confirmed bills, stock additions, money entries, and personalized product nicknames. Final verification passed 175 backend cases on Windows and in an isolated Docker stack, including all 132 multilingual text cases and 21 Phase 1 and 2 regressions. The isolated ₹60 billing flow passed receipt, dashboard, inventory, cash and duplicate checks. The final pass also fixed drafts that could drop products with missing quantities.

The typed demo is ready for GitHub review. Chrome and Edge detected speech without producing usable text in the final browser probes. The Android development build and physical microphone checks are paused by request. [Phase 3 test report](docs/PHASE_3_TEST_REPORT.md)

## Phase 2 core business operations

| Module | Status |
| --- | --- |
| Stock | Product registration, search, editing and archiving, plus batch additions, adjustments with reasons, and stock and expiry alerts. |
| Billing | Server-quoted bills, atomic batch deductions, duplicate request protection, Cash, recorded UPI, Credit, and receipts. |
| My Money | Expense and other income entries, received and spent totals, net money flow, and unpaid credit. |
| History and Home | Shop-scoped transaction history, linked receipts, live dashboard totals and refresh after writes. |
| Physical Android | Phase 2 workflow checklist pending. Phase 1 verified only the device results below. TalkBack and system font scaling remain scheduled for final testing. |

See the [Phase 2 test report](docs/PHASE_2_TEST_REPORT.md) for automated and Docker results, prototype limitations, and the device checklist.

Phase 2 passed 21 backend integration tests on Windows and in Docker, TypeScript, direct ESLint, six-language catalog checks, and the Docker Web billing and stock workflow. The ₹100 Murugan Stores test sale reduced Milk from three to one and Bread from eight to seven in an isolated database. The receipt and updated records survived a normal Docker restart.

| Phase 1 step | Status |
| --- | --- |
| 1 · Project foundation | Implemented. Docker serves the evaluation app on port 3000 with a seeded FastAPI and SQLite backend. |
| 2 · Brand identity and logo | Complete. The existing storefront-and-microphone mark is the official Round 2 logo. Editable SVGs, transparent PNGs, launcher and adaptive icons, splash artwork, light and dark variants, and the favicon are available. |
| 3 · UI/UX design system | Implemented. The reusable components and development gallery use the approved logo. |
| 4 · Splash screen and welcome experience | Complete. The native splash and Web startup use the approved artwork. The welcome screen uses both taglines, a local shopkeeper illustration, and links to the existing language picker and seeded demo. Returning users go directly to the dashboard. |
| 5 · Six-language selection and localization | Complete. The picker previews all six languages. Bundled translations cover the prototype screens, and the device saves the selected language offline. See the [localization guide](docs/LOCALIZATION.md). |
| 6 · Business profile and basic onboarding | Complete. Registration, sign-in, resumable onboarding, editable shop details and preferences, and sign-out work. The seeded demo stays accessible without an account. See the [onboarding guide](docs/ONBOARDING.md). |
| 7 · Backend and database foundation | Complete. SQLite has a product catalogue, per-shop stock and batches, sales, expenses, movement history and six-language product aliases. The existing app reads the new shop summary. See the [database guide](docs/DATABASE.md). |
| 8 · Colourful business dashboard | Complete. Home shows shop-scoped figures, batch alerts and recent activity from SQLite. The demo switcher loads each shop's own data and language. The eight feature tiles and microphone explain the available destinations and planned workflows. See the [dashboard guide](docs/DASHBOARD.md). |
| 9 · Navigation and application settings | Complete. The five primary tabs are Home, Bills, Speak, Stock and More. More connects the existing tools, Settings, Help and About. Settings supports business edits, six languages, larger text, reduced animations, connection status, sign-out and demo exit. See the [navigation and settings guide](docs/NAVIGATION_AND_SETTINGS.md). |
| 10 · Docker verification, integration testing and GitHub preparation | Complete. Tested the exact judge command on port 3000, built and started a clean copy, and verified SQLite persistence and browser journeys. The Phase 1 foundation is published at `88f58a2`. See the [Phase 1 test report](docs/PHASE_1_TEST_REPORT.md). |

See the [brand guidelines](docs/BRAND_GUIDELINES.md), [design system](docs/DESIGN_SYSTEM.md), and [implementation plan](IMPLEMENTATION_PLAN.md).

## Verification

| Check | Result |
| --- | --- |
| Mobile TypeScript and lint | `tsc --noEmit` and ESLint for the Step 7 TypeScript changes passed. The locale check passed with 177 matching keys across six languages. |
| Docker startup | `docker compose up -d --build --wait` completed without a `.env` file or API keys. The Expo Web build passed. The evaluation page and favicon on port 3000 returned HTTP 200. The migrated volume kept all 28 legacy inventory rows and added 45 new rows for 73 across three demo shops. |
| Backend tests | 11 passed locally and 11 passed inside Docker. They cover SQLite initialization and migration, repeated seeding, foreign keys, per-shop inventory, expiry, low stock, dashboard totals around Kolkata midnight, registration, session security, and private data isolation. Pytest reported one Starlette/AnyIO deprecation warning in each environment. |
| Splash configuration | Expo SDK 58 config introspection resolved the splash plugin with the local PNG, Market Green background, and 152 dp image width. Chrome rendered the branded Web startup and transitioned automatically to welcome. |
| Welcome navigation | Chrome verified Get Started to the language picker and its back action, Try Demo Shop to the existing dashboard, browser Back to welcome, demo retry after a simulated connection failure, and returning-user bypass. The demo checks used an isolated SQLite database. |
| Welcome layout | Chrome passed at 360 and 320 CSS px. Both buttons met the 48 px minimum and remained reachable by scrolling at simulated 200% browser text size. |
| Localization resources | `npm run check:locales` passed for 129 matching keys in each of six files, with interpolation checks and English fallback tests. TypeScript and lint passed. |
| Language picker and persistence | Windows Chrome rendered all six scripts, updated the checkmark and Continue label, and passed the 320 CSS px layout at simulated 200% text size. Tamil saved and survived refresh with the shop API blocked. Kannada survived a dashboard refresh and a full Chrome restart. |
| Localized app flow | An isolated Docker stack verified Welcome → Language → Business Profile, back without saving, seeded demo entry, translated dashboard and tabs, and both language-change controls in Settings. The regular Docker preview stayed available on port 3000 without credentials or a `.env` file. |
| Account and onboarding | Chrome verified registration with owner name prefill, resume after reload, back navigation with draft preservation, confirmed save, profile and preference editing, sign-in error handling, and guest demo access. Eight category cards met the 48 px minimum at 320 CSS px. Settings and the preference form rendered in all six languages. |
| Step 6 persistence | A full Chrome reopen after an isolated Docker Compose restart restored the signed-in dashboard, edited shop, hours, language, and collaboration flag. Signing out revoked access, and the guest demo remained available. TypeScript, lint, and the 177-key locale check passed. The standard port 3000 stack started without a `.env` file or API keys. |
| Step 7 browser integration | Chrome verified demo entry, registration, correct and incorrect sign-in, onboarding and preference editing, and the localized settings in all six languages through the same-origin Docker API. A stalled summary request timed out and retried once. A simulated registration connection failure showed an error and sent one write attempt. |
| Step 7 persistence | An isolated Docker stop and startup preserved 45 seeded inventory rows, 12 seeded sale and expense records, and an applied one-packet test adjustment without duplication. Reopening Chrome restored the signed-in session, edited profile, hours, language and collaboration preference. Sign-out returned to the guest experience. |
| Step 8 automated checks | All 13 backend tests passed locally and in Docker, with one Starlette/AnyIO deprecation warning per run. TypeScript and mobile source lint passed. All six locale catalogues passed parity, interpolation and fallback checks at 238 keys. The existing Docker configuration built the web preview, and the dashboard and API responded on port 3000 without a `.env` file or credentials. |
| Step 8 demo dashboard | Chrome verified all six metrics against SQLite in all three demo shops, each warning type, all four activity types, the six interface languages, saved demo and language selection, and the localized voice message. All eight feature tiles opened their mapped destinations and returned to Home. At 320 CSS px, tested dashboard actions were at least 48 CSS px and headings stayed within the viewport. |
| Step 8 connection handling | Chrome verified first-load and failed-refresh states, automatic retry of a failed read, explicit retry, and the web Refresh control. The app hid metrics on initial failure and labelled retained same-shop data as stale after a failed refresh. |
| Step 8 private dashboard | Chrome verified that onboarding opened the owned shop with genuine zero metrics and empty alerts and activity. Anonymous requests for the private summary returned 404. Returning from a profile edit refreshed the dashboard, and the root entry restored the signed-in dashboard directly. |
| Step 9 navigation | Chrome verified all five tabs, all six More tool destinations, Help and About, browser Back and Forward, and recovery from unauthorized and unknown links. At 320 CSS px with Larger text enabled, all five English tab labels stayed in one row with targets of at least 48 CSS px. |
| Step 9 settings and sessions | Chrome verified profile, category, location, hours and collaboration changes in SQLite, localized settings in all six languages, saved language and accessibility preferences after reload, and recovery after a failed health check. Demo shop switching and exit passed. Registration, incomplete onboarding resume, login, session restoration, and logout passed. The revoked session returned HTTP 401, and anonymous access to a private shop returned HTTP 404. |
| Step 9 regression checks | The Step 8 dashboard Chrome workflow passed against the new navigation. All 13 backend tests passed locally and in Docker, with one Starlette/AnyIO deprecation warning per run. TypeScript, mobile lint, and the 272-key locale check passed. Docker built and served the web preview on port 3000 without a `.env` file or credentials. |
| Step 10 final verification | The exact `docker compose up` command brought up the port 3000 preview. The isolated clean copy built without cached layers or local dependencies. Chrome passed the registration and demo journeys, 13 backend tests passed locally and in Docker, and SQLite records and a signed-in session survived container recreation. TypeScript, lint, locale checks and all 20 Expo Doctor checks passed. |
| Android connectivity follow-up | Rebuilt the Docker preview with the local Android override present. Chrome still used same-origin API requests on port 3000. Read-only SQLite queries matched the proxied dashboard summaries for all three demo shops. The last activity card cleared the navigation bar at 320×600 and 360×800 CSS px, including at 320×600 with Larger text enabled. All 13 Docker backend tests passed. |

Native-speaker review of the UI translations and product aliases is pending for Tamil, Malayalam, Telugu, Kannada, and Hindi.
Mobile-number ownership verification and advanced account recovery are deferred to the finale.

## Physical Android testing

The results below are from the project owner's manual Expo Go test on a physical Android phone on 29 November 2026. The remaining device checks are pending.

| Check | Status |
| --- | --- |
| Expo Go launch, Welcome, logo and illustration rendering | Pass |
| Android backend connectivity and demo entry | Pass. Try Demo Shop opened the Murugan Stores dashboard and displayed Connected. |
| Murugan Stores dashboard, personalized greeting, bottom navigation and voice assistant interface | Pass for rendering |
| Standalone Android build and device compatibility | Pending |
| Android narrow layouts, dashboard scrolling and other screens | Pending |
| Android language switching and persistence | Pending |
| Android registration, sign-in and sign-out | Pending |
| Android system font scaling | Pending |
| TalkBack screen-reader behavior | Pending |
| Android hardware Back navigation | Pending |
