# KadaiOS database foundation

FastAPI opens one SQLite connection per database operation and enables foreign keys on every connection. Docker stores the database at `/app/data/kadaios.db` in the named volume `kadaios_sqlite_data`. Startup applies the schema and seeds the demo automatically.

## Tables and relationships

| Table | Purpose |
| --- | --- |
| `users`, `sessions` | An account can have multiple sessions. Users store a unique normalized mobile number and an Argon2id password hash. Sessions store token hashes, expiry and revocation. |
| `shops`, `business_profiles` | Shop details include a demo flag. Each registered user owns at most one shop through a unique profile link. A demo shop has no owner account. |
| `business_preferences` | One row per private profile for language, optional hours and neighbourhood collaboration. |
| `demo_shop_preferences`, `preferences` | Each demo shop has its own saved language. The older singleton retains the compatibility routes’ default demo shop and onboarding flag. The app also keeps its UI language and demo selection on the device. |
| `catalog_products` | Canonical product ID, name, category, unit, optional unique barcode and creation timestamp. A product can be stocked by multiple shops. |
| `shop_inventory` | One row per shop and product. Stores purchase and selling prices, low-stock threshold and last update. Quantity is derived from batches. |
| `inventory_batches` | A shop's inventory row can have multiple batches. Each holds remaining quantity, purchase date and optional expiry date. |
| `sales`, `sale_items` | A sale belongs to a shop and contains line items for products in that shop's inventory. Each line stores its quantity and unit sale price. |
| `expenses` | A dated expense has a shop, category, description and amount. |
| `stock_movements` | A batch can have opening, receipt, sale or adjustment movements. A sale movement references a sale in the same shop. |
| `product_aliases` | Shared names and optional shop-specific aliases point to canonical products. Shop-specific aliases can reference products stocked by that shop. |
| `initialization_steps` | Records the successful one-time legacy migration and demo seed. |
| `products`, `daily_metrics`, `legacy_daily_totals`, `activities` | The first two retain the original records. The migration copies aggregate totals into integer paise by shop and date. Existing activity entries still appear in the compatibility dashboard feed. |

## Units, validation and dates

- Store money as integer paise. ₹28 is `2800`. Store quantities as thousandths of the product's unit. For example, `1250` represents 1.25 kg for an item whose unit is `kg`. The catalogue supports `pack`, `pcs`, `kg`, `g`, `l` and `ml` and retains existing unit labels.
- Stock, thresholds and prices are non-negative. Sale quantities and expense amounts must be positive. Sale items snapshot their unit prices, with line totals rounded half up to the nearest paisa. Receipts add stock and sales subtract it. Composite foreign keys enforce matching shop and product IDs for inventory, batches and movements.
- A shop's total quantity is the sum of its remaining batches. Available quantity excludes batches with an expiry before the current business date. A batch can be used through its listed expiry date. Low stock means available quantity is at or below the threshold. Near expiry counts distinct products with remaining stock expiring today through three days from today, inclusive. A null expiry has no time limit in these calculations.
- Sales and expenses use UTC timestamps. The dashboard selects transactions from midnight to midnight in `Asia/Kolkata` for today's totals and includes any migrated aggregate for that same shop and date. Recent transactions are drawn from sale and expense records, with up to eight entries.
- Future stock writes can use a single SQLite transaction for the sale and its line items, batch decrements and their matching movements. That transaction will need to check available stock before decrementing batches and update the inventory timestamp. The current API exposes reads for these records.

## Demo data

The three shops and their transactions are fictional and share Market Lane, Sundar Nagar.

| Shop | Default language | Milk packets at seed |
| --- | --- | --- |
| Murugan Stores | Tamil | 3 |
| Raja Stores | Hindi | 30 |
| Lakshmi Mart | Telugu | 18 |

A fresh database has 15 catalogue products stocked separately by each shop, for 45 inventory rows. The set includes milk, rice, sugar, bread, biscuits, eggs, cooking oil, salt, toor dal, tea powder, onion, potato, tomato, wheat flour and soap. Each shop starts with two sales and two expenses, one of each on the seed date and one of each two days earlier. Batch receipts and sale movements reconcile to the remaining stock. The expiry dates of the fresh stock are set relative to the first seed and then stay fixed. Private shops start with empty inventory and transaction history.

Shared aliases cover Tamil, English, Malayalam, Telugu, Kannada and Hindi. Tamil examples include பால் and Paal for Milk, அரிசி and Arisi for Rice, சர்க்கரை and Seeni for Sugar, and எண்ணெய் and Ennai for Cooking oil. Names are normalized with Unicode NFKC, case folding and trimming. Personalized aliases have a unique normalized spelling per shop and language.

## Read endpoints

| Route | Data and access |
| --- | --- |
| `GET /api/health` | Database connectivity and public demo counts. `/health` is the existing alias. |
| `GET /api/shops` | Demo shops for guests or the owned shop for a signed-in account. |
| `GET /api/products` | Existing product-plus-stock payload with decimal rupees and units. Without a shop filter, a guest gets all demo inventory and an account gets its own inventory. |
| `GET /api/inventory` | Per-shop inventory in integer paise and thousandths, including total and available quantities and stock alerts. |
| `GET /api/inventory/batches` | Remaining batches for the shop, optionally filtered with `product_id`, and an expiry flag. |
| `GET /api/dashboard/summary` | Shop name, business date, today's sales and expenses, available product count, stock and expiry warnings, and recent sales, expenses and stock movements. The old dashboard routes return the same response and retain the earlier rupee and activity fields. |
| `GET /api/business/profile`, `GET /api/business/preferences` | Signed-in access to the account's own profile and preferences. |

Inventory, batches and dashboard accept an optional `shop_id`. Without it, they use the signed-in account's shop or the default demo shop for a guest. Explicit demo IDs are public. Explicit IDs for an absent or unowned private shop return 404. A missing session on a private business route returns 401. Interactive schema and response examples are available at `http://localhost:8000/docs`.

## Persistence and migration

Schema updates and legacy conversion run in one transaction, and the demo seed runs in its own transaction. Each records its completion only after the operation succeeds. The migration preserves existing accounts, sessions, profiles and preferences and copies legacy stock with the original product and shop IDs. It converts prices and quantities with half-up rounding and creates a batch and an opening movement for each product with stock. The three known demo shop rows are renamed in place to keep their IDs. Existing demo inventory stays alongside the new 45 rows. The active demo shop keeps its previous language if the legacy demo preference was changed or onboarding was completed.

`docker compose stop` followed by `docker compose up -d` preserves the database. `docker compose down` also retains the named volume. Adding `--volumes` removes the development database. The default preview starts at `http://localhost:3000` using the existing Compose file without secrets, a `.env` file or a manual migration.

## Prototype limits

This step prepares stock, sales, expenses and aliases for future workflows. Billing, stock updates, transfers, expense entry, speech recognition and alias matching have no public workflow yet. Existing daily aggregates remain historical snapshots whose individual transactions are unavailable. A migrated batch uses the legacy creation date, or the earlier saved expiry date where necessary, as its receipt-date approximation. Demo expiry alerts change as the original seeded dates pass. Native-speaker review of aliases is pending.
