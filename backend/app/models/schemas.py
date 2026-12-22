"""Pydantic request and response schemas ensuring strict API validation."""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field, field_validator

from app.optimization.models import DeliveryStatus, DisruptionType, RiskLevel


class SimulationStartRequest(BaseModel):
    scenario_id: str = Field(default="NORMAL", description="Preset scenario identifier")
    advance_stops: Optional[int] = Field(
        default=None, ge=0, le=30, description="Optional override for completed stops"
    )


class AdvanceCourierRequest(BaseModel):
    stops: int = Field(default=1, ge=1, le=30)


class InjectDisruptionRequest(BaseModel):
    disruption_type: DisruptionType
    affected_corridors: Optional[List[str]] = None
    speed_multiplier: Optional[float] = Field(default=None, ge=1.0, le=10.0)
    description: Optional[str] = Field(default=None, max_length=280)
    blocked_parcel_ids: Optional[List[str]] = None


class OptimizeRouteRequest(BaseModel):
    trigger_reason: str = Field(
        default="Dispatcher optimization request", max_length=200
    )


class UpdateWeightsRequest(BaseModel):
    alpha_late_penalty: float = Field(ge=0.0, le=10.0)
    beta_travel_time: float = Field(ge=0.0, le=10.0)
    gamma_route_change: float = Field(ge=0.0, le=100.0)
    lateness_per_min_penalty: float = Field(default=1.5, ge=0.0, le=20.0)
    risk_threshold_min: float = Field(default=12.0, ge=1.0, le=60.0)
    min_net_improvement: float = Field(default=8.0, ge=0.0, le=200.0)


class GenerateNotificationsRequest(BaseModel):
    parcel_ids: Optional[List[str]] = None
    publish_via_sns: bool = False


class LaboratoryScenarioRequest(BaseModel):
    scenario_id: Optional[str] = None
    advance_stops: int = Field(default=5, ge=0, le=29)
    disruptions: List[InjectDisruptionRequest] = Field(default_factory=list)


class DepotSchema(BaseModel):
    depot_id: str
    name: str
    latitude: float
    longitude: float
    x_km: float
    y_km: float
    zone: str
    shift_start_min: float
    max_shift_min: float


class CorridorSchema(BaseModel):
    corridor_id: str
    name: str
    x_min: float
    x_max: float
    y_min: float
    y_max: float
    base_speed_kmh: float
    coordinates: List[List[float]]


class AffectedSegmentSchema(BaseModel):
    corridor_id: str
    corridor_name: str
    disruption_type: DisruptionType
    travel_time_multiplier: float
    severity_label: str


class DisruptionEventSchema(BaseModel):
    event_id: str
    disruption_type: DisruptionType
    affected_corridors: List[str]
    speed_multiplier: float
    description: str
    injected_at_min: float
    blocked_parcel_ids: List[str]


class ParcelDetailSchema(BaseModel):
    parcel_id: str
    latitude: float
    longitude: float
    x_km: float
    y_km: float
    zone: str
    address_label: str
    customer_name: str
    time_window_start: float
    time_window_end: float
    window_start_clock: str
    window_end_clock: str
    service_time: float
    delivery_priority: int
    late_delivery_penalty: float
    delivery_status: DeliveryStatus
    weight_kg: float
    route_position: Optional[int] = None
    original_route_position: Optional[int] = None
    predicted_arrival_min: Optional[float] = None
    predicted_arrival_clock: Optional[str] = None
    baseline_arrival_min: Optional[float] = None
    waiting_time_min: Optional[float] = None
    departure_time_min: Optional[float] = None
    lateness_minutes: Optional[float] = None
    slack_minutes: Optional[float] = None
    risk_level: Optional[RiskLevel] = None
    priority_score: Optional[float] = None
    priority_breakdown: Optional[Dict[str, Any]] = None


class StopETASchema(BaseModel):
    parcel_id: str
    sequence_index: int
    arrival_time: Optional[float]
    arrival_clock: str
    waiting_time: float
    departure_time: Optional[float]
    time_window_start: float
    time_window_end: float
    lateness_minutes: Optional[float]
    slack_minutes: Optional[float]
    is_feasible_window: bool
    is_within_shift: bool
    is_reachable: bool
    penalty_incurred: float
    risk_level: RiskLevel


