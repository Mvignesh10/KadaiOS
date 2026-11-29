"""Use the Expo dictionaries for shared labels and add demo-only copy."""

import json
from pathlib import Path

LOCALES = Path(__file__).resolve().parents[1] / "mobile" / "locales"
LANGUAGES = {"en": "English", "ta": "தமிழ்", "ml": "മലയാളം", "te": "తెలుగు", "kn": "ಕನ್ನಡ", "hi": "हिन्दी"}

DEMO_KEYS = ("fictional", "guide", "reset", "reset_prompt", "reset_done", "saved", "browser_voice",
             "cart_update", "page_number", "listening", "transcribing")
DEMO_COPY = {
    "en": (
        "All shops and records are fictional. Enter sample data only. Each visitor has a temporary copy.",
        "Try “Create a bill for two milk packets”, then “Cash” and confirm the review.",
        "Reset demo data", "Reset all three shops in this session?", "Demo data reset.", "Saved.",
        "Browser speech depends on your device, language, and microphone permission. You can type or use keyboard dictation.",
        "Add or update bill item", "Page number", "Listening…", "Transcribing…",
    ),
    "ta": (
        "அனைத்துக் கடைகளும் பதிவுகளும் கற்பனையானவை. மாதிரித் தரவை மட்டும் உள்ளிடவும். ஒவ்வொரு அமர்வுக்கும் தனித் தற்காலிக நகல் உண்டு.",
        "“ரெண்டு பால் பாக்கெட் பில் போடு”, பிறகு “Cash” எனச் சொல்லி பில்லைச் சரிபார்த்து உறுதிசெய்யவும்.",
        "மாதிரித் தரவை மீட்டமை", "இந்த அமர்வின் மூன்று கடைகளையும் மீட்டமைக்கவா?", "மாதிரித் தரவு மீட்டமைக்கப்பட்டது.", "சேமிக்கப்பட்டது.",
        "குரல் வசதி சாதனம், மொழி, மைக் அனுமதியைப் பொறுத்தது. தட்டச்சு அல்லது விசைப்பலகை மைக்கைப் பயன்படுத்தலாம்.",
        "பில் பொருளைச் சேர் அல்லது திருத்து", "பக்க எண்", "கேட்டுக்கொண்டிருக்கிறது…", "பேச்சு எழுத்தாகிறது…",
    ),
    "ml": (
        "എല്ലാ കടകളും രേഖകളും സാങ്കൽപ്പികമാണ്. മാതൃകാ വിവരങ്ങൾ മാത്രം നൽകുക. ഓരോ സെഷനും താൽക്കാലിക പകർപ്പുണ്ട്.",
        "രണ്ട് പാക്കറ്റ് പാലിന് ബിൽ ചോദിക്കുക. തുടർന്ന് “Cash” എന്ന് നൽകി ബിൽ പരിശോധിച്ച് സ്ഥിരീകരിക്കുക.",
        "മാതൃകാ ഡാറ്റ പുനഃക്രമീകരിക്കുക", "ഈ സെഷനിലെ മൂന്നു കടകളും പുനഃക്രമീകരിക്കണോ?", "മാതൃകാ ഡാറ്റ പുനഃക്രമീകരിച്ചു.", "സേവ് ചെയ്തു.",
        "ശബ്ദസൗകര്യം ഉപകരണം, ഭാഷ, മൈക്ക് അനുമതി എന്നിവയെ ആശ്രയിക്കുന്നു. ടൈപ്പ് ചെയ്യുകയോ കീബോർഡ് മൈക്ക് ഉപയോഗിക്കുകയോ ചെയ്യാം.",
        "ബിൽ ഇനം ചേർക്കുക അല്ലെങ്കിൽ തിരുത്തുക", "പേജ് നമ്പർ", "കേൾക്കുന്നു…", "എഴുത്തിലേക്ക് മാറ്റുന്നു…",
    ),
    "te": (
        "అన్ని దుకాణాలు, రికార్డులు కల్పితం. నమూనా డేటాను మాత్రమే నమోదు చేయండి. ప్రతి సెషన్‌కు తాత్కాలిక కాపీ ఉంటుంది.",
        "రెండు పాల ప్యాకెట్లకు బిల్లు అడగండి. తర్వాత “Cash” అని ఇచ్చి బిల్లును పరిశీలించి నిర్ధారించండి.",
        "నమూనా డేటాను రీసెట్ చేయండి", "ఈ సెషన్‌లోని మూడు దుకాణాలను రీసెట్ చేయాలా?", "నమూనా డేటా రీసెట్ అయింది.", "సేవ్ అయింది.",
        "మాటల సదుపాయం పరికరం, భాష, మైక్ అనుమతిపై ఆధారపడుతుంది. టైప్ చేయండి లేదా కీబోర్డ్ మైక్ వాడండి.",
        "బిల్లు అంశాన్ని జోడించండి లేదా సవరించండి", "పేజీ సంఖ్య", "వింటోంది…", "మాటలను రాస్తోంది…",
    ),
    "kn": (
        "ಎಲ್ಲ ಅಂಗಡಿಗಳು ಮತ್ತು ದಾಖಲೆಗಳು ಕಾಲ್ಪನಿಕ. ಮಾದರಿ ಮಾಹಿತಿಯನ್ನು ಮಾತ್ರ ನಮೂದಿಸಿ. ಪ್ರತಿ ಸೆಷನ್‌ಗೆ ತಾತ್ಕಾಲಿಕ ಪ್ರತಿ ಇರುತ್ತದೆ.",
        "ಎರಡು ಹಾಲಿನ ಪ್ಯಾಕೆಟ್‌ಗಳಿಗೆ ಬಿಲ್ ಕೇಳಿ. ನಂತರ “Cash” ಎಂದು ನೀಡಿ, ಬಿಲ್ ಪರಿಶೀಲಿಸಿ ದೃಢಪಡಿಸಿ.",
        "ಮಾದರಿ ಡೇಟಾವನ್ನು ಮರುಹೊಂದಿಸಿ", "ಈ ಸೆಷನ್‌ನ ಮೂರು ಅಂಗಡಿಗಳನ್ನು ಮರುಹೊಂದಿಸಬೇಕೇ?", "ಮಾದರಿ ಡೇಟಾ ಮರುಹೊಂದಿಸಲಾಗಿದೆ.", "ಉಳಿಸಲಾಗಿದೆ.",
        "ಧ್ವನಿ ಸೌಲಭ್ಯ ಸಾಧನ, ಭಾಷೆ ಮತ್ತು ಮೈಕ್ ಅನುಮತಿಯನ್ನು ಅವಲಂಬಿಸಿದೆ. ಟೈಪ್ ಮಾಡಿ ಅಥವಾ ಕೀಬೋರ್ಡ್ ಮೈಕ್ ಬಳಸಿ.",
        "ಬಿಲ್ ವಸ್ತುವನ್ನು ಸೇರಿಸಿ ಅಥವಾ ತಿದ್ದಿ", "ಪುಟ ಸಂಖ್ಯೆ", "ಆಲಿಸುತ್ತಿದೆ…", "ಮಾತನ್ನು ಬರಹಕ್ಕೆ ಬದಲಾಯಿಸುತ್ತಿದೆ…",
    ),
    "hi": (
        "सभी दुकानें और रिकॉर्ड काल्पनिक हैं। केवल नमूना डेटा डालें। हर सत्र को एक अस्थायी प्रति मिलती है।",
        "दो दूध के पैकेट का बिल माँगें। फिर “Cash” लिखें, बिल की समीक्षा करें और पुष्टि करें।",
        "डेमो डेटा रीसेट करें", "इस सत्र की तीनों दुकानें रीसेट करें?", "डेमो डेटा रीसेट हो गया।", "सहेज लिया गया।",
        "आवाज़ की सुविधा डिवाइस, भाषा और माइक अनुमति पर निर्भर है। टाइप करें या कीबोर्ड के माइक का उपयोग करें।",
        "बिल में सामान जोड़ें या बदलें", "पेज नंबर", "सुन रहा है…", "बोले गए शब्द लिखे जा रहे हैं…",
    ),
}

ERRORS = {
    "PRODUCT_NOT_FOUND": "ops.errProduct", "AMBIGUOUS_PRODUCT": "ops.errDuplicate",
    "BARCODE_IN_USE": "ops.errBarcode", "INVALID_QUANTITY": "ops.errQty",
    "INVALID_PRICE": "ops.errPrice", "INVALID_AMOUNT": "ops.errAmount",
    "INVALID_DATE": "ops.errDate", "INSUFFICIENT_STOCK": "ops.errStock",
    "EXPIRED_STOCK": "ops.errExpired", "PRODUCT_ARCHIVED": "ops.errArchived",
    "PRICE_CHANGED": "ops.errChanged", "UNAUTHORIZED": "ops.errAuth",
    "DUPLICATE_OPERATION": "ops.errOperation", "INVALID_INPUT": "ops.errInput",
    "BILL_NOT_FOUND": "ops.errBill", "TRANSACTION_FAILED": "ops.errFailed",
}


def labels(language):
    translations = json.loads((LOCALES / f"{language}.json").read_text(encoding="utf-8"))
    translations.update(zip(DEMO_KEYS, DEMO_COPY[language], strict=True))
    return translations.__getitem__
