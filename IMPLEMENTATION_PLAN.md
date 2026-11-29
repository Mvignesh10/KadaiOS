# KadaiOS implementation plan

## 1. Objective & Scope

Phase 1 establishes the foundational architecture for **KadaiOS**, a multilingual, voice-first business management mobile application for Indian small shopkeepers (Wispr x Scaler Hackathon — Round 2).

Phase 1 delivers a runnable end-to-end prototype with:
- A modular **React Native + Expo + TypeScript + Expo Router** mobile application (with an Expo Web evaluation preview on port `3000`).
- A **Python FastAPI + SQLite** backend with seeded demo data and persistent storage.
- **Docker Compose** orchestration that launches with `docker compose up` without requiring external AI keys, `.env` configuration, or manual setup.

Phase 2 adds product registration and inventory editing, billing with batch deductions, and the expense and income ledger. Phase 3 connects those services to a multilingual assistant with platform speech input and output. Phase 4 adds predictive stockout, expiry rescue within a shop, business analytics, and in-app notifications. Phase 5 is skipped for Round 2. Phase 6 covers final testing, documentation, and submission after approval.

### Phase 2 delivery

1. Stock forms use the same shop-scoped SQLite batch and stock movement tables as the dashboard. [Products and inventory](docs/PRODUCTS_AND_INVENTORY.md)
2. Checkout previews authoritative prices and confirms sale, payment method and stock deductions together. [Billing](docs/BILLING.md)
3. My Money and transaction history use the live sales, other income, expense, and stock records. [Money management](docs/MONEY_MANAGEMENT.md)
4. Shop ownership and demo sessions protect writes. The migration applies at startup while preserving the volume. The [Phase 2 test report](docs/PHASE_2_TEST_REPORT.md) records the verified workflows and pending physical Android tests.

### Phase 3 delivery

1. Platform speech adapters and the command field feed the same deterministic parser. [Voice architecture](docs/VOICE_ARCHITECTURE.md)
2. Six text locales, Tamil and Tanglish vocabulary, and product aliases support contextual queries, corrections, and clarifications. [Supported commands](docs/MULTILINGUAL_COMMANDS.md)
3. An authorized review protects writes through the Phase 2 services. The [Phase 3 test report](docs/PHASE_3_TEST_REPORT.md) records the verified and pending speech paths.
4. Final verification passed the isolated ₹60 billing flow, forced rollback and retry, and all 132 multilingual text cases. Bill drafts now ask for each missing quantity before review. Physical microphone acceptance is paused while the typed flow supports Phase 4 evaluation.

### Phase 4 delivery

1. Completed Kolkata business days and actual stock batches drive [stockout forecasts](docs/PREDICTIVE_STOCKOUT.md) and [expiry warnings](docs/EXPIRY_RESCUE.md).
2. [Smart Tips and Notifications](docs/BUSINESS_INTELLIGENCE.md) use shared backend rules and existing shop permissions. Voice queries use the same calculations.
3. Review the [Phase 4 test report](docs/PHASE_4_TEST_REPORT.md) before moving to Phase 6. Neighbourhood networking, retailer transfers, cooperative purchasing, live supplier ordering, external marketplaces, advanced forecasting, offline sync, payment processing, IVR and SMS are reserved for the finale.

---

## Phase 1 progress

Phase 1 is complete. See the [Phase 1 test report](docs/PHASE_1_TEST_REPORT.md) for verification and deferred checks.

