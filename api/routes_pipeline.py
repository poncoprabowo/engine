from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import text
from db.session import get_db

router = APIRouter(prefix="/pipeline", tags=["Pipeline"])

PIPELINE_LENGTH_KM = 92.0

@router.get("")
def get_pipeline(db: Session = Depends(get_db)):
    row = db.execute(text("""
        SELECT ST_AsGeoJSON(geom)::json
        FROM pipelines
        LIMIT 1
    """)).scalar()

    return {
        "type": "FeatureCollection",
        "features": [{
            "type": "Feature",
            "properties": {"name": "Pipeline JENE"},
            "geometry": row
        }]
    }
# ===============================
# UI COMPAT ENDPOINT (MINOR ADD)
# ===============================

@router.get("/ui")
def get_pipeline_ui(db: Session = Depends(get_db)):
    """
    Endpoint tambahan khusus UI frontend
    Tidak mengganggu endpoint lama
    """
    row = db.execute(text("""
        SELECT ST_AsGeoJSON(geom)::json
        FROM pipelines
        LIMIT 1
    """)).scalar()

    if not row or "coordinates" not in row:
        return []

    coords = row.get("coordinates", [])

    return [{
        "id": 1,
        "coordinates": [[c[1], c[0]] for c in coords],  # lat, lng
        "km_start": 0,
        "km_end": PIPELINE_LENGTH_KM,
        "pressure": None
    }]

