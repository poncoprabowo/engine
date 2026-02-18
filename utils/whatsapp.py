import requests
from datetime import datetime

def send_whatsapp_alert(
    api_url: str,
    group: str,
    km: float,
    lat: float,
    lon: float,
    diameter_inch: int,
    loss_estimate: float = None
):
    time_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    gmaps_link = f"https://maps.google.com/?q={lat},{lon}"

    message = (
        "🚨 *PIPELINE ANOMALY DETECTED*\n\n"
        f"📍 *KM Posisi* : {km:.3f} km\n"
        f"📌 *Koordinat* : {lat:.6f}, {lon:.6f}\n"
        f"🛢️ *Diameter* : {diameter_inch}\"\n"
    )

    if loss_estimate is not None:
        message += f"📉 *Est. Loss* : {loss_estimate:.2f} bbl/hour\n"

    message += (
        f"🕒 *Waktu* : {time_str}\n\n"
        f"🗺️ *Buka Peta*:\n{gmaps_link}\n\n"
        "_FOL Jene – Enterprise_"
    )

    payload = {
        "group": group,
        "message": message
    }

    res = requests.post(api_url, json=payload, timeout=10)
    res.raise_for_status()

    return True
