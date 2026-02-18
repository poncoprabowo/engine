import uuid
from statistics import mean
from db.models import Incident
from geoalchemy2.shape import from_shape
from shapely.geometry import Point

def calculate_confidence(cluster):
    node_count = len(set(e.node_id for e in cluster))
    avg_loss = mean(e.loss for e in cluster)

    # skor jumlah node (maks 40)
    node_score = min(node_count * 20, 40)

    # skor loss (maks 40)
    loss_score = min(avg_loss, 40)

    # skor kerapatan spasial (maks 20)
    kms = [e.km_position for e in cluster]
    spread = max(kms) - min(kms)
    spatial_score = max(0, 20 - (spread * 10))

    confidence = node_score + loss_score + spatial_score
    return min(confidence, 100)

def create_incident(db, cluster):
    confidence = calculate_confidence(cluster)

    if confidence < 40:
        return None  # belum cukup kuat

    avg_km = mean(e.km_position for e in cluster)
    avg_loss = mean(e.loss for e in cluster)

    if confidence >= 80:
        severity = "CRITICAL"
    elif confidence >= 60:
        severity = "HIGH"
    elif confidence >= 40:
        severity = "MEDIUM"
    else:
        severity = "LOW"

    # lokasi incident diambil dari KM rata-rata (di-snap lagi nanti di API)
    location = Point(0, 0)  # placeholder, diset di PHASE 7/8 via pipeline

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
