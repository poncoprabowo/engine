from datetime import timedelta

def temporal_validation(events, window_seconds=60, min_count=3):
    """
    events: list of Event (node_id sama)
    return: Event terakhir jika valid, None jika tidak
    """
    if len(events) < min_count:
        return None

    events_sorted = sorted(events, key=lambda e: e.created_at)

    window_start = events_sorted[-1].created_at - timedelta(seconds=window_seconds)

    recent_events = [
        e for e in events_sorted
        if e.created_at >= window_start
    ]

    if len(recent_events) >= min_count:
        return events_sorted[-1]

    return None
