"""Independent domain dataclasses for the Lantern 2.0 optimization engine.

Kept strictly independent of FastAPI, Pydantic, and AWS SDKs so the optimization
core remains portable, unit-testable, and mathematically self-contained.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional


class DeliveryStatus(str, Enum):
    PENDING = "PENDING"
    IN_TRANSIT = "IN_TRANSIT"
    COMPLETED = "COMPLETED"
    UNREACHABLE = "UNREACHABLE"


class RiskLevel(str, Enum):
    ON_TRACK = "ON-TRACK"
    AT_RISK = "AT-RISK"
    LIKELY_TO_MISS = "LIKELY-TO-MISS"


class DisruptionType(str, Enum):
    NORMAL = "NORMAL"
    MODERATE_FOG = "MODERATE_FOG"
    SEVERE_FOG = "SEVERE_FOG"
    TRAFFIC_CONGESTION = "TRAFFIC_CONGESTION"
    CUSTOM_SLOWDOWN = "CUSTOM_SLOWDOWN"
    ROAD_CLOSURE = "ROAD_CLOSURE"


@dataclass(frozen=True)
class Depot:
    depot_id: str
    name: str
    latitude: float
    longitude: float
    x_km: float
    y_km: float
    zone: str
    shift_start_min: float = 0.0
    max_shift_min: float = 480.0


@dataclass
class Parcel:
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
    service_time: float
    delivery_priority: int  # 1 = Standard, 2 = Express, 3 = Critical SLA
    late_delivery_penalty: float
    delivery_status: DeliveryStatus = DeliveryStatus.PENDING
    weight_kg: float = 2.0

    def validate(self) -> None:
        if self.time_window_start < 0:
            raise ValueError(f"{self.parcel_id}: time_window_start cannot be negative.")
        if self.time_window_end <= self.time_window_start:
            raise ValueError(
                f"{self.parcel_id}: time_window_end ({self.time_window_end}) "
                f"must exceed time_window_start ({self.time_window_start})."
            )
        if self.service_time < 0:
            raise ValueError(f"{self.parcel_id}: service_time cannot be negative.")
        if self.late_delivery_penalty < 0:
            raise ValueError(f"{self.parcel_id}: late_delivery_penalty cannot be negative.")
        if self.delivery_priority not in (1, 2, 3):
            raise ValueError(f"{self.parcel_id}: delivery_priority must be 1, 2, or 3.")


@dataclass(frozen=True)
class RoadCorridor:
    corridor_id: str
    name: str
    x_min: float
    x_max: float
    y_min: float
    y_max: float
    base_speed_kmh: float
    coordinates: List[List[float]]  # [[lat, lon], ...] polyline for visualization


@dataclass
class DisruptionEvent:
    event_id: str
    disruption_type: DisruptionType
    affected_corridors: List[str]
    speed_multiplier: float  # > 1.0 means slower travel (e.g. 1.85 = 85% longer travel time)
    description: str
    injected_at_min: float
    blocked_parcel_ids: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class AffectedSegment:
    corridor_id: str
    corridor_name: str
    disruption_type: DisruptionType
    travel_time_multiplier: float
    severity_label: str


@dataclass
class StopETA:
    parcel_id: str
    sequence_index: int
    arrival_time: float
    waiting_time: float
    departure_time: float
    time_window_start: float
    time_window_end: float
    lateness_minutes: float
    slack_minutes: float
    is_feasible_window: bool
    is_within_shift: bool
    is_reachable: bool
    penalty_incurred: float
    risk_level: RiskLevel


@dataclass
class RouteEvaluation:
    route_sequence: List[str]
    stop_etas: List[StopETA]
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
    objective_score: float = 0.0


@dataclass
class ParcelPriorityScore:
    parcel_id: str
    total_score: float
    urgency_component: float
    delay_component: float
    penalty_component: float
    travel_efficiency_component: float
    feasibility_component: float
    predicted_arrival: float
    time_window_end: float
    expected_delay: float
    is_feasible: bool
    explanation: str


@dataclass
class OptimizationWeights:
    alpha_late_penalty: float = 1.0
    beta_travel_time: float = 0.45
    gamma_route_change: float = 14.0
    lateness_per_min_penalty: float = 1.5
    risk_threshold_min: float = 12.0
    min_net_improvement: float = 8.0


@dataclass
class StabilityAssessment:
    previous_remaining_route: List[str]
    proposed_remaining_route: List[str]
    completed_stops: List[str]
    current_destination: Optional[str]
    changed_stops_count: int
    moved_parcels: List[Dict[str, object]]
    previous_objective: float
    proposed_objective_without_change_cost: float
    proposed_objective_with_change_cost: float
    net_improvement: float
    route_change_penalty: float
    accepted: bool
    reason: str


@dataclass
class OptimizationDecision:
    decision_id: str
    timestamp_min: float
    trigger_reason: str
    previous_route: List[str]
    proposed_route: List[str]
    final_route: List[str]
    previous_evaluation: RouteEvaluation
    proposed_evaluation: RouteEvaluation
    final_evaluation: RouteEvaluation
    stability: StabilityAssessment
    priority_ranking: List[ParcelPriorityScore]
    explanations: List[str]
    accepted: bool
