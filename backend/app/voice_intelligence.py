"""Format concise speech replies from the same calculations as the screens."""

from app.business_intelligence import Intelligence, business_summary
from app.stock_intelligence import EXPIRY_STATES, InventoryIntelligence, expiry_summary
from app.voice_messages import scaled_text, spoken_unit

PHRASES = {
    "forecast": (
        "{name} may run out in about {days} days. Recorded daily sales average {daily} {unit}.",
        "{name} சுமார் {days} நாளில் தீரலாம். தினசரி சராசரி விற்பனை {daily} {unit}.",
        "{name} ഏകദേശം {days} ദിവസത്തിൽ തീരാം. ശരാശരി ദിവസ വിൽപ്പന {daily} {unit}.",
        "{name} దాదాపు {days} రోజుల్లో అయిపోవచ్చు. రోజువారీ సగటు అమ్మకం {daily} {unit}.",
        "{name} ಸುಮಾರು {days} ದಿನಗಳಲ್ಲಿ ಖಾಲಿಯಾಗಬಹುದು. ದಿನದ ಸರಾಸರಿ ಮಾರಾಟ {daily} {unit}.",
        "{name} करीब {days} दिन में खत्म हो सकता है। रोज़ औसतन {daily} {unit} बिकते हैं।",
    ),
    "out": (
        "No saleable stock remains for {name}.",
        "{name} விற்கக்கூடிய இருப்பு இல்லை.",
        "{name} വിൽക്കാവുന്ന ശേഖരം ഇല്ല.",
        "{name} అమ్మగల నిల్వ లేదు.",
        "{name} ಮಾರಾಟಕ್ಕೆ ಲಭ್ಯವಿಲ್ಲ.",
        "{name} का बिक्री योग्य स्टॉक नहीं है।",
    ),
    "no_demand": (
        "{name} has recorded zero sales over the observed days.",
        "கணக்கிட்ட நாட்களில் {name} விற்பனை பதிவாகவில்லை.",
        "നിരീക്ഷിച്ച ദിവസങ്ങളിൽ {name} വിൽപ്പന രേഖപ്പെടുത്തിയിട്ടില്ല.",
        "గమనించిన రోజుల్లో {name} అమ్మకాలు నమోదు కాలేదు.",
        "ಗಮನಿಸಿದ ದಿನಗಳಲ್ಲಿ {name} ಮಾರಾಟ ದಾಖಲಾಗಿಲ್ಲ.",
        "देखे गए दिनों में {name} की बिक्री दर्ज नहीं हुई।",
    ),
    "insufficient": (
        "There is too little recorded history to estimate stock for {name}.",
        "{name} இருப்பைக் கணிக்க போதிய பதிவுகள் இல்லை.",
        "{name} ശേഖരം കണക്കാക്കാൻ മതിയായ രേഖകളില്ല.",
        "{name} నిల్వ అంచనాకు తగిన నమోదులు లేవు.",
        "{name} ದಾಸ್ತಾನು ಅಂದಾಜಿಗೆ ಸಾಕಷ್ಟು ದಾಖಲೆಗಳಿಲ್ಲ.",
        "{name} के स्टॉक का अनुमान लगाने के लिए पर्याप्त रिकॉर्ड नहीं हैं।",
    ),
    "restock": (
        "Review buying about {quantity} {unit} of {name}, based on recorded sales and your delivery estimate.",
        "விற்பனைப் பதிவையும் விநியோக நேரத்தையும் பார்த்து {name} சுமார் {quantity} {unit} வாங்கலாமா என பாருங்கள்.",
        "വിൽപ്പനയും വിതരണ സമയവും നോക്കി {name} ഏകദേശം {quantity} {unit} വാങ്ങുന്നത് പരിഗണിക്കുക.",
        "అమ్మకాలు, సరఫరా సమయం చూసి దాదాపు {quantity} {unit} {name} కొనడాన్ని పరిశీలించండి.",
        "ಮಾರಾಟ ಮತ್ತು ಸರಬರಾಜು ಸಮಯದ ಆಧಾರದಲ್ಲಿ {name} ಸುಮಾರು {quantity} {unit} ಖರೀದಿಸುವುದನ್ನು ಪರಿಗಣಿಸಿ.",
        "बिक्री और डिलीवरी समय के हिसाब से {name} करीब {quantity} {unit} खरीदने पर विचार करें।",
    ),
    "restock_review": (
        "Review {name} first. The saleable stock is {quantity} {unit}.",
        "முதலில் {name} இருப்பைப் பாருங்கள். விற்கக்கூடிய இருப்பு {quantity} {unit}.",
        "ആദ്യം {name} നോക്കുക. വിൽക്കാവുന്ന ശേഖരം {quantity} {unit}.",
        "ముందు {name} చూడండి. అమ్మగల నిల్వ {quantity} {unit}.",
        "ಮೊದಲು {name} ಪರಿಶೀಲಿಸಿ. ಲಭ್ಯವಿರುವ ದಾಸ್ತಾನು {quantity} {unit}.",
        "पहले {name} देखें। बिक्री योग्य स्टॉक {quantity} {unit} है।",
    ),
    "expiring": (
        "{name} has {quantity} {unit} with an expiry date of {date}. Review it first and sell only while safe.",
        "{name} {quantity} {unit}, {date} அன்று காலாவதியாகும். முதலில் பாருங்கள்; பாதுகாப்பாக இருந்தால் மட்டும் விற்கவும்.",
        "{name} {quantity} {unit} കാലാവധി {date}. ആദ്യം പരിശോധിക്കുക. സുരക്ഷിതമാണെങ്കിൽ മാത്രം വിൽക്കുക.",
        "{name} {quantity} {unit} గడువు {date}. ముందుగా చూడండి. సురక్షితంగా ఉంటేనే అమ్మండి.",
        "{name} {quantity} {unit} ಅವಧಿ {date}. ಮೊದಲು ನೋಡಿ. ಸುರಕ್ಷಿತವಾಗಿದ್ದರೆ ಮಾತ್ರ ಮಾರಿ.",
        "{name} का {quantity} {unit} स्टॉक {date} को एक्सपायर होगा। पहले जाँचें और सुरक्षित होने पर ही बेचें।",
    ),
    "expired": (
        "{name} expired on {date}. Remove it from saleable stock and record the adjustment.",
        "{name} {date} அன்று காலாவதியானது. விற்பனையிலிருந்து நீக்கி இருப்புத் திருத்தத்தைப் பதிவு செய்யுங்கள்.",
        "{name} കാലാവധി {date} കഴിഞ്ഞു. വിൽപ്പനയിൽ നിന്ന് നീക്കി മാറ്റം രേഖപ്പെടുത്തുക.",
        "{name} గడువు {date}న ముగిసింది. అమ్మకం నుంచి తొలగించి సవరణ నమోదు చేయండి.",
        "{name} ಅವಧಿ {date} ರಂದು ಮುಗಿದಿದೆ. ಮಾರಾಟದಿಂದ ತೆಗೆದು ತಿದ್ದುಪಡಿಯನ್ನು ದಾಖಲಿಸಿ.",
        "{name} की अवधि {date} को समाप्त हुई। इसे बिक्री से हटाएँ और स्टॉक समायोजन दर्ज करें।",
    ),
    "exposure": (
        "Known stock cost at risk is ₹{total}. Purchase costs are missing for {unknown} warning batches.",
        "ஆபத்தில் உள்ள தெரிந்த கொள்முதல் மதிப்பு ₹{total}. {unknown} தொகுதிகளுக்கு கொள்முதல் விலை இல்லை.",
        "അപകടത്തിലുള്ള രേഖപ്പെടുത്തിയ വാങ്ങൽ ചെലവ് ₹{total}. {unknown} ബാച്ചുകളുടെ ചെലവ് ലഭ്യമല്ല.",
        "ప్రమాదంలో ఉన్న నమోదైన కొనుగోలు ఖర్చు ₹{total}. {unknown} బ్యాచ్‌ల ఖర్చు తెలియదు.",
        "ಅಪಾಯದಲ್ಲಿರುವ ದಾಖಲಿತ ಖರೀದಿ ವೆಚ್ಚ ₹{total}. {unknown} ಬ್ಯಾಚ್‌ಗಳ ವೆಚ್ಚ ತಿಳಿದಿಲ್ಲ.",
        "जोखिम में दर्ज खरीद लागत ₹{total} है। {unknown} बैच की लागत उपलब्ध नहीं है।",
    ),
    "week": (
        "In the last seven completed days, recorded sales were ₹{total} across {bills} bills.",
        "முடிந்த ஏழு நாட்களில் {bills} பில்களில் ₹{total} விற்பனை பதிவானது.",
        "കഴിഞ്ഞ ഏഴ് പൂർത്തിയായ ദിവസങ്ങളിൽ {bills} ബില്ലുകളിലൂടെ ₹{total} വിൽപ്പന രേഖപ്പെടുത്തി.",
        "గత ఏడు పూర్తయిన రోజుల్లో {bills} బిల్లుల ద్వారా ₹{total} అమ్మకాలు నమోదయ్యాయి.",
        "ಕಳೆದ ಏಳು ಪೂರ್ಣ ದಿನಗಳಲ್ಲಿ {bills} ಬಿಲ್‌ಗಳಲ್ಲಿ ₹{total} ಮಾರಾಟ ದಾಖಲಾಗಿದೆ.",
        "पिछले सात पूरे दिनों में {bills} बिलों की दर्ज बिक्री ₹{total} रही।",
    ),
    "trend": (
        "Recorded sales were ₹{total} in the last seven completed days and ₹{previous} in the seven days before.",
        "முடிந்த ஏழு நாட்களில் ₹{total}, அதற்கு முந்தைய ஏழு நாட்களில் ₹{previous} விற்பனை பதிவானது.",
        "കഴിഞ്ഞ ഏഴ് ദിവസങ്ങളിൽ ₹{total}, മുൻ ഏഴ് ദിവസങ്ങളിൽ ₹{previous} വിൽപ്പന രേഖപ്പെടുത്തി.",
        "గత ఏడు రోజుల్లో ₹{total}, అంతకు ముందు ఏడు రోజుల్లో ₹{previous} అమ్మకాలు నమోదయ్యాయి.",
        "ಕಳೆದ ಏಳು ದಿನಗಳಲ್ಲಿ ₹{total}, ಅದಕ್ಕೂ ಹಿಂದಿನ ಏಳು ದಿನಗಳಲ್ಲಿ ₹{previous} ಮಾರಾಟ ದಾಖಲಾಗಿದೆ.",
        "पिछले सात पूरे दिनों की दर्ज बिक्री ₹{total} और उससे पहले के सात दिनों की ₹{previous} रही।",
    ),
    "best": (
        "{name} led the week by recorded sales value, at ₹{total}.",
        "இந்த வாரம் {name} ₹{total} விற்பனையுடன் முதலிடம்.",
        "ഈ ആഴ്ച ₹{total} വിൽപ്പനയോടെ {name} മുന്നിൽ.",
        "ఈ వారం ₹{total} అమ్మకాలతో {name} ముందుంది.",
        "ಈ ವಾರ ₹{total} ಮಾರಾಟದೊಂದಿಗೆ {name} ಮೊದಲ ಸ್ಥಾನದಲ್ಲಿದೆ.",
        "इस हफ्ते ₹{total} की बिक्री के साथ {name} पहले स्थान पर रहा।",
    ),
    "slow": (
        "{name} has stock but no recorded sales in the past 14 completed days. Review demand before buying more.",
        "{name} இருப்பு உள்ளது. கடந்த 14 நாட்களில் விற்பனை இல்லை. மீண்டும் வாங்கும் முன் தேவையைப் பாருங்கள்.",
        "{name} ശേഖരമുണ്ട്. കഴിഞ്ഞ 14 ദിവസങ്ങളിൽ വിൽപ്പനയില്ല. വീണ്ടും വാങ്ങും മുമ്പ് ആവശ്യം നോക്കുക.",
        "{name} నిల్వ ఉంది. గత 14 రోజుల్లో అమ్మకాలు లేవు. మళ్లీ కొనే ముందు డిమాండ్ చూడండి.",
        "{name} ದಾಸ್ತಾನು ಇದೆ. ಕಳೆದ 14 ದಿನಗಳಲ್ಲಿ ಮಾರಾಟ ದಾಖಲಾಗಿಲ್ಲ. ಮತ್ತೆ ಖರೀದಿಸುವ ಮುನ್ನ ಬೇಡಿಕೆ ನೋಡಿ.",
        "{name} का स्टॉक है, पर पिछले 14 पूरे दिनों में बिक्री दर्ज नहीं हुई। फिर खरीदने से पहले मांग देखें।",
    ),
    "expenses": (
        "The largest recorded weekly expense was {category}, at ₹{total}.",
        "இந்த வாரத்தின் அதிகச் செலவு {category}, ₹{total}.",
        "ആഴ്ചയിലെ ഏറ്റവും വലിയ രേഖപ്പെടുത്തിയ ചെലവ് {category}, ₹{total}.",
        "వారంలో ఎక్కువ నమోదైన ఖర్చు {category}, ₹{total}.",
        "ವಾರದ ಅತಿ ಹೆಚ್ಚು ದಾಖಲಿತ ಖರ್ಚು {category}, ₹{total}.",
        "इस हफ्ते का सबसे बड़ा दर्ज खर्च {category}, ₹{total} रहा।",
    ),
    "empty": (
        "There are no matching records for this question.",
        "இந்தக் கேள்விக்குப் பொருந்தும் பதிவுகள் இல்லை.",
        "ഈ ചോദ്യത്തിന് യോജിച്ച രേഖകളില്ല.",
        "ఈ ప్రశ్నకు సరిపోయే నమోదులు లేవు.",
        "ಈ ಪ್ರಶ್ನೆಗೆ ಹೊಂದುವ ದಾಖಲೆಗಳಿಲ್ಲ.",
        "इस सवाल के लिए कोई मेल खाता रिकॉर्ड नहीं है।",
    ),
    "smart": (
        "There are {count} shop tips. The most urgent are shown first.",
        "கடைக்கு {count} ஆலோசனைகள் உள்ளன. அவசரமானவை முதலில் உள்ளன.",
        "കടയ്ക്ക് {count} നിർദ്ദേശങ്ങളുണ്ട്. അടിയന്തരമുള്ളവ ആദ്യം.",
        "దుకాణానికి {count} సూచనలు ఉన్నాయి. అత్యవసరమైనవి మొదట కనిపిస్తాయి.",
        "ಅಂಗಡಿಗೆ {count} ಸಲಹೆಗಳಿವೆ. ತುರ್ತಾದವು ಮೊದಲು ಕಾಣುತ್ತವೆ.",
        "दुकान के लिए {count} सुझाव हैं। सबसे ज़रूरी पहले दिखेंगे।",
    ),
}


