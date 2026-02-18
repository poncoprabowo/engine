def calculate_loss(pressure, baseline):
    if pressure is None or baseline is None:
        return None

    return baseline - pressure
