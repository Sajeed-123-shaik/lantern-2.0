"""REST API endpoints for Lantern 2.0 Control Tower."""

from __future__ import annotations

from typing import Any, Dict, List

from fastapi import APIRouter, HTTPException, status

from app.models.schemas import (
    AdvanceCourierRequest,
    ComparisonReportSchema,
    CustomerNotificationSchema,
    DisruptionEventSchema,
    GenerateNotificationsRequest,
    InjectDisruptionRequest,
    LaboratoryScenarioRequest,
    OptimizationDecisionSchema,
    OptimizeRouteRequest,
    ParcelDetailSchema,
    RouteEvaluationSchema,
    SimulationStartRequest,
    SimulationStateSchema,
    UpdateWeightsRequest,
    WeightsSchema,
)
from app.optimization.models import OptimizationWeights
from app.services.simulation_service import _map_route_evaluation, services
from app.simulation.simulation_engine import SCENARIO_PRESETS

router = APIRouter(prefix="/api", tags=["lantern"])


@router.get("/health")
def health_check() -> Dict[str, Any]:
    return {
        "status": "ok",
        "service": "lantern-2-backend",
        "is_simulated_data": True,
        "total_parcels": len(services.engine.parcels),
        "aws_services": services.aws.get_status_report(),
    }


@router.get("/scenarios")
def list_scenarios() -> List[Dict[str, Any]]:
    return [
        {
            "scenario_id": p.scenario_id,
            "name": p.name,
            "description": p.description,
            "advance_stops": p.advance_stops,
        }
        for p in SCENARIO_PRESETS.values()
    ]


@router.post("/simulation/start", response_model=SimulationStateSchema)
def start_simulation(req: SimulationStartRequest) -> SimulationStateSchema:
    if req.scenario_id not in SCENARIO_PRESETS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unknown scenario_id '{req.scenario_id}'. Valid options: {list(SCENARIO_PRESETS.keys())}",
        )
    services.engine.reset(scenario_id=req.scenario_id, advance_stops=req.advance_stops)
    return services.get_simulation_state()


@router.post("/simulation/advance", response_model=SimulationStateSchema)
def advance_simulation(req: AdvanceCourierRequest) -> SimulationStateSchema:
    services.engine.advance_courier(stops_to_complete=req.stops)
    return services.get_simulation_state()


@router.get("/simulation/state", response_model=SimulationStateSchema)
def get_simulation_state() -> SimulationStateSchema:
    return services.get_simulation_state()


@router.post("/disruptions/inject", response_model=Dict[str, Any])
def inject_disruption(req: InjectDisruptionRequest) -> Dict[str, Any]:
    valid_corridors = {c.corridor_id for c in services.engine.corridors}
    if req.affected_corridors:
        unknown = [c for c in req.affected_corridors if c not in valid_corridors]
        if unknown:
            raise HTTPException(
                status_code=422,
                detail=f"Unknown corridor(s): {unknown}. Valid corridors: {sorted(valid_corridors)}",
            )

    if req.blocked_parcel_ids:
        unknown_p = [
            p for p in req.blocked_parcel_ids if p not in services.engine.parcels_by_id
        ]
        if unknown_p:
            raise HTTPException(
                status_code=422,
                detail=f"Unknown parcel ID(s) for closure: {unknown_p}",
            )

    event = services.engine.inject_disruption(
        disruption_type=req.disruption_type,
        affected_corridors=req.affected_corridors,
        speed_multiplier=req.speed_multiplier,
        description=req.description,
        blocked_parcel_ids=req.blocked_parcel_ids,
    )
    return {
        "event": DisruptionEventSchema(
            event_id=event.event_id,
            disruption_type=event.disruption_type,
            affected_corridors=event.affected_corridors,
            speed_multiplier=event.speed_multiplier,
            description=event.description,
            injected_at_min=event.injected_at_min,
            blocked_parcel_ids=event.blocked_parcel_ids,
        ),
        "state": services.get_simulation_state(),
    }


@router.post("/routes/optimize", response_model=OptimizationDecisionSchema)
def optimize_route(req: OptimizeRouteRequest) -> OptimizationDecisionSchema:
    return services.optimize_and_persist(trigger_reason=req.trigger_reason)


@router.get("/routes/current", response_model=Dict[str, Any])
def get_current_route() -> Dict[str, Any]:
    eng = services.engine
    return {
        "original_route": eng.original_route,
        "current_route": eng.current_route,
        "completed_stops": eng.completed_stops,
        "current_destination": eng.current_destination,
        "evaluation": _map_route_evaluation(eng.current_evaluation),
    }


@router.get("/routes/history", response_model=List[OptimizationDecisionSchema])
def get_route_history() -> List[OptimizationDecisionSchema]:
    return services.get_decision_history()


@router.get("/deliveries", response_model=List[ParcelDetailSchema])
def list_deliveries() -> List[ParcelDetailSchema]:
    return services.build_parcel_details()


@router.get("/deliveries/{parcel_id}", response_model=ParcelDetailSchema)
def get_delivery(parcel_id: str) -> ParcelDetailSchema:
    details = services.build_parcel_details()
    for item in details:
        if item.parcel_id == parcel_id:
            return item
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"Parcel '{parcel_id}' not found.",
    )


@router.get("/analytics", response_model=ComparisonReportSchema)
def get_analytics() -> ComparisonReportSchema:
    return services.get_analytics()


@router.post("/notifications/generate", response_model=List[CustomerNotificationSchema])
def generate_notifications(
    req: GenerateNotificationsRequest,
) -> List[CustomerNotificationSchema]:
    return services.generate_notifications(
        parcel_ids=req.parcel_ids, publish_via_sns=req.publish_via_sns
    )


@router.post("/config/weights", response_model=WeightsSchema)
def update_weights(req: UpdateWeightsRequest) -> WeightsSchema:
    new_w = OptimizationWeights(
        alpha_late_penalty=req.alpha_late_penalty,
        beta_travel_time=req.beta_travel_time,
        gamma_route_change=req.gamma_route_change,
        lateness_per_min_penalty=req.lateness_per_min_penalty,
        risk_threshold_min=req.risk_threshold_min,
        min_net_improvement=req.min_net_improvement,
    )
    services.engine.update_weights(new_w)
    return WeightsSchema(
        alpha_late_penalty=new_w.alpha_late_penalty,
        beta_travel_time=new_w.beta_travel_time,
        gamma_route_change=new_w.gamma_route_change,
        lateness_per_min_penalty=new_w.lateness_per_min_penalty,
        risk_threshold_min=new_w.risk_threshold_min,
        min_net_improvement=new_w.min_net_improvement,
    )


@router.post("/laboratory/run")
def run_laboratory(req: LaboratoryScenarioRequest) -> Dict[str, Any]:
    disruptions_payload = [d.model_dump() for d in req.disruptions]
    return services.run_laboratory_experiment(
        scenario_id=req.scenario_id,
        advance_stops=req.advance_stops,
        disruptions=disruptions_payload,
    )
