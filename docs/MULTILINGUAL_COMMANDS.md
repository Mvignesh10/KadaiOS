# Multilingual commands

The assistant understands documented shop vocabulary in Tamil, English, Malayalam, Telugu, Kannada and Hindi. Choose **Assistant language** in Speak. This also sets the requested microphone locale and the reply language. Speech recognition depends on the browser or device service and its installed languages.

| Language | Start a milk bill |
| --- | --- |
| Tamil | ரெண்டு பால் பாக்கெட் பில் போடு |
| English | Create a bill for two milk packets |
| Malayalam | രണ്ട് പാൽ പാക്കറ്റിന് ബിൽ ഉണ്ടാക്കൂ |
| Telugu | రెండు పాల ప్యాకెట్లకు బిల్లు వేయి |
| Kannada | ಎರಡು ಹಾಲಿನ ಪ್ಯಾಕೆಟ್‌ಗೆ ಬಿಲ್ ಮಾಡಿ |
| Hindi | दूध के दो पैकेट का बिल बनाओ |
| Tamil with English or Latin script | Rendu milk packet bill podu |

## Commands and follow-ups

- **Billing.** Start a bill, add or remove products, correct quantities, or say “add one more.” Pick a product when several could match. Select Cash, UPI or Credit. Verify the items and amount in the review and tap Confirm or say an explicit confirmation such as **சரி, பில் போடு**. **வேண்டாம்** cancels a draft. **Bread வேண்டாம்** removes Bread from a bill that is still being drafted.
- **Stock.** Ask “How much rice is left?”, “Which products are low in stock?”, or “What expires soon?” Say “Add 500 grams of rice,” provide the purchase date, then review and confirm. To set optional purchase price or expiry, use the dedicated Stock form.
- **Money.** Say “Record five hundred rupees as electricity expense,” then choose payment. For “Record other income of 150 rupees,” supply a description when asked. Ask “What are today's sales?”, “Show total expense,” “Show my cash flow” or “Open recent transactions.”
- **Nicknames.** Say “Call Aavin Green Milk, green packet” or open “Nicknames for Milk.” Select the actual product and review before saving. The nicknames card lets you add or remove shop-specific names. The first sample assumes Aavin Green Milk already exists in the active shop.
- **Help.** Say “Help” for available actions. Start new bills explicitly with “Start a new bill.” To find a saved bill, use Bill History or follow the assistant receipt link.

The Tamil packs include standard written Tamil, commonly spoken Tamil, and examples heard across Chennai, Kongu and Coimbatore, Madurai, and Nellai. Examples include **எவ்ளோ**, **எம்புட்டு**, **சேர்த்துக்கோங்க**, **பில் போட்டுரு**, **வந்துருக்கு**, and **ஸ்டாக் ஏத்து**. Some expressions are common across regions. The Tanglish pack includes variants such as **rendu/randu/irandu**, **moonu/moondru**, **anju/anchu/aindhu**, **evlo/evalo/evvalavu**, and **vendam/venam**. This is vocabulary coverage. Accent recognition and native-speaker review are separate.

Numerals are normalized from Tamil and the other supported regional scripts. Common spoken numbers, simple hundreds and thousands, and expressions such as **அரை**, **முக்கால்**, **இரண்டரை**, **ढाई**, and “two and a half” use exact decimal parsing. Money is validated in paise and quantities in thousandths of the product unit. For example, 500 grams becomes 0.5 kg for a product measured in kilograms. Packets, pieces, and boxes use whole quantities. Weight, volume, and package counts are never exchanged without a compatible unit.

The catalogue uses canonical product names, default multilingual aliases and confirmed shop nicknames. Close spellings only suggest a product. Review the assistant’s choices when names or quantities are unclear. The command datasets and actual pass counts are in the [Phase 3 test report](PHASE_3_TEST_REPORT.md).
