"""Dynamic deadline-aware route optimizer with local search and explainability."""

from __future__ import annotations

import math
import uuid
from typing import Dict, List, Optional, Tuple

from app.optimization.eta_calculator import evaluate_route
from app.optimization.models import (
    Depot,
    OptimizationDecision,
    OptimizationWeights,
    Parcel,
    ParcelPriorityScore,
    RouteEvaluation,
    StabilityAssessment,
)
from app.optimization.priority_engine import score_remaining_parcels
from app.optimization.route_stability import assess_route_stability, compute_route_changes
from app.optimization.travel_time import TravelTimeMatrix


def _score_candidate(
    candidate_mutable: List[str],
    baseline_mutable: List[str],
    unreachable_mutable: List[str],
    current_destination: Optional[str],
    completed_stops: List[str],
    depot: Depot,
    parcels_by_id: Dict[str, Parcel],
    matrix: TravelTimeMatrix,
    weights: OptimizationWeights,
    current_node_id: str,
    current_time_min: float,
) -> Tuple[RouteEvaluation, float]:
    """Evaluate a mutable tail sequence with exact objective J including route changes."""
    remaining_seq = (
        ([current_destination] if current_destination else [])
        + candidate_mutable
        + unreachable_mutable
    )
    changed_count, _ = compute_route_changes(
        baseline_mutable, candidate_mutable + unreachable_mutable
    )
    ev = evaluate_route(
        route_sequence=remaining_seq,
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
    # Only shift-end violations (not isolated road closures already pushed to tail) penalize search feasibility
    shift_violations = any(not s.is_within_shift and s.is_reachable for s in ev.stop_etas)
    penalty_guard = 100000.0 if shift_violations else 0.0
    return ev, ev.objective_score + penalty_guard


def _local_search_improve(
    seed: List[str],
    baseline_mutable: List[str],
    unreachable_mutable: List[str],
    current_destination: Optional[str],
    completed_stops: List[str],
    depot: Depot,
    parcels_by_id: Dict[str, Parcel],
    matrix: TravelTimeMatrix,
    weights: OptimizationWeights,
    current_node_id: str,
    current_time_min: float,
    max_passes: int = 8,
) -> Tuple[List[str], RouteEvaluation, float]:
    """Run Or-opt (single-stop relocation) + 2-opt local search minimizing J."""
    best_seq = list(seed)
    best_eval, best_cost = _score_candidate(
        best_seq,
        baseline_mutable,
        unreachable_mutable,
        current_destination,
        completed_stops,
        depot,
        parcels_by_id,
        matrix,
        weights,
        current_node_id,
        current_time_min,
    )

    if len(best_seq) < 2:
        return best_seq, best_eval, best_cost

    for _ in range(max_passes):
        improved = False

        # 1. Or-opt: relocate single parcel to a better index (rescues urgent/late stops)
        n = len(best_seq)
        for i in range(n):
            item = best_seq[i]
            without = best_seq[:i] + best_seq[i + 1 :]
            for j in range(n):
                if j == i:
                    continue
                trial = without[:j] + [item] + without[j:]
                trial_eval, trial_cost = _score_candidate(
                    trial,
                    baseline_mutable,
                    unreachable_mutable,
                    current_destination,
                    completed_stops,
                    depot,
                    parcels_by_id,
                    matrix,
                    weights,
                    current_node_id,
                    current_time_min,
                )
                if trial_cost < best_cost - 1e-6:
                    best_seq = trial
                    best_eval = trial_eval
                    best_cost = trial_cost
                    improved = True
                    break
            if improved:
                break

        if improved:
            continue

        # 2. 2-opt segment reversal
        for i in range(n - 1):
            for j in range(i + 2, n):
                trial = best_seq[:i] + list(reversed(best_seq[i : j + 1])) + best_seq[j + 1 :]
                trial_eval, trial_cost = _score_candidate(
                    trial,
                    baseline_mutable,
                    unreachable_mutable,
                    current_destination,
                    completed_stops,
                    depot,
                    parcels_by_id,
                    matrix,
                    weights,
                    current_node_id,
                    current_time_min,
                )
                if trial_cost < best_cost - 1e-6:
                    best_seq = trial
                    best_eval = trial_eval
                    best_cost = trial_cost
                    improved = True
                    break
            if improved:
                break

        if not improved:
            break

    return best_seq, best_eval, best_cost


def _greedy_insertion_seed(
    ordered_ids: List[str],
    baseline_mutable: List[str],
    unreachable_mutable: List[str],
    current_destination: Optional[str],
    completed_stops: List[str],
    depot: Depot,
    parcels_by_id: Dict[str, Parcel],
    matrix: TravelTimeMatrix,
    weights: OptimizationWeights,
    current_node_id: str,
    current_time_min: float,
) -> List[str]:
    """Build a candidate tail sequence via incremental objective-minimizing insertion."""
    seq: List[str] = []
    for pid in ordered_ids:
        best_pos = len(seq)
        best_cost = math.inf
        for pos in range(len(seq) + 1):
            trial = seq[:pos] + [pid] + seq[pos:]
            # During partial construction, evaluate only the partial tail without change penalty
            partial_rem = ([current_destination] if current_destination else []) + trial
            ev = evaluate_route(
                route_sequence=partial_rem,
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
            if ev.objective_score < best_cost:
                best_cost = ev.objective_score
                best_pos = pos
        seq.insert(best_pos, pid)
    return seq


def _build_factual_explanations(
    previous_eval: RouteEvaluation,
    final_eval: RouteEvaluation,
    proposed_eval: RouteEvaluation,
    stability: StabilityAssessment,
    priority_ranking: List[ParcelPriorityScore],
    completed_stops: List[str],
    current_destination: Optional[str],
) -> List[str]:
    """Generate transparent, numbers-backed explanations from real engine outputs."""
    explanations: List[str] = []

    if completed_stops:
        explanations.append(
            f"Preserved {len(completed_stops)} completed deliveries ({', '.join(completed_stops[:4])}"
            f"{'...' if len(completed_stops) > 4 else ''}) untouched."
        )
    if current_destination:
        explanations.append(
            f"Locked current in-transit destination {current_destination} as immediate next stop."
        )

    prev_etas = {s.parcel_id: s for s in previous_eval.stop_etas}
    prop_etas = {s.parcel_id: s for s in proposed_eval.stop_etas}

    if stability.accepted:
        rescued = 0
        for pid, p_eta in prop_etas.items():
            old_eta = prev_etas.get(pid)
            if old_eta and old_eta.lateness_minutes > 0 and p_eta.lateness_minutes == 0:
                rescued += 1

        penalty_saved = round(
            previous_eval.total_late_penalty - final_eval.total_late_penalty, 1
        )
        time_delta = round(
            final_eval.total_travel_time - previous_eval.total_travel_time, 1
        )
        explanations.append(
            f"Accepted revised sequence ({stability.changed_stops_count} stops adjusted): "
            f"reduced late penalty by {penalty_saved:.1f} units, rescued {rescued} deadline(s), "
            f"with travel time delta {time_delta:+.1f} min and net objective improvement "
            f"{stability.net_improvement:.1f}."
        )

        # Highlight top 3 meaningful parcel moves with actual metrics
        for move in stability.moved_parcels[:3]:
            pid = str(move["parcel_id"])
            old_pos = int(move["previous_position"]) + 1
            new_pos = int(move["proposed_position"]) + 1
            old_s = prev_etas.get(pid)
            new_s = prop_etas.get(pid)
            if old_s and new_s:
                direction = "ahead to" if new_pos < old_pos else "later to"
                explanations.append(
                    f"Parcel {pid} moved {direction} remaining slot #{new_pos} (from #{old_pos}): "
                    f"predicted arrival changed from {old_s.arrival_time:.1f}m to {new_s.arrival_time:.1f}m "
                    f"(deadline {new_s.time_window_end:.1f}m, penalty delta "
                    f"{new_s.penalty_incurred - old_s.penalty_incurred:+.1f})."
                )
    else:
        explanations.append(stability.reason)

    if final_eval.unreachable_parcel_ids:
        explanations.append(
            f"Unreachable due to road closure: {', '.join(final_eval.unreachable_parcel_ids)}. "
            "Isolated at route tail so reachable deliveries remain unaffected."
        )

    if priority_ranking:
        top = priority_ranking[0]
        explanations.append(
            f"Highest priority parcel: {top.parcel_id} (score {top.total_score:.1f}: "
            f"urgency {top.urgency_component:.1f}, delay {top.delay_component:.1f}, "
            f"penalty {top.penalty_component:.1f})."
        )

    return explanations


def optimize_remaining_route(
    current_full_route: List[str],
    completed_stops: List[str],
    current_destination: Optional[str],
    current_node_id: str,
    current_time_min: float,
    depot: Depot,
    parcels_by_id: Dict[str, Parcel],
    matrix: TravelTimeMatrix,
    weights: Optional[OptimizationWeights] = None,
    trigger_reason: str = "Manual optimization trigger",
) -> OptimizationDecision:
    """Dynamically replan remaining stops while enforcing invariants and stability."""
    cfg = weights or OptimizationWeights()
    completed_count = len(completed_stops)

    prev_remaining = current_full_route[completed_count:]
    previous_eval = evaluate_route(
        route_sequence=prev_remaining,
        depot=depot,
        parcels_by_id=parcels_by_id,
        matrix=matrix,
        weights=cfg,
        start_node_id=current_node_id,
        start_time_min=current_time_min,
        use_baseline_times=False,
        route_change_count=0,
        completed_prefix=completed_stops,
    )

    locked_prefix = list(completed_stops) + (
        [current_destination] if current_destination else []
    )
    anchor_count = len(locked_prefix)
    baseline_mutable = current_full_route[anchor_count:]

    # Partition unreachable stops cleanly to the tail
    reachable_mutable = [
        pid for pid in baseline_mutable if pid not in matrix.blocked_parcels
    ]
    unreachable_mutable = [
        pid for pid in baseline_mutable if pid in matrix.blocked_parcels
    ]

    remaining_parcel_objs = [
        parcels_by_id[pid] for pid in prev_remaining if pid in parcels_by_id
    ]
    priority_ranking = score_remaining_parcels(
        remaining_parcels=remaining_parcel_objs,
        current_evaluation=previous_eval,
        current_node_id=current_node_id,
        current_time_min=current_time_min,
        depot=depot,
        matrix=matrix,
    )
    priority_order = [
        s.parcel_id for s in priority_ranking if s.parcel_id in set(reachable_mutable)
    ]

    if not reachable_mutable:
        proposed_full_route = locked_prefix + unreachable_mutable
        proposed_eval_raw = evaluate_route(
            route_sequence=proposed_full_route[completed_count:],
            depot=depot,
            parcels_by_id=parcels_by_id,
            matrix=matrix,
            weights=cfg,
            start_node_id=current_node_id,
            start_time_min=current_time_min,
            use_baseline_times=False,
            route_change_count=0,
            completed_prefix=completed_stops,
        )
        stability = assess_route_stability(
            previous_full_route=current_full_route,
            proposed_full_route=proposed_full_route,
            completed_stops=completed_stops,
            current_destination=current_destination,
            previous_eval=previous_eval,
            proposed_eval_no_change_cost=proposed_eval_raw,
            weights=cfg,
        )
        final_route = proposed_full_route if stability.accepted else list(current_full_route)
        final_eval = proposed_eval_raw if stability.accepted else previous_eval
        explanations = _build_factual_explanations(
            previous_eval,
            final_eval,
            proposed_eval_raw,
            stability,
            priority_ranking,
            completed_stops,
            current_destination,
        )
        return OptimizationDecision(
            decision_id=f"OPT-{uuid.uuid4().hex[:8].upper()}",
            timestamp_min=current_time_min,
            trigger_reason=trigger_reason,
            previous_route=list(current_full_route),
            proposed_route=proposed_full_route,
            final_route=final_route,
            previous_evaluation=previous_eval,
            proposed_evaluation=proposed_eval_raw,
            final_evaluation=final_eval,
            stability=stability,
            priority_ranking=priority_ranking,
            explanations=explanations,
            accepted=stability.accepted,
        )

    # Generate diverse candidate seeds
    edd_order = sorted(
        reachable_mutable,
        key=lambda pid: (
            parcels_by_id[pid].time_window_end,
            -parcels_by_id[pid].late_delivery_penalty,
            pid,
        ),
    )
    penalty_order = sorted(
        reachable_mutable,
        key=lambda pid: (
            -parcels_by_id[pid].late_delivery_penalty,
            parcels_by_id[pid].time_window_end,
            pid,
        ),
    )

    seeds: List[List[str]] = [
        list(reachable_mutable),
        priority_order,
        _greedy_insertion_seed(
            edd_order,
            baseline_mutable,
            unreachable_mutable,
            current_destination,
            completed_stops,
            depot,
            parcels_by_id,
            matrix,
            cfg,
            current_node_id,
            current_time_min,
        ),
        _greedy_insertion_seed(
            penalty_order,
            baseline_mutable,
            unreachable_mutable,
            current_destination,
            completed_stops,
            depot,
            parcels_by_id,
            matrix,
            cfg,
            current_node_id,
            current_time_min,
        ),
    ]

    best_seq = list(reachable_mutable)
    best_cost = math.inf

    for seed in seeds:
        cand_seq, _, cand_cost = _local_search_improve(
            seed=seed,
            baseline_mutable=baseline_mutable,
            unreachable_mutable=unreachable_mutable,
            current_destination=current_destination,
            completed_stops=completed_stops,
            depot=depot,
            parcels_by_id=parcels_by_id,
            matrix=matrix,
            weights=cfg,
            current_node_id=current_node_id,
            current_time_min=current_time_min,
        )
        if cand_cost < best_cost:
            best_cost = cand_cost
            best_seq = cand_seq

    # If stability-penalized search kept the baseline unchanged, also surface the best
    # raw-objective candidate (gamma=0) so Route Stability Intelligence can demonstrate
    # why minor gains are rejected when route-change cost exceeds the benefit.
    if best_seq == reachable_mutable and matrix.affected_segments:
        raw_weights = OptimizationWeights(
            alpha_late_penalty=cfg.alpha_late_penalty,
            beta_travel_time=cfg.beta_travel_time,
            gamma_route_change=0.0,
            lateness_per_min_penalty=cfg.lateness_per_min_penalty,
            risk_threshold_min=cfg.risk_threshold_min,
            min_net_improvement=cfg.min_net_improvement,
        )
        raw_seq, _, raw_cost = _local_search_improve(
            seed=list(reachable_mutable),
            baseline_mutable=baseline_mutable,
            unreachable_mutable=unreachable_mutable,
            current_destination=current_destination,
            completed_stops=completed_stops,
            depot=depot,
            parcels_by_id=parcels_by_id,
            matrix=matrix,
            weights=raw_weights,
            current_node_id=current_node_id,
            current_time_min=current_time_min,
        )
        if raw_seq != reachable_mutable and raw_cost < previous_eval.objective_score - 1e-3:
            best_seq = raw_seq

    proposed_full_route = locked_prefix + best_seq + unreachable_mutable

    # Evaluate raw proposed objective (without route_change_count) for transparent stability breakdown
    proposed_eval_raw = evaluate_route(
        route_sequence=proposed_full_route[completed_count:],
        depot=depot,
        parcels_by_id=parcels_by_id,
        matrix=matrix,
        weights=cfg,
        start_node_id=current_node_id,
        start_time_min=current_time_min,
        use_baseline_times=False,
        route_change_count=0,
        completed_prefix=completed_stops,
    )

    stability = assess_route_stability(
        previous_full_route=current_full_route,
        proposed_full_route=proposed_full_route,
        completed_stops=completed_stops,
        current_destination=current_destination,
        previous_eval=previous_eval,
        proposed_eval_no_change_cost=proposed_eval_raw,
        weights=cfg,
    )

    if stability.accepted:
        final_route = proposed_full_route
        final_eval = evaluate_route(
            route_sequence=final_route[completed_count:],
            depot=depot,
            parcels_by_id=parcels_by_id,
            matrix=matrix,
            weights=cfg,
            start_node_id=current_node_id,
            start_time_min=current_time_min,
            use_baseline_times=False,
            route_change_count=stability.changed_stops_count,
            completed_prefix=completed_stops,
        )
    else:
        final_route = list(current_full_route)
        final_eval = previous_eval

    explanations = _build_factual_explanations(
        previous_eval=previous_eval,
        final_eval=final_eval,
        proposed_eval=proposed_eval_raw,
        stability=stability,
        priority_ranking=priority_ranking,
        completed_stops=completed_stops,
        current_destination=current_destination,
    )

    return OptimizationDecision(
        decision_id=f"OPT-{uuid.uuid4().hex[:8].upper()}",
        timestamp_min=current_time_min,
        trigger_reason=trigger_reason,
        previous_route=list(current_full_route),
        proposed_route=proposed_full_route,
        final_route=final_route,
        previous_evaluation=previous_eval,
        proposed_evaluation=proposed_eval_raw,
        final_evaluation=final_eval,
        stability=stability,
        priority_ranking=priority_ranking,
        explanations=explanations,
        accepted=stability.accepted,
    )