class RouteEvaluationSchema(BaseModel):
    route_sequence: List[str]
    stop_etas: List[StopETASchema]
    total_travel_time: float
    total_travel_distance_km: float
    total_waiting_time: float
    total_late_penalty: float
    total_delay_minutes: float
    on_time_count: int
    at_risk_count: int
    likely_to_miss_count: int
    unreachable_parcel_ids: List[str]
    is_feasible: bool
    infeasibility_reasons: List[str]
    objective_score: float


class StabilityAssessmentSchema(BaseModel):
    previous_remaining_route: List[str]
    proposed_remaining_route: List[str]
    completed_stops: List[str]
    current_destination: Optional[str]
    changed_stops_count: int
    moved_parcels: List[Dict[str, Any]]
    previous_objective: float
    proposed_objective_without_change_cost: float
    proposed_objective_with_change_cost: float
    net_improvement: float
    route_change_penalty: float
    accepted: bool
    reason: str


class PriorityScoreSchema(BaseModel):
    parcel_id: str
    total_score: float
    urgency_component: float
    delay_component: float
    penalty_component: float
    travel_efficiency_component: float
    feasibility_component: float
    predicted_arrival: Optional[float]
    time_window_end: float
    expected_delay: Optional[float]
    is_feasible: bool
    explanation: str


class OptimizationDecisionSchema(BaseModel):
    decision_id: str
    timestamp_min: float
    timestamp_clock: str
    trigger_reason: str
    previous_route: List[str]
    proposed_route: List[str]
    final_route: List[str]
    previous_evaluation: RouteEvaluationSchema
    proposed_evaluation: RouteEvaluationSchema
    final_evaluation: RouteEvaluationSchema
    stability: StabilityAssessmentSchema
    priority_ranking: List[PriorityScoreSchema]
    explanations: List[str]
    accepted: bool


class OperationalAlertSchema(BaseModel):
    alert_id: str
    severity: str
    title: str
    message: str
    timestamp_min: float
    source: str


class WeightsSchema(BaseModel):
    alpha_late_penalty: float
    beta_travel_time: float
    gamma_route_change: float
    lateness_per_min_penalty: float
    risk_threshold_min: float
    min_net_improvement: float


class AWSServiceStatusSchema(BaseModel):
    service: str
    mode: str  # CONNECTED | LOCAL_FALLBACK | NOT_CONFIGURED
    configured: bool
    detail: str


class CustomerNotificationSchema(BaseModel):
    notification_id: str
    parcel_id: str
    customer_name: str
    previous_eta_min: Optional[float]
    previous_eta_clock: str
    updated_eta_min: Optional[float]
    updated_eta_clock: str
    reason: str
    message: str
    generator_mode: str
    delivery_status: str
    created_at_min: float


class PlanMetricsSchema(BaseModel):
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


class ComparisonReportSchema(BaseModel):
    original_baseline_plan: PlanMetricsSchema
    disrupted_original_plan: PlanMetricsSchema
    lantern_optimized_plan: PlanMetricsSchema
    on_time_delta_vs_disrupted: int
    penalty_delta_vs_disrupted: float
    travel_time_delta_vs_disrupted: float
    honest_assessment: str


class SimulationSummarySchema(BaseModel):
    total_parcels: int
    completed_deliveries: int
    remaining_deliveries: int
    on_track_parcels: int
    at_risk_parcels: int
    likely_to_miss_parcels: int
    unreachable_parcels: int
    disruption_level: str


class SimulationStateSchema(BaseModel):
    scenario_id: str
    is_simulated_data: bool = True
    shift_start_label: str = "08:00"
    current_time_min: float
    current_clock: str
    courier_position: Dict[str, Any]
    depot: DepotSchema
    corridors: List[CorridorSchema]
    summary: SimulationSummarySchema
    original_route: List[str]
    current_route: List[str]
    completed_stops: List[str]
    current_destination: Optional[str]
    active_disruptions: List[DisruptionEventSchema]
    affected_segments: List[AffectedSegmentSchema]
    current_evaluation: RouteEvaluationSchema
    baseline_evaluation: RouteEvaluationSchema
    parcels: List[ParcelDetailSchema]
    priority_ranking: List[PriorityScoreSchema]
    alerts: List[OperationalAlertSchema]
    latest_decision: Optional[OptimizationDecisionSchema]
    weights: WeightsSchema
    aws_services: List[AWSServiceStatusSchema]
    notifications: List[CustomerNotificationSchema]
