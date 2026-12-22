"""Service layer bridging the Python simulation engine, Pydantic API schemas, and AWS."""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional

from app.integrations.aws_adapter import AWSIntegrationManager
from app.models.schemas import (
    AWSServiceStatusSchema,
    AffectedSegmentSchema,
    ComparisonReportSchema,
    CorridorSchema,
    CustomerNotificationSchema,
    DepotSchema,
    DisruptionEventSchema,
    OperationalAlertSchema,
    OptimizationDecisionSchema,
    ParcelDetailSchema,
    PlanMetricsSchema,
    PriorityScoreSchema,
    RouteEvaluationSchema,
    SimulationStateSchema,
    SimulationSummarySchema,
    StabilityAssessmentSchema,
    StopETASchema,
    WeightsSchema,
)
from app.optimization.models import (
    OptimizationDecision,
    OptimizationWeights,
    ParcelPriorityScore,
    RouteEvaluation,
    StopETA,
)
from app.optimization.performance_metrics import PlanMetrics
from app.services.notification_service import format_clock, generate_notifications_for_engine
from app.simulation.simulation_engine import (
    CustomerNotification,
    LanternSimulationEngine,
    SCENARIO_PRESETS,
)


def _finite_or_none(value: Optional[float]) -> Optional[float]:
    if value is None or math.isinf(value) or math.isnan(value):
        return None
    return round(value, 3)


def _map_stop_eta(stop: StopETA) -> StopETASchema:
    return StopETASchema(
        parcel_id=stop.parcel_id,
        sequence_index=stop.sequence_index,
        arrival_time=_finite_or_none(stop.arrival_time),
        arrival_clock=format_clock(stop.arrival_time),
        waiting_time=round(stop.waiting_time, 3),
        departure_time=_finite_or_none(stop.departure_time),
        time_window_start=stop.time_window_start,
        time_window_end=stop.time_window_end,
        lateness_minutes=_finite_or_none(stop.lateness_minutes),
        slack_minutes=_finite_or_none(stop.slack_minutes),
        is_feasible_window=stop.is_feasible_window,
        is_within_shift=stop.is_within_shift,
        is_reachable=stop.is_reachable,
        penalty_incurred=round(stop.penalty_incurred, 2),
        risk_level=stop.risk_level,
    )


def _map_route_evaluation(ev: RouteEvaluation) -> RouteEvaluationSchema:
    return RouteEvaluationSchema(
        route_sequence=list(ev.route_sequence),
        stop_etas=[_map_stop_eta(s) for s in ev.stop_etas],
        total_travel_time=round(ev.total_travel_time, 2),
        total_travel_distance_km=round(ev.total_travel_distance_km, 2),
        total_waiting_time=round(ev.total_waiting_time, 2),
        total_late_penalty=round(ev.total_late_penalty, 2),
        total_delay_minutes=round(ev.total_delay_minutes, 2),
        on_time_count=ev.on_time_count,
        at_risk_count=ev.at_risk_count,
        likely_to_miss_count=ev.likely_to_miss_count,
        unreachable_parcel_ids=list(ev.unreachable_parcel_ids),
        is_feasible=ev.is_feasible,
        infeasibility_reasons=list(ev.infeasibility_reasons),
        objective_score=round(ev.objective_score, 2),
    )


def _map_priority(p: ParcelPriorityScore) -> PriorityScoreSchema:
    return PriorityScoreSchema(
        parcel_id=p.parcel_id,
        total_score=p.total_score,
        urgency_component=p.urgency_component,
        delay_component=p.delay_component,
        penalty_component=p.penalty_component,
        travel_efficiency_component=p.travel_efficiency_component,
        feasibility_component=p.feasibility_component,
        predicted_arrival=_finite_or_none(p.predicted_arrival),
        time_window_end=p.time_window_end,
        expected_delay=_finite_or_none(p.expected_delay),
        is_feasible=p.is_feasible,
        explanation=p.explanation,
    )


