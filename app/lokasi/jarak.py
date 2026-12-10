from math import asin, cos, radians, sin, sqrt

JARI_JARI_BUMI_KM = 6371.0


def jarak_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Jarak garis lurus (haversine) antara dua titik, dalam km."""
    dlat = radians(lat2 - lat1)
    dlon = radians(lon2 - lon1)
    a = sin(dlat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon / 2) ** 2
    return 2 * JARI_JARI_BUMI_KM * asin(sqrt(a))
