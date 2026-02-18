# core/ingest.py - SIMPLE WORKING VERSION
from datetime import datetime
from sqlalchemy import text
from db.models import Node
from core.spatial import snap_and_validate
from core.loss import calculate_loss
from shapely.geometry import Point
import traceback
from typing import Optional
from fastapi import BackgroundTasks

try:
    from api.routes_ws import manager
except ImportError:
    manager = None


def ingest_node(
    db,
    device_id: str,
    lat: float,
    lon: float,
    pressure: float | None,
    baseline: float | None,
    pipeline_id: int = 1,
    background_tasks: Optional[BackgroundTasks] = None
):
    """
    SIMPLE WORKING VERSION - Fokus pada core functionality
    """
    try:
        print(f"📥 INGEST: {device_id}, Pressure: {pressure}")
        
        # 1. Snap ke pipeline
        raw_point = Point(lon, lat)
        raw_wkt = raw_point.wkt
        snapped_geom, km = snap_and_validate(db, pipeline_id, raw_wkt)
        
        # 2. Cari atau buat node
        node = db.query(Node).filter(
            Node.device_id == device_id
        ).first()

        # 3. Hitung loss jika ada pressure dan baseline
        loss = None
        if pressure is not None and baseline is not None:
            loss = calculate_loss(pressure, baseline)

        now = datetime.utcnow()
        
        # 4. Tentukan state
        node_state = "OK" if pressure is not None else "FAULT"

        if node:
            # Update existing
            node.raw_location = f"SRID=4326;{raw_wkt}"
            node.snapped_location = snapped_geom
            node.km_position = km
            node.pressure = pressure
            node.baseline = baseline
            node.loss = loss
            node.state = node_state
            node.last_seen = now
        else:
            # Create new
            node = Node(
                device_id=device_id,
                raw_location=f"SRID=4326;{raw_wkt}",
                snapped_location=snapped_geom,
                km_position=km,
                pressure=pressure,
                baseline=baseline,
                loss=loss,
                state=node_state,
                last_seen=now
            )
            db.add(node)
            db.flush()

        # 5. SIMPAN KE HISTORY - HANYA JIKA PRESSURE ADA
        if pressure is not None:
            db.execute(
                text("INSERT INTO pressure_history (node_id, pressure) VALUES (:node_id, :pressure)"),
                {"node_id": node.id, "pressure": pressure}
            )
            print(f"   ✅ History saved: {pressure}")
        
        db.commit()

        # 6. BROADCAST (SIMPLE VERSION)
        if manager and hasattr(manager, 'broadcast'):
            broadcast_data = {
                "type": "node_update",
                "device_id": device_id,
                "pressure": pressure,
                "km": float(km) if km else 0.0,
                "state": node_state,
                "timestamp": now.isoformat()
            }
            
            # Add optional fields
            if loss is not None:
                broadcast_data["loss"] = loss
            if baseline is not None:
                broadcast_data["baseline"] = baseline
            
            print(f"   📡 Broadcast data: {broadcast_data}")
            
            if background_tasks:
                # Schedule broadcast
                background_tasks.add_task(
                    simple_broadcast,
                    broadcast_data
                )
            else:
                # Immediate broadcast (sync)
                try:
                    import asyncio
                    asyncio.create_task(simple_broadcast(broadcast_data))
                except:
                    pass

        db.refresh(node)
        return node

    except Exception as e:
        db.rollback()
        print(f"❌ INGEST ERROR: {str(e)}")
        traceback.print_exc()
        raise


async def simple_broadcast(data: dict):
    """Simple broadcast function"""
    try:
        if manager is None:
            return
        
        await manager.broadcast(data)
        print(f"   ✅ Broadcast sent")
    except Exception as e:
        print(f"   ⚠️ Broadcast failed: {e}")