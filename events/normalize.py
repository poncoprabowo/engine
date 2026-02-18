from db.models import Event

def normalize_node_to_event(db, node):
    """
    Mengubah Node (fakta) menjadi Event (netral)
    """
    if node.loss <= 0:
        return None

    event = Event(
        node_id=node.id,
        event_type="PRESSURE_DROP",
        km_position=node.km_position,
        loss=node.loss
    )

    db.add(event)
    db.commit()
    db.refresh(event)

    return event