def spoken(code, locale, **values):
    locales = ("en", "ta", "ml", "te", "kn", "hi")
    return PHRASES[code][locales.index(locale[:2])].format(**values)


def answer(conn, shop, today, command):
    intent, locale = command.intent, command.locale
    engine = InventoryIntelligence(conn, shop, today)

    def name(item):
        return item["localized_names"].get(locale[:2], item["name"])

    def reply(code, section, rows=None, **values):
        return spoken(code, locale, **values), {"kind": "intelligence", "section": section, **(rows or {})}

    ids = {m.choices[0].id for m in command.mentions}
    if intent in {"GET_STOCKOUT_PREDICTION", "GET_CRITICAL_STOCK", "GET_RESTOCK_RECOMMENDATION", "GET_RESTOCK_QUANTITY"}:
        products = [engine.forecast(pid) for pid in engine.inventory if not ids or pid in ids]
        if not ids:
            risks = {"critical"} if intent == "GET_CRITICAL_STOCK" else {"critical", "restock_soon"}
            products = [row for row in products if row["risk"] in risks]
        products.sort(key=lambda row: (row["risk"] != "critical", row["days_remaining"] is None,
                                       row["days_remaining"] or 0, row["product_id"]))
        data = {"forecasts": products[:8], "assumptions": engine.settings.model_dump()}
        if not products:
            return reply("empty", "stock", data)
        top = products[0]
        product = {"name": name(top), "unit": spoken_unit(top["unit"], locale)}
        if intent in {"GET_RESTOCK_RECOMMENDATION", "GET_RESTOCK_QUANTITY"}:
            if top["recommended_milli"]:
                return reply("restock", "stock", data, **product, quantity=scaled_text(top["recommended_milli"], 3))
            return reply("restock_review", "stock", data, **product, quantity=scaled_text(top["available_milli"], 3))
        if not top["available_milli"]:
            return reply("out", "stock", data, name=product["name"])
        if top["days_remaining"] is None:
            return reply("no_demand" if top["average_daily_milli"] == 0 else "insufficient", "stock", data, name=product["name"])
        return reply("forecast", "stock", data, **product, days=top["days_remaining"],
                     daily=scaled_text(top["average_daily_milli"], 3))

    if intent in {"GET_NEAR_EXPIRY", "GET_EXPIRED_PRODUCTS", "GET_EXPIRY_COST_EXPOSURE", "GET_EXPIRY_RECOMMENDATIONS"}:
        batches = [row for row in engine.expiry_batches() if not ids or row["product_id"] in ids]
        states = {"expired"} if intent == "GET_EXPIRED_PRODUCTS" else set(EXPIRY_STATES)
        if intent == "GET_NEAR_EXPIRY":
            states.remove("expired")
        rows = [row for row in batches if row["state"] in states]
        summary = expiry_summary(rows)
        data = {"batches": rows[:8], "expiry": summary}
        if intent == "GET_EXPIRY_COST_EXPOSURE":
            return reply("exposure", "expiry", data, total=scaled_text(summary["cost_paise"], 2), unknown=summary["unknown_cost_count"])
        if not rows:
            return reply("empty", "expiry", data)
        top = rows[0]
        return reply("expired" if top["state"] == "expired" else "expiring", "expiry", data, name=name(top),
                     date=top["expiry_date"], unit=spoken_unit(top["unit"], locale), quantity=scaled_text(top["quantity_milli"], 3))

    if intent == "GET_SMART_RECOMMENDATIONS":
        intelligence = Intelligence(conn, shop, today, list(engine.inventory.values()))
        tips = intelligence.recommendations
        return reply("smart", "tips", {"recommendations": tips[:5]}, count=len(tips))
    business = business_summary(engine)
    week = business["week"]
    total = scaled_text(week["sales_paise"], 2)
    if intent == "GET_SALES_TREND":
        return reply("trend", "business", {"business": business}, total=total,
                     previous=scaled_text(business["previous_week"]["sales_paise"], 2))
    if intent == "GET_EXPENSE_INSIGHTS":
        expenses = week["expense_categories"]
        if expenses:
            return reply("expenses", "business", {"business": business}, category=expenses[0]["category"],
                         total=scaled_text(expenses[0]["amount_paise"], 2))
        return reply("empty", "business", {"business": business})
    if intent in {"GET_BEST_SELLING_PRODUCTS", "GET_SLOW_MOVING_PRODUCTS"}:
        slow = intent == "GET_SLOW_MOVING_PRODUCTS"
        rows = business["slow_products" if slow else "best_products"]
        if rows:
            top = rows[0]
            return reply("slow" if slow else "best", "business", {"business": business}, name=name(top),
                         total=scaled_text(top.get("sales_paise", 0), 2))
        return reply("empty", "business", {"business": business})
    return reply("week", "business", {"business": business}, total=total, bills=week["bill_count"])

