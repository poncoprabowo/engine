from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import text
from db.session import get_db
from utils.whatsapp import send_whatsapp_alert
from analytics.compare import compare_with_history
import json

router = APIRouter(prefix="/api/incidents", tags=["Incidents"])

PIPELINE_LENGTH_KM = 92.0
PIPE_DIAMETER_INCH = 8

with open("config/system.json") as f:
    SYSTEM = json.load(f)


@router.post("/simulate")
def simulate_leak(
    lat: float,
    lon: float,
    db: Session = Depends(get_db)
):
    # 1️⃣ SNAP KE PIPA
    row = db.execute(text("""
        WITH pipe AS (
          SELECT geom FROM pipeline_geom
        ),
        leak AS (
          SELECT ST_SetSRID(ST_Point(:lon, :lat), 4326) AS geom
        ),
        snap AS (
          SELECT
            ST_ClosestPoint(pipe.geom, leak.geom) AS snapped,
            ST_LineLocatePoint(pipe.geom, leak.geom) AS ratio
          FROM pipe, leak
        )
        INSERT INTO incidents (raw_lat, raw_lon, snapped_geom, km_position)
        SELECT
          :lat,
          :lon,
          snapped,
          ROUND(ratio * :len, 3)
        FROM snap
        RETURNING
          id,
          snapped,
          ST_AsGeoJSON(snapped) AS snapped_geojson,
          ROUND(ratio * :len, 3) AS km,
          ST_Y(snapped) AS lat_snap,
          ST_X(snapped) AS lon_snap;
    """), {
        "lat": lat,
        "lon": lon,
        "len": PIPELINE_LENGTH_KM
    }).mappings().first()

    # 2️⃣ ANALYTICS / COMPARISON
    analysis = compare_with_history(
        db=db,
        km=row["km"],
        snapped_geom=row["snapped"]
    )

    db.execute(text("""
        UPDATE incidents
        SET
          incident_type = :type,
          confidence_level = :confidence,
          reference_incident = :ref,
          notes = :notes
        WHERE id = :id;
    """), {
        **analysis,
        "id": row["id"]
    })

    db.commit()

    # 3️⃣ WHATSAPP ALERT
    send_whatsapp_alert(
        api_url=SYSTEM["whatsapp_api_url"],
        group=SYSTEM["whatsapp_group"],
        km=row["km"],
        lat=row["lat_snap"],
        lon=row["lon_snap"],
        diameter_inch=PIPE_DIAMETER_INCH,
        loss_estimate=None
    )

    return {
        "incident_id": row["id"],
        "km": row["km"],
        "confidence": analysis["confidence"],
        "type": analysis["type"],
        "wa_sent": True
    }


@router.get("/history")
def incident_history(db: Session = Depends(get_db)):
    rows = db.execute(text("""
        SELECT
          id,
          detected_at,
          km_position,
          incident_type,
          confidence_level,
          notes
        FROM incidents
        ORDER BY detected_at DESC
        LIMIT 100;
    """)).mappings().all()

    return rows

# ===============================
# UI ENDPOINT (MINOR ADD)
# ===============================
@router.get("")
def get_active_incidents(db: Session = Depends(get_db)):
    """
    Endpoint khusus UI Alarm Panel
    Read-only, tidak mengubah workflow engine
    """
    rows = db.execute(text("""
        SELECT
          id,
          device_id,
          km_position,
          pressure,
          incident_type,
          confidence_level,
          detected_at AS created_at,
          COALESCE(state, 'NEW') AS status
        FROM incidents
        ORDER BY detected_at DESC
        LIMIT 50;
    """)).mappings().all()

    return rows
