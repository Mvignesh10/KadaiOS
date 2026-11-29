# Predictive stockout

Open **Stock Warnings** from Home or More. Filter by critical risk, zero stock, restock soon, monitor, limited history or adequate stock. Each product shows saleable stock, recorded daily sales, estimated coverage, the reorder point, and a purchase quantity when the history supports it. Product, Add stock, and Sales history open the existing workflows. Restocking preferences save separately for each shop.

## Calculation

The engine reads completed sale lines in the latest seven completed Kolkata business days. Five observed days are required. The observation starts on the earliest supported product, sale, or stock record and includes days with zero sales. Today's sale reduces current stock immediately. It enters the daily sales average on the next Kolkata business day. The API also reports the observed days and recorded quantity over 30 completed days.

| Value | Calculation |
| --- | --- |
| Recorded sales per day | Completed sale quantity ÷ observed days |
| Estimated days left | Saleable stock ÷ recorded sales per day |
| Reorder point | Recorded sales per day × (delivery days + safety days) |
| Estimated quantity to buy | Maximum of zero and recorded sales per day × (delivery + safety + additional coverage) minus saleable stock |

The planning defaults are two days for delivery, one safety day, and seven additional days of coverage. For products with dated batches the estimate caps the additional coverage using observed purchase-to-expiry durations. For dairy, bakery, and produce without a recorded duration, the additional coverage is capped at two days and the screen identifies the missing information. Whole units round up. Weight and volume round up to their next thousandth.

Zero saleable stock or expected runout by the estimated delivery date is critical. The forecast reorder point and the existing low-stock threshold can also flag a product. Dates, changing weekly sales and reconstructed end-of-day stock gaps can flag a product for monitoring. When movement history cannot be reconciled with the batches, the API reports availability history as unknown. Days with zero closing stock can understate demand. Forecasts are estimates based on recorded sales and known batch dates, and the shopkeeper reviews purchases.

Example: 3 saleable Milk packets and 2 sold per completed day yield 1.5 days of stock and a 6-packet reorder point with the default delivery and buffer. Home, Stock Warnings and Speak use the same service. Ask “When will milk run out?” or “பால் எப்போ தீரும்?” in Speak.

The API exposes `GET /api/intelligence/stockout`, `GET /api/intelligence/stockout/{product_id}`, and `GET` and `PUT /api/intelligence/preferences` with the existing shop scope. It works without external models or credentials.
