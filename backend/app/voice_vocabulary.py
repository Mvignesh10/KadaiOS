"""Small, editable multilingual lexicons for the deterministic voice parser."""

ENGLISH = {
    "CREATE_BILL": "bill|invoice|checkout",
    "ADD_BILL_ITEM": "add|extra|one more|another",
    "REMOVE_BILL_ITEM": "remove|exclude|without",
    "UPDATE_BILL_QUANTITY": "change|set|make it|update quantity",
    "CHECK_STOCK": "how much|how many|left|available|in stock|stock of|check stock|stock",
    "ADD_STOCK": "add stock|restock|stock add|received stock|stock came|add inventory",
    "CHECK_LOW_STOCK": "low stock|running low|short on stock",
    "GET_NEAR_EXPIRY": "near expiry|expiring|expires soon",
    "RECORD_EXPENSE": "expense|spent|spend|paid",
    "RECORD_INCOME": "other income|income",
    "GET_TODAY_SALES": "sales|sold today|today sold",
    "GET_TODAY_EXPENSES": "expenses|spent today|today spent|total expense",
    "GET_MONEY_SUMMARY": "money summary|cash flow|money today|money received|outstanding",
    "GET_TRANSACTION_HISTORY": "transaction history|transactions|recent transactions|bill history",
    "HELP": "help|what can you do",
    "LIST_ALIASES": "nicknames|aliases",
}

TAMIL_PACKS = {
    "standard": {
        "CREATE_BILL": "பில்|விற்பனை பதிவு|ரசீது",
        "CHECK_STOCK": "எவ்வளவு|எத்தனை|கையிருப்பு|இருப்பு|சரக்கு|இருக்கிறதா",
        "ADD_STOCK": "சரக்கு சேரு|சரக்கு சேர்க்கவும்|சரக்கு சேர்த்து",
        "CHECK_LOW_STOCK": "குறைந்த சரக்கு|சரக்கு குறைவு|ஸ்டாக் குறைவு|சரக்கு குறைவா",
        "GET_NEAR_EXPIRY": "காலாவதி ஆகப்போகும்|காலாவதி|கெட்டுப்போகும்",
        "RECORD_EXPENSE": "செலவு|செலவு எழுது|செலவை பதிவு",
        "RECORD_INCOME": "வரவு|பிற வரவு",
        "GET_TODAY_SALES": "விற்பனை|விற்றோம்|வித்தோம்",
        "GET_TODAY_EXPENSES": "மொத்த செலவு|இன்றைய செலவு|செலவு எவ்வளவு",
        "GET_MONEY_SUMMARY": "வரவு செலவு|பண நிலை|பண சுருக்கம்",
        "GET_TRANSACTION_HISTORY": "பரிவர்த்தனைகள்|பரிவர்த்தனை வரலாறு|பழைய பில்கள்",
        "HELP": "உதவி|என்ன செய்ய முடியும்",
        "LIST_ALIASES": "செல்லப்பெயர்கள்|மாற்றுப் பெயர்கள்",
    },
    "spoken": {
        "CREATE_BILL": "பில் போடு|பில் போடுங்க|பில் போட்டுக்கோ|பில் கட்டு",
        "ADD_BILL_ITEM": "சேரு|சேர்த்துக்கோ|சேர்க்கவும்|கூட சேர்த்துக்கோ|கூட போடு|சேருங்க",
        "REMOVE_BILL_ITEM": "நீக்கு|எடுத்துடு|எடுத்துரு",
        "UPDATE_BILL_QUANTITY": "மாத்து|ஆக்கு|அளவை மாற்று|மாற்று",
        "CHECK_STOCK": "எவ்ளோ|எவ்வளவு|இருக்கு|இருக்கா|ஸ்டாக்",
    },
    "chennai": {"CHECK_STOCK": "எவ்ளோ இருக்கு|ஸ்டாக் இருக்கா", "ADD_STOCK": "ஸ்டாக் ஏத்து|ஸ்டாக் சேரு"},
    "kongu": {"ADD_STOCK": "சரக்கு சேர்த்துக்கோங்க|சேர்த்துக்கோங்க", "CREATE_BILL": "பில் போட்டுக்கோங்க"},
    "madurai": {"CHECK_STOCK": "எம்புட்டு|எம்புட்டு இருக்கு", "CREATE_BILL": "பில் போட்டுரு"},
    "nellai": {"ADD_STOCK": "வந்திருக்கு|வந்துருக்கு|சரக்கு வந்திருக்கு", "CHECK_STOCK": "எம்பிட்டு"},
    "tanglish": {
        "CREATE_BILL": "bill podu|bill podunga|bill pottuko|bill pannu",
        "ADD_BILL_ITEM": "add pannu|add pannunga|kooda seru",
        "REMOVE_BILL_ITEM": "eduthu vidu|neekku",
        "UPDATE_BILL_QUANTITY": "maathu|mathu",
        "CHECK_STOCK": "evlo|evalo|evvalavu|iruku|irukku|irukka|embuttu",
        "ADD_STOCK": "stock yethu|saraku seru|sarakku vandhirukku",
        "GET_TODAY_SALES": "sales evlo|innaiku vithom|inniku vithom",
        "RECORD_EXPENSE": "selavu|current bill|கணக்குல போட்டுக்கோ",
        "RECORD_INCOME": "varavu",
    },
}

