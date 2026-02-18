from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import text
from db.session import get_db
from api.deps import get_current_user

router = APIRouter(
    prefix="/incident-ack",
    tags=["Incident State"]
)

@router.post("/{incident_id}")
def acknowledge_incident(
    incident_id: int,
    db: Session = Depends(get_db),
    user=Depends(get_current_user)
):
    # Cek apakah sudah di-ACK
    row = db.execute(text("""
        SELECT acked FROM incidents WHERE id = :id
    """), {"id": incident_id}).fetchone()

    if not row:
        raise HTTPException(status_code=404, detail="Incident not found")

    if row.acked:
        return {"status": "already_acked"}

    db.execute(text("""
        UPDATE incidents
        SET
          acked = TRUE,
          acked_at = NOW(),
          acked_by = :user
        WHERE id = :id
    """), {
        "id": incident_id,
        "user": user["sub"]
    })

    db.commit()

    return {
        "status": "acked",
        "incident_id": incident_id,
        "acked_by": user["sub"]
    }
