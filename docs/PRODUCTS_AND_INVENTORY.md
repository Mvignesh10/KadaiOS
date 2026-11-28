# Products and inventory

Open **Stock** to see product counts, available quantities, selling prices, and stock and expiry warnings. Filter by category or stock status and search by name, known translation or alias, or barcode. Open a product to see its prices, physical and available stock, batches, and recent changes.

Use **Add product** to set the category, unit, prices, opening quantity, low-stock limit, and optional expiry date and barcode. Packet, piece, and box quantities use whole numbers. Weight and volume can use up to three decimal places. Editing changes the product details and prices. Use **Add stock** or **Adjust stock** for quantity changes.

- A positive opening quantity creates a batch and an opening movement. An addition creates a batch with its purchase date, optional expiry date, and any entered purchase price. Each confirmed addition records its movement and updates the product's purchase price when one was supplied.
- Physical stock includes expired batches. A batch is sellable through its expiry date in Asia/Kolkata. A positive sellable batch with an expiry within three days triggers the near-expiry warning. Low stock uses the sellable quantity and the product's threshold.
- Adjustments record the reason and before and after quantities. Expired removals consume expired batches. A recount or other manual correction can increase the count. Review and confirm changes before saving.
- Archive a product once its physical quantity is zero. Archiving removes it from stock search and new bills and preserves its movements and previous receipts.
- Adding stock and recording an expense are separate actions. Record a paid purchase in My Money once the payment is made.

## API

All Phase 2 calls specify `shop_id`. Keep an `operation_id` for retries of the same write.

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/api/products`, `/api/inventory` | Existing catalogue and inventory reads |
| GET | `/api/inventory/search` | Active products with optional `q`, `category` and `status` |
| POST | `/api/products` | Register a product and its opening stock |
| GET, PUT | `/api/products/{product_id}` | Product, batches and movements, or update product metadata and prices |
| POST | `/api/products/{product_id}/archive` | Archive a product with zero physical stock |
| GET | `/api/inventory/batches`, `/api/inventory/movements` | Shop batches or movements, optionally filtered by product |
| POST | `/api/inventory/add`, `/api/inventory/adjust` | Receive stock or correct the physical count |

Stock uses integer thousandths of a unit. Product and batch prices use integer paise. Product edits override shared catalogue fields within the active shop. The migration adds archive metadata, batch purchase prices, and movement reasons and before and after counts. Existing batches without a recorded purchase price and movements without recorded before and after quantities keep those fields empty.
