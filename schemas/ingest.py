# schemas/ingest.py
from pydantic import BaseModel, Field
from typing import Optional

class NodeIngestPayload(BaseModel):
    device_name: str
    latitude: float
    longitude: float
    pressure: Optional[float] = None
    baseline: Optional[float] = None
    sensor_state: Optional[str] = None
    node_state: Optional[str] = None
    uptime: Optional[int] = None
    timestamp: Optional[str] = None

    class Config:
        extra = "ignore"  # ⬅️ PENTING: ignore extra fields
        
        schema_extra = {
            "example": {
                "device_name": "KM-00",
                "latitude": -3.262691,
                "longitude": 103.373469,
                "pressure": 25.5,
                "sensor_state": "OK"
            }
        }