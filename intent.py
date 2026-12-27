"""Keyword-based intent detection for customer replies (no external dependencies)."""
import re

STOP = {"stop", "unsubscribe", "stopall", "रोकें", "బంద్", "ఆపు", "நிறுத்து"}
# Checked in this order: cancel comes first so "do not deliver" is not read as a reattempt.
INTENTS = [
    ("cancel", {"cancel", "refuse", "reject"},
     ("don't want", "do not want", "don't deliver", "do not deliver", "रद्द", "रद्द करें", "రద్దు", "ரத்து")),
    ("address", {"address", "location"}, ("पता", "చిరునామా", "முகவரி")),
    ("reschedule", {"tomorrow", "reschedule", "again", "deliver", "morning"},
     ("दोबारा", "फिर", "कल", "మళ్లీ", "రేపు", "மீண்டும்", "நாளை")),
    ("prepaid", {"prepaid", "online", "payment"}, ("भुगतान", "చెల్లింపు", "கட்டணம்", "ऑनलाइन", "ఆన్‌లైన్", "ஆன்லைன்")),
]
PIN = re.compile(r"(?<!\d)[1-9]\d{5}(?!\d)")


def detect(text: str, waiting_for_address: bool = False) -> str:
    """Return the message key to reply with."""
    clean = text.strip().lower()
    if clean.strip(" .!।") in STOP:
        return "stop"
    if waiting_for_address and PIN.search(clean) and len(clean) >= 15:
        return "address_saved"
    words = set(re.split(r"[\s,.!?;:।]+", clean))
    found = next((key for key, english, phrases in INTENTS
                  if words & english or any(p in clean for p in phrases)), None)
    if waiting_for_address and found in (None, "address"):
        return "address_invalid"
    return found or "unknown"