| Step | Status |
| --- | --- |
| 1 · Project foundation | Implemented. See the repository structure and verification plan below. |
| 2 · Brand identity and logo | Complete. The existing storefront-and-microphone logo is approved for Round 2. The [brand guidelines](docs/BRAND_GUIDELINES.md) list the final assets and archived concepts. |
| 3 · UI/UX design system | Implemented 18 reusable React Native components, semantic theme and feature tokens, seven visual voice states, and a development-only `/design-system` gallery with six language samples. See the [design system](docs/DESIGN_SYSTEM.md). |
| 4 · Splash screen and welcome experience | Complete. Expo uses the approved splash artwork, with a matching Web startup and a bilingual welcome. Get Started and Try Demo Shop use the existing routes with back navigation. Welcome text keys are ready for Step 5 localization. |
| 5 · Six-language selection and localization | Complete. The language picker, existing business profile, dashboard, tabs, and settings use bundled translation resources. Language selection uses device storage and the demo keeps its existing backend flow. See the [localization guide](docs/LOCALIZATION.md). |
| 6 · Business profile and basic onboarding | Complete. Account, shop details, and business preferences form a three-stage flow with private profiles, session restoration, and a public seeded demo. See the [onboarding guide](docs/ONBOARDING.md). |
| 7 · Backend and database foundation | Complete. Normalized inventory, batches, sales, expenses, stock movements and six-language aliases are available in SQLite. Read-only shop inventory and summary endpoints are live. See the [database guide](docs/DATABASE.md). |
| 8 · Colourful business dashboard | Complete. Home uses the shop-scoped summary for live metrics, alerts and activity. It includes a three-shop demo switcher, six-language copy, a voice preview, and eight feature tiles with planned destinations. See the [dashboard guide](docs/DASHBOARD.md). |
| 9 · Navigation and application settings | Complete. Home, Bills, Speak, Stock and More share a session-aware tab bar. Settings uses the existing shop forms and adds local accessibility preferences, live backend status, version information and session controls. See the [navigation and settings guide](docs/NAVIGATION_AND_SETTINGS.md). |
| 10 · Docker verification and release preparation | Complete. Verified the no-cache build from a clean copy, the exact `docker compose up` command, browser journeys, backend tests and volume persistence. Prepared the source locally for the Phase 1 Git commit. |

See [project status](PROJECT_STATUS.md) for verification results and pending physical Android checks.

## 2. Repository Structure

```text
KadaiOS/
├── .env.example
├── .gitignore
├── IMPLEMENTATION_PLAN.md
├── README.md
├── docker-compose.yml
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py          # FastAPI entrypoint, CORS, lifespan seeding
│   │   ├── config.py        # Settings (DB path, CORS origins, defaults)
│   │   ├── database.py      # SQLite connection helper & schema initialization
│   │   ├── inventory_schema.py # Inventory, transactions, and aliases
│   │   ├── migrations.py    # Legacy stock and totals migration
│   │   ├── seed.py           # Three independent demo shops
│   │   ├── schemas.py       # Pydantic request/response models
│   │   └── routers/
│   │       ├── health.py    # Health check endpoints
│   │       ├── shops.py     # Shop listing, lookup, creation, dashboard data
│   │       ├── products.py  # Product inventory read endpoints
│   │       └── preferences.py # App preferences (language & active shop)
│   └── tests/
│       └── test_api.py      # Pytest integration tests for DB & endpoints
└── mobile/
    ├── Dockerfile           # Expo Web build + Nginx server on port 3000
    ├── nginx.conf           # SPA routing + /api proxy to backend:8000
    ├── package.json
    ├── tsconfig.json
    ├── app.json
    ├── locales/            # Six bundled translations and i18next setup
    ├── src/
    │   ├── theme/
    │   │   └── tokens.ts    # Exact Phase 1 palette, spacing, typography
    │   ├── constants/
    │   │   └── languages.ts # Language names, card colours, and speech locale codes
    │   ├── types/
    │   │   └── api.ts       # TypeScript domain & API interfaces
    │   ├── services/
    │   │   └── api.ts       # Typed fetch client for FastAPI backend
    │   ├── context/
    │   │   └── AppContext.tsx # Active shop, language preference, refresh state
    │   └── components/
    │       ├── ScreenHeader.tsx
    │       ├── StatusBadge.tsx
    │       ├── MetricCard.tsx
    │       └── ModulePlaceholder.tsx # Honest Phase 2+ status screen component
    └── src/app/
        ├── _layout.tsx      # Root Stack + AppProvider
        ├── index.tsx        # Entry redirect based on onboarding state
        ├── welcome.tsx      # Welcome screen + Demo Shop quick entry
        ├── language.tsx     # 6-language selector with local persistence
        ├── setup.tsx        # Business profile setup + Demo Shop selector
        ├── settings.tsx     # Business, accessibility, language and account settings
        ├── help.tsx         # Localized app guidance
        ├── about.tsx        # Prototype information and branding
        ├── rescue.tsx       # Shared planned destination from Home and More
        └── (tabs)/
            ├── _layout.tsx  # Home, Bills, Speak, Stock and More
            ├── index.tsx    # Business dashboard
            ├── billing.tsx  # Bill history and checkout entry
            ├── speak.tsx    # Multilingual shop assistant
            ├── inventory.tsx# Product search, stock counts and management
            └── more.tsx     # Shop profile, tools, settings and session actions
```

---

## 3. UI & Design System

