from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from db.session import get_db
from core.ingest import ingest_node
from schemas.ingest import NodeIngestPayload

router = APIRouter(prefix="/api/ingest", tags=["Ingest"])


@router.post("")
def ingest_node_http(payload: NodeIngestPayload, db: Session = Depends(get_db)):
    """
    Endpoint ingest data dari node lapangan
    HANYA KIRIM PARAMETER YANG DITERIMA OLEH ingest_node!
    """
    print(f"📥 [INGEST API] Received from {payload.device_name}")
    
    # Cek fungsi ingest_node yang asli di core/ingest.py
    # Dari error, fungsi hanya terima:
    # db, device_id, lat, lon, pressure, baseline, pipeline_id
    
    node = ingest_node(
        db=db,
        device_id=payload.device_name,
        lat=payload.latitude,
        lon=payload.longitude,
        pressure=payload.pressure,
        baseline=getattr(payload, 'baseline', None),
        pipeline_id=1
        # JANGAN KIRIM: timestamp, sensor_state, node_state
        # KARENA FUNGSI TIDAK TERIMA PARAMETER ITU
    )

    return {
        "status": "ok",
        "device_id": node.device_id,
        "km": node.km_position,
        "pressure": node.pressure,
        "loss": node.loss
    }