from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import text
from db.session import get_db
from api.deps import get_current_user

router = APIRouter(
    prefix="/incident-ack",
    tags=["Incident ACK"]
)

@router.post("/{incident_id}")
def acknowledge_incident(
    incident_id: int,
    db: Session = Depends(get_db),
    user=Depends(get_current_user)
):
    # 🔍 cek sudah di-ack atau belum
    exists = db.execute(text("""
        SELECT 1 FROM incident_ack_log
        WHERE incident_id = :id
    """), {"id": incident_id}).first()

    if exists:
        return {
            "status": "already_acknowledged"
        }

    # 💾 simpan audit trail
    db.execute(text("""
        INSERT INTO incident_ack_log (
            incident_id,
            ack_by
        ) VALUES (
            :id,
            :user
        )
    """), {
        "id": incident_id,
        "user": user["sub"]
    })

    db.commit()

    return {
        "status": "acknowledged",
        "incident_id": incident_id,
        "ack_by": user["sub"]
    }
