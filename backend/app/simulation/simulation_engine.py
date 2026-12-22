"""Reproducible stateful Simulation Engine orchestrating deliveries, disruptions, and replanning."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from app.optimization.eta_calculator import evaluate_route
from app.optimization.models import (
    DeliveryStatus,
    Depot,
    DisruptionEvent,
    DisruptionType,
    OptimizationDecision,
    OptimizationWeights,
    Parcel,
    ParcelPriorityScore,
    RoadCorridor,
    RouteEvaluation,
    RiskLevel,
)
from app.optimization.performance_metrics import ComparisonReport, compute_performance_comparison
from app.optimization.priority_engine import score_remaining_parcels
from app.optimization.route_generator import generate_initial_route
from app.optimization.route_optimizer import optimize_remaining_route
from app.optimization.travel_time import TravelTimeMatrix, build_travel_time_matrix
from app.simulation.city_network import build_simulated_corridors, build_simulated_depot
from app.simulation.parcel_dataset import build_simulated_parcels


@dataclass
class OperationalAlert:
    alert_id: str
    severity: str  # INFO | WARNING | CRITICAL
    title: str
    message: str
    timestamp_min: float
    source: str


@dataclass
class CustomerNotification:
    notification_id: str
    parcel_id: str
    customer_name: str
    previous_eta_min: float
    updated_eta_min: float
    reason: str
    message: str
    generator_mode: str  # AWS_BEDROCK | LOCAL_FALLBACK
    delivery_status: str  # GENERATED_NOT_SENT | SENT_VIA_SNS | LOCAL_PREVIEW
    created_at_min: float


@dataclass
class ScenarioPreset:
    scenario_id: str
    name: str
    description: str
    advance_stops: int
    disruptions: List[Dict[str, object]]


SCENARIO_PRESETS: Dict[str, ScenarioPreset] = {
    "NORMAL": ScenarioPreset(
        scenario_id="NORMAL",
        name="Scenario A: Normal Operating Conditions",
        description="Clear visibility across all 6 urban corridors with baseline travel speeds.",
        advance_stops=0,
        disruptions=[],
    ),
    "MODERATE_FOG": ScenarioPreset(
        scenario_id="MODERATE_FOG",
        name="Scenario B: Moderate Fog (Central & Harbor)",
        description="Courier has completed 5 stops; moderate fog slows Central Fog Belt and North Harbor.",
        advance_stops=5,
        disruptions=[
            {
                "disruption_type": DisruptionType.MODERATE_FOG,
                "affected_corridors": ["CENTRAL_FOG_BELT", "NORTH_HARBOR"],
                "speed_multiplier": 1.65,
                "description": "Moderate coastal fog reduces arterial visibility across Central Fog Belt & North Harbor.",
            }
        ],
    ),
    "SEVERE_FOG": ScenarioPreset(
        scenario_id="SEVERE_FOG",
        name="Scenario C: Severe Fog Outbreak",
        description="Courier has completed 5 stops and is en route to stop #6 when dense fog severely impacts Central, Harbor, and East corridors.",
        advance_stops=5,
        disruptions=[
            {
                "disruption_type": DisruptionType.SEVERE_FOG,
                "affected_corridors": ["CENTRAL_FOG_BELT", "NORTH_HARBOR", "EAST_INDUSTRIAL"],
                "speed_multiplier": 2.35,
                "description": "Dense zero-visibility fog slows Central Fog Belt, North Harbor, and Eastside Parkway by +135%.",
            }
        ],
    ),
    "FOG_AND_TRAFFIC": ScenarioPreset(
        scenario_id="FOG_AND_TRAFFIC",
        name="Scenario D: Fog Followed by Traffic Congestion",
        description="Compound disruption: severe fog in Central/Harbor followed by peak congestion on Southgate & Westbridge.",
        advance_stops=5,
        disruptions=[
            {
                "disruption_type": DisruptionType.SEVERE_FOG,
                "affected_corridors": ["CENTRAL_FOG_BELT", "NORTH_HARBOR"],
                "speed_multiplier": 2.15,
                "description": "Dense fog over Central Fog Belt and North Harbor Arterial.",
            },
            {
                "disruption_type": DisruptionType.TRAFFIC_CONGESTION,
                "affected_corridors": ["SOUTHGATE_LOOP", "WESTBRIDGE_CANAL"],
                "speed_multiplier": 1.85,
                "description": "Heavy spillback congestion along Southgate Loop and Westbridge Canal Road.",
            },
        ],
    ),
    "MINOR_SLOWDOWN": ScenarioPreset(
        scenario_id="MINOR_SLOWDOWN",
        name="Scenario E: Minor Localized Slowdown (Stability Gate)",
        description="Slight 12% slowdown on Midtown Ridge where Route Stability rejects unnecessary replanning.",
        advance_stops=5,
        disruptions=[
            {
                "disruption_type": DisruptionType.CUSTOM_SLOWDOWN,
                "affected_corridors": ["MIDTOWN_RIDGE"],
                "speed_multiplier": 1.12,
                "description": "Minor 12% signal timing slowdown along Midtown Ridge Corridor.",
            }
        ],
    ),
}


class LanternSimulationEngine:
    """Self-contained simulation state manager and coordinator."""

    def __init__(self, weights: Optional[OptimizationWeights] = None) -> None:
        self.weights: OptimizationWeights = weights or OptimizationWeights()
        self.depot: Depot = build_simulated_depot()
        self.corridors: List[RoadCorridor] = build_simulated_corridors()
        self.parcels: List[Parcel] = []
        self.parcels_by_id: Dict[str, Parcel] = {}
        self.active_disruptions: List[DisruptionEvent] = []
        self.matrix: TravelTimeMatrix
        self.original_route: List[str] = []
        self.current_route: List[str] = []
        self.completed_stops: List[str] = []
        self.current_destination: Optional[str] = None
        self.current_node_id: str = self.depot.depot_id
        self.current_time_min: float = self.depot.shift_start_min
        self.courier_x_km: float = self.depot.x_km
        self.courier_y_km: float = self.depot.y_km
        self.courier_lat: float = self.depot.latitude
        self.courier_lon: float = self.depot.longitude
        self.baseline_evaluation: RouteEvaluation
        self.current_evaluation: RouteEvaluation
        self.decision_history: List[OptimizationDecision] = []
        self.notifications: List[CustomerNotification] = []
        self.scenario_id: str = "NORMAL"

        self.reset()

    def reset(self, scenario_id: str = "NORMAL", advance_stops: Optional[int] = None) -> None:
        """Reset simulation deterministically and optionally load a preset scenario."""
        self.parcels = build_simulated_parcels()
        self.parcels_by_id = {p.parcel_id: p for p in self.parcels}
        self.active_disruptions = []
        self.completed_stops = []
        self.decision_history = []
        self.notifications = []
        self.current_node_id = self.depot.depot_id
        self.current_time_min = self.depot.shift_start_min
        self.courier_x_km = self.depot.x_km
        self.courier_y_km = self.depot.y_km
        self.courier_lat = self.depot.latitude
        self.courier_lon = self.depot.longitude
        self.scenario_id = scenario_id if scenario_id in SCENARIO_PRESETS else "NORMAL"

        self.matrix = build_travel_time_matrix(
            self.depot, self.parcels, self.corridors, disruptions=[]
        )
        initial_eval = generate_initial_route(
            self.depot, self.parcels, self.matrix, weights=self.weights
        )
        self.original_route = list(initial_eval.route_sequence)
        self.current_route = list(initial_eval.route_sequence)
        self.baseline_evaluation = initial_eval
        self.current_destination = self.current_route[0] if self.current_route else None
        self._sync_parcel_statuses()
        self._recompute_current_evaluation()

        preset = SCENARIO_PRESETS.get(self.scenario_id)
        steps = preset.advance_stops if (advance_stops is None and preset) else (advance_stops or 0)
        if steps > 0:
            self.advance_courier(steps)

        if preset and preset.disruptions:
            for item in preset.disruptions:
                self.inject_disruption(
                    disruption_type=DisruptionType(item["disruption_type"]),
                    affected_corridors=list(item["affected_corridors"]),  # type: ignore[arg-type]
                    speed_multiplier=float(item["speed_multiplier"]),  # type: ignore[arg-type]
                    description=str(item["description"]),
                )

    def _sync_parcel_statuses(self) -> None:
        completed_set = set(self.completed_stops)
        blocked_set = set(self.matrix.blocked_parcels) if hasattr(self, "matrix") else set()
        for p in self.parcels:
            if p.parcel_id in completed_set:
                p.delivery_status = DeliveryStatus.COMPLETED
            elif p.parcel_id in blocked_set:
                p.delivery_status = DeliveryStatus.UNREACHABLE
            elif p.parcel_id == self.current_destination:
                p.delivery_status = DeliveryStatus.IN_TRANSIT
            else:
                p.delivery_status = DeliveryStatus.PENDING

    def _recompute_current_evaluation(self) -> None:
        remaining = self.current_route[len(self.completed_stops) :]
        self.current_evaluation = evaluate_route(
            route_sequence=remaining,
            depot=self.depot,
            parcels_by_id=self.parcels_by_id,
            matrix=self.matrix,
            weights=self.weights,
            start_node_id=self.current_node_id,
            start_time_min=self.current_time_min,
            use_baseline_times=False,
            route_change_count=0,
            completed_prefix=self.completed_stops,
        )

    def advance_courier(self, stops_to_complete: int = 1) -> int:
        """Advance courier through `stops_to_complete` deliveries along current_route."""
        if stops_to_complete <= 0:
            return 0
        completed_now = 0
        for _ in range(stops_to_complete):
            idx = len(self.completed_stops)
            if idx >= len(self.current_route):
                self.current_destination = None
                break
            target_id = self.current_route[idx]
            leg_time = self.matrix.get_time(self.current_node_id, target_id)
            if leg_time == float("inf"):
                break
            parcel = self.parcels_by_id[target_id]
            arrival = self.current_time_min + leg_time
            departure = max(arrival, parcel.time_window_start) + parcel.service_time

            self.completed_stops.append(target_id)
            self.current_node_id = target_id
            self.current_time_min = round(departure, 3)
            self.courier_x_km = parcel.x_km
            self.courier_y_km = parcel.y_km
            self.courier_lat = parcel.latitude
            self.courier_lon = parcel.longitude
            completed_now += 1

        next_idx = len(self.completed_stops)
        self.current_destination = (
            self.current_route[next_idx] if next_idx < len(self.current_route) else None
        )
        self._sync_parcel_statuses()
        self._recompute_current_evaluation()
        return completed_now

    def inject_disruption(
        self,
        disruption_type: DisruptionType,
        affected_corridors: Optional[List[str]] = None,
        speed_multiplier: Optional[float] = None,
        description: Optional[str] = None,
        blocked_parcel_ids: Optional[List[str]] = None,
    ) -> DisruptionEvent:
        """Inject a disruption event and immediately recalculate travel matrix & ETAs."""
        if disruption_type == DisruptionType.NORMAL:
            self.active_disruptions = []
            self.matrix = build_travel_time_matrix(
                self.depot, self.parcels, self.corridors, disruptions=[]
            )
            self._sync_parcel_statuses()
            self._recompute_current_evaluation()
            return DisruptionEvent(
                event_id="CLR-NORMAL",
                disruption_type=DisruptionType.NORMAL,
                affected_corridors=[],
                speed_multiplier=1.0,
                description="Cleared all active disruptions; restored normal corridor speeds.",
                injected_at_min=self.current_time_min,
            )

        default_corridors = {
            DisruptionType.MODERATE_FOG: ["CENTRAL_FOG_BELT", "NORTH_HARBOR"],
            DisruptionType.SEVERE_FOG: ["CENTRAL_FOG_BELT", "NORTH_HARBOR", "EAST_INDUSTRIAL"],
            DisruptionType.TRAFFIC_CONGESTION: ["SOUTHGATE_LOOP", "WESTBRIDGE_CANAL"],
            DisruptionType.CUSTOM_SLOWDOWN: ["CENTRAL_FOG_BELT"],
            DisruptionType.ROAD_CLOSURE: ["WESTBRIDGE_CANAL"],
        }
        default_multipliers = {
            DisruptionType.MODERATE_FOG: 1.65,
            DisruptionType.SEVERE_FOG: 2.35,
            DisruptionType.TRAFFIC_CONGESTION: 1.85,
            DisruptionType.CUSTOM_SLOWDOWN: 1.50,
            DisruptionType.ROAD_CLOSURE: 1.0,
        }
        corridors = affected_corridors or default_corridors.get(
            disruption_type, ["CENTRAL_FOG_BELT"]
        )
        mult = (
            speed_multiplier
            if speed_multiplier is not None
            else default_multipliers.get(disruption_type, 1.5)
        )
        blocked = list(blocked_parcel_ids or [])
        if disruption_type == DisruptionType.ROAD_CLOSURE and not blocked:
            # Default blocked parcel in selected corridor that is still pending
            rem = set(self.current_route[len(self.completed_stops) :])
            for p in self.parcels:
                if (
                    p.parcel_id in rem
                    and p.parcel_id != self.current_destination
                    and p.zone in corridors
                ):
                    blocked.append(p.parcel_id)
                    break

        event = DisruptionEvent(
            event_id=f"DIS-{uuid.uuid4().hex[:6].upper()}",
            disruption_type=disruption_type,
            affected_corridors=corridors,
            speed_multiplier=mult,
            description=description
            or f"{disruption_type.value.replace('_', ' ').title()} affecting {', '.join(corridors)} ({mult:.2f}x travel time).",
            injected_at_min=self.current_time_min,
            blocked_parcel_ids=blocked,
        )
        self.active_disruptions.append(event)
        self.matrix = build_travel_time_matrix(
            self.depot, self.parcels, self.corridors, disruptions=self.active_disruptions
        )
        self._sync_parcel_statuses()
        self._recompute_current_evaluation()
        return event

    def run_optimization(self, trigger_reason: str = "Manual optimization request") -> OptimizationDecision:
        """Execute Python optimization engine on remaining route and apply if accepted."""
        decision = optimize_remaining_route(
            current_full_route=self.current_route,
            completed_stops=self.completed_stops,
            current_destination=self.current_destination,
            current_node_id=self.current_node_id,
            current_time_min=self.current_time_min,
            depot=self.depot,
            parcels_by_id=self.parcels_by_id,
            matrix=self.matrix,
            weights=self.weights,
            trigger_reason=trigger_reason,
        )
        if decision.accepted:
            self.current_route = list(decision.final_route)
            self._sync_parcel_statuses()
            self._recompute_current_evaluation()
        self.decision_history.append(decision)
        return decision

    def update_weights(self, new_weights: OptimizationWeights) -> None:
        self.weights = new_weights
        self._recompute_current_evaluation()

    def get_disruption_level(self) -> str:
        if not self.active_disruptions:
            return "NORMAL"
        if any(d.disruption_type == DisruptionType.ROAD_CLOSURE for d in self.active_disruptions):
            return "CRITICAL_CLOSURE"
        max_mult = max(d.speed_multiplier for d in self.active_disruptions)
        if len(self.active_disruptions) >= 2 or max_mult >= 2.0:
            return "SEVERE"
        if max_mult >= 1.35:
            return "MODERATE"
        return "LOW"

    def get_priority_scores(self) -> List[ParcelPriorityScore]:
        rem_ids = self.current_route[len(self.completed_stops) :]
        rem_parcels = [self.parcels_by_id[pid] for pid in rem_ids]
        return score_remaining_parcels(
            remaining_parcels=rem_parcels,
            current_evaluation=self.current_evaluation,
            current_node_id=self.current_node_id,
            current_time_min=self.current_time_min,
            depot=self.depot,
            matrix=self.matrix,
        )

    def get_operational_alerts(self) -> List[OperationalAlert]:
        """Generate factual operational alerts strictly from calculated state."""
        alerts: List[OperationalAlert] = []
        ev = self.current_evaluation
        level = self.get_disruption_level()

        if self.active_disruptions:
            seg_names = ", ".join(s.corridor_name for s in self.matrix.affected_segments)
            max_m = max(
                (s.travel_time_multiplier for s in self.matrix.affected_segments),
                default=1.0,
            )
            alerts.append(
                OperationalAlert(
                    alert_id="ALT-DISRUPT",
                    severity="CRITICAL" if level in ("SEVERE", "CRITICAL_CLOSURE") else "WARNING",
                    title=f"{level.replace('_', ' ').title()} Disruption Active",
                    message=(
                        f"{len(self.active_disruptions)} disruption(s) active across {seg_names or 'selected corridors'} "
                        f"(peak travel multiplier {max_m:.2f}x)."
                    ),
                    timestamp_min=self.current_time_min,
                    source="TravelTimeMatrix",
                )
            )

        if ev.likely_to_miss_count > 0:
            late_ids = [
                s.parcel_id for s in ev.stop_etas if s.risk_level == RiskLevel.LIKELY_TO_MISS
            ]
            alerts.append(
                OperationalAlert(
                    alert_id="ALT-MISS",
                    severity="CRITICAL",
                    title=f"{ev.likely_to_miss_count} Parcel(s) Likely to Miss Deadline",
                    message=(
                        f"Stops {', '.join(late_ids[:5])}{'...' if len(late_ids) > 5 else ''} "
                        f"exceed promised windows under the active route (total penalty {ev.total_late_penalty:.1f})."
                    ),
                    timestamp_min=self.current_time_min,
                    source="ETACalculator",
                )
            )

        if ev.at_risk_count > 0:
            risk_ids = [
                s.parcel_id for s in ev.stop_etas if s.risk_level == RiskLevel.AT_RISK
            ]
            alerts.append(
                OperationalAlert(
                    alert_id="ALT-RISK",
                    severity="WARNING",
                    title=f"{ev.at_risk_count} Parcel(s) Approaching Risk Threshold",
                    message=(
                        f"Stops {', '.join(risk_ids[:5])}{'...' if len(risk_ids) > 5 else ''} "
                        f"have <= {self.weights.risk_threshold_min:.0f} min deadline slack."
                    ),
                    timestamp_min=self.current_time_min,
                    source="RiskAssessment",
                )
            )

        if ev.unreachable_parcel_ids:
            alerts.append(
                OperationalAlert(
                    alert_id="ALT-UNREACH",
                    severity="CRITICAL",
                    title="Road Closure Blocked Delivery",
                    message=(
                        f"Parcel(s) {', '.join(ev.unreachable_parcel_ids)} cannot be reached due to road closure."
                    ),
                    timestamp_min=self.current_time_min,
                    source="CityNetwork",
                )
            )

        if (ev.likely_to_miss_count > 0 or ev.at_risk_count >= 2) and not (
            self.decision_history
            and self.decision_history[-1].timestamp_min == self.current_time_min
        ):
            alerts.append(
                OperationalAlert(
                    alert_id="ALT-REPLAN",
                    severity="INFO",
                    title="Dynamic Replanning Recommended",
                    message=(
                        "Active deadlines are exposed. Run Lantern Optimizer to evaluate a deadline-protecting sequence."
                    ),
                    timestamp_min=self.current_time_min,
                    source="DecisionIntelligence",
                )
            )

        if not alerts:
            alerts.append(
                OperationalAlert(
                    alert_id="ALT-NOMINAL",
                    severity="INFO",
                    title="All Remaining Deliveries On-Track",
                    message=(
                        f"All {len(ev.stop_etas)} remaining parcels meet promised delivery windows under current travel times."
                    ),
                    timestamp_min=self.current_time_min,
                    source="SimulationEngine",
                )
            )
        return alerts

    def get_performance_comparison(self) -> ComparisonReport:
        return compute_performance_comparison(
            original_full_route=self.original_route,
            optimized_full_route=self.current_route,
            completed_stops=self.completed_stops,
            current_node_id=self.current_node_id,
            current_time_min=self.current_time_min,
            depot=self.depot,
            parcels_by_id=self.parcels_by_id,
            matrix=self.matrix,
            weights=self.weights,
            notifications_count=len(self.notifications),
        )
