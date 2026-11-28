# Billing

From **Bills**, create a bill, search for products and enter quantities, select a payment method and review the server quote. You can edit or cancel the draft before confirmation. A successful confirmation opens the saved receipt. Bills can be searched by number, product description or customer name and filtered by date.

- **Cash** and **UPI** record money that the shopkeeper confirms receiving. UPI is a manual record.
- **Credit** records an outstanding balance with an optional customer name. The full amount contributes to sales revenue and enters received money only when payment is recorded. Credit repayment is outside this prototype.
- The server multiplies integer paise by integer thousandths, rounds each line half up to the nearest paise, and sums the rounded lines. The receipt preserves names, quantities, units and selling prices as recorded at checkout.
- Confirmation starts a SQLite immediate write transaction. It checks shop authorization, the quote, product status, quantity and available stock, then commits the receipt, items, payment selection and movements together. Sellable batches are consumed by earliest expiry first and, for batches without expiry, oldest purchase date first. Expired batches are excluded.
- A changed quote requires review and confirmation again. A confirmed request retried with the same operation ID and contents returns its saved receipt. Reusing the ID with changed contents returns `DUPLICATE_OPERATION`.

## API

Use `POST /api/sales/preview` with product IDs, quantities, and a payment method. The response contains line totals and a `quote`. Send the same draft with the quote and `operation_id` to `POST /api/sales/confirm`. Get bill summaries at `GET /api/sales` and a saved receipt at `GET /api/sales/{sale_id}`. All routes take the active `shop_id`.

Private shops use the existing account session. The three fictional demos share their own persistent records within each installation. For demo writes and bill preview, use `POST /api/demo/session` with the fictional shop ID and send the returned token in `X-KadaiOS-Demo-Session`. Use fictional customer details in shared demos.