OTHER_PACKS = {
    "ml": {
        "CREATE_BILL": "ബിൽ|ബില്ല്|ബില്ലാക്കൂ", "ADD_BILL_ITEM": "ചേർക്കൂ|കൂട്ടൂ|ചേർക്കുക",
        "REMOVE_BILL_ITEM": "നീക്കൂ|ഒഴിവാക്കൂ", "UPDATE_BILL_QUANTITY": "മാറ്റൂ|അളവ് മാറ്റുക",
        "CHECK_STOCK": "എത്ര|സ്റ്റോക്ക്|ഉണ്ടോ|ബാക്കി", "ADD_STOCK": "സ്റ്റോക്ക് ചേർക്കൂ|സ്റ്റോക്ക് ചേർക്കുക|സ്റ്റോക്ക് കൂട്ടൂ|വാങ്ങി",
        "CHECK_LOW_STOCK": "സ്റ്റോക്ക് കുറവ്|കുറഞ്ഞ സ്റ്റോക്ക്", "GET_NEAR_EXPIRY": "കാലാവധി തീരുന്ന|കാലാവധി കഴിഞ്ഞ",
        "RECORD_EXPENSE": "ചെലവ്|ചെലവായി", "RECORD_INCOME": "വരുമാനം|വരവ്",
        "GET_TODAY_SALES": "വിൽപ്പന|വിറ്റു", "GET_TODAY_EXPENSES": "ഇന്നത്തെ ചെലവ്|മൊത്തം ചെലവ്",
        "GET_MONEY_SUMMARY": "പണത്തിന്റെ ചുരുക്കം|പണച്ചുരുക്കം", "GET_TRANSACTION_HISTORY": "ഇടപാടുകൾ|ഇടപാട് ചരിത്രം",
        "HELP": "സഹായം", "LIST_ALIASES": "വിളിപ്പേരുകൾ",
    },
    "te": {
        "CREATE_BILL": "బిల్లు|బిల్|రసీదు", "ADD_BILL_ITEM": "చేర్చు|కలుపు|జోడించు",
        "REMOVE_BILL_ITEM": "తీసేయి|తొలగించు", "UPDATE_BILL_QUANTITY": "మార్చు|పరిమాణం మార్చు",
        "CHECK_STOCK": "ఎంత|ఎన్ని|నిల్వ|ఉందా|మిగిలింది|స్టాక్", "ADD_STOCK": "నిల్వ చేర్చు|స్టాక్ చేర్చు|నిల్వ జోడించు|కొన్నాను",
        "CHECK_LOW_STOCK": "తక్కువ నిల్వ|తక్కువ స్టాక్", "GET_NEAR_EXPIRY": "గడువు ముగిసే|గడువు దగ్గర",
        "RECORD_EXPENSE": "ఖర్చు|చెల్లించాను", "RECORD_INCOME": "ఆదాయం|రాబడి",
        "GET_TODAY_SALES": "అమ్మకాలు|అమ్మాము", "GET_TODAY_EXPENSES": "నేటి ఖర్చు|మొత్తం ఖర్చు",
        "GET_MONEY_SUMMARY": "డబ్బు సారాంశం|వరవు ఖర్చు", "GET_TRANSACTION_HISTORY": "లావాదేవీలు|లావాదేవీ చరిత్ర",
        "HELP": "సహాయం", "LIST_ALIASES": "మారుపేర్లు",
    },
    "kn": {
        "CREATE_BILL": "ಬಿಲ್|ಬಿಲ್ಲು|ರಸೀದಿ", "ADD_BILL_ITEM": "ಸೇರಿಸಿ|ಸೇರಿಸು|ಕೂಡಿಸಿ",
        "REMOVE_BILL_ITEM": "ತೆಗೆದುಹಾಕಿ|ತೆಗೆದುಹಾಕು", "UPDATE_BILL_QUANTITY": "ಬದಲಿಸಿ|ಬದಲಾಯಿಸಿ",
        "CHECK_STOCK": "ಎಷ್ಟು|ದಾಸ್ತಾನು|ಇದೆಯಾ|ಉಳಿದಿದೆ|ಸ್ಟಾಕ್", "ADD_STOCK": "ದಾಸ್ತಾನು ಸೇರಿಸಿ|ಸ್ಟಾಕ್ ಸೇರಿಸಿ|ಖರೀದಿಸಿದೆ",
        "CHECK_LOW_STOCK": "ಕಡಿಮೆ ದಾಸ್ತಾನು|ಕಡಿಮೆ ಸ್ಟಾಕ್", "GET_NEAR_EXPIRY": "ಅವಧಿ ಮುಗಿಯುವ",
        "RECORD_EXPENSE": "ಖರ್ಚು|ವೆಚ್ಚ", "RECORD_INCOME": "ಆದಾಯ|ವರಮಾನ",
        "GET_TODAY_SALES": "ಮಾರಾಟ|ಮಾರಿದೆವು", "GET_TODAY_EXPENSES": "ಇಂದಿನ ಖರ್ಚು|ಒಟ್ಟು ವೆಚ್ಚ",
        "GET_MONEY_SUMMARY": "ಹಣದ ಸಾರಾಂಶ|ವರಮಾನ ಖರ್ಚು", "GET_TRANSACTION_HISTORY": "ವಹಿವಾಟುಗಳು|ವಹಿವಾಟಿನ ಇತಿಹಾಸ",
        "HELP": "ಸಹಾಯ", "LIST_ALIASES": "ಅಡ್ಡಹೆಸರುಗಳು",
    },
    "hi": {
        "CREATE_BILL": "बिल|रसीद", "ADD_BILL_ITEM": "जोड़ो|जोड़ें|और डालो",
        "REMOVE_BILL_ITEM": "हटाओ|निकालो|हटा दो", "UPDATE_BILL_QUANTITY": "बदलो|कर दो|मात्रा बदलो",
        "CHECK_STOCK": "कितना|कितने|स्टॉक|बचा|बचे|उपलब्ध", "ADD_STOCK": "स्टॉक जोड़ो|स्टॉक जोड़ें|माल जोड़ो|माल आया",
        "CHECK_LOW_STOCK": "कम स्टॉक|स्टॉक कम", "GET_NEAR_EXPIRY": "एक्सपायर होने वाला|समाप्ति नज़दीक",
        "RECORD_EXPENSE": "खर्च|ख़र्च|खर्च हुआ", "RECORD_INCOME": "आमदनी|आय|कमाई",
        "GET_TODAY_SALES": "बिक्री|बेचा", "GET_TODAY_EXPENSES": "आज का खर्च|कुल खर्च|खर्च कितना",
        "GET_MONEY_SUMMARY": "पैसे का सारांश|हिसाब दिखाओ", "GET_TRANSACTION_HISTORY": "लेनदेन|लेनदेन का इतिहास",
        "HELP": "मदद|सहायता", "LIST_ALIASES": "उपनाम",
    },
}

