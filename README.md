# KadaiOS

**KadaiOS** is a multilingual, voice-first business management mobile application designed for Indian small shopkeepers (Wispr x Scaler Hackathon — Round 2).

> **Prototype Scope (Phase 1):** The foundation includes project scaffolding, onboarding & navigation, 6-language preference persistence, business profile setup + demo mode, a live SQLite-backed business dashboard, and a Dockerized Expo Web evaluation preview. Step 2 establishes the official Round 2 logo and assets. Step 3 adds a reusable design system and a development gallery. Voice ASR, billing POS, full inventory CRUD, and stock rescue engines are scheduled for future phases and clearly marked as in development.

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

## Implemented Phase 1 Features

### Screens & Navigation
- **Welcome Screen:** Introduces KadaiOS with a **Try Demo Shop** fast-path bypassing registration.
- **Language Selection:** Supports **Tamil, English, Malayalam, Telugu, Kannada, and Hindi**. The choice is saved on the device and can be changed in Settings.
- **Business Profile Setup:** After account creation or sign-in, collect shop details and set optional business preferences. Judges can open a seeded demo shop directly from Welcome.
- **Main Business Dashboard (`Home` tab):** Shows today's sales and expenses, products in stock, stock and expiry warnings, and recent activity from SQLite. The microphone explains the planned Phase 3 voice features. Demo shop switching loads each shop's own data.
- **Bottom Navigation:** `Home`, `Bills`, `Speak`, `Stock`, and `More`. More includes the additional tools, Settings, Help, and About.
- **Settings:** Edit the signed-in business profile and preferences, change language and accessibility options, check the backend, and sign out or exit the demo.

### Seeded SQLite Database
On first startup, SQLite seeds three simulated shops in the same neighbourhood. Murugan Stores (Tamil) has 3 packets of Milk, Raja Stores (Hindi) has 30, and Lakshmi Mart (Telugu) has 18. Each shop has 15 common groceries, low-stock examples, stock with and without expiry dates, and sample sales and expenses. An existing database retains previously stored inventory.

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

The Docker web preview uses same-origin requests through Nginx. Android emulators default to `10.0.2.2:8000`. For a physical Android device, connect the phone and laptop to the same local network. Use `ipconfig` to find the laptop's LAN IPv4 address and substitute it below. Port 8000 must be reachable from the phone. Docker already publishes it. If running FastAPI directly, start it with `uvicorn app.main:app --reload --host 0.0.0.0 --port 8000`.

```powershell
cd mobile
$env:EXPO_PUBLIC_API_URL = 'http://192.168.1.20:8000'
npx expo start
```

Use the LAN HTTP address for local development. For a separate local Web preview, run `npx expo start --web --port 3001`. Physical Android rendering, system font scaling, TalkBack, and hardware Back testing are scheduled for Phase 6.

---

## Known Limitations (Phase 1)
- Voice recognition, spoken replies, Tamil regional speech and personalized vocabulary are planned for Phase 3.
- `Billing`, `Inventory` editing, and `Stock Rescue` are placeholder screens showing their development status.
- Mobile-number ownership verification, advanced account recovery, and offline synchronization are deferred.
