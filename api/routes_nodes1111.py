from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import text
from datetime import datetime, timedelta

from db.session import get_db

router = APIRouter(prefix="/api/nodes", tags=["Nodes"])


# ===============================
# API ENDPOINT - FIXED (pakai state dari database)
# ===============================
@router.get("")
def list_nodes(db: Session = Depends(get_db)):
    """
    Get all nodes for dashboard
    KOLOM state SUDAH ADA DI DATABASE!
    """
    # QUERY YANG BENAR - pakai kolom yang ada
    query = text("""
        SELECT DISTINCT ON (device_id)
            device_id,
            pressure,
            baseline,
            loss,
            state,  -- ⬅️ KOLOM INI SUDAH ADA!
            sensor_state,
            node_state,
            last_seen,
            ST_Y(snapped_location::geometry) AS lat,
            ST_X(snapped_location::geometry) AS lon,
            created_at
        FROM nodes
        ORDER BY device_id, created_at DESC
    """)

    try:
        rows = db.execute(query).mappings().all()
        
        print(f"📊 [NODES API] Found {len(rows)} nodes")
        
        result = []
        for r in rows:
            node_data = {
                "device_id": r["device_id"],
                "pressure": r["pressure"],
                "baseline": r["baseline"],
                "loss": r["loss"],
                "state": r["state"],  # ⬅️ LANGSUNG AMBIL DARI DB
                "sensor_state": r["sensor_state"],
                "node_state": r["node_state"],
                "lat": r["lat"],
                "lon": r["lon"],
                "last_seen": r["last_seen"].isoformat() if r["last_seen"] else None,
                "created_at": r["created_at"].isoformat() if r["created_at"] else None
            }
            result.append(node_data)
            
            # Debug log
            print(f"   Node: {r['device_id']}, "
                  f"Pressure: {r['pressure']}, "
                  f"State: {r['state']}, "
                  f"Loss: {r['loss']}")
        
        return result
        
    except Exception as e:
        print(f"❌ [NODES API ERROR]: {e}")
        # Fallback query jika masih error
        fallback_query = text("""
            SELECT DISTINCT ON (device_id)
                device_id,
                pressure,
                baseline,
                loss,
                created_at
            FROM nodes
            ORDER BY device_id, created_at DESC
        """)
        
        rows = db.execute(fallback_query).mappings().all()
        return [dict(r) for r in rows]


# ===============================
# NODE PRESSURE HISTORY - FIXED
# ===============================
@router.get("/{device_id}/history")
def node_pressure_history(
    device_id: str,
    hours: int = 24,
    db: Session = Depends(get_db)
):
    """
    Get pressure history from pressure_history table
    """
    print(f"📅 [HISTORY] Request for {device_id}, last {hours} hours")
    
    since = datetime.utcnow() - timedelta(hours=hours)

    rows = db.execute(
        text("""
            SELECT
                ph.created_at as ts,
                ph.pressure
            FROM pressure_history ph
            JOIN nodes n ON ph.node_id = n.id
            WHERE n.device_id = :device_id
              AND ph.created_at >= :since
            ORDER BY ph.created_at ASC
        """),
        {
            "device_id": device_id,
            "since": since
        }
    ).mappings().all()

    print(f"   Found {len(rows)} history records")
    
    return [
        {
            "ts": r["ts"].isoformat() if r["ts"] else None,
            "pressure": r["pressure"]
        }
        for r in rows
    ]


# ===============================
# SIMPLE DEBUG ENDPOINT
# ===============================
@router.get("/debug/simple/{device_id}")
def debug_simple(device_id: str, db: Session = Depends(get_db)):
    """
    Simple debug endpoint
    """
    print(f"🔍 [DEBUG SIMPLE] {device_id}")
    
    # Cek node
    node = db.execute(
        text("SELECT * FROM nodes WHERE device_id = :device_id ORDER BY created_at DESC LIMIT 1"),
        {"device_id": device_id}
    ).mappings().first()
    
    if not node:
        return {"error": "Node not found"}
    
    # Cek history count
    history_count = db.execute(
        text("SELECT COUNT(*) as count FROM pressure_history WHERE node_id = :node_id"),
        {"node_id": node["id"]}
    ).scalar()
    
    return {
        "device_id": device_id,
        "exists": True,
        "node_data": {
            "pressure": node["pressure"],
            "baseline": node["baseline"],
            "loss": node["loss"],
            "state": node["state"],
            "created_at": node["created_at"].isoformat() if node["created_at"] else None
        },
        "history_count": history_count
    }