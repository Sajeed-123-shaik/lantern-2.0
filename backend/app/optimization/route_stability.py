"""Route Stability Intelligence module for Lantern 2.0."""

from __future__ import annotations

from typing import Dict, List, Optional

from app.optimization.models import (
    OptimizationWeights,
    RouteEvaluation,
    StabilityAssessment,
)


def compute_route_changes(
    previous_remaining: List[str],
    proposed_remaining: List[str],
) -> tuple[int, List[Dict[str, object]]]:
    """Count position changes and identify individual parcel sequence movements."""
    prev_index = {pid: idx for idx, pid in enumerate(previous_remaining)}
    changed_count = 0
    moved_parcels: List[Dict[str, object]] = []

    for new_idx, pid in enumerate(proposed_remaining):
        old_idx = prev_index.get(pid, new_idx)
        if old_idx != new_idx:
            changed_count += 1
            moved_parcels.append(
                {
                    "parcel_id": pid,
                    "previous_position": old_idx,
                    "proposed_position": new_idx,
                    "delta_positions": old_idx - new_idx,  # positive => moved earlier
                }
            )

    moved_parcels.sort(key=lambda item: -abs(int(item["delta_positions"])))
    return changed_count, moved_parcels


def assess_route_stability(
    previous_full_route: List[str],
    proposed_full_route: List[str],
    completed_stops: List[str],
    current_destination: Optional[str],
    previous_eval: RouteEvaluation,
    proposed_eval_no_change_cost: RouteEvaluation,
    weights: OptimizationWeights,
) -> StabilityAssessment:
    """Verify invariants and decide whether replanning justifies route disruption."""
    completed_count = len(completed_stops)
    anchor_count = completed_count + (1 if current_destination else 0)

    prev_remaining = previous_full_route[completed_count:]
    prop_remaining = proposed_full_route[completed_count:]

    # Hard operational invariant checks
    if proposed_full_route[:completed_count] != completed_stops:
        return StabilityAssessment(
            previous_remaining_route=prev_remaining,
            proposed_remaining_route=prop_remaining,
            completed_stops=list(completed_stops),
            current_destination=current_destination,
            changed_stops_count=len(prop_remaining),
            moved_parcels=[],
            previous_objective=previous_eval.objective_score,
            proposed_objective_without_change_cost=proposed_eval_no_change_cost.objective_score,
            proposed_objective_with_change_cost=float("inf"),
            net_improvement=0.0,
            route_change_penalty=float("inf"),
            accepted=False,
            reason="Rejected: Proposed route violated preservation of completed deliveries.",
        )

    if current_destination is not None:
        if len(proposed_full_route) <= completed_count or proposed_full_route[completed_count] != current_destination:
            return StabilityAssessment(
                previous_remaining_route=prev_remaining,
                proposed_remaining_route=prop_remaining,
                completed_stops=list(completed_stops),
                current_destination=current_destination,
                changed_stops_count=len(prop_remaining),
                moved_parcels=[],
                previous_objective=previous_eval.objective_score,
                proposed_objective_without_change_cost=proposed_eval_no_change_cost.objective_score,
                proposed_objective_with_change_cost=float("inf"),
                net_improvement=0.0,
                route_change_penalty=float("inf"),
                accepted=False,
                reason=f"Rejected: Proposed route attempted to alter current in-transit destination {current_destination}.",
            )

    # Compare only stops strictly after current_destination for operational disruption cost
    prev_mutable = previous_full_route[anchor_count:]
    prop_mutable = proposed_full_route[anchor_count:]
    changed_count, moved_parcels = compute_route_changes(prev_mutable, prop_mutable)

    route_change_penalty = round(weights.gamma_route_change * changed_count, 3)
    prev_obj = round(previous_eval.objective_score, 3)
    prop_obj_raw = round(proposed_eval_no_change_cost.objective_score, 3)
    prop_obj_with_change = round(prop_obj_raw + route_change_penalty, 3)
    net_improvement = round(prev_obj - prop_obj_with_change, 3)

    if changed_count == 0:
        return StabilityAssessment(
            previous_remaining_route=prev_remaining,
            proposed_remaining_route=prop_remaining,
            completed_stops=list(completed_stops),
            current_destination=current_destination,
            changed_stops_count=0,
            moved_parcels=[],
            previous_objective=prev_obj,
            proposed_objective_without_change_cost=prop_obj_raw,
            proposed_objective_with_change_cost=prop_obj_raw,
            net_improvement=0.0,
            route_change_penalty=0.0,
            accepted=False,
            reason="No sequence change needed: current remaining route is already locally optimal.",
        )

    if not proposed_eval_no_change_cost.is_feasible and previous_eval.is_feasible:
        return StabilityAssessment(
            previous_remaining_route=prev_remaining,
            proposed_remaining_route=prop_remaining,
            completed_stops=list(completed_stops),
            current_destination=current_destination,
            changed_stops_count=changed_count,
            moved_parcels=moved_parcels,
            previous_objective=prev_obj,
            proposed_objective_without_change_cost=prop_obj_raw,
            proposed_objective_with_change_cost=prop_obj_with_change,
            net_improvement=net_improvement,
            route_change_penalty=route_change_penalty,
            accepted=False,
            reason="Rejected: candidate route violates operational feasibility constraints.",
        )

    # Stability gate: require net improvement above minimum threshold
    raw_savings = round(prev_obj - prop_obj_raw, 3)
    if net_improvement >= weights.min_net_improvement:
        accepted = True
        reason = (
            f"Accepted: replanning modifies {changed_count} stops (stability cost {route_change_penalty:.1f}) "
            f"but achieves {raw_savings:.1f} raw objective reduction, yielding {net_improvement:.1f} net benefit "
            f"(>= {weights.min_net_improvement:.1f} threshold)."
        )
    else:
        accepted = False
        reason = (
            f"Rejected for Route Stability: modifying {changed_count} stops adds {route_change_penalty:.1f} "
            f"stability penalty against only {raw_savings:.1f} raw objective savings "
            f"(net benefit {net_improvement:.1f} < {weights.min_net_improvement:.1f} threshold). "
            f"Existing route retained."
        )

    return StabilityAssessment(
        previous_remaining_route=prev_remaining,
        proposed_remaining_route=prop_remaining,
        completed_stops=list(completed_stops),
        current_destination=current_destination,
        changed_stops_count=changed_count,
        moved_parcels=moved_parcels,
        previous_objective=prev_obj,
        proposed_objective_without_change_cost=prop_obj_raw,
        proposed_objective_with_change_cost=prop_obj_with_change,
        net_improvement=net_improvement,
        route_change_penalty=route_change_penalty,
        accepted=accepted,
        reason=reason,
    )
