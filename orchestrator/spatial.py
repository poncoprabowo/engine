def spatial_validation(events, max_km_gap=0.5, min_nodes=2):
    """
    events: list of Event (SUDAH lolos temporal)
    return: list of clustered events jika valid, None jika tidak
    """

    if len(events) < min_nodes:
        return None

    # urutkan berdasarkan KM
    events_sorted = sorted(events, key=lambda e: e.km_position)

    cluster = [events_sorted[0]]

    for e in events_sorted[1:]:
        last = cluster[-1]
        if abs(e.km_position - last.km_position) <= max_km_gap:
            cluster.append(e)

    if len(cluster) >= min_nodes:
        return cluster

    return None
