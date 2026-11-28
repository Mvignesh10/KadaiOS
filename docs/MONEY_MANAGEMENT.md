# My Money

Open **My Money** from Home or More. Record paid expenses and other money received, review the details and confirm. Use **Other income** for money received outside product sales. Record a paid stock purchase as a separate expense. The prototype uses Cash and manually recorded UPI for these entries.

## Financial figures

Figures use the Asia/Kolkata business day and integer paise.

| Figure | Calculation |
| --- | --- |
| Sales revenue | All completed bills, including credit sales. A migrated daily total is included for its original business date. |
| Money received | Recorded cash and UPI sales plus recorded other income. Outstanding credit is excluded. |
| Money spent | Recorded expenses. A migrated daily expense total is included for its original business date. |
| Net money flow | Received cash and UPI minus paid expense records. |
| Net cash movement | Cash sales and other cash income minus cash expenses. |
| Outstanding credit | The full balances of all unpaid credit bills for the shop. |

Older records can lack a payment method. Their recorded sales remain in sales revenue. Their payments are excluded from received cash and UPI totals, and daily snapshots lack the individual payments needed for net flow. Profit calculation is outside this prototype.

## API and history

Use `POST /api/expenses` and `POST /api/income` to save entries with an `operation_id`. The corresponding GET routes list saved records. `GET /api/money/summary` returns the current totals and recent financial records. `GET /api/transactions` combines sales, income, expenses and stock movements, with type and date filters. Sale entries open their original receipt. Stock movements contain quantities and leave the financial amount empty, so deductions associated with a sale are counted only once in sales totals. All routes take `shop_id`.
