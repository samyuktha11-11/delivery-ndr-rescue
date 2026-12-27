"""Rule-based customer recovery conversations; no paid AI call is required."""
from datetime import datetime, timezone
from uuid import uuid4
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from backend.intent import detect

RESULTS = {
    "stop": ("opted_out", "opted_out"),
    "cancel": ("refusal_reported", "action_requested"),
    "address": ("address_correction_requested", "waiting_for_address"),
    "address_invalid": ("address_incomplete", "waiting_for_address"),
    "address_saved": ("address_submitted_for_review", "action_requested"),
    "reschedule": ("reattempt_requested", "action_requested"),
    "prepaid": ("prepaid_requested", "action_requested"),
    "unknown": ("needs_clarification", "waiting_for_customer"),
}

router = APIRouter(prefix="/api/chat", tags=["Customer Conversation"])
conversations: dict[str, dict] = {}

MESSAGES = {
    "English": {
        "hello": "Hello {name}! We couldn't complete delivery for shipment {shipment}. What would you like to do? Reply RESCHEDULE, ADDRESS, PREPAID, CANCEL or STOP.",
        "reschedule": "Thanks. Your request for another delivery attempt has been recorded for the operations team. No delivery date is confirmed yet.",
        "address": "Please provide the corrected delivery address and 6-digit PIN code. Do not share payment details or OTPs.",
        "prepaid": "Your request about online payment has been recorded. Please use only the official payment link supplied by the seller or courier.",
        "cancel": "Your cancellation/refusal request has been recorded for review by the operations team.",
        "stop": "You have opted out of this conversation. No further messages will be sent in this chat.",
        "unknown": "I didn't understand that. Please reply RESCHEDULE, ADDRESS, PREPAID, CANCEL or STOP.",
        "address_invalid": "Please send the full address with a 6-digit PIN code in one message.",
        "address_saved": "Thank you. Your address details have been recorded for the operations team to verify."
    },
    "Hindi": {
        "hello": "नमस्ते {name}! आपकी शिपमेंट {shipment} की डिलीवरी पूरी नहीं हो सकी। RESCHEDULE, ADDRESS, PREPAID, CANCEL या STOP लिखकर जवाब दें।",
        "reschedule": "आपकी दोबारा डिलीवरी की मांग ऑपरेशन टीम को भेज दी गई है। अभी कोई तारीख पक्की नहीं हुई है।",
        "address": "कृपया सही पता और 6 अंकों का पिन कोड भेजें। OTP या भुगतान की जानकारी साझा न करें।",
        "prepaid": "ऑनलाइन भुगतान से जुड़ी आपकी मांग दर्ज कर ली गई है। केवल आधिकारिक भुगतान लिंक का उपयोग करें।",
        "cancel": "आपकी रद्द करने की मांग ऑपरेशन टीम की समीक्षा के लिए दर्ज कर ली गई है।",
        "stop": "आपने इस बातचीत से बाहर निकलने का अनुरोध किया है।",
        "unknown": "कृपया RESCHEDULE, ADDRESS, PREPAID, CANCEL या STOP में से एक लिखें।",
        "address_invalid": "कृपया पूरा पता और 6 अंकों का पिन कोड एक ही संदेश में भेजें।",
        "address_saved": "धन्यवाद। आपका पता ऑपरेशन टीम द्वारा सत्यापन के लिए दर्ज कर लिया गया है।"
    },
    "Telugu": {
        "hello": "నమస్కారం {name}! మీ షిప్‌మెంట్ {shipment} డెలివరీ కాలేదు. RESCHEDULE, ADDRESS, PREPAID, CANCEL లేదా STOP అని పంపండి.",
        "reschedule": "మళ్లీ డెలివరీ చేయాలనే మీ అభ్యర్థన ఆపరేషన్స్ బృందానికి నమోదు చేశాము. తేదీ ఇంకా నిర్ధారించలేదు.",
        "address": "దయచేసి సరైన చిరునామా మరియు 6 అంకెల PIN కోడ్ పంపండి. OTP లేదా చెల్లింపు వివరాలు పంపవద్దు.",
        "prepaid": "ఆన్‌లైన్ చెల్లింపుపై మీ అభ్యర్థన నమోదు చేశాము. అధికారిక చెల్లింపు లింక్ మాత్రమే ఉపయోగించండి.",
        "cancel": "రద్దు అభ్యర్థనను ఆపరేషన్స్ బృందం పరిశీలనకు నమోదు చేశాము.",
        "stop": "ఈ సంభాషణ నుంచి తప్పుకోవాలనే మీ అభ్యర్థన నమోదు చేశాము.",
        "unknown": "RESCHEDULE, ADDRESS, PREPAID, CANCEL లేదా STOP అని పంపండి.",
        "address_invalid": "దయచేసి పూర్తి చిరునామా మరియు 6 అంకెల PIN కోడ్ ఒకే సందేశంలో పంపండి.",
        "address_saved": "ధన్యవాదాలు. మీ చిరునామా వివరాలను పరిశీలన కోసం నమోదు చేశాము."
    },
    "Tamil": {
        "hello": "வணக்கம் {name}! உங்கள் சரக்கு {shipment} விநியோகிக்கப்படவில்லை. RESCHEDULE, ADDRESS, PREPAID, CANCEL அல்லது STOP என பதிலளிக்கவும்.",
        "reschedule": "மீண்டும் விநியோகிக்க வேண்டும் என்ற உங்கள் கோரிக்கை செயல்பாட்டுக் குழுவிடம் பதிவு செய்யப்பட்டது. தேதி இன்னும் உறுதி செய்யப்படவில்லை.",
        "address": "சரியான முகவரி மற்றும் 6 இலக்க PIN குறியீட்டை அனுப்பவும். OTP அல்லது கட்டண விவரங்களைப் பகிர வேண்டாம்.",
        "prepaid": "ஆன்லைன் கட்டணம் குறித்த உங்கள் கோரிக்கை பதிவு செய்யப்பட்டது. அதிகாரப்பூர்வ கட்டண இணைப்பை மட்டும் பயன்படுத்தவும்.",
        "cancel": "ரத்து கோரிக்கை செயல்பாட்டுக் குழுவின் பரிசீலனைக்காக பதிவு செய்யப்பட்டது.",
        "stop": "இந்த உரையாடலிலிருந்து விலகும் உங்கள் கோரிக்கை பதிவு செய்யப்பட்டது.",
        "unknown": "RESCHEDULE, ADDRESS, PREPAID, CANCEL அல்லது STOP என பதிலளிக்கவும்.",
        "address_invalid": "முழு முகவரி மற்றும் 6 இலக்க PIN குறியீட்டை ஒரே செய்தியில் அனுப்பவும்.",
        "address_saved": "நன்றி. உங்கள் முகவரி விவரங்கள் சரிபார்ப்புக்காக பதிவு செய்யப்பட்டன."
    }
}

