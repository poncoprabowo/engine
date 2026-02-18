from sqlalchemy import text

def compare_with_history(db, km, snapped_geom):
    row = db.execute(text("""
        SELECT
          id,
          km_position,
          detected_at,
          confidence_level
        FROM incidents
        WHERE
          ST_DWithin(snapped_geom, :geom, 0.003)
          AND ABS(km_position - :km) <= 0.7
          AND detected_at >= now() - interval '30 days'
        ORDER BY detected_at DESC
        LIMIT 1;
    """), {
        "geom": snapped_geom,
        "km": km
    }).mappings().first()

    if not row:
        return {
            "type": "SUSPECT",
            "confidence": 2,
            "ref": None,
            "notes": "No similar incident in last 30 days"
        }

    # Found similar
    new_conf = min(row["confidence_level"] + 1, 5)

    return {
        "type": "CONFIRMED" if new_conf >= 4 else "SUSPECT",
        "confidence": new_conf,
        "ref": row["id"],
        "notes": f"Similar to incident #{row['id']} at KM {row['km_position']}"
    }
