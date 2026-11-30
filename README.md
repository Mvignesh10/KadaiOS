# KadaiOS

**Your shop. Your voice.** · உங்க கடை. உங்க குரல்.

A multilingual, voice-first Android business management prototype for India's neighbourhood retailers and small rural businesses. Built for the Wispr × Scaler Hackathon, Round 2.

## 1. Quick start — for judges

**Prerequisites:** Git, Docker Desktop (running), or Docker Engine with Compose v2, an internet connection for the initial dependency downloads, and free local ports 3000 and 8000.

```bash
git clone https://github.com/Mvignesh10/KadaiOS.git
cd KadaiOS
docker compose up
```

Open **http://localhost:3000** and choose **Try Demo Shop → Murugan Stores**. The Docker evaluation interface is the Expo Web build of the mobile application, served by Nginx. SQLite initializes fictional demo data automatically. No API keys, `.env` file, Android emulator, or host-side Python/Node installation are required for this startup path.

| Resource | Location |
|---|---|
| Evaluation application | http://localhost:3000 |
| Backend health | http://localhost:8000/health |
| API documentation | http://localhost:8000/docs |
| Optional interactive web demo | [kadaios.streamlit.app](https://kadaios.streamlit.app/) |
| Android demo video | Uploaded to YouTube; insert the actual video URL before submission. |

<!-- TODO: Replace the video status above with the public/unlisted YouTube URL. -->

To rebuild after a code change, run `docker compose up --build`. To stop the local stack and retain its database, run `docker compose down`. Do not use `down -v` unless you intend to delete the database volume. The existing Compose configuration uses fixed resource names; inspect port and volume conflicts before attempting isolated runs on the same machine.

## Live Demo

[Launch KadaiOS](https://footing-attractor-running.ngrok-free.dev)

The original KadaiOS web interface is accessible through an ngrok HTTPS tunnel.

Note: Live availability depends on the host machine, Docker services and ngrok tunnel remaining active.

## 2. Problem and solution

Small retailers often track sales, stock and expenses manually. Typing product names, switching between business tools and interpreting analytics can be difficult for shopkeepers who prefer a local language. Missed stock shortages and approaching expiry dates also create avoidable business losses.

KadaiOS combines billing, inventory, money tracking and actionable business insights in one mobile workspace. Its multilingual command assistant lets users review business information and prepare transactions using familiar language. Speech input is provided by compatible devices or browsers, while typed commands remain available when speech recognition fails. The backend validates and confirms business changes rather than allowing an AI model to write arbitrary transactions.

**Initial audience:** neighbourhood grocery stores and kirana retailers. Other small business types are part of the longer-term vision; the Round 2 demonstration uses fictional grocery catalogues, not complete tea-shop or food-production workflows.

## 3. Round 2 implementation scope

| Phase | Implemented prototype scope |
|---|---|
| 1 — Foundation | Android-first Expo application, six-language UI, onboarding, local account and shop profile, SQLite, dashboard, demo shops and navigation. |
| 2 — Core business operations | Product catalogue, batch stock, sales and receipts, Cash/UPI/Credit bookkeeping, stock adjustments, income, expenses and history. |
| 3 — Multilingual assistant | Deterministic text intent parsing, selected colloquial Tamil and Tanglish expressions, product aliases, number/unit handling, contextual drafts, explicit confirmations and speech adapters. |
| 4 — Intelligent business engines | Sales-based stockout estimates, restocking suggestions, batch expiry alerts, cost exposure, business analytics and prioritized recommendations. |
| Streamlit live demo | Separate browser interface reusing the FastAPI routes and existing calculation services, with temporary visitor-specific demo data. |
| 6 — Final verification | Release testing and submission checks. See the verification baseline and pending checks below. |

Phase 5 is intentionally deferred. No real payment processing, production retailer network, or comprehensive offline synchronization is claimed.

## 4. Languages and example workflow

Tamil, English, Malayalam, Telugu, Kannada and Hindi are supported by the interface and representative text-command patterns. Tanglish and selected Tamil colloquialisms are supported in the parser. Full regional accent coverage is not claimed.

Try these commands in **Speak**, using the matching language:

- `ரெண்டு பால் பாக்கெட், ஒரு பிரெட் பில் போடு.` — prepare a bill draft.
- `Bread வேண்டாம்.` — remove bread from the draft.
- `Cash.` — select payment method.
- `சரி, பில் போடு.` — confirm the reviewed sale.
- `பால் எப்போ தீரும்?` — request a stockout estimate.
- `என்ன சரக்கு வாங்கணும்?` — request restocking suggestions.

Check the saved receipt, remaining inventory, dashboard and stock warnings after confirmation. Prices and available stock are read from the actual demo database. The assistant must not save a draft without explicit confirmation. Use fictional data only.

## 5. Architecture and technology stack

| Layer | Technology |
|---|---|
| Primary client | React Native, Expo, Expo Router, TypeScript |
| Docker web preview | Expo Web static build, Nginx |
| Backend | Python 3.12, FastAPI, Pydantic |
| Storage | SQLite, persistent Docker volume `kadaios_sqlite_data` |
| Speech input | Android device recognition via `expo-speech-recognition` development build (documented), browser Web Speech recognition |
| Speech output | Device/browser speech synthesis adapters; actual locale availability depends on installed voices |
| Intelligence | Custom multilingual rules, statistical sales forecasts, deterministic recommendations |
| Optional live demo | Streamlit, HTTPX ASGI transport, temporary SQLite per visitor |
| Packaging | Docker Compose; GitHub |

The application is a **modular monolith with separate client and backend layers**, not a distributed microservices system. The Streamlit UI is supplementary and shares backend logic, not a replacement for the mobile app.

```mermaid
flowchart TD
    A[Android / Expo client] -->|REST over local network| B[FastAPI backend]
    W[Browser / Expo Web] -->|HTTP port 3000| N[Nginx]
    N -->|Internal API port 8000| B
    B --> V[Multilingual intent and conversation]
    B --> C[Commerce and inventory services]
    B --> I[Stockout, expiry and business intelligence]
    V --> C
    V --> I
    C --> D[(Persistent SQLite)]
    I --> D
    S[Browser / Streamlit HTTPS] --> T[Streamlit UI]
    T -->|In-process HTTPX ASGI| P[FastAPI public-demo routes and shared logic]
    P --> Q[(Temporary SQLite per visitor)]
    A -.-> R[Device speech services]
    W -.-> U[Browser speech services]
    S -.-> U
```

The cloud demo and the local Docker database are independent. Cloud visitor data is temporary and may disappear on reload, reconnection or host restart. The public demo is for sample data only.

### North–south and east–west (NEWS) traffic

| Direction | Actual path | Purpose |
|---|---|---|
| North–south | Android client ↔ FastAPI; browser ↔ Nginx; browser ↔ Streamlit over HTTPS | User input, API responses and display updates |
| North–south, external provider | Device/browser ↔ speech provider, where the selected provider uses a network | Optional transcription and speech synthesis |
| East–west | Nginx ↔ FastAPI within the Compose network (`backend:8000`) | Proxy API and health requests |
| In-process calls / storage I/O | FastAPI routes ↔ domain services ↔ SQLite; Streamlit ↔ FastAPI via HTTPX ASGI transport | Business logic and persistence, not separate network microservices |

No measured traffic volumes, load-balancer throughput, service mesh or separate east–west service fleet are claimed. These labels describe the traffic paths in the current architecture.

### Coupling — qualitative assessment: medium overall

The UI and backend communicate through defined REST contracts. Billing, inventory, voice and intelligence reuse domain logic to keep results consistent. Billing and stock deductions deliberately have stronger transactional coupling: changing only one would risk incorrect records. The shared backend process and database schema also introduce dependencies between modules. The optional speech adapters are more loosely coupled because text input remains usable without them.

This medium overall classification is an architectural assessment, not a numerical measurement or a guarantee that every subsystem is independently deployable. The Streamlit adapter is coupled to the existing backend API and schema; changes to shared contracts should be regression-tested in both interfaces.

### Blast radius and failure containment

| Failure | Expected impact | Implemented or documented containment |
|---|---|---|
| Speech provider unavailable | Microphone or spoken responses unavailable | Typed commands, keyboard dictation where available, text responses |
| Nginx / web frontend unavailable | Docker browser evaluation unavailable | Backend is a separate container; native access may remain possible if API is healthy |
| FastAPI backend unavailable | Core local reads and writes unavailable | Health checks; report failed requests rather than claiming success |
| SQLite failure or lock contention | Multiple business modules within that database may be affected | Transactions, validation, duplicate-event safeguards; no high-availability database failover |
| Invalid sale or failure during stock deduction | A single attempted transaction | Atomic rollback and idempotent confirmation behavior tested |
| Streamlit visitor resets demo | That visitor's temporary records | Visitor-scoped databases and session state |
| Streamlit hosting outage | Public browser demo unavailable | Independent Android/Docker evaluation path |

Blast radius is limited for optional speech and individual demo sessions, but shared backend/storage failures have a larger impact. Overall containment is moderate for a prototype; distributed failover has not been implemented.

### Bottlenecks and scaling boundaries

These are **potential bottlenecks identified from the architecture**, not measured saturation points:

| Potential bottleneck | Reason | Prototype handling / future validation |
|---|---|---|
| Speech transcription | Browser/device language support, network and recognition accuracy vary | Text fallback; test with real audio and regional speakers |
| SQLite writes | Concurrent writes share a single database writer | Atomic operations; benchmark concurrency before scaling |
| Analytics queries | Repeated aggregations can become expensive as sales history grows | Reuse backend calculations; profile queries with larger datasets before adding indexes/caching as needed |
| Shared FastAPI process | Business workloads share process resources | Health checks and regression tests; measure request latency and resource use before horizontal scaling |
| Streamlit hosting | Free compute limits, cold starts and reruns | Keep demo lightweight; no production uptime promise |

## 6. Intelligent business engines

### Predictive stockout

Estimate daily demand from completed sales over observed days, including valid zero-sale days. Divide saleable inventory by positive average daily sales to estimate coverage. Reorder estimates use configured supplier lead time and buffer assumptions. Missing or insufficient history must not be turned into a fabricated prediction. Expired stock is excluded. Recommendations are planning estimates, not actual supplier orders.

### Expiry rescue

Identify upcoming expiry and expired batches, calculate known purchase-cost exposure from remaining quantity and recorded unit cost, and recommend safe action. Expired stock is not eligible for billing. Cost exposure is not the same as realized loss; missing cost data remains unknown.

### Business intelligence

Analyze completed sales, comparable weekly periods, product performance, expense categories and net money flow. Distinguish sales from received money and unpaid credit. Do not label sales minus expenses as profit. The assistant and dashboard use the same underlying analytics as the intelligence screens.

## 7. Third-party dependencies, cost and fallback

No mandatory OpenAI, Google Cloud or Sarvam AI API key is required for documented prototype startup, commerce, text parsing or intelligence. There is no external LLM or trained forecasting model required by these workflows. Device/browser speech services may use a provider's network and are not guaranteed to function offline.

| Dependency | Risk or cost | Fallback / boundary |
|---|---|---|
| Device and browser speech services | Availability, language coverage, network or provider changes | Typed commands and text output; keyboard dictation when available |
| Expo / React Native, FastAPI / Pydantic | Dependency compatibility | Versioned dependency files and regression tests |
| SQLite | Concurrent writer and local storage constraints | Persistent local volume, transactional consistency; future database scaling only when justified |
| Streamlit Community Cloud | Free-tier resource limits, temporary data, uptime not guaranteed | Primary Docker evaluation remains independent |

The Cloud demo's target hosting cost is zero; this is not a production hosting cost guarantee. Wispr Flow and coding assistants, where used in development, are not runtime dependencies of KadaiOS.

## 8. Verification baseline

The following figures are **reported in the repository's Phase 3 and Phase 4 test reports**, not production metrics. The Phase 4 backend suite includes earlier regression coverage; do not add its count to the Phase 3 backend count.

| Check | Recorded result |
|---|---|
| Phase 4 backend suite | 240 passed (175 prior-phase regressions + 65 Phase 4 cases), locally and inside Docker |
| Phase 3 multilingual transcript dataset | 132/132 passed, including 12 held-out cases |
| Phase 4 assistant text commands | 49/49 passed |
| Phase 4 browser scenarios | 6 passed |
| Localization | 525 matching keys across six dictionaries in the Phase 4 report |
| TypeScript, ESLint and exports | Passed in the Phase 4 report |
| Keyless clean Docker startup | Passed in the Phase 4 report using an isolated stack |
| SQLite persistence | Verified in recorded restart/recreation tests |
| Browser transcription | 0/2 successful Phase 3 probes; Phase 4 also reports no usable transcript from the generated fixture |
| English browser synthesis | Synthesis start observed in Chrome and Edge; audible quality and all locale voices not fully verified |
| Streamlit local tests | Documented page, billing, stock, alias, isolation and reset checks; simulated speech events are not live microphone accuracy tests |
| Physical Android | Phase 1 launch/demo reported by owner; later device and microphone acceptance checks require actual evidence |

### Phase 6 final verification

| Check | Verified result |
|---|---|
| Automated tests | **250 unique tests passed, 0 failed.** The same 243 backend regression tests passed on Windows and inside the fresh Linux container. The 7 Streamlit integration tests passed. |
| Multilingual transcripts | **132 cases passed within the backend suite**, including Tamil and Tanglish. |
| Frontend and localization | Six supported languages, 525 matching localization keys, and passing TypeScript and ESLint checks. |
| Fresh Docker checkout | An isolated checkout built and started with `docker compose up`. Chrome opened the actual Expo application and reached the same-origin API. Startup seeded the fictional shops without a `.env` file or mandatory API keys. |
| SQLite persistence | A ?56 cash sale and its stock deduction, receipt, movement and totals survived restarting the isolated backend. Repeated confirmation returned the same receipt. |
| Public Streamlit | Signed-out Chrome verified public access, typed billing, inventory and intelligence screens. A separate browser context retained its original demo totals. |

The multilingual results verify **text transcript processing**. A separate Chrome microphone-path probe with generated audio returned ?no speech,? so successful microphone transcription remains unverified. Native English synthesis reported start and completion events. Physical-device microphone acceptance and audible playback quality remain pending. [Phase 6 final test report](docs/PHASE_6_FINAL_TEST_REPORT.md)

**Functional baseline examples (controlled fixtures):**

- Phase 3: reviewed ₹100 draft corrected to ₹60; one Cash sale, milk stock 3 → 1, bread unchanged; duplicate confirmation and rollback tested.
- Phase 4: three milk packets with two recorded sales/day give 1.5 days of coverage and a six-packet reorder point.
- Phase 4: five bread packets at ₹30 purchase cost produce ₹150 cost exposure.

Fixture values are not necessarily the current live demo prices or stock. Throughput, p50/p95 latency, resource usage under load, production availability and real-world speech accuracy have **not been benchmarked** in the reviewed reports. Establish those baselines in the finale rather than inventing measurements.

Sources: [Phase 1](docs/PHASE_1_TEST_REPORT.md), [Phase 2](docs/PHASE_2_TEST_REPORT.md), [Phase 3](docs/PHASE_3_TEST_REPORT.md), [Phase 4](docs/PHASE_4_TEST_REPORT.md), [Streamlit deployment and verification](docs/STREAMLIT_DEPLOYMENT.md).

## 9. Run the native Android application

Keep the local backend running. Connect the laptop and Android device to the same Wi-Fi. Use `ipconfig` on Windows to find the laptop Wi-Fi IPv4 address.

From the repository root, in PowerShell:

```powershell
docker compose up -d
cd mobile
npm.cmd ci
$env:EXPO_PUBLIC_API_URL = 'http://<laptop-Wi-Fi-IPv4>:8000'
npx.cmd expo start --go --lan --clear
```

Replace the placeholder with the actual LAN address; do not commit a personal IP. Scan the Metro QR code with Expo Go. Check `/api/health` from the phone browser first if connection fails. Keep any working local configuration in the ignored `mobile/.env.local`.

Expo Go supports the typed command path and keyboard dictation where available. The Phase 3 report documents a separate native development build for in-app microphone recognition. Follow the actual dependency and Android SDK instructions in the latest source and [Phase 3 test report](docs/PHASE_3_TEST_REPORT.md); do not assume the Expo Go microphone is equivalent to the development-build microphone.

## 10. Run the optional Streamlit web demo locally

Use Python 3.12 in a separate virtual environment. From the project root (Windows PowerShell):

```powershell
python -m venv .streamlit-venv
.\.streamlit-venv\Scripts\python.exe -m pip install -r streamlit_demo/requirements.txt
.\.streamlit-venv\Scripts\python.exe -m streamlit run streamlit_demo/app.py
```

Open http://localhost:8501. Cloud deployment uses `main`, `streamlit_demo/app.py`, Python 3.12 and no required Streamlit Secrets. Read [Streamlit deployment](docs/STREAMLIT_DEPLOYMENT.md) for details. The public demo uses fictional records and does not guarantee persistence. The local Docker path remains the required evaluation environment.

## 11. Repository layout

```text
KadaiOS/
├── mobile/              # Expo application and web build
├── backend/             # FastAPI, SQLite and business services
├── streamlit_demo/      # Optional public web demo
├── docs/                # Architecture and phase test reports
├── docker-compose.yml   # Judge evaluation stack
├── .env.example         # Safe configuration examples
├── PROJECT_STATUS.md
└── README.md
```

For implementation details see [stockout](docs/PREDICTIVE_STOCKOUT.md), [expiry](docs/EXPIRY_RESCUE.md) and [business intelligence](docs/BUSINESS_INTELLIGENCE.md).

## 12. Known limitations and finale roadmap

Round 2 prioritizes a working grocery-store prototype. Broader colloquial and regional speech coverage, native microphone and accessibility verification, mixed-category onboarding, multiple independent shops, tea-shop recipes and ingredient inventory, category-specific templates, neighbourhood stock rescue, cooperative purchasing, offline synchronization, calls/SMS and real payment integration remain limited, pending or deferred. Do not represent planned features as shipped.

The public demo is supplementary. Free hosting and browser recognition can fail; typed commands and the local Docker evaluation path remain the relevant fallbacks. UPI and Credit are bookkeeping labels, not payment processing or bank integrations.

## 13. Submission readiness

Before submitting, verify the final Git commit with a fresh clone and `docker compose up` without secrets, verify the public live link in a signed-out browser, test actual speech input and safe transaction handling, and check that the YouTube demo is public or unlisted and no longer than three minutes. Add its actual link above. Submit the PDF pitch deck covering the problem, solution, target users and market size, dependency costs/failure alternatives, and launch plan. No production-readiness or fresh final-commit verification is claimed by this draft.
