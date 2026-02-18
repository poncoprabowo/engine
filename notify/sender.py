import requests
from config import WHATSAPP_API_URL, WHATSAPP_GROUP

def send_whatsapp(message):
    payload = {
        "group": WHATSAPP_GROUP,
        "message": message
    }

    try:
        response = requests.post(
            WHATSAPP_API_URL,
            json=payload,
            timeout=10
        )

        if response.status_code == 200:
            return True

        print("[WA ERROR]", response.status_code, response.text)
        return False

    except Exception as e:
        print("[WA EXCEPTION]", str(e))
        return False
