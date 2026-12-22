"""Initial feasible route generator using time-window-aware greedy insertion + 2-opt."""

from __future__ import annotations

import math
from typing import Dict, List, Optional

from app.optimization.eta_calculator import evaluate_route
from app.optimization.models import Depot, OptimizationWeights, Parcel, RouteEvaluation
from app.optimization.travel_time import TravelTimeMatrix


def generate_initial_route(
    depot: Depot,
    parcels: List[Parcel],
    matrix: TravelTimeMatrix,
    weights: Optional[OptimizationWeights] = None,
) -> RouteEvaluation:
    """Construct a feasible baseline route respecting time windows and shift limits.

    Algorithm:
      1. Validate all parcel windows and parameters.
      2. Sort parcels by earliest deadline + window midpoint to seed insertion order.
      3. Greedily insert each parcel at the position minimizing weighted objective J
         (with zero route-change penalty during initial construction), breaking ties
         by minimal travel time increase and maximum deadline feasibility.
      4. Apply an improving 2-opt local polish pass on the initial route.
    """
    if not parcels:
        return evaluate_route([], depot, {}, matrix, weights, use_baseline_times=True)

    for parcel in parcels:
        parcel.validate()

    cfg = weights or OptimizationWeights()
    parcels_by_id: Dict[str, Parcel] = {p.parcel_id: p for p in parcels}

    # Order parcels by deadline urgency & window start so tight windows anchor the route
    ordered_candidates = sorted(
        parcels,
        key=lambda p: (p.time_window_end, p.time_window_start, -p.late_delivery_penalty, p.parcel_id),
    )

    route: List[str] = []
    for candidate in ordered_candidates:
        best_pos = 0
        best_cost = math.inf

        for pos in range(len(route) + 1):
            trial = route[:pos] + [candidate.parcel_id] + route[pos:]
            ev = evaluate_route(
                trial,
                depot,
                parcels_by_id,
                matrix,
                weights=cfg,
                use_baseline_times=True,
            )
            # Heavily discourage infeasible shift or late arrivals during initial construction
            infeasibility_penalty = 0.0 if ev.is_feasible else 100000.0
            cost = ev.objective_score + infeasibility_penalty
            if cost < best_cost:
                best_cost = cost
                best_pos = pos

        route.insert(best_pos, candidate.parcel_id)

    # Local 2-opt polish under baseline travel times
    best_eval = evaluate_route(
        route, depot, parcels_by_id, matrix, weights=cfg, use_baseline_times=True
    )
    improved = True
    while improved and len(route) >= 4:
        improved = False
        for i in range(len(route) - 1):
            for j in range(i + 2, len(route)):
                candidate_route = route[:i] + list(reversed(route[i : j + 1])) + route[j + 1 :]
                cand_eval = evaluate_route(
                    candidate_route,
                    depot,
                    parcels_by_id,
                    matrix,
                    weights=cfg,
                    use_baseline_times=True,
                )
                if (cand_eval.is_feasible and not best_eval.is_feasible) or (
                    cand_eval.is_feasible == best_eval.is_feasible
                    and cand_eval.objective_score < best_eval.objective_score - 1e-6
                ):
                    route = candidate_route
                    best_eval = cand_eval
                    improved = True
                    break
            if improved:
                break

    return best_eval
