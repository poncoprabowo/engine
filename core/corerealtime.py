# core/realtime.py
# SAFE BROADCAST HOOK (NO ENGINE LOGIC)

from api.ws_pressure import manager
import asyncio

def publish_pressure(device_id: str, pressure: float, ts: str):
    payload = {
        "device_id": device_id,
        "pressure": pressure,
        "ts": ts
    }
    try:
        asyncio.create_task(manager.broadcast(payload))
    except RuntimeError:
        pass
