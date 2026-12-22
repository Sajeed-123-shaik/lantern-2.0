"""Three-way performance comparison metrics engine for Lantern 2.0."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List

from app.optimization.eta_calculator import evaluate_route
from app.optimization.models import Depot, OptimizationWeights, Parcel, RouteEvaluation
from app.optimization.route_stability import compute_route_changes
from app.optimization.travel_time import TravelTimeMatrix


@dataclass
class PlanMetrics:
    plan_name: str
    on_time_count: int
    late_count: int
    unreachable_count: int
    on_time_percentage: float
    total_travel_time: float
    total_travel_distance_km: float
    total_delay_penalty: float
    total_delay_minutes: float
    route_modifications: int
    affected_customers: int
    notifications_generated: int
    objective_score: float


@dataclass
class ComparisonReport:
    original_baseline_plan: PlanMetrics
    disrupted_original_plan: PlanMetrics
    lantern_optimized_plan: PlanMetrics
    on_time_delta_vs_disrupted: int
    penalty_delta_vs_disrupted: float
    travel_time_delta_vs_disrupted: float
    honest_assessment: str


def _to_plan_metrics(
    name: str,
    evaluation: RouteEvaluation,
    route_modifications: int,
    affected_customers: int,
    notifications_generated: int,
) -> PlanMetrics:
    total = max(1, len(evaluation.stop_etas))
    on_time_actual = sum(1 for s in evaluation.stop_etas if s.is_feasible_window)
    late_actual = len(evaluation.stop_etas) - on_time_actual
    unreachable_actual = len(evaluation.unreachable_parcel_ids)
    pct = round((on_time_actual / float(total)) * 100.0, 2)

    return PlanMetrics(
        plan_name=name,
        on_time_count=on_time_actual,
        late_count=late_actual,
        unreachable_count=unreachable_actual,
        on_time_percentage=pct,
        total_travel_time=round(evaluation.total_travel_time, 2),
        total_travel_distance_km=round(evaluation.total_travel_distance_km, 2),
        total_delay_penalty=round(evaluation.total_late_penalty, 2),
        total_delay_minutes=round(evaluation.total_delay_minutes, 2),
        route_modifications=route_modifications,
        affected_customers=affected_customers,
        notifications_generated=notifications_generated,
        objective_score=round(evaluation.objective_score, 2),
    )


def compute_performance_comparison(
    original_full_route: List[str],
    optimized_full_route: List[str],
    completed_stops: List[str],
    current_node_id: str,
    current_time_min: float,
    depot: Depot,
    parcels_by_id: Dict[str, Parcel],
    matrix: TravelTimeMatrix,
    weights: OptimizationWeights,
    notifications_count: int = 0,
) -> ComparisonReport:
    """Compare Original Plan (normal), Disrupted Original Plan, and Lantern Optimized Plan."""
    completed_count = len(completed_stops)
    orig_rem = original_full_route[completed_count:]
    opt_rem = optimized_full_route[completed_count:]

    # 1. Original plan evaluated under baseline normal travel times
    orig_normal_eval = evaluate_route(
        route_sequence=orig_rem,
        depot=depot,
        parcels_by_id=parcels_by_id,
        matrix=matrix,
        weights=weights,
        start_node_id=current_node_id,
        start_time_min=current_time_min,
        use_baseline_times=True,
        route_change_count=0,
        completed_prefix=completed_stops,
    )

    # 2. Disrupted original plan evaluated under current active disruptions
    orig_disrupted_eval = evaluate_route(
        route_sequence=orig_rem,
        depot=depot,
        parcels_by_id=parcels_by_id,
        matrix=matrix,
        weights=weights,
        start_node_id=current_node_id,
        start_time_min=current_time_min,
        use_baseline_times=False,
        route_change_count=0,
        completed_prefix=completed_stops,
    )

    # 3. Lantern optimized plan evaluated under current active disruptions
    changed_count, _ = compute_route_changes(orig_rem, opt_rem)
    opt_eval = evaluate_route(
        route_sequence=opt_rem,
        depot=depot,
        parcels_by_id=parcels_by_id,
        matrix=matrix,
        weights=weights,
        start_node_id=current_node_id,
        start_time_min=current_time_min,
        use_baseline_times=False,
        route_change_count=changed_count,
        completed_prefix=completed_stops,
    )

    orig_eta_map = {s.parcel_id: s for s in orig_normal_eval.stop_etas}
    disrupted_affected = sum(
        1
        for s in orig_disrupted_eval.stop_etas
        if abs(s.arrival_time - orig_eta_map[s.parcel_id].arrival_time) >= 3.0
        or not s.is_feasible_window
    )
    opt_affected = sum(
        1
        for s in opt_eval.stop_etas
        if abs(s.arrival_time - orig_eta_map[s.parcel_id].arrival_time) >= 3.0
        or not s.is_feasible_window
    )

    m_orig = _to_plan_metrics(
        "Original Plan (Normal Conditions)",
        orig_normal_eval,
        route_modifications=0,
        affected_customers=0,
        notifications_generated=0,
    )
    m_disrupted = _to_plan_metrics(
        "Disrupted Original Plan",
        orig_disrupted_eval,
        route_modifications=0,
        affected_customers=disrupted_affected,
        notifications_generated=0,
    )
    m_opt = _to_plan_metrics(
        "Lantern Optimized Plan",
        opt_eval,
        route_modifications=changed_count,
        affected_customers=opt_affected,
        notifications_generated=notifications_count,
    )

    on_time_delta = m_opt.on_time_count - m_disrupted.on_time_count
    penalty_delta = round(m_opt.total_delay_penalty - m_disrupted.total_delay_penalty, 2)
    travel_delta = round(m_opt.total_travel_time - m_disrupted.total_travel_time, 2)

    if changed_count == 0:
        assessment = (
            "Route Stability retained the existing sequence because no alternative sequence "
            "justified disruption cost."
        )
    elif penalty_delta < 0 or on_time_delta > 0:
        assessment = (
            f"Lantern improved disrupted operations: {on_time_delta:+d} on-time deliveries, "
            f"{penalty_delta:+.1f} late penalty delta, {travel_delta:+.1f} min travel delta across "
            f"{changed_count} route adjustment(s)."
        )
    elif penalty_delta > 0 or on_time_delta < 0:
        assessment = (
            f"Honest trade-off report: Lantern's candidate scored {penalty_delta:+.1f} penalty delta "
            f"and {on_time_delta:+d} on-time delta due to severe network constraints."
        )
    else:
        assessment = "Lantern matched the disrupted plan's penalty with adjusted stop ordering."

    return ComparisonReport(
        original_baseline_plan=m_orig,
        disrupted_original_plan=m_disrupted,
        lantern_optimized_plan=m_opt,
        on_time_delta_vs_disrupted=on_time_delta,
        penalty_delta_vs_disrupted=penalty_delta,
        travel_time_delta_vs_disrupted=travel_delta,
        honest_assessment=assessment,
    )
