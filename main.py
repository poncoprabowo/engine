from db.session import get_db
from core.ingest import ingest_node
from events.normalize import normalize_node_to_event

if __name__ == "__main__":
    db = get_db()

    node = ingest_node(
        db=db,
        device_id="KM-TEST-02",
        lat=-6.20123,
        lon=106.84511,
        pressure=300,
        baseline=350
    )

    event = normalize_node_to_event(db, node)

    if event:
        print("EVENT CREATED")
        print("TYPE:", event.event_type)
        print("KM:", event.km_position)
        print("LOSS:", event.loss)
    else:
        print("NO EVENT")
