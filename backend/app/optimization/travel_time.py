"""Travel-time matrix computation and disruption modeling for Lantern 2.0."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, List, Optional, Set, Tuple

from app.optimization.models import (
    AffectedSegment,
    Depot,
    DisruptionEvent,
    DisruptionType,
    Parcel,
    RoadCorridor,
)

URBAN_CIRCUITY_FACTOR = 1.18
DEFAULT_URBAN_SPEED_KMH = 34.0


@dataclass
class TravelTimeMatrix:
    node_ids: List[str]
    distances_km: Dict[str, Dict[str, float]]
    baseline_times_min: Dict[str, Dict[str, float]]
    current_times_min: Dict[str, Dict[str, float]]
    segment_corridors: Dict[str, Dict[str, List[str]]]
    affected_segments: List[AffectedSegment]
    blocked_parcels: Set[str]

    def get_time(self, origin: str, destination: str, use_baseline: bool = False) -> float:
        matrix = self.baseline_times_min if use_baseline else self.current_times_min
        return matrix[origin][destination]

    def get_distance(self, origin: str, destination: str) -> float:
        return self.distances_km[origin][destination]


def _point_in_corridor(x: float, y: float, corridor: RoadCorridor) -> bool:
    return (
        corridor.x_min <= x <= corridor.x_max
        and corridor.y_min <= y <= corridor.y_max
    )


def _segment_corridor_coverage(
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    corridors: List[RoadCorridor],
    zone_a: str,
    zone_b: str,
) -> Tuple[List[str], Dict[str, float]]:
    """Determine which road corridors a straight-line route leg intersects."""
    samples = 7
    counts: Dict[str, int] = {c.corridor_id: 0 for c in corridors}

    for step in range(samples):
        t = step / (samples - 1)
        px = x1 + t * (x2 - x1)
        py = y1 + t * (y2 - y1)
        for corridor in corridors:
            if _point_in_corridor(px, py, corridor):
                counts[corridor.corridor_id] += 1

    # Ensure endpoint zones are included if geometric box missed a border point
    for cid in (zone_a, zone_b):
        if cid in counts and counts[cid] == 0:
            counts[cid] = 1

    traversed = [cid for cid, cnt in counts.items() if cnt > 0]
    fractions = {
        cid: cnt / float(samples) for cid, cnt in counts.items() if cnt > 0
    }
    return traversed, fractions


def build_travel_time_matrix(
    depot: Depot,
    parcels: List[Parcel],
    corridors: List[RoadCorridor],
    disruptions: Optional[List[DisruptionEvent]] = None,
) -> TravelTimeMatrix:
    """Build deterministic baseline and disruption-adjusted travel-time matrices."""
    active_disruptions = disruptions or []

    coords: Dict[str, Tuple[float, float, str]] = {
        depot.depot_id: (depot.x_km, depot.y_km, depot.zone)
    }
    for p in parcels:
        coords[p.parcel_id] = (p.x_km, p.y_km, p.zone)

    node_ids = list(coords.keys())
    corridor_map = {c.corridor_id: c for c in corridors}

    # Aggregate disruption impact per corridor
    corridor_excess_multiplier: Dict[str, float] = {c.corridor_id: 0.0 for c in corridors}
    corridor_dominant_type: Dict[str, Tuple[float, DisruptionType]] = {}
    blocked_parcels: Set[str] = set()

    for event in active_disruptions:
        if event.disruption_type == DisruptionType.NORMAL:
            continue
        if event.disruption_type == DisruptionType.ROAD_CLOSURE:
            blocked_parcels.update(event.blocked_parcel_ids)
        excess = max(0.0, event.speed_multiplier - 1.0)
        for cid in event.affected_corridors:
            if cid in corridor_excess_multiplier:
                corridor_excess_multiplier[cid] += excess
                prev = corridor_dominant_type.get(cid)
                if prev is None or event.speed_multiplier >= prev[0]:
                    corridor_dominant_type[cid] = (event.speed_multiplier, event.disruption_type)

    affected_segments: List[AffectedSegment] = []
    for cid, excess in corridor_excess_multiplier.items():
        if excess > 0.0:
            mult = round(1.0 + excess, 3)
            dom_type = corridor_dominant_type[cid][1]
            severity = "HIGH" if mult >= 1.75 else ("MODERATE" if mult >= 1.3 else "LOW")
            affected_segments.append(
                AffectedSegment(
                    corridor_id=cid,
                    corridor_name=corridor_map[cid].name,
                    disruption_type=dom_type,
                    travel_time_multiplier=mult,
                    severity_label=severity,
                )
            )

    distances_km: Dict[str, Dict[str, float]] = {nid: {} for nid in node_ids}
    baseline_times_min: Dict[str, Dict[str, float]] = {nid: {} for nid in node_ids}
    current_times_min: Dict[str, Dict[str, float]] = {nid: {} for nid in node_ids}
    segment_corridors: Dict[str, Dict[str, List[str]]] = {nid: {} for nid in node_ids}

    for origin in node_ids:
        x1, y1, z1 = coords[origin]
        for dest in node_ids:
            if origin == dest:
                distances_km[origin][dest] = 0.0
                baseline_times_min[origin][dest] = 0.0
                current_times_min[origin][dest] = 0.0
                segment_corridors[origin][dest] = []
                continue

            x2, y2, z2 = coords[dest]
            euclid = math.hypot(x2 - x1, y2 - y1)
            dist_km = round(euclid * URBAN_CIRCUITY_FACTOR, 4)
            distances_km[origin][dest] = dist_km

            traversed, fractions = _segment_corridor_coverage(
                x1, y1, x2, y2, corridors, z1, z2
            )
            segment_corridors[origin][dest] = traversed

            if traversed:
                avg_speed_kmh = sum(
                    corridor_map[cid].base_speed_kmh for cid in traversed
                ) / len(traversed)
            else:
                avg_speed_kmh = DEFAULT_URBAN_SPEED_KMH

            base_time = (dist_km / max(5.0, avg_speed_kmh)) * 60.0
            # Minimum 1.2 min dispatch/turn overhead between distinct locations
            base_time = round(max(1.2, base_time), 3)
            baseline_times_min[origin][dest] = base_time

            if origin in blocked_parcels or dest in blocked_parcels:
                current_times_min[origin][dest] = math.inf
                continue

            # Weighted disruption penalty across traversed corridors
            leg_excess = 0.0
            for cid, frac in fractions.items():
                c_excess = corridor_excess_multiplier.get(cid, 0.0)
                if c_excess > 0.0:
                    # Both partial traversal and entry/exit slowdown contribute
                    leg_excess += c_excess * (0.35 + 0.65 * frac)

            current_times_min[origin][dest] = round(base_time * (1.0 + leg_excess), 3)

    return TravelTimeMatrix(
        node_ids=node_ids,
        distances_km=distances_km,
        baseline_times_min=baseline_times_min,
        current_times_min=current_times_min,
        segment_corridors=segment_corridors,
        affected_segments=affected_segments,
        blocked_parcels=blocked_parcels,
    )