CONFIRM = (
    "yes|confirm|confirm sale|confirm bill|confirm and save|save it|yes save it|okay|ok|"
    "சரி|சரிங்க|ஆமா|ஆமாம்|ஆமாங்க|ஓகே|உறுதி செய்|சரி பில் போடு|ஆமா பில் போடு|"
    "seri|sari|aama|seri bill podu|sari bill podu|"
    "അതെ|ശരി|ഉറപ്പാക്കൂ|ഉറപ്പിക്കുക|అవును|సరే|నిర్ధారించు|"
    "ಹೌದು|ಸರಿ|ದೃಢಪಡಿಸಿ|हाँ|हां|ठीक है|पुष्टि करो|पुष्टि करें"
)
CANCEL = (
    "no|not|don't|dont|never|stop|cancel|cancel everything|"
    "வேண்டாம்|வேணாம்|இல்ல|இல்லை|நிறுத்து|கேன்சல்|vendam|venam|illa|illai|"
    "വേണ്ട|ഇല്ല|റദ്ദാക്കൂ|వద్దు|లేదు|రద్దు|ಬೇಡ|ಇಲ್ಲ|ರದ್ದು|नहीं|नही|मत|रद्द"
)

PAYMENTS = {
    "cash": "cash|காசு|ரொக்கம்|பணம்|பணமா|பணமாக|panam|ക്യാഷ്|പണം|നഗദ്|నగదు|క్యాష్|ನಗದು|ಕ್ಯಾಶ್|नकद|कैश",
    "upi": "upi|u p i|யுபிஐ|യുപിഐ|యూపీఐ|ಯುಪಿಐ|यूपीआई|gpay|google pay|phonepe",
    "credit": "credit|கடன்|கடனில்|kadan|കടം|అరువు|క్రెడిట్|బాకీ|ಸಾಲ|उधार",
}

