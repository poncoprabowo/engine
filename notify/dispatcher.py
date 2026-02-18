from notify.formatter import format_incident_message
from notify.sender import send_whatsapp
from db.models import WALogOperational

def dispatch_incident_wa(db, incident):
    exists = db.query(WALogOperational).filter(
        WALogOperational.incident_id == incident.id
    ).first()

    if exists:
        return False

    message = format_incident_message(incident)

    success = send_whatsapp(message)

    if success:
        log = WALogOperational(
            incident_id=incident.id,
            wa_number="GROUP:" + "FOL Monitoring Jene",
            message=message
        )
        db.add(log)
        db.commit()
        return True

    return False
