from datetime import datetime
from sqlalchemy import text

def acknowledge_incident(db, incident_id: int, user: str, notes: str = None):
    db.execute(text("""
        INSERT INTO incident_states (
            incident_id,
            state,
            acknowledged_by,
            acknowledged_at,
            notes
        )
        VALUES (
            :id,
            'ACKNOWLEDGED',
            :user,
            :time,
            :notes
        )
    """), {
        "id": incident_id,
        "user": user,
        "time": datetime.utcnow(),
        "notes": notes
    })

    db.commit()
