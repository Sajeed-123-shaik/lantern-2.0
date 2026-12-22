"""ETA, waiting-time, penalty, and objective calculation engine."""

from __future__ import annotations

import math
from typing import Dict, List, Optional

from app.optimization.models import (
    Depot,
    OptimizationWeights,
    Parcel,
    RiskLevel,
    RouteEvaluation,
    StopETA,
)
from app.optimization.risk_assessment import classify_parcel_risk
from app.optimization.travel_time import TravelTimeMatrix


def compute_parcel_late_penalty(
    parcel: Parcel,
    lateness_minutes: float,
    lateness_per_min_penalty: float = 1.5,
) -> float:
    """Compute penalty incurred when a parcel arrives past its promised window."""
    if math.isinf(lateness_minutes):
        return parcel.late_delivery_penalty * 2.5
    if lateness_minutes <= 0.0:
        return 0.0
    return round(
        parcel.late_delivery_penalty + (lateness_per_min_penalty * lateness_minutes),
        3,
    )


def evaluate_route(
    route_sequence: List[str],
    depot: Depot,
    parcels_by_id: Dict[str, Parcel],
    matrix: TravelTimeMatrix,
    weights: Optional[OptimizationWeights] = None,
    start_node_id: Optional[str] = None,
    start_time_min: Optional[float] = None,
    use_baseline_times: bool = False,
    route_change_count: int = 0,
    completed_prefix: Optional[List[str]] = None,
) -> RouteEvaluation:
    """Evaluate a route sequence with exact Arrival, Waiting, Departure, Risk, and Objective.

    Formula:
      Arrival Time = Previous Departure Time + Travel Time
      Waiting Time = max(0, Delivery Window Start - Arrival Time)
      Departure Time = max(Arrival Time, Delivery Window Start) + Service Time
    """
    cfg = weights or OptimizationWeights()
    prev_node = start_node_id or depot.depot_id
    prev_departure = depot.shift_start_min if start_time_min is None else start_time_min

    stop_etas: List[StopETA] = []
    total_travel_time = 0.0
    total_distance_km = 0.0
    total_waiting_time = 0.0
    total_late_penalty = 0.0
    total_delay_minutes = 0.0
    on_time_count = 0
    at_risk_count = 0
    likely_to_miss_count = 0
    unreachable_ids: List[str] = []
    infeasibility_reasons: List[str] = []

    completed_set = set(completed_prefix or [])
    seen_stops = set()

    for idx, parcel_id in enumerate(route_sequence):
        if parcel_id in completed_set:
            infeasibility_reasons.append(
                f"Completed parcel {parcel_id} cannot reappear in remaining route."
            )
        if parcel_id in seen_stops:
            infeasibility_reasons.append(f"Duplicate stop {parcel_id} in route.")
        seen_stops.add(parcel_id)

        parcel = parcels_by_id.get(parcel_id)
        if parcel is None:
            infeasibility_reasons.append(f"Unknown parcel ID {parcel_id}.")
            continue
        parcel.validate()

        leg_time = matrix.get_time(prev_node, parcel_id, use_baseline=use_baseline_times)
        leg_dist = matrix.get_distance(prev_node, parcel_id)

        if math.isinf(leg_time):
            unreachable_ids.append(parcel_id)
            arrival = math.inf
            waiting = 0.0
            departure = math.inf
            lateness = math.inf
            slack = -math.inf
            is_within_shift = False
            is_feasible_window = False
            is_reachable = False
            penalty = compute_parcel_late_penalty(
                parcel, math.inf, cfg.lateness_per_min_penalty
            )
            risk = RiskLevel.LIKELY_TO_MISS
            infeasibility_reasons.append(
                f"Parcel {parcel_id} is unreachable due to road closure."
            )
            total_late_penalty += penalty
            likely_to_miss_count += 1
        else:
            arrival = round(prev_departure + leg_time, 3)
            waiting = round(max(0.0, parcel.time_window_start - arrival), 3)
            departure = round(
                max(arrival, parcel.time_window_start) + parcel.service_time, 3
            )
            lateness = round(max(0.0, arrival - parcel.time_window_end), 3)
            slack = round(parcel.time_window_end - arrival, 3)
            is_within_shift = departure <= depot.max_shift_min
            is_feasible_window = arrival <= parcel.time_window_end
            is_reachable = True

            if not is_within_shift:
                infeasibility_reasons.append(
                    f"Parcel {parcel_id} departure ({departure:.1f}m) exceeds shift end ({depot.max_shift_min:.1f}m)."
                )

            penalty = compute_parcel_late_penalty(
                parcel, lateness, cfg.lateness_per_min_penalty
            )
            risk = classify_parcel_risk(
                arrival, parcel.time_window_end, cfg.risk_threshold_min
            )

            total_travel_time += leg_time
            total_distance_km += leg_dist
            total_waiting_time += waiting
            total_late_penalty += penalty
            total_delay_minutes += lateness

            if risk == RiskLevel.ON_TRACK:
                on_time_count += 1
            elif risk == RiskLevel.AT_RISK:
                at_risk_count += 1
            else:
                likely_to_miss_count += 1

            prev_node = parcel_id
            prev_departure = departure

        stop_etas.append(
            StopETA(
                parcel_id=parcel_id,
                sequence_index=idx,
                arrival_time=arrival,
                waiting_time=waiting,
                departure_time=departure,
                time_window_start=parcel.time_window_start,
                time_window_end=parcel.time_window_end,
                lateness_minutes=lateness,
                slack_minutes=slack,
                is_feasible_window=is_feasible_window,
                is_within_shift=is_within_shift,
                is_reachable=is_reachable,
                penalty_incurred=penalty,
                risk_level=risk,
            )
        )

    is_feasible = len(infeasibility_reasons) == 0
    objective_score = round(
        (cfg.alpha_late_penalty * total_late_penalty)
        + (cfg.beta_travel_time * total_travel_time)
        + (cfg.gamma_route_change * route_change_count),
        3,
    )

    return RouteEvaluation(
        route_sequence=list(route_sequence),
        stop_etas=stop_etas,
        total_travel_time=round(total_travel_time, 3),
        total_travel_distance_km=round(total_distance_km, 3),
        total_waiting_time=round(total_waiting_time, 3),
        total_late_penalty=round(total_late_penalty, 3),
        total_delay_minutes=round(total_delay_minutes, 3),
        on_time_count=on_time_count,
        at_risk_count=at_risk_count,
        likely_to_miss_count=likely_to_miss_count,
        unreachable_parcel_ids=unreachable_ids,
        is_feasible=is_feasible,
        infeasibility_reasons=infeasibility_reasons,
        objective_score=objective_score,
    )
