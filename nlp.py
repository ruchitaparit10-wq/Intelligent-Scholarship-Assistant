
import re


def detect_language(question):
    text = question.strip().lower()

    # Marathi and Hindi written in Devanagari
    marathi_words = [
        "मला", "शिष्यवृत्ती", "कागदपत्रे", "कागदपत्र",
        "उत्पन्न", "रक्कम", "गुण", "मिळेल", "पात्रता",
        "अर्ज", "शेवटची", "तारीख", "माझे", "कसे",
        "कोणती", "सांगा", "आहे", "मिळते"
    ]

    hindi_words = [
        "मुझे", "छात्रवृत्ति", "दस्तावेज", "आय",
        "राशि", "अंक", "मिलेगी", "पात्रता", "आवेदन",
        "अंतिम", "तारीख", "कैसे", "क्या", "कौन",
        "है", "बताइए", "चाहिए"
    ]

    if re.search(r"[\u0900-\u097F]", text):
        marathi_count = sum(word in text for word in marathi_words)
        hindi_count = sum(word in text for word in hindi_words)

        if marathi_count > hindi_count:
            return "mr"

        if hindi_count > marathi_count:
            return "hi"

        # If Devanagari is ambiguous, use Marathi as default.
        return "mr"

    # Roman Marathi / Hindi phrases
    marathi_roman = [
        "mala", "milel ka", "kagadpatra", "kagadpatre",
        "kiti", "paise", "utpanna", "arj kasa",
        "karaycha", "shevatchi tarikh", "gun pahijet",
        "majhe", "mazi", "aahe ka", "sanga",
        "konti", "shishyavrutti"
    ]

    hindi_roman = [
        "mujhe", "chahiye", "kaise kare",
        "kitne paise", "aakhiri tarikh",
        "kya mujhe", "meri scholarship",
        "patrata", "dastavez", "kitni rashi"
    ]

    marathi_count = sum(word in text for word in marathi_roman)
    hindi_count = sum(word in text for word in hindi_roman)

    if marathi_count > 0 and marathi_count >= hindi_count:
        return "mr"

    if hindi_count > 0:
        return "hi"

    return "en"


def understand_question(question):
    text = question.lower().strip()
    text = re.sub(r"[^\w\s]", " ", text)
    text = re.sub(r"\s+", " ", text)

    intents = {
        "eligibility": [
            "eligible", "eligibility", "qualify",
            "पात्र", "पात्रता", "मला शिष्यवृत्ती मिळेल",
            "पात्र आहे का", "कौन पात्र",
            "scholarship milel ka", "mala scholarship milel",
            "will i get a scholarship", "am i eligible",
            "mujhe scholarship milegi"
        ],

        "documents": [
            "document", "documents", "certificate",
            "कागदपत्र", "कागदपत्रे", "दस्तावेज",
            "konti kagadpatre", "konse documents",
            "which documents", "required documents",
            "कौन से दस्तावेज", "कौनसे दस्तावेज",
            "कौन से कागज"
        ],

        "amount": [
            "amount", "money", "scholarship amount",
            "रक्कम", "किती पैसे", "किती रक्कम",
            "किती मिळतात", "कितना पैसा", "कितनी राशि",
            "kitne paise", "kiti paise",
            "how much money", "how much scholarship"
        ],

        "deadline": [
            "deadline", "last date", "due date",
            "शेवटची तारीख", "अंतिम तारीख", "आखिरी तारीख",
            "last date kay", "shevatchi tarikh",
            "when is the deadline", "application deadline"
        ],

        "application": [
            "apply", "application", "how to apply",
            "अर्ज", "अर्ज कसा", "अर्ज कसा करायचा",
            "आवेदन", "आवेदन कैसे करें", "फॉर्म कैसे भरें",
            "arj kasa", "apply kasa karaycha"
        ],

        "income": [
            "income", "family income", "annual income",
            "उत्पन्न", "कौटुंबिक उत्पन्न", "उत्पन्न मर्यादा",
            "आय कितनी", "परिवार की आय", "वार्षिक आय",
            "utpanna", "income limit",
            "family income limit"
        ]
    }

    for intent, keywords in intents.items():
        for keyword in keywords:
            if keyword in text:
                return intent

    return "unknown"


def get_bot_response(question):
    language = detect_language(question)
    intent = understand_question(question)

    responses = {
        "eligibility": {
            "en": "Scholarship eligibility depends on your marks, family income, category and the scheme rules.",
            "mr": "शिष्यवृत्तीची पात्रता तुमचे गुण, कौटुंबिक उत्पन्न, प्रवर्ग आणि योजनेच्या नियमांवर अवलंबून असते.",
            "hi": "छात्रवृत्ति की पात्रता आपके अंक, परिवार की आय, श्रेणी और योजना के नियमों पर निर्भर करती है."
        },

        "documents": {
            "en": "Common documents include a marksheet and income certificate. Other documents depend on the scheme.",
            "mr": "सामान्यतः गुणपत्रिका आणि उत्पन्नाचा दाखला लागू शकतो. इतर कागदपत्रे योजनेनुसार बदलतात.",
            "hi": "आमतौर पर अंकपत्र और आय प्रमाणपत्र की आवश्यकता हो सकती है. अन्य दस्तावेज योजना पर निर्भर करते हैं."
        },

        "amount": {
            "en": "The scholarship amount depends on the scheme. Check the official scheme details for the exact amount.",
            "mr": "शिष्यवृत्तीची रक्कम योजनेनुसार वेगवेगळी असते. अचूक रक्कम अधिकृत योजनेच्या माहितीत तपासा.",
            "hi": "छात्रवृत्ति की राशि योजना के अनुसार अलग-अलग होती है. सही राशि के लिए आधिकारिक जानकारी देखें."
        },

        "deadline": {
            "en": "Please check the official scholarship portal for the latest application deadline.",
            "mr": "शिष्यवृत्ती अर्जाची नवीनतम शेवटची तारीख अधिकृत पोर्टलवर तपासा.",
            "hi": "छात्रवृत्ति आवेदन की नवीनतम अंतिम तारीख आधिकारिक पोर्टल पर देखें."
        },

        "application": {
            "en": "Open your scholarship dashboard, check your eligibility and select Apply for the scholarship.",
            "mr": "तुमचे शिष्यवृत्ती डॅशबोर्ड उघडा, पात्रता तपासा आणि Apply हा पर्याय निवडा.",
            "hi": "अपना छात्रवृत्ति डैशबोर्ड खोलें, पात्रता जाँचें और Apply विकल्प चुनें."
        },

        "income": {
            "en": "The family income limit depends on the scholarship scheme. Check the official eligibility rules.",
            "mr": "कौटुंबिक उत्पन्नाची मर्यादा शिष्यवृत्तीच्या योजनेनुसार ठरते. अधिकृत पात्रता नियम तपासा.",
            "hi": "परिवार की आय सीमा छात्रवृत्ति योजना पर निर्भर करती है. आधिकारिक पात्रता नियम देखें."
        },

        "unknown": {
            "en": "Please ask about scholarship eligibility, documents, amount, deadline, application or family income.",
            "mr": "शिष्यवृत्तीची पात्रता, कागदपत्रे, रक्कम, शेवटची तारीख, अर्ज किंवा कौटुंबिक उत्पन्नाबद्दल विचारा.",
            "hi": "छात्रवृत्ति की पात्रता, दस्तावेज, राशि, अंतिम तारीख, आवेदन या परिवार की आय के बारे में पूछें."
        }
    }

    return responses[intent][language]