def _map_decision(dec: OptimizationDecision) -> OptimizationDecisionSchema:
    return OptimizationDecisionSchema(
        decision_id=dec.decision_id,
        timestamp_min=dec.timestamp_min,
        timestamp_clock=format_clock(dec.timestamp_min),
        trigger_reason=dec.trigger_reason,
        previous_route=list(dec.previous_route),
        proposed_route=list(dec.proposed_route),
        final_route=list(dec.final_route),
        previous_evaluation=_map_route_evaluation(dec.previous_evaluation),
        proposed_evaluation=_map_route_evaluation(dec.proposed_evaluation),
        final_evaluation=_map_route_evaluation(dec.final_evaluation),
        stability=StabilityAssessmentSchema(
            previous_remaining_route=list(dec.stability.previous_remaining_route),
            proposed_remaining_route=list(dec.stability.proposed_remaining_route),
            completed_stops=list(dec.stability.completed_stops),
            current_destination=dec.stability.current_destination,
            changed_stops_count=dec.stability.changed_stops_count,
            moved_parcels=list(dec.stability.moved_parcels),
            previous_objective=dec.stability.previous_objective,
            proposed_objective_without_change_cost=dec.stability.proposed_objective_without_change_cost,
            proposed_objective_with_change_cost=dec.stability.proposed_objective_with_change_cost,
            net_improvement=dec.stability.net_improvement,
            route_change_penalty=dec.stability.route_change_penalty,
            accepted=dec.stability.accepted,
            reason=dec.stability.reason,
        ),
        priority_ranking=[_map_priority(p) for p in dec.priority_ranking],
        explanations=list(dec.explanations),
        accepted=dec.accepted,
    )


def _map_notification(n: CustomerNotification) -> CustomerNotificationSchema:
    return CustomerNotificationSchema(
        notification_id=n.notification_id,
        parcel_id=n.parcel_id,
        customer_name=n.customer_name,
        previous_eta_min=_finite_or_none(n.previous_eta_min),
        previous_eta_clock=format_clock(n.previous_eta_min),
        updated_eta_min=_finite_or_none(n.updated_eta_min),
        updated_eta_clock=format_clock(n.updated_eta_min),
        reason=n.reason,
        message=n.message,
        generator_mode=n.generator_mode,
        delivery_status=n.delivery_status,
        created_at_min=n.created_at_min,
    )


def _map_plan_metrics(m: PlanMetrics) -> PlanMetricsSchema:
    return PlanMetricsSchema(
        plan_name=m.plan_name,
        on_time_count=m.on_time_count,
        late_count=m.late_count,
        unreachable_count=m.unreachable_count,
        on_time_percentage=m.on_time_percentage,
        total_travel_time=m.total_travel_time,
        total_travel_distance_km=m.total_travel_distance_km,
        total_delay_penalty=m.total_delay_penalty,
        total_delay_minutes=m.total_delay_minutes,
        route_modifications=m.route_modifications,
        affected_customers=m.affected_customers,
        notifications_generated=m.notifications_generated,
        objective_score=m.objective_score,
    )