UNITS = {
    "pack": "pack|packs|packet|packets|பாக்கெட்|பாக்கெட்டுகள்|பாக்கெட்டு|பாக்கெட்டுக்கு|பாக்கெட்ஸ்|pocket|pakkettu|பேக்கெட்|പാക്കറ്റ്|പാക്കറ്റിന്|പാക്കറ്റുകൾ|പാക്കറ്റിന്റെ|ప్యాకెట్|ప్యాకెట్లు|ప్యాకెట్లకు|ప్యాకెట్ల|ಪ್ಯಾಕೆಟ್|ಪ್ಯಾಕೆಟ್‌ಗೆ|ಪ್ಯಾಕೆಟ್ ಗೆ|ಪ್ಯಾಕೆಟ್ಟು|ಪ್ಯಾಕೆಟ್‌ಗಳು|पैकेट|पैक",
    "pcs": "pcs|pc|piece|pieces|பீஸ்|பீசு|துண்டு|പീസ്|കഷണം|ముక్క|పీస్|ಪೀಸ್|ತುಂಡು|पीस|टुकड़ा",
    "kg": "kg|kgs|kilo|kilos|kilogram|kilograms|கிலோ|கிலோகிராம்|കിലോ|കിലോഗ്രാം|కిలో|కిలోలు|కిలోగ్రాము|ಕಿಲೋ|ಕೆಜಿ|ಕಿಲೋಗ್ರಾಂ|किलो|किलोग्राम|केजी",
    "g": "g|gram|grams|கிராம்|ഗ്രാം|గ్రాము|గ్రాములు|ಗ್ರಾಂ|ग्राम",
    "l": "l|litre|liter|litres|liters|லிட்டர்|லிட்ரு|ലിറ്റർ|ലിറ്റർക്ക്|లీటరు|లీటర్లు|ಲೀಟರ್|लीटर",
    "ml": "ml|millilitres|milliliters|millilitre|milliliter|மில்லி|மில்லிலிட்டர்|മില്ലി|മില്ലിലിറ്റർ|మిల్లీ|మిల్లీలీటర్లు|ಮಿಲಿ|ಮಿಲಿಲೀಟರ್|मिलीलीटर|मिली",
    "box": "box|boxes|பெட்டி|பெட்டிகள்|പെട്ടി|പెట్టె|ಪೆಟ್ಟಿಗೆ|डिब्बा|डिब्बे",
}

