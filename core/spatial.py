from sqlalchemy import text

SNAP_TOLERANCE_METER = 200  # toleransi maksimum jarak node ke pipeline (meter)

def snap_and_validate(db, pipeline_id, raw_point_wkt):
    query = text("""
        SELECT
            -- titik hasil snapping ke pipeline
            ST_ClosestPoint(
                p.geom,
                ST_GeomFromText(:point, 4326)
            ) AS snapped,

            -- jarak node ke pipeline (meter)
            ST_Distance(
                ST_GeomFromText(:point, 4326)::geography,
                ST_ClosestPoint(
                    p.geom,
                    ST_GeomFromText(:point, 4326)
                )::geography
            ) AS deviation,

            -- posisi KM (AMAN: semua numeric)
            ST_LineLocatePoint(
                p.geom,
                ST_ClosestPoint(
                    p.geom,
                    ST_GeomFromText(:point, 4326)
                )
            )
            *
            (
                ST_Length(p.geom::geography) / 1000.0
            ) AS km

        FROM pipelines p
        WHERE p.id = :pid
    """)

    result = db.execute(query, {
        "point": raw_point_wkt,
        "pid": pipeline_id
    }).fetchone()

    if not result:
        raise ValueError("Pipeline not found")

    if result.deviation is None:
        raise ValueError("Spatial calculation failed")

    if result.deviation > SNAP_TOLERANCE_METER:
        raise ValueError(
            f"Node location outside pipeline tolerance ({result.deviation:.2f} m)"
        )

    return result.snapped, float(result.km)
