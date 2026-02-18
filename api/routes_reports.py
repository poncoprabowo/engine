from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from sqlalchemy import text
from db.session import get_db
from utils.pdf_report import generate_incident_pdf, generate_summary_pdf
from api.deps import admin_only
import tempfile

router = APIRouter(prefix="/api/reports", tags=["Reports"])


@router.get("/incident/{incident_id}")
def report_incident(
    incident_id: int,
    db: Session = Depends(get_db),
    user=Depends(admin_only)
):
    incident = db.execute(text("""
        SELECT
            id,
            detected_at,
            km_position,
            incident_type,
            confidence_level,
            notes
        FROM incidents
        WHERE id = :id
    """), {"id": incident_id}).mappings().first()

    if not incident:
        return {"error": "Incident not found"}

    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
    generate_incident_pdf(tmp.name, incident)

    return FileResponse(
        tmp.name,
        media_type="application/pdf",
        filename=f"incident_{incident_id}.pdf"
    )


@router.get("/summary")
def report_summary(
    db: Session = Depends(get_db),
    user=Depends(admin_only)
):
    incidents = db.execute(text("""
        SELECT
            id,
            detected_at,
            km_position,
            incident_type,
            confidence_level
        FROM incidents
        ORDER BY detected_at DESC
    """)).mappings().all()

    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
    generate_summary_pdf(tmp.name, incidents)

    return FileResponse(
        tmp.name,
        media_type="application/pdf",
        filename="incident_summary.pdf"
    )