CATEGORIES = {
    "electricity": "electricity|current|power|கரண்ட்|கரண்டுக்கு|மின்சாரம்|வைദ്യുതി|വൈദ്യുതി|కరెంట్|విద్యుత్|ವಿದ್ಯುತ್|बिजली",
    "rent": "rent|வாடகை|വാടക|అద్దె|ಬಾಡಿಗೆ|किराया",
    "transport": "transport|delivery|போக்குவரத்து|ഗതാഗതം|రవాణా|ಸಾರಿಗೆ|ढुलाई",
    "wholesale": "wholesale|கொள்முதல்|മൊത്തവാങ്ങൽ|టోకు|ಸಗಟು|थोक",
    "wages": "wages|salary|சம்பளம்|വേതനം|జీతం|ವೇತನ|मज़दूरी|वेतन",
    "packaging": "packaging|பொதி|പാക്കിങ്|ప్యాకింగ్|ಪ್ಯಾಕಿಂಗ್|पैकिंग",
    "maintenance": "maintenance|repair|பராமரிப்பு|അറ്റകുറ്റപ്പണി|మరమ్మత్తు|ದುರಸ್ತಿ|रखरखाव",
    "other": "other|மற்றவை|മറ്റുള്ളവ|ఇతర|ಇತರೆ|अन्य",
}

# Packs supplement existing SQLite aliases. They apply to the original catalogue names only.
PRODUCT_VARIANTS = {
    "Milk": "paal|pal|doodh|duudh|பாலு|പാലിന്റെ|പാലിന്|పాల|పాలకు|ಹಾಲಿನ|ಹಾಲು|दुध",
    "Rice": "arisi|chawal|chaaval|அரிசிக்கு|അരിക്ക്|బియ్యానికి|ಅಕ್ಕಿಗೆ|चावल",
    "Sugar": "seeni|chakkarai|sakkarai|சீனி|சக்கரை|പഞ്ചസാര|పంచదార|ಸಕ್ಕರೆ|चीनी",
    "Cooking oil": "oil|ennai|ennay|எண்ணை|எண்ணெய்|എണ്ണ|നല്ലെണ്ണ|నూనె|ಎಣ್ಣೆ|तेल|tel",
    "Bread": "breads|பிரெட்|ப்ரெட்|breadu|ബ്രെഡ്|బ్రెడ్|ಬ್ರೆಡ್",
    "Eggs": "egg|muttai|முட்டைகள்|മുട്ടകൾ|గుడ్లు|ಮೊಟ್ಟೆಗಳು|अंडा|anda|ande",
    "Biscuits": "biscuit|பிஸ்கட்|பிஸ்கெட்|ബിസ്കറ്റ്|బిస్కట్|ಬಿಸ್ಕತ್|बिस्कुट",
    "Salt": "uppu|namak|உப்பு|ఉప్పు|ಉಪ್ಪಿಗೆ|नमक",
    "Onion": "onions|vengayam|pyaz|pyaaz|വെങ്ങായം|ఉల్లిపాయలు|ಈರುಳ್ಳಿಗೆ|प्याज",
    "Potato": "potatoes|aloo|aaloo|ஆலு|ഉരുളക്കിഴങ്ങ്|బంగాళాదుంప|ಆಲೂಗಡ್ಡೆ|आलू",
    "Tomato": "tomatoes|thakkali|tamatar|തക്കാളിക്ക്|టమాటాలు|ಟೊಮೇಟೊ|टमाटर",
    "Toor dal": "dal|thuvaram paruppu|துவரம்|துவரம் பருப்பு|துவரம் பருப்புக்கு|अरहर दाल",
    "Tea powder": "tea|tea dust|chai|டீ தூள்|चाय",
    "Wheat flour": "atta|aata|கோதுமை மாவு|आटा",
    "Soap": "soaps|soapu|sabun|சோப்பு|സോപ്പ്|సబ్బు|ಸಾಬೂನು|साबुन",
}

CURRENCY = "rupee|rupees|rs|inr|ரூபாய்|ரூபா|ரூவை|രൂപ|രൂപയ്ക്ക്|రూపాయి|రూపాయలు|ರೂಪಾಯಿ|ರೂಪಾಯಿಗಳು|रुपया|रुपये|रुपए"
TODAY = "today|இன்று|இன்னைக்கு|இன்னிக்கி|innaiku|inniku|ഇന്ന്|ഇന്നത്തെ|ఈ రోజు|నేడు|ಇಂದು|ಇವತ್ತು|आज"
NEW_BILL = "new bill|start a new bill|புதிய பில்|புது பில்|puthu bill|പുതിയ ബിൽ|కొత్త బిల్లు|ಹೊಸ ಬಿಲ್|नया बिल"
MORE = "more|extra|another|கூட|kooda|kuda|കൂടി|ఇంకా|ಇನ್ನೊಂದು|और"
