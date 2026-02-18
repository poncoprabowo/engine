from datetime import datetime
from sqlalchemy import text
from db.models import Node
from core.spatial import snap_and_validate
from core.loss import calculate_loss
from shapely.geometry import Point
import traceback
from api.routes_ws import manager



def ingest_node(
    db,
    device_id: str,
    lat: float,
    lon: float,
    pressure: float | None,
    baseline: float | None,
    pipeline_id: int = 1
):
    try:
        raw_point = Point(lon, lat)
        raw_wkt = raw_point.wkt

        snapped_geom, km = snap_and_validate(
            db, pipeline_id, raw_wkt
        )

        node = db.query(Node).filter(
            Node.device_id == device_id
        ).first()

        loss = None
        if pressure is not None and baseline is not None:
            loss = calculate_loss(pressure, baseline)

        now = datetime.utcnow()

        if node:
            node.raw_location = f"SRID=4326;{raw_wkt}"
            node.snapped_location = snapped_geom
            node.km_position = km
            node.pressure = pressure
            node.baseline = baseline
            node.loss = loss
            node.state = "ONLINE"
            node.last_seen = now
        else:
            node = Node(
                device_id=device_id,
                raw_location=f"SRID=4326;{raw_wkt}",
                snapped_location=snapped_geom,
                km_position=km,
                pressure=pressure,
                baseline=baseline,
                loss=loss,
                state="ONLINE",
                last_seen=now
            )
            db.add(node)
            db.flush()

        # history tetap
        if pressure is not None:
            db.execute(
                text("""
                    INSERT INTO pressure_history (node_id, pressure)
                    VALUES (:node_id, :pressure)
                """),
                {
                    "node_id": node.id,
                    "pressure": pressure
                }
            )

        db.commit()
        
        db.refresh(node)
        return node

    except Exception:
        db.rollback()
        print("❌ INGEST ERROR")
        traceback.print_exc()
        raise
