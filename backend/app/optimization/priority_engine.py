"""Deadline-aware parcel priority scoring engine for Lantern 2.0."""

from __future__ import annotations

import math
from typing import Dict, List

from app.optimization.models import (
    Depot,
    Parcel,
    ParcelPriorityScore,
    RouteEvaluation,
    StopETA,
)
from app.optimization.travel_time import TravelTimeMatrix


def score_remaining_parcels(
    remaining_parcels: List[Parcel],
    current_evaluation: RouteEvaluation,
    current_node_id: str,
    current_time_min: float,
    depot: Depot,
    matrix: TravelTimeMatrix,
) -> List[ParcelPriorityScore]:
    """Compute deadline-aware priority scores from actual route state and travel times.

    Score components (deterministic, normalized):
      1. Urgency: proximity of promised deadline relative to current clock.
      2. Predicted Delay: severity of projected lateness under the current route.
      3. Penalty Exposure: SLA penalty weight + priority tier multiplier.
      4. Travel Efficiency: proximity from courier's current position.
      5. Direct Feasibility: whether serving this stop next can meet its window and shift end.
    """
    eta_by_id: Dict[str, StopETA] = {s.parcel_id: s for s in current_evaluation.stop_etas}
    scores: List[ParcelPriorityScore] = []

    for parcel in remaining_parcels:
        eta = eta_by_id.get(parcel.parcel_id)
        predicted_arrival = eta.arrival_time if eta else math.inf
        expected_delay = eta.lateness_minutes if eta else math.inf

        time_remaining = max(1.0, parcel.time_window_end - current_time_min)
        # Higher urgency when deadline is closer (0..40 scale)
        urgency_component = round(min(40.0, 900.0 / (time_remaining + 15.0)), 2)

        # Predicted delay pressure (0..35 scale)
        if math.isinf(expected_delay):
            delay_component = 0.0  # Unreachable cannot be rescued by sequencing alone
        elif expected_delay > 0.0:
            delay_component = round(min(35.0, 12.0 + expected_delay * 0.75), 2)
        else:
            slack = max(0.0, parcel.time_window_end - predicted_arrival)
            delay_component = round(max(0.0, 10.0 - slack * 0.4), 2)

        # Penalty exposure (0..30 scale)
        tier_bonus = (parcel.delivery_priority - 1) * 5.0
        penalty_component = round(
            min(30.0, (parcel.late_delivery_penalty / 6.0) + tier_bonus), 2
        )

        # Travel efficiency from current position (0..15 scale)
        direct_travel = matrix.get_time(current_node_id, parcel.parcel_id)
        if math.isinf(direct_travel):
            travel_efficiency_component = -25.0
            direct_feasible = False
        else:
            travel_efficiency_component = round(max(0.0, 15.0 - direct_travel * 0.45), 2)
            direct_arrival = current_time_min + direct_travel
            direct_departure = max(direct_arrival, parcel.time_window_start) + parcel.service_time
            direct_feasible = (
                direct_arrival <= parcel.time_window_end
                and direct_departure <= depot.max_shift_min
            )

        feasibility_component = 12.0 if direct_feasible else (-8.0 if not math.isinf(direct_travel) else -50.0)

        total_score = round(
            urgency_component
            + delay_component
            + penalty_component
            + travel_efficiency_component
            + feasibility_component,
            2,
        )

        if math.isinf(direct_travel):
            explanation = (
                f"{parcel.parcel_id} is currently unreachable due to road closure "
                f"(penalty exposure {parcel.late_delivery_penalty:.0f})."
            )
        elif expected_delay > 0 and direct_feasible:
            explanation = (
                f"{parcel.parcel_id} is projected {expected_delay:.1f}m late on current route "
                f"with {parcel.late_delivery_penalty:.0f} SLA penalty, and can still be rescued if advanced."
            )
        elif urgency_component >= 18.0:
            explanation = (
                f"{parcel.parcel_id} has tight remaining deadline window "
                f"({time_remaining:.0f}m left, tier P{parcel.delivery_priority})."
            )
        else:
            explanation = (
                f"{parcel.parcel_id} has slack {max(0.0, parcel.time_window_end - predicted_arrival):.1f}m "
                f"and standard penalty {parcel.late_delivery_penalty:.0f}."
            )

        scores.append(
            ParcelPriorityScore(
                parcel_id=parcel.parcel_id,
                total_score=total_score,
                urgency_component=urgency_component,
                delay_component=delay_component,
                penalty_component=penalty_component,
                travel_efficiency_component=travel_efficiency_component,
                feasibility_component=feasibility_component,
                predicted_arrival=predicted_arrival,
                time_window_end=parcel.time_window_end,
                expected_delay=expected_delay,
                is_feasible=direct_feasible,
                explanation=explanation,
            )
        )

    scores.sort(key=lambda s: (-s.total_score, s.time_window_end, s.parcel_id))
    return scores
