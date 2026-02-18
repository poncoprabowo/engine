from geoalchemy2.shape import to_shape

def format_incident_message(incident):
    point = to_shape(incident.location)
    lat = point.y
    lon = point.x

    message = f"""
🚨 PIPELINE INCIDENT (OFFICIAL) 🚨

Pipeline   : Main Line (92 km / 8")
Incident   : {incident.incident_code}
KM         : {incident.km_position:.2f} km
Koordinat  : {lat:.6f}, {lon:.6f}
Maps       : https://maps.google.com/?q={lat:.6f},{lon:.6f}
Loss       : {incident.loss:.1f} bar
Severity   : {incident.severity}
Confidence : {incident.confidence:.0f}%
Waktu      : {incident.created_at.strftime('%Y-%m-%d %H:%M:%S')}
""".strip()

    return message
