from core.temporal import temporal_validation
from core.spatial_cluster import spatial_validation
from core.confidence import calculate_confidence
from db.models import Incident
from shapely.geometry import Point
import uuid

def process_events(db, events):
    temporal = temporal_validation(events)
    if not temporal:
        return None

    cluster = spatial_validation(events)
    if not cluster:
        return None

    confidence = calculate_confidence(cluster)
    if confidence < 40:
        return None

    avg_km = sum(e.km_position for e in cluster) / len(cluster)
    avg_loss = sum(e.loss for e in cluster) / len(cluster)

    severity = (
        "CRITICAL" if confidence >= 80 else
        "HIGH" if confidence >= 60 else
        "MEDIUM"
    )

    location = Point(0, 0)  # 🔒 di-set lewat snap pipeline

    incident = Incident(
        incident_code=f"INC-{uuid.uuid4().hex[:8].upper()}",
        km_position=avg_km,
        location=f"SRID=4326;{location.wkt}",
        loss=avg_loss,
        severity=severity,
        confidence=confidence
    )

    db.add(incident)
    db.commit()
    db.refresh(incident)
    return incident