The Step 3 components use Market Green (`#115E48`), Warm Cream (`#FFF8E9`), and Turmeric Yellow (`#FFCB47`) for primary actions, page backgrounds, and the Speak button respectively. The [design system](docs/DESIGN_SYSTEM.md) records semantic colours, typography, feature identities, component interfaces, and accessibility conventions. The foundation screens use their original styles until they adopt the new components.

---

## 4. Database and demo data

Step 7 uses SQLite with foreign keys and startup migrations. Account ownership and business preferences reuse the Step 6 tables. The product catalogue is shared, and each shop's prices, batches, sales, expenses and stock movements have their own scope. Money uses integer paise and quantities use thousandths of a unit. The dashboard uses the Asia/Kolkata business date.

The first startup seeds Murugan Stores (Tamil), Raja Stores (Hindi) and Lakshmi Mart (Telugu) in one fictional neighbourhood. Each shop has 15 groceries and sample transactions. Existing records are migrated in place, and the `kadaios_sqlite_data` Docker volume persists across restarts. See the [database guide](docs/DATABASE.md).

## 5. Backend API

- `GET /health`, `GET /api/health` for database health and demo counts.
- `GET /api/shops`, `GET /api/products`, `GET /api/inventory`, and `GET /api/inventory/batches` for shop and stock reads.
- `GET /api/dashboard/summary` for today's sales and expenses, available product count, low-stock and expiry warnings, and recent sales, expenses and stock movements. The previous dashboard endpoints remain available.
- `GET /api/business/profile` and `GET /api/business/preferences` for the authenticated owner's data. Registration, sign-in, onboarding and preference updates use the existing Step 6 routes.
- `GET /api/preferences` and `PUT /api/preferences` retain the public demo compatibility settings.

---

## 6. Verification Plan

1. **Backend Tests**: Run `pytest` covering health check, database seeding (3 shops, >=15 products), preference updates, shop creation, and dashboard aggregation.
2. **Mobile TypeScript & Web Build Check**: Run `npx tsc --noEmit` and `npx expo export --platform web` to ensure zero type or bundling errors.
3. **Docker Compose End-to-End Verification**:
   - Build and start via `docker compose up -d --build` with zero `.env` or API keys.
   - Verify backend health (`http://localhost:8000/health`), API responses, and Expo Web preview on port `3000` (`http://localhost:3000`).
   - Verify SQLite persistence across `docker compose restart`.
4. **Step 4 verification**. Expo splash configuration, TypeScript, Docker startup, and Chrome checks for welcome, both navigation paths, retry, and narrow layouts passed. Native rendering, system font scaling, and TalkBack remain pending on a physical Android device in the final testing phase.
5. **Step 5 verification**. Locale key parity and English fallback, TypeScript, lint, and Docker startup passed. Chrome verified all six picker choices and scripts, localized routes and settings, preference persistence with the shop API blocked, browser restart, and 200% text at 320 CSS px. Native-speaker review and physical Android checks are pending.
6. **Step 6 verification**. Seven API tests, TypeScript, lint, and all locale catalogs passed. Chrome verified the three onboarding stages, draft preservation, profile and preference editing, login and logout, and the public demo. The signed-in session and edited SQLite data survived reopening Chrome after an isolated Docker restart. Physical Android checks remain pending.
7. **Step 7 verification**. Eleven backend tests passed locally and in Docker. TypeScript, lint, locale checks, and the Docker Expo Web build passed. Chrome verified the public demo, signed-in app flow, a timeout and retry on a dashboard read, and a single attempt on a failed registration write. An isolated Docker stop and startup preserved a stock adjustment, seeded transactions, the edited profile and the session. Physical Android rendering, system font scaling and TalkBack remain scheduled for final testing.
8. **Step 8 verification**. Thirteen backend tests passed locally and in Docker. TypeScript, lint, locale checks and Docker startup passed. Chrome checked the three demo dashboards, six languages, all feature destinations, loading and recovery from a failed request, and the private dashboard from onboarding through session restoration. Physical Android rendering, system font scaling and TalkBack remain scheduled for final testing.
9. **Step 9 verification**. Chrome checked the five tabs, More destinations, settings and accessibility persistence, demo switching and exit, registration and login, route guards, server session revocation, and browser Back and Forward. The dashboard regression suite, 13 backend tests locally and in Docker, TypeScript, lint, locale checks, and port 3000 startup all passed. Android hardware Back joins the physical Android checks in final testing.
10. **Step 10 verification**. The clean build, exact judge command, browser integration, 13 backend tests, container recreation with data persistence, TypeScript, lint, locale checks and Expo Doctor passed. The test report records the advisory in Expo build tooling, pending GitHub publication and deferred Phase 6 device checks.
