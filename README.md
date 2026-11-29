# KadaiOS

**KadaiOS** is a multilingual, voice-first business management mobile application designed for Indian small shopkeepers (Wispr x Scaler Hackathon — Round 2).

> **Round 2 prototype.** KadaiOS includes a six-language shop assistant, a live SQLite dashboard, batch inventory, billing, and a money ledger. Phase 4 adds stockout estimates, expiry warnings, and Smart Tips based on recorded shop activity. Judges can open any of the three fictional demo shops without an account or AI credentials.

---

## Tech Stack

- **Mobile & Web Preview:** React Native, Expo (`SDK 58`), TypeScript, Expo Router
- **Backend API:** Python 3.12, FastAPI, Pydantic
- **Database:** SQLite (persisted via Docker named volume `kadaios_sqlite_data`)
- **Containerization:** Docker & Docker Compose (Expo Web preview served on port `3000`)

---

## Docker quick start

From the repository root, run the following command with Docker Compose. Docker installs the app dependencies and initializes SQLite on first startup. The preview needs no API keys, `.env` file, host-side Node.js or Python, or Android emulator.

```bash
docker compose up
```

Open [http://localhost:3000](http://localhost:3000) and choose **Try Demo Shop**. Use **Switch demo shop** on Home or **Settings** to try the other two shops, and **Exit Demo** to return to Welcome. **Get Started** opens language selection and account setup.

FastAPI health and interactive docs are available at [localhost:8000/health](http://localhost:8000/health) and [localhost:8000/docs](http://localhost:8000/docs). Use `docker compose up --build` when rebuilding after source changes.

To stop containers while keeping SQLite data persisted:

```bash
docker compose down
```

## Interactive Web Demo

Run the supplementary Streamlit demo locally or deploy it to Streamlit Community Cloud. It uses the same business services with fictional data in a separate database for each visitor. See the [Streamlit deployment guide](docs/STREAMLIT_DEPLOYMENT.md).

---

## Phase 1 Progress

- **Step 1 · Project foundation** is implemented. The screens and endpoints are listed below.
- **Step 2 · Brand identity and logo** is complete. The official Round 2 logo and exports are listed in the [brand guidelines](docs/BRAND_GUIDELINES.md).
- **Step 3 · UI/UX design system** adds 18 reusable components, voice states, feature colours and icons, typography, and a development-only [component gallery](docs/DESIGN_SYSTEM.md).
- **Step 4 · Splash and welcome** adds the branded startup and welcome experience.
- **Step 5 · Localization** adds a six-language picker, offline language preferences, and translated app screens. See the [localization guide](docs/LOCALIZATION.md).
- **Step 6 · Account and shop onboarding** adds local sign-in, an owned shop profile, and saved preferences. See the [onboarding guide](docs/ONBOARDING.md).
- **Step 7 · Backend and database foundation** adds a product catalogue, shop inventory, batches, and read-only sales and expense summaries. See the [database guide](docs/DATABASE.md).
- **Step 8 · Business dashboard** adds the localized Home workspace with live shop figures, stock and expiry alerts, recent activity, and a three-shop demo switcher. See the [dashboard guide](docs/DASHBOARD.md).
- **Step 9 · Navigation and settings** connects Home, Bills, Speak, Stock, and More. Settings includes business details, language, device accessibility preferences, live connection status, and session controls. See the [navigation and settings guide](docs/NAVIGATION_AND_SETTINGS.md).
- **Step 10 · Integration and release preparation** completes Phase 1. The [Phase 1 test report](docs/PHASE_1_TEST_REPORT.md) records the Docker, browser, backend, and repository checks.

To open the temporary brand screen, run `npm run web -- --port 3001` from `mobile/` and visit [localhost:3001/brand-preview](http://localhost:3001/brand-preview). The development server uses a separate port so the Docker evaluation preview can keep port `3000`.

For the design system, run `npm run web -- --port 3002` from `mobile/` and open [localhost:3002/design-system](http://localhost:3002/design-system).

See [project status](PROJECT_STATUS.md) for verification results and pending physical Android checks.

## Phase 2 core business operations

- **Stock** registers and edits products, tracks expiry and stock movements, and archives products after remaining stock is accounted for. [Products and inventory](docs/PRODUCTS_AND_INVENTORY.md)
- **Bills** quotes and saves Cash, UPI, or Credit sales, deducts available stock in the same SQLite transaction, and opens a saved receipt. [Billing](docs/BILLING.md)
- **My Money** records paid expenses and other income, keeps unpaid credit separate from receipts, and links to the filterable transaction history. [Money management](docs/MONEY_MANAGEMENT.md)
- **Home** refreshes after successful changes and shows sales, received money, expenses, outstanding credit, stock alerts, and recent activity. [Phase 2 test report](docs/PHASE_2_TEST_REPORT.md)

## Phase 3 shop assistant

Open **Speak** from Home or the bottom navigation. Type a command, use the keyboard's dictation, or start the microphone where a supported speech service is available. Try “How much rice is left?” or “Rendu milk packet bill podu.” The assistant asks for missing details, displays the quoted bill, and saves it only after a separate confirmation. [Multilingual commands](docs/MULTILINGUAL_COMMANDS.md)

Expo Go supports typing and keyboard dictation. In-app Android recognition requires a development build with the native speech module and an available device recognizer. Synthesized replies use browser or device voices. The typed flow is verified, and live microphone transcription and Phase 3 physical Android testing remain open. [Speech setup and Android commands](docs/VOICE_ARCHITECTURE.md) · [Phase 3 test report](docs/PHASE_3_TEST_REPORT.md)

## Phase 4 intelligent business engines

- **Stock Warnings** estimates when saleable stock may run out and how much to buy. Set delivery, safety buffer, and coverage days for the shop. [Predictive stockout](docs/PREDICTIVE_STOCKOUT.md)
- **Save Products** shows approaching and expired batches, known purchase cost at risk, and a link to review stock removal. [Expiry rescue](docs/EXPIRY_RESCUE.md)
- **Smart Tips** shows actual sales and expense trends, product performance, money flow, and recommendations. Home and Notifications show current priorities. [Business intelligence](docs/BUSINESS_INTELLIGENCE.md)

In a fresh Murugan Stores demo, ask “பால் எப்போ தீரும்?” or “When will milk run out?” in the matching assistant language. The forecast starts at about 1.5 days from 3 saleable packets and 2 recorded sales per completed day. Confirm a fictional bill, then check the updated forecast. New demo databases include 14 completed days of sales. Previous demo data is retained. [Phase 4 test report](docs/PHASE_4_TEST_REPORT.md)

## Implemented Phase 1 Features

### Screens & Navigation
- **Welcome Screen:** Introduces KadaiOS with a **Try Demo Shop** fast-path bypassing registration.
- **Language Selection:** Supports **Tamil, English, Malayalam, Telugu, Kannada, and Hindi**. The choice is saved on the device and can be changed in Settings.
- **Business Profile Setup:** After account creation or sign-in, collect shop details and set optional business preferences. Judges can open a seeded demo shop directly from Welcome.
- **Main Business Dashboard (`Home` tab):** Shows today's sales and expenses, products in stock, stock and expiry warnings, and recent activity from SQLite. The microphone opens the assistant. Demo shop switching loads each shop's own data.
- **Bottom Navigation:** `Home`, `Bills`, `Speak`, `Stock`, and `More`. More includes the additional tools, Settings, Help, and About.
- **Settings:** Edit the signed-in business profile and preferences, change language and accessibility options, check the backend, and sign out or exit the demo.

### Seeded SQLite Database
On first startup, SQLite seeds three simulated shops in the same neighbourhood. Murugan Stores starts with Tamil, Raja Stores with Hindi, and Lakshmi Mart with Telugu. Each shop has 15 common groceries, low-stock examples, stock with and without expiry dates, and sample sales and expenses. The three demo shops maintain separate inventories. Changes to a given demo shop persist and are shared within that installation. Use fictional details when testing it.

### Backend API Endpoints
- `GET /health` and `GET /api/health`
- `GET /api/shops`, `GET /api/shops/{shop_id}`, `POST /api/shops`
- `GET /api/dashboard/summary`, `GET /api/dashboard`, `GET /api/shops/{shop_id}/dashboard`
- `GET /api/products`, `GET /api/shops/{shop_id}/products`
- `GET /api/inventory`, `GET /api/inventory/batches`
- `GET /api/business/profile`, `GET /api/business/preferences` (signed-in owner)
- `GET /api/preferences`, `PUT /api/preferences`

## Project folders

| Location | Contents |
| --- | --- |
| `mobile/src/` | Expo Router screens, shared components, app state, and the API client |
| `mobile/locales/`, `mobile/assets/` | Six language catalogues, branding, and illustrations |
| `backend/app/`, `backend/tests/` | FastAPI routes, SQLite schema and seed, and API integration tests |
| `docs/` | Product foundation, developer guides, and verification results |
| `docker-compose.yml` | Backend, Web preview, and persistent SQLite volume |

---

## Local Development (Without Docker)

### Backend
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Run backend tests:
```bash
python -m pytest tests -v
```

### Mobile / Expo
```bash
cd mobile
npm ci
npx expo start
```

### Physical Android development

The Docker Web preview uses same-origin requests through Nginx. The native default `10.0.2.2:8000` is the Android emulator's host address. For a physical phone, connect both devices to the same Wi-Fi. Run `ipconfig` on the laptop and use the IPv4 address listed under **Wireless LAN adapter Wi-Fi**. Docker publishes FastAPI on port 8000. If running FastAPI directly, start it with `uvicorn app.main:app --reload --host 0.0.0.0 --port 8000`.

```powershell
docker compose up --build -d
cd mobile
$env:EXPO_PUBLIC_API_URL = 'http://<Wi-Fi IPv4>:8000'
npx.cmd expo start --go --lan --clear
```

Replace the example address with your Wi-Fi IPv4 address. You can also put `EXPO_PUBLIC_API_URL` in the Git-ignored `mobile/.env.local`. Stop the previous Expo server before restarting and scan the new QR code. In the phone's browser, open `http://<Wi-Fi IPv4>:8000/api/health` and look for `"status":"ok"`. Then open KadaiOS in Expo Go and tap **Try Demo Shop**. If the direct address is unreachable but the same health path on port 3000 works, use port 3000 for the API URL and restart Metro.

Use the LAN HTTP address for local development. For a separate local Web preview, run `npx expo start --web --port 3001`. The owner verified Phase 1 demo connectivity on physical Android. The [Phase 2 checklist](docs/PHASE_2_TEST_REPORT.md) covers the new workflows. System font scaling, TalkBack, and hardware Back are scheduled for final device testing.

---

## Prototype limitations
- Microphone recognition and spoken replies depend on the browser or device speech service. The Tamil packs cover documented shop vocabulary. Accent and dialect coverage need further device testing.
- The prototype records UPI manually and tracks unpaid credit. Credit repayment, payment gateways, commercial invoicing, and retailer-to-retailer stock rescue are reserved for the finale.
- Mobile-number ownership verification, advanced account recovery, and offline synchronization are deferred.
