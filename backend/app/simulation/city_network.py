"""Simulated urban road network and corridors for Meridian Metro (Explicitly Simulated)."""

from __future__ import annotations

from typing import List

from app.optimization.models import Depot, RoadCorridor

# Explicitly simulated coordinate origin (not live Amazon or real-world telemetry)
SIMULATED_ORIGIN_LAT = 37.5200
SIMULATED_ORIGIN_LON = -122.0200
KM_PER_DEG_LAT = 111.0
KM_PER_DEG_LON = 88.5


def km_to_latlon(x_km: float, y_km: float) -> tuple[float, float]:
    """Convert local simulated city km coordinates (0..10 x 0..10) to simulated lat/lon."""
    lat = round(SIMULATED_ORIGIN_LAT + (y_km / KM_PER_DEG_LAT), 6)
    lon = round(SIMULATED_ORIGIN_LON + (x_km / KM_PER_DEG_LON), 6)
    return lat, lon


def build_simulated_depot() -> Depot:
    x_km, y_km = 5.0, 5.0
    lat, lon = km_to_latlon(x_km, y_km)
    return Depot(
        depot_id="DEPOT",
        name="Meridian Central Hub (Simulated)",
        latitude=lat,
        longitude=lon,
        x_km=x_km,
        y_km=y_km,
        zone="CENTRAL_FOG_BELT",
        shift_start_min=0.0,
        max_shift_min=480.0,
    )


def build_simulated_corridors() -> List[RoadCorridor]:
    """Define 6 named urban corridors partitioning the 10km x 10km simulated city."""
    raw = [
        ("NORTH_HARBOR", "Northbound Harbor Arterial", 0.0, 5.2, 6.2, 10.0, 38.0, [(1.0, 8.2), (3.0, 8.0), (5.0, 7.6)]),
        ("CENTRAL_FOG_BELT", "Central Fog Belt", 2.5, 7.5, 3.3, 6.7, 34.0, [(2.8, 5.0), (5.0, 5.0), (7.2, 5.0)]),
        ("EAST_INDUSTRIAL", "Eastside Industrial Parkway", 5.2, 10.0, 5.2, 10.0, 42.0, [(5.6, 6.5), (7.8, 7.6), (9.2, 8.8)]),
        ("MIDTOWN_RIDGE", "Midtown Ridge Corridor", 0.0, 3.6, 2.5, 6.7, 33.0, [(0.8, 3.2), (2.0, 4.8), (3.1, 6.2)]),
        ("SOUTHGATE_LOOP", "Southgate Express Loop", 2.5, 8.0, 0.0, 3.3, 44.0, [(2.8, 1.8), (5.2, 1.6), (7.6, 2.1)]),
        ("WESTBRIDGE_CANAL", "Westbridge Canal Road", 7.5, 10.0, 0.0, 5.2, 36.0, [(7.8, 1.4), (8.6, 3.1), (9.1, 4.8)]),
    ]
    corridors: List[RoadCorridor] = []
    for cid, name, x0, x1, y0, y1, speed, pts in raw:
        coords = [list(km_to_latlon(px, py)) for px, py in pts]
        corridors.append(
            RoadCorridor(
                corridor_id=cid,
                name=name,
                x_min=x0,
                x_max=x1,
                y_min=y0,
                y_max=y1,
                base_speed_kmh=speed,
                coordinates=coords,
            )
        )
    return corridors