class StartChatRequest(BaseModel):
    shipment_id: str = Field(min_length=1, max_length=80)
    customer_name: str = Field(min_length=1, max_length=100)
    reason_code: str = Field(default="CUSTOMER_NOT_REACHABLE", max_length=80)
    language: str = "English"

class MessageRequest(BaseModel):
    text: str = Field(min_length=1, max_length=1000)

@router.post("/start")
def start_chat(request: StartChatRequest):
    language = request.language if request.language in MESSAGES else "English"
    cid = str(uuid4())
    first = MESSAGES[language]["hello"].format(
        name=request.customer_name.strip(), shipment=request.shipment_id.strip()
    )
    conversations[cid] = {
        "conversation_id": cid,
        "shipment_id": request.shipment_id.strip(),
        "customer_name": request.customer_name.strip(),
        "reason_code": request.reason_code,
        "language": language,
        "status": "waiting_for_customer",
        "outcome": None,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "messages": [{"sender": "agent", "text": first}],
    }
    return {"success": True, "conversation_id": cid, "message": first, "status": "waiting_for_customer"}

@router.post("/{conversation_id}/message")
def receive_message(conversation_id: str, request: MessageRequest):
    chat = conversations.get(conversation_id)
    if not chat:
        raise HTTPException(status_code=404, detail="Conversation not found")
    if chat["status"] == "opted_out":
        raise HTTPException(status_code=409, detail="This conversation has been opted out")

    user_text = request.text.strip()
    if not user_text:
        raise HTTPException(status_code=400, detail="Message cannot be empty")

    now = datetime.now(timezone.utc).isoformat()
    chat["messages"].append({"sender": "customer", "text": user_text, "timestamp": now})
    waiting = chat["status"] == "waiting_for_address"
    lang = MESSAGES[chat["language"]]
    key = detect(user_text, waiting)
    outcome, status = RESULTS[key]
    if key == "unknown" and waiting:
        status = "waiting_for_address"
    if key == "address_saved":
        chat["address_submitted"] = True

    reply = lang[key]
    chat["outcome"] = outcome
    chat["status"] = status
    chat["updated_at"] = datetime.now(timezone.utc).isoformat()
    chat["messages"].append({"sender": "agent", "text": reply, "timestamp": datetime.now(timezone.utc).isoformat()})
    return {"success": True, "conversation_id": conversation_id, "agent_reply": reply, "outcome": outcome, "status": status}

@router.get("")
def list_conversations():
    return {"items": list(conversations.values()), "total": len(conversations)}

@router.get("/{conversation_id}")
def get_conversation(conversation_id: str):
    if conversation_id not in conversations:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return conversations[conversation_id]
