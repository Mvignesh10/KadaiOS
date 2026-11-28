# KadaiOS business dashboard

The Home tab is the shop's workspace. It opens after onboarding, after a completed account signs in, or from Try Demo Shop. The header shows the active shop, language controls, notifications, and the result of the latest shop data request. Settings opens the business profile and preferences. The dashboard uses the approved brand artwork and the shared `AppLogo`, `VoiceButton`, `FeatureCard`, and feedback components.

## Architecture and endpoints

The app uses its centralized API service. Opening Home, returning to it from another screen, pulling down on a device, or pressing Refresh issues a dashboard read. Reads use the existing five-second timeout and one retry for transient failures. The loading and error states keep missing metrics distinct from genuine zero values. When a refresh fails, the dashboard can show the last loaded data for the same shop with a visible stale-data notice. The app does not present that notice as a synchronization status.

| Endpoint | Role |
| --- | --- |
| `GET /api/dashboard/summary?shop_id=…` | Reads the profile, summary metrics, warnings and recent events from a single SQLite read transaction. The earlier dashboard routes retain their response fields. |
| `GET /api/shops` | Supplies the three simulated shop choices for the guest experience. |
| `GET /api/inventory`, `GET /api/inventory/batches` | Expose the stock and batch records behind the summary. The dashboard uses the summary directly. |
| `GET /api/business/profile`, `GET /api/business/preferences` | Supply the owner's profile and account preferences through the existing onboarding and settings flow. |

The backend checks ownership of private data. Demo reads omit account credentials. The client displays a loaded summary only when its shop ID matches the active shop.

## Metrics

| Metric | Definition |
| --- | --- |
| Today's sales | Sum of recorded line totals and any migrated daily sales total for the current shop and business date. |
| Today's expenses | Sum of recorded expenses and any migrated daily expense total for that shop and date. |
| Sales minus expenses | The two daily totals subtracted in integer paise. This is a comparison of recorded sales and expenses. Separate cash receipts, payments, and cost of goods are outside this calculation. |
| Products in stock | Distinct products with a positive available quantity after excluding expired stock. |
| Low-stock alerts | Products at or below their stored threshold, including items that are out of stock. |
| Near expiry | Distinct products with a positive batch expiring today through three days from today. |

Business dates and displayed activity timestamps use `Asia/Kolkata`. The app formats rupees and quantities using the selected locale. An empty shop has genuine zero metrics and an empty activity feed.

## Alerts and activity

- Out of stock means zero available quantity. Low stock means positive available quantity at or below the threshold.
- Near-expiry warnings show the time until the earliest qualifying expiry. A batch remains available through its expiry date. An expired warning gives the total quantity left in batches whose expiry date has passed.
- The dashboard shows one example of each active warning type. The bell and View all alerts open the full list. The bell counts warnings, so a product with two warnings contributes twice.
- Recent activity shows up to eight sales, expenses, stock additions and stock deductions in descending timestamp order. The feed uses recorded descriptions, times and amounts or quantities. Opening stock and adjustments count as movements. Unknown product names and user-entered descriptions appear as stored.

## Feature tiles

| Tile | Destination |
| --- | --- |
| My Bills | Existing Billing tab |
| My Stock | Existing Inventory tab |
| My Money | Expense and cash flow placeholder |
| Stock Warnings | Predictive stock warnings placeholder. Current stock warnings appear on Home. |
| Nearby Shops | Neighbourhood stock placeholder |
| Save Products | Shared Stock Rescue screen, also available from More |
| Buy Together | Cooperative purchasing placeholder |
| Smart Tips | Business intelligence placeholder |

The tile destinations explain the planned functionality and provide a route back to Home. The yellow microphone opens a localized explanation of the Phase 3 voice plans. The prompts below it are examples.

## Demo shops and localization

The demo header labels the data as simulated. Its switcher lists Murugan Stores, Raja Stores, and Lakshmi Mart. The app loads the selected shop's summary before committing the selection and uses that shop's Tamil, Hindi, or Telugu preference. An explicit language selection overrides the interface language without changing the active shop. The app remembers both settings on the device. A first demo visit uses the shop's language when the visitor has no saved choice.

All new labels and messages are in the existing Tamil, English, Malayalam, Telugu, Kannada, and Hindi catalogues. When product aliases are available, the dashboard shows the name in the chosen language. Earlier inventory and proper names may retain their stored spelling. Native-speaker review remains pending.

## Prototype limits

Home is read-only. Billing, stock editing and transfers, purchasing, forecasting, voice recognition, and offline synchronization belong to later steps. Demo expiry dates are based on the first seed, so reachable alerts change over time. Physical Android rendering, system font scaling and TalkBack testing are scheduled for the final testing phase.
