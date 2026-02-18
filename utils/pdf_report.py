from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from datetime import datetime


def generate_incident_pdf(filename, incident):
    styles = getSampleStyleSheet()

    doc = SimpleDocTemplate(
        filename,
        pagesize=A4,
        rightMargin=2 * cm,
        leftMargin=2 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm
    )

    elements = []

    elements.append(Paragraph("<b>PIPELINE INCIDENT REPORT</b>", styles["Title"]))
    elements.append(Spacer(1, 14))

    elements.append(Paragraph(
        f"Generated: {datetime.now().strftime('%d %B %Y %H:%M:%S')}",
        styles["Normal"]
    ))
    elements.append(Spacer(1, 12))

    table_data = [
        ["Incident ID", incident["id"]],
        ["Detected At", incident["detected_at"]],
        ["KM Position", f'{incident["km_position"]:.3f}'],
        ["Incident Type", incident["incident_type"]],
        ["Confidence Level", incident["confidence_level"]],
        ["Notes", incident.get("notes", "-")]
    ]

    table = Table(table_data, colWidths=[5 * cm, 9 * cm])
    elements.append(table)

    elements.append(Spacer(1, 20))
    elements.append(Paragraph(
        "<i>Pipeline Guardian – Enterprise Monitoring System</i>",
        styles["Italic"]
    ))

    doc.build(elements)


def generate_summary_pdf(filename, incidents):
    styles = getSampleStyleSheet()

    doc = SimpleDocTemplate(filename, pagesize=A4)
    elements = []

    elements.append(Paragraph("<b>PIPELINE INCIDENT SUMMARY</b>", styles["Title"]))
    elements.append(Spacer(1, 14))

    table_data = [
        ["ID", "Date", "KM", "Type", "Confidence"]
    ]

    for i in incidents:
        table_data.append([
            i["id"],
            i["detected_at"].strftime("%Y-%m-%d"),
            f'{i["km_position"]:.2f}',
            i["incident_type"],
            i["confidence_level"]
        ])

    table = Table(table_data, repeatRows=1)
    elements.append(table)

    elements.append(Spacer(1, 20))
    elements.append(Paragraph(
        "<i>Pipeline Guardian – Enterprise Monitoring System</i>",
        styles["Italic"]
    ))

    doc.build(elements)
