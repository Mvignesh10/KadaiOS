# Expiry rescue

Open **Save Products** from Home or More. View all warnings, expired batches, today, the next three or seven days, or all remaining batches. Each warning links to product information, the selected batch and the existing reviewed stock-adjustment flow.

The engine compares the recorded expiry date with the Kolkata business date using the existing inventory convention. A batch dated today remains saleable today if safe. From the next business day the billing service excludes it. Empty batches are omitted. Missing expiry dates remain unknown, and the app uses the generic expiry date available in the database.

Purchase-cost exposure is remaining quantity times the batch's recorded unit purchase cost, rounded to the nearest paise. A missing batch cost is shown as unknown and excluded from the known-cost sum. Potential retail value is displayed separately for unexpired warnings. Exposure represents stock currently at risk. Disposal and financial decisions remain with the shopkeeper.

With enough history, expected sales are allocated by first expiry across a product's remaining unexpired batches. Each batch uses only the projected demand left after earlier batches. The expiry day is included, matching billing eligibility. Inventory past its expiry receives a removal recommendation through the existing review and confirmation flow. Unexpired stock receives a review-first recommendation and can be sold only while safe and within its date.

`GET /api/intelligence/expiry` returns batch details and warning totals. Home and Speak use the same expiry calculations. Ask “Which products are expiring soon?” or “Which bread batches are expiring soon?” for batch details. Marketplace transfers and the optional discount calculator are deferred.
