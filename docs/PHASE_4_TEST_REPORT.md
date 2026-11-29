# KadaiOS Phase 4 verification

Phase 4 adds deterministic stock forecasts, batch expiry monitoring, weekly business analytics and recommendations. Stock Warnings, Save Products, Smart Tips, Home, Notifications and the existing assistant use the same calculations. No external analytics or AI account is required.

## Results

| Check | Actual result |
| --- | --- |
| Windows backend | 240 passed, including 175 Phase 1–3 regressions and 65 Phase 4 cases. Pytest reported one Starlette/AnyIO deprecation warning. |
| Phase 4 assistant | 49 multilingual text commands passed through the authorized assistant API. Tamil 9, Tanglish 7, English 9, Malayalam 6, Telugu 6, Kannada 6, and Hindi 6. Each returned a read-only structured intelligence card in the selected locale. |
| Frontend | TypeScript passed after generating the Expo Router types. The Expo flat ESLint configuration passed, and the existing locale check found 525 matching keys in six dictionaries. Web and Android bundle exports passed. |
| Chrome | Six scenarios passed against the isolated Docker app. They cover Stock Warnings, product navigation, the 320 CSS-pixel viewport, the ₹150 Bread warning and batch details, Smart Tips, notification read marks, failed-request recovery, empty filters, Tamil billing and restock, and shop and language switching. |
| Docker | A clean copy built and started without a .env file or API keys using the isolated Compose project. All 240 backend tests passed inside Docker. The main project serves the actual app and Phase 4 dashboard on localhost:3000. |
| Speech providers | Chrome and Edge each started synthesizing an English Phase 4 reply. Both recognition probes opened audio capture but returned no usable transcript from the generated audio fixture. Typed fallback worked in both browsers. Physical Expo Go, development-build microphone recognition, audible Android playback, TalkBack and system font scaling remain pending. |

The main `kadaios` stack kept its `kadaios_sqlite_data` volume and the same shop, inventory, batch, sales, sale-item, expense, and income record counts after the upgrade. Chrome rendered KadaiOS on port 3000. The clean Phase 4 stack used isolated loopback ports 13400 and 18400 and a separate SQLite volume. Its ₹56 browser receipt and thirteen remaining Milk packets persisted through backend recreation. No Docker cleanup was performed. Other projects and pre-existing temporary stacks were left alone.

### Mandatory scenarios

- **Milk forecast.** Three packets and two sold per completed day yielded 1.5 days of coverage and a six-packet reorder point, marked critical. Home's recommendation and the Tamil and Tanglish assistant cards agreed. A confirmed two-packet Cash bill reduced stock to one and coverage to 0.5 day. Adding twelve packets via the existing reviewed workflow yielded thirteen packets and 6.5 days. The critical warning cleared. Chrome completed the same billing, receipt, and inventory sequence.
- **Bread expiry.** Five packets due tomorrow at ₹30 purchase cost each produced ₹150 exposure. Save Products data and the voice query returned the same batch and cost. An expired batch stayed out of saleable stock and failed billing. The expired recommendation offered removal through the reviewed adjustment flow. Zero-quantity batches were omitted, missing costs remained unknown, and projected demand was allocated once across multiple batches.
- **Business intelligence.** The controlled week's ₹1,303.01 in completed sales compared with ₹770 in the preceding week, up 69.2%. Rice led by revenue. Slow-product checks excluded recently registered products. Recorded expenses grouped to ₹220 of transport, and the ₹30.01 credit sale increased outstanding credit without increasing receipts. Smart Tips, dashboard and voice reused the same services. Notification tests covered isolation, sorting, acknowledgement and persistence.

## Issues fixed

- The parser now recognizes “not selling” as a read-only query and checks the more specific Hindi near-expiry phrase before the expired-product phrase.
- Expense aggregation combines case variants such as legacy `Transport` and current `transport`. Restock estimates use the same unit rules as stock operations, including older indivisible units.
- The first container build stalled in npm installation. The locked install completed after removing the audit and funding requests from the build step.

## Implementation map

- `backend/app/stock_intelligence.py` and `business_intelligence.py` implement the engines. `intelligence_schema.py` adds only the preference and notification read-mark tables. `routers/intelligence.py` authorizes the stockout, expiry, business-summary, sales-trends, recommendations, notifications, notification read and preferences endpoints.
- `backend/app/intelligence_vocabulary.py` and `voice_intelligence.py` connect normalized transcripts to localized read-only responses. Existing parser, conversation, dashboard, commerce, database and demo seed files integrate the new services.
- `mobile/src/app/stock-warnings.tsx`, `smart-tips.tsx` and `notifications.tsx` are the new screens. The existing Save Products route now renders expiry results. `IntelligenceCards.tsx` and `types/intelligence.ts` support all screens and the assistant. Existing navigation, Home, product details, stock adjustment, transaction history, API client and six locale dictionaries were extended.
- `backend/tests/test_intelligence.py` covers analytics and end-to-end integration. The existing dashboard fixture expectation reflects its intentionally revised fictional Bread batch. Docker's locked npm install removes the audit and funding network requests from the build.
- [Predictive Stockout](PREDICTIVE_STOCKOUT.md), [Expiry Rescue](EXPIRY_RESCUE.md), [Business Intelligence](BUSINESS_INTELLIGENCE.md), README, project status and the implementation plan document the design and boundaries.

## Startup and Android checklist

From the repository root, run `docker compose up` and open `http://localhost:3000`. New demo databases have fourteen completed days of fictional sales. An existing demo database uses its own records.

For Expo Go on Windows, keep the existing backend running and preserve `mobile/.env.local`. Open the existing backend URL with `/api/health` on the phone on the same Wi-Fi. From the repo root run:

```powershell
cd mobile
npm.cmd ci
npx.cmd expo start
```

Scan the QR code with Expo Go. If the CLI targets a development build by default, switch to Expo Go in the Metro terminal or use `npx.cmd expo start --go --lan --clear`. Open Murugan Stores and select Tamil in Speak. Type or dictate “ரெண்டு பால் பாக்கெட் பில் போடு.” Review the bill, choose Cash, confirm, and verify the inventory and today's sales. Open Stock Warnings, ask “பால் எப்போ தீரும்?”, review the suggestions, and add fictional stock. Check Save Products and Smart Tips, then switch languages and demo shops. The in-app Android microphone setup remains documented in the [voice architecture](VOICE_ARCHITECTURE.md).

## Limitations and handoff

Forecasts use recorded sales and assumed delivery times. Dates and movement evidence can be incomplete. Localizations still need native-speaker review. The optional stock-projection graph and discount calculator were deferred. A simple completed-week sales visual is available in Smart Tips.

Phase 5 is skipped. Retailer networking and transfers, bulk purchasing, live supplier orders, advanced models, the external expiry marketplace, complete offline sync, calls and SMS, and real payments are reserved for the finale.

The verified typed prototype is ready for Phase 6 final testing and submission preparation, with the device and speech checks above still open.

Prepared commit message `feat: implement KadaiOS Phase 4 intelligent business engines`. No commit or push was made.
