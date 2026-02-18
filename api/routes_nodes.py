from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import text
from db.session import get_db
from datetime import datetime, timedelta

router = APIRouter(prefix="/api/nodes", tags=["Nodes"])


# ===============================
# STATUS HELPER
# ===============================
def calc_status(r):
    if r["baseline"] is None:
        return "WARMING_UP"
    if r["pressure"] is None:
        return "SENSOR_FAULT"
    if r["loss"] is None:
        return "UNKNOWN"
    if r["loss"] > 10:
        return "CRITICAL"
    if r["loss"] > 5:
        return "WARNING"
    return "NORMAL"


# ===============================
# NODE STATE (DASHBOARD)
# ===============================
@router.get("")
def list_nodes(db: Session = Depends(get_db)):
    query = text("""
        SELECT DISTINCT ON (device_id)
            device_id,
            pressure,
            baseline,
            loss,
            state,
            last_seen,
            ST_Y(snapped_location::geometry) AS lat,
            ST_X(snapped_location::geometry) AS lon
        FROM nodes
        ORDER BY device_id, last_seen DESC
    """)

    rows = db.execute(query).mappings().all()

    return [
        {
            "device_id": r["device_id"],
            "pressure": r["pressure"],
            "baseline": r["baseline"],
            "loss": r["loss"],
            "state": r["state"],
            "status": calc_status(r),
            "last_seen": r["last_seen"].isoformat() if r["last_seen"] else None,
            "lat": r["lat"],
            "lon": r["lon"],
        }
        for r in rows
    ]


# ===============================
# PRESSURE HISTORY (REALTIME GRAPH)
# ===============================
@router.get("/{device_id}/history")
def node_pressure_history(
    device_id: str,
    hours: int = 24,
    db: Session = Depends(get_db)
):
    since = datetime.utcnow() - timedelta(hours=hours)

    rows = db.execute(
        text("""
            SELECT
                pressure_history.created_at,
                pressure_history.pressure
            FROM pressure_history
            JOIN nodes ON nodes.id = pressure_history.node_id
            WHERE nodes.device_id = :device_id
              AND pressure_history.created_at >= :since
            ORDER BY pressure_history.created_at ASC
        """),
        {
            "device_id": device_id,
            "since": since
        }
    ).mappings().all()

    return [
        {
            "ts": r["created_at"].isoformat(),
            "pressure": r["pressure"]
        }
        for r in rows
    ]
