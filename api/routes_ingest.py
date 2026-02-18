# api/routes_ingest.py - SIMPLE
from fastapi import APIRouter, Depends, BackgroundTasks
from sqlalchemy.orm import Session
from db.session import get_db
from core.ingest import ingest_node
from schemas.ingest import NodeIngestPayload

router = APIRouter(prefix="/api/ingest", tags=["Ingest"])


@router.post("")
def ingest_node_http(
    payload: NodeIngestPayload,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """Simple ingest endpoint"""
    print(f"📥 Received: {payload.device_name}, Pressure: {payload.pressure}")
    
    node = ingest_node(
        db=db,
        device_id=payload.device_name,
        lat=payload.latitude,
        lon=payload.longitude,
        pressure=payload.pressure,
        baseline=payload.baseline,
        background_tasks=background_tasks
    )
    
    return {
        "status": "ok",
        "device_id": node.device_id,
        "pressure": node.pressure,
        "km": node.km_position,
        "state": node.state
    }