class LanternServiceContainer:
    """Singleton state and service coordinator for the FastAPI process."""

    def __init__(self) -> None:
        self.engine = LanternSimulationEngine()
        self.aws = AWSIntegrationManager()

    def build_parcel_details(
        self, engine: Optional[LanternSimulationEngine] = None
    ) -> List[ParcelDetailSchema]:
        eng = engine or self.engine
        cur_eta_map = {s.parcel_id: s for s in eng.current_evaluation.stop_etas}
        base_eta_map = {s.parcel_id: s for s in eng.baseline_evaluation.stop_etas}
        route_pos = {pid: idx + 1 for idx, pid in enumerate(eng.current_route)}
        orig_pos = {pid: idx + 1 for idx, pid in enumerate(eng.original_route)}
        priority_map = {p.parcel_id: p for p in eng.get_priority_scores()}

        details: List[ParcelDetailSchema] = []
        for parcel in eng.parcels:
            cur_s = cur_eta_map.get(parcel.parcel_id)
            base_s = base_eta_map.get(parcel.parcel_id)
            prio = priority_map.get(parcel.parcel_id)

            details.append(
                ParcelDetailSchema(
                    parcel_id=parcel.parcel_id,
                    latitude=parcel.latitude,
                    longitude=parcel.longitude,
                    x_km=parcel.x_km,
                    y_km=parcel.y_km,
                    zone=parcel.zone,
                    address_label=parcel.address_label,
                    customer_name=parcel.customer_name,
                    time_window_start=parcel.time_window_start,
                    time_window_end=parcel.time_window_end,
                    window_start_clock=format_clock(parcel.time_window_start),
                    window_end_clock=format_clock(parcel.time_window_end),
                    service_time=parcel.service_time,
                    delivery_priority=parcel.delivery_priority,
                    late_delivery_penalty=parcel.late_delivery_penalty,
                    delivery_status=parcel.delivery_status,
                    weight_kg=parcel.weight_kg,
                    route_position=route_pos.get(parcel.parcel_id),
                    original_route_position=orig_pos.get(parcel.parcel_id),
                    predicted_arrival_min=_finite_or_none(cur_s.arrival_time) if cur_s else None,
                    predicted_arrival_clock=format_clock(cur_s.arrival_time) if cur_s else "COMPLETED",
                    baseline_arrival_min=_finite_or_none(base_s.arrival_time) if base_s else None,
                    waiting_time_min=round(cur_s.waiting_time, 2) if cur_s else None,
                    departure_time_min=_finite_or_none(cur_s.departure_time) if cur_s else None,
                    lateness_minutes=_finite_or_none(cur_s.lateness_minutes) if cur_s else None,
                    slack_minutes=_finite_or_none(cur_s.slack_minutes) if cur_s else None,
                    risk_level=cur_s.risk_level if cur_s else None,
                    priority_score=prio.total_score if prio else None,
                    priority_breakdown=(
                        {
                            "urgency": prio.urgency_component,
                            "delay": prio.delay_component,
                            "penalty": prio.penalty_component,
                            "travel_efficiency": prio.travel_efficiency_component,
                            "feasibility": prio.feasibility_component,
                            "explanation": prio.explanation,
                        }
                        if prio
                        else None
                    ),
                )
            )
        return details

    def get_simulation_state(
        self, engine: Optional[LanternSimulationEngine] = None
    ) -> SimulationStateSchema:
        eng = engine or self.engine
        ev = eng.current_evaluation
        prios = eng.get_priority_scores()
        alerts = eng.get_operational_alerts()
        latest_dec = eng.decision_history[-1] if eng.decision_history else None

        return SimulationStateSchema(
            scenario_id=eng.scenario_id,
            is_simulated_data=True,
            shift_start_label="08:00",
            current_time_min=round(eng.current_time_min, 2),
            current_clock=format_clock(eng.current_time_min),
            courier_position={
                "node_id": eng.current_node_id,
                "x_km": eng.courier_x_km,
                "y_km": eng.courier_y_km,
                "latitude": eng.courier_lat,
                "longitude": eng.courier_lon,
            },
            depot=DepotSchema(
                depot_id=eng.depot.depot_id,
                name=eng.depot.name,
                latitude=eng.depot.latitude,
                longitude=eng.depot.longitude,
                x_km=eng.depot.x_km,
                y_km=eng.depot.y_km,
                zone=eng.depot.zone,
                shift_start_min=eng.depot.shift_start_min,
                max_shift_min=eng.depot.max_shift_min,
            ),
            corridors=[
                CorridorSchema(
                    corridor_id=c.corridor_id,
                    name=c.name,
                    x_min=c.x_min,
                    x_max=c.x_max,
                    y_min=c.y_min,
                    y_max=c.y_max,
                    base_speed_kmh=c.base_speed_kmh,
                    coordinates=c.coordinates,
                )
                for c in eng.corridors
            ],
            summary=SimulationSummarySchema(
                total_parcels=len(eng.parcels),
                completed_deliveries=len(eng.completed_stops),
                remaining_deliveries=len(eng.parcels) - len(eng.completed_stops),
                on_track_parcels=ev.on_time_count,
                at_risk_parcels=ev.at_risk_count,
                likely_to_miss_parcels=ev.likely_to_miss_count,
                unreachable_parcels=len(ev.unreachable_parcel_ids),
                disruption_level=eng.get_disruption_level(),
            ),
            original_route=list(eng.original_route),
            current_route=list(eng.current_route),
            completed_stops=list(eng.completed_stops),
            current_destination=eng.current_destination,
            active_disruptions=[
                DisruptionEventSchema(
                    event_id=d.event_id,
                    disruption_type=d.disruption_type,
                    affected_corridors=list(d.affected_corridors),
                    speed_multiplier=d.speed_multiplier,
                    description=d.description,
                    injected_at_min=d.injected_at_min,
                    blocked_parcel_ids=list(d.blocked_parcel_ids),
                )
                for d in eng.active_disruptions
            ],
            affected_segments=[
                AffectedSegmentSchema(
                    corridor_id=s.corridor_id,
                    corridor_name=s.corridor_name,
                    disruption_type=s.disruption_type,
                    travel_time_multiplier=s.travel_time_multiplier,
                    severity_label=s.severity_label,
                )
                for s in eng.matrix.affected_segments
            ],
            current_evaluation=_map_route_evaluation(ev),
            baseline_evaluation=_map_route_evaluation(eng.baseline_evaluation),
            parcels=self.build_parcel_details(eng),
            priority_ranking=[_map_priority(p) for p in prios],
            alerts=[
                OperationalAlertSchema(
                    alert_id=a.alert_id,
                    severity=a.severity,
                    title=a.title,
                    message=a.message,
                    timestamp_min=a.timestamp_min,
                    source=a.source,
                )
                for a in alerts
            ],
            latest_decision=_map_decision(latest_dec) if latest_dec else None,
            weights=WeightsSchema(
                alpha_late_penalty=eng.weights.alpha_late_penalty,
                beta_travel_time=eng.weights.beta_travel_time,
                gamma_route_change=eng.weights.gamma_route_change,
                lateness_per_min_penalty=eng.weights.lateness_per_min_penalty,
                risk_threshold_min=eng.weights.risk_threshold_min,
                min_net_improvement=eng.weights.min_net_improvement,
            ),
            aws_services=[
                AWSServiceStatusSchema(**svc) for svc in self.aws.get_status_report()
            ],
            notifications=[_map_notification(n) for n in eng.notifications],
        )

    def optimize_and_persist(self, trigger_reason: str) -> OptimizationDecisionSchema:
        decision = self.engine.run_optimization(trigger_reason=trigger_reason)
        mapped = _map_decision(decision)
        self.aws.persist_decision(
            {
                "decision_id": decision.decision_id,
                "timestamp_min": decision.timestamp_min,
                "accepted": decision.accepted,
                "changed_stops_count": decision.stability.changed_stops_count,
                "net_improvement": decision.stability.net_improvement,
                "final_route": decision.final_route,
            }
        )
        return mapped

    def get_decision_history(self) -> List[OptimizationDecisionSchema]:
        return [_map_decision(d) for d in reversed(self.engine.decision_history)]

    def get_analytics(self, engine: Optional[LanternSimulationEngine] = None) -> ComparisonReportSchema:
        eng = engine or self.engine
        report = eng.get_performance_comparison()
        return ComparisonReportSchema(
            original_baseline_plan=_map_plan_metrics(report.original_baseline_plan),
            disrupted_original_plan=_map_plan_metrics(report.disrupted_original_plan),
            lantern_optimized_plan=_map_plan_metrics(report.lantern_optimized_plan),
            on_time_delta_vs_disrupted=report.on_time_delta_vs_disrupted,
            penalty_delta_vs_disrupted=report.penalty_delta_vs_disrupted,
            travel_time_delta_vs_disrupted=report.travel_time_delta_vs_disrupted,
            honest_assessment=report.honest_assessment,
        )

    def generate_notifications(
        self, parcel_ids: Optional[List[str]] = None, publish_via_sns: bool = False
    ) -> List[CustomerNotificationSchema]:
        items = generate_notifications_for_engine(
            self.engine,
            self.aws,
            parcel_ids=parcel_ids,
            publish_via_sns=publish_via_sns,
        )
        return [_map_notification(n) for n in items]

    def run_laboratory_experiment(
        self,
        scenario_id: Optional[str],
        advance_stops: int,
        disruptions: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """Run a fresh isolated simulation + optimization for Route Laboratory."""
        lab_engine = LanternSimulationEngine(weights=self.engine.weights)
        if scenario_id and scenario_id in SCENARIO_PRESETS and not disruptions:
            lab_engine.reset(scenario_id=scenario_id, advance_stops=advance_stops)
        else:
            lab_engine.reset(scenario_id="NORMAL", advance_stops=advance_stops)
            for item in disruptions:
                lab_engine.inject_disruption(
                    disruption_type=item["disruption_type"],
                    affected_corridors=item.get("affected_corridors"),
                    speed_multiplier=item.get("speed_multiplier"),
                    description=item.get("description"),
                    blocked_parcel_ids=item.get("blocked_parcel_ids"),
                )
        pre_state = self.get_simulation_state(lab_engine)
        decision = lab_engine.run_optimization(
            trigger_reason=f"Route Laboratory Experiment ({scenario_id or 'CUSTOM'})"
        )
        post_state = self.get_simulation_state(lab_engine)
        analytics = self.get_analytics(lab_engine)
        return {
            "pre_optimization_state": pre_state,
            "post_optimization_state": post_state,
            "decision": _map_decision(decision),
            "analytics": analytics,
        }


services = LanternServiceContainer()
