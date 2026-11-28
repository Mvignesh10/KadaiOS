# KadaiOS Phase 2 test report

## Implementation

Stock, Bills, My Money, History and Home use the active shop's SQLite records. The three fictional demo shops keep independent records. Private operations validate the existing account session and shop ownership. The migration retains existing data and applies once at startup. It adds product archive and shop-specific catalogue fields, batch purchase prices, movement reasons and before and after counts, receipt snapshots, payment methods, other income, operation receipts and demo session tokens stored as hashes.

| Area | Files |
| --- | --- |
| Services and migration added | `backend/app/commerce.py`, `shop_operations.py`, `operation_schemas.py`, `operations_migration.py`, `routers/operations.py` |
| Backend integration updated | `backend/app/database.py`, `dashboard.py`, `inventory.py`, `main.py`, `schemas.py`, `security.py`, `seed.py` |
| Integration tests | `backend/tests/test_operations.py` added and direct SQL fixtures in `test_api.py` updated |
| Workspace screens added | `mobile/src/app/` screens for `product`, `product-form`, `stock-change`, `bill-create`, `receipt`, `money`, `money-entry` and `transactions` |
| Workspace integration updated | Existing Home, Bills and Stock tabs, root navigator, dashboard tools and records, shared feedback and API types and client, and six locale files |
| Shared UI and types added | `mobile/src/components/BusinessUI.tsx`, `BusinessTransactions.tsx`, `mobile/src/types/operations.ts` |

The operation routes and prototype rules are documented in the [inventory guide](PRODUCTS_AND_INVENTORY.md), [billing guide](BILLING.md) and [money guide](MONEY_MANAGEMENT.md). The existing `GET /api/dashboard/summary` returns the new shop totals.

## Verification

| Check | Result |
| --- | --- |
| Backend | 21 pytest integration tests passed on Windows and inside the FastAPI image. Coverage includes the Phase 1 regression suite, product and batch validation, fractional rounding, FEFO and FIFO, expired stock, archiving, duplicate and conflicting requests, changed quotes, rollback and concurrent confirmations, Cash, UPI and Credit, history, shop ownership, and persistence through reinitialization. |
| Frontend static checks | TypeScript and direct ESLint passed. All six locale files matched across 406 keys, with interpolation and English fallback checked. The `expo lint` wrapper attempted to fetch dependencies because the repo has no Expo ESLint configuration. The sandbox denied that fetch. |
| Chrome integration | Product search and details, creation, editing, batch addition, adjustment, cart quantity control, UPI selection, bill editing and Cash checkout, receipt, dashboard refresh, My Money expense and income, transaction filters and receipt links, isolated demo shop switching and six-language rendering passed. At 320×600 CSS pixels, the last Home action and the last Stock row cleared the bottom navigation after scrolling. |
| Compose | `docker compose config` and `docker compose up --build -d --wait` passed. Port 3000 served KadaiOS and proxied health and dashboard requests for all three demo shops. Direct health on port 8000 matched the proxy. The existing named volume kept its 73 stock rows. A separate build from a clean source copy without local environment files or installed dependencies seeded three shops and 45 stock rows. The Chrome workflow also passed on that build. |
| Docker persistence | A normal restart of the isolated test containers preserved the Cash receipt, inventory, transaction history and money summary. |
| Repository audit | The local LAN address and common credential formats were absent from project source. Git tracks no private environment files, dependencies or SQLite databases. The project retains an environment example. |
| Physical Android | Phase 2 workflow verification pending. The [Phase 1 results](PHASE_1_TEST_REPORT.md) cover the owner's previously verified launch, demo connectivity and initial screens. |

### Isolated Murugan Stores fixture

The acceptance test configures Milk at ₹30 with three packets and Bread at ₹40 with eight packets in a separate SQLite database. Two Milk packets plus one Bread packet produce a ₹100 Cash bill. Pytest verified a single receipt, stock of one Milk and seven Bread, sale movements, ₹100 increases in sales and cash receipts, a low-stock warning for Milk, and the same receipt on retry and after database initialization. Chrome repeated the sale through the Docker Web preview and verified the SQLite quantities and totals through same-origin requests. The working database was excluded from fixture changes.

Previous demo sale rows can lack product snapshots and payment details. The migration and receipt read preserve their product names and units, and the UI shows the payment method as unavailable. The dashboard also uses the shop's stored product identity when a recent movement belongs to an item that has since been archived.

## Physical Android checklist

Stop the old Expo process with Ctrl+C. Run these commands from the repository root on Windows.

```powershell
docker compose up --build -d
cd mobile
npx.cmd expo start --go --lan --clear
```

The existing Git-ignored `mobile/.env.local` supplies the laptop's LAN API address. If Wi-Fi changed, run `ipconfig` and replace the value of `EXPO_PUBLIC_API_URL` in that file with `http://<laptop Wi-Fi IPv4>:8000`. Confirm `http://<laptop Wi-Fi IPv4>:8000/api/health` opens on the phone before scanning the Expo Go QR code.

1. Open Expo Go and choose **Try Demo Shop**. Confirm the Murugan Stores dashboard shows Connected.
2. Open Stock. Add a fictional product, open its details, add a batch, and check the updated quantity and movement.
3. In Bills, add the product, change the quantity, choose Cash, review and confirm. Check the receipt and stock deduction.
4. In My Money, record an expense and check Home and transaction history.
5. Switch demo shops, change the app language, and check small-screen scrolling and tab clearance.
6. During final device testing, verify Android system font scaling, TalkBack, hardware Back, language persistence, and registered account flows.

## Prototype limits

The prototype records UPI manually. Credit repayment, automatic purchase expense entries, and voice recognition are deferred. Demo records persist and are shared within each installation. Use fictional customer details in demo shops.
