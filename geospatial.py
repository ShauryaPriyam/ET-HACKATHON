"""
Simulated AIS vessel tracking.

IMPORTANT: this is a simulation, not a live satellite feed. Real AIS data requires a
paid subscription (Spire, MarineTraffic, Windward, etc.). For a hackathon demo this
module moves vessels along realistic waypoint routes on real shipping corridors, which
is sufficient to demonstrate the geospatial intelligence layer end-to-end. Swapping in
a real provider later only means replacing get_vessel_positions() with an API call --
everything downstream (map rendering, corridor risk overlay) stays the same.
"""
from data import VESSELS


def _interpolate(route, t):
    """t in [0, 1] maps to a position along the route's waypoints."""
    n = len(route) - 1
    if n <= 0:
        return route[0]
    scaled = t * n
    idx = min(int(scaled), n - 1)
    local_t = scaled - idx
    lat0, lon0 = route[idx]
    lat1, lon1 = route[idx + 1]
    lat = lat0 + (lat1 - lat0) * local_t
    lon = lon0 + (lon1 - lon0) * local_t
    return lat, lon


def get_vessel_positions(step, disrupted_corridor=None):
    """
    step: integer time step (0..99), cycles vessels along their routes.
    Returns a list of vessel dicts with current lat/lon and a risk flag.
    """
    t = (step % 100) / 100.0
    positions = []
    for v in VESSELS:
        # stagger each vessel's phase so they don't all move in lockstep
        offset = (hash(v["id"]) % 40) / 100.0
        vt = (t + offset) % 1.0
        lat, lon = _interpolate(v["route"], vt)
        at_risk = v["corridor"] == disrupted_corridor
        positions.append({
            "id": v["id"], "name": v["name"], "type": v["type"],
            "corridor": v["corridor"], "lat": round(lat, 2), "lon": round(lon, 2),
            "at_risk": at_risk,
        })
    return positions


def corridor_vessel_count(disrupted_corridor=None):
    counts = {}
    for v in VESSELS:
        counts[v["corridor"]] = counts.get(v["corridor"], 0) + 1
    return counts
