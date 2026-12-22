export type DeliveryStatus = 'PENDING' | 'IN_TRANSIT' | 'COMPLETED' | 'UNREACHABLE';
export type RiskLevel = 'ON-TRACK' | 'AT-RISK' | 'LIKELY-TO-MISS';
export type DisruptionType =
  | 'NORMAL'
  | 'MODERATE_FOG'
  | 'SEVERE_FOG'
  | 'TRAFFIC_CONGESTION'
  | 'CUSTOM_SLOWDOWN'
  | 'ROAD_CLOSURE';

export interface Depot {
  depot_id: string;
  name: string;
  latitude: number;
  longitude: number;
  x_km: number;
  y_km: number;
  zone: string;
  shift_start_min: number;
  max_shift_min: number;
}

export interface Corridor {
  corridor_id: string;
  name: string;
  x_min: number;
  x_max: number;
  y_min: number;
  y_max: number;
  base_speed_kmh: number;
  coordinates: number[][];
}

export interface AffectedSegment {
  corridor_id: string;
  corridor_name: string;
  disruption_type: DisruptionType;
  travel_time_multiplier: number;
  severity_label: string;
}

export interface DisruptionEvent {
  event_id: string;
  disruption_type: DisruptionType;
  affected_corridors: string[];
  speed_multiplier: number;
  description: string;
  injected_at_min: number;
  blocked_parcel_ids: string[];
}

export interface PriorityBreakdown {
  urgency: number;
  delay: number;
  penalty: number;
  travel_efficiency: number;
  feasibility: number;
  explanation: string;
}

export interface ParcelDetail {
  parcel_id: string;
  latitude: number;
  longitude: number;
  x_km: number;
  y_km: number;
  zone: string;
  address_label: string;
  customer_name: string;
  time_window_start: number;
  time_window_end: number;
  window_start_clock: string;
  window_end_clock: string;
  service_time: number;
  delivery_priority: number;
  late_delivery_penalty: number;
  delivery_status: DeliveryStatus;
  weight_kg: number;
  route_position: number | null;
  original_route_position: number | null;
  predicted_arrival_min: number | null;
  predicted_arrival_clock: string;
  baseline_arrival_min: number | null;
  waiting_time_min: number | null;
  departure_time_min: number | null;
  lateness_minutes: number | null;
  slack_minutes: number | null;
  risk_level: RiskLevel | null;
  priority_score: number | null;
  priority_breakdown: PriorityBreakdown | null;
}

export interface StopETA {
  parcel_id: string;
  sequence_index: number;
  arrival_time: number | null;
  arrival_clock: string;
  waiting_time: number;
  departure_time: number | null;
  time_window_start: number;
  time_window_end: number;
  lateness_minutes: number | null;
  slack_minutes: number | null;
  is_feasible_window: boolean;
  is_within_shift: boolean;
  is_reachable: boolean;
  penalty_incurred: number;
  risk_level: RiskLevel;
}

export interface RouteEvaluation {
  route_sequence: string[];
  stop_etas: StopETA[];
  total_travel_time: number;
  total_travel_distance_km: number;
  total_waiting_time: number;
  total_late_penalty: number;
  total_delay_minutes: number;
  on_time_count: number;
  at_risk_count: number;
  likely_to_miss_count: number;
  unreachable_parcel_ids: string[];
  is_feasible: boolean;
  infeasibility_reasons: string[];
  objective_score: number;
}

export interface MovedParcel {
  parcel_id: string;
  previous_position: number;
  proposed_position: number;
  delta_positions: number;
}

export interface StabilityAssessment {
  previous_remaining_route: string[];
  proposed_remaining_route: string[];
  completed_stops: string[];
  current_destination: string | null;
  changed_stops_count: number;
  moved_parcels: MovedParcel[];
  previous_objective: number;
  proposed_objective_without_change_cost: number;
  proposed_objective_with_change_cost: number;
  net_improvement: number;
  route_change_penalty: number;
  accepted: boolean;
  reason: string;
}

export interface PriorityScoreItem {
  parcel_id: string;
  total_score: number;
  urgency_component: number;
  delay_component: number;
  penalty_component: number;
  travel_efficiency_component: number;
  feasibility_component: number;
  predicted_arrival: number | null;
  time_window_end: number;
  expected_delay: number | null;
  is_feasible: boolean;
  explanation: string;
}

export interface OptimizationDecision {
  decision_id: string;
  timestamp_min: number;
  timestamp_clock: string;
  trigger_reason: string;
  previous_route: string[];
  proposed_route: string[];
  final_route: string[];
  previous_evaluation: RouteEvaluation;
  proposed_evaluation: RouteEvaluation;
  final_evaluation: RouteEvaluation;
  stability: StabilityAssessment;
  priority_ranking: PriorityScoreItem[];
  explanations: string[];
  accepted: boolean;
}

export interface OperationalAlert {
  alert_id: string;
  severity: 'INFO' | 'WARNING' | 'CRITICAL' | string;
  title: string;
  message: string;
  timestamp_min: number;
  source: string;
}

export interface OptimizationWeights {
  alpha_late_penalty: number;
  beta_travel_time: number;
  gamma_route_change: number;
  lateness_per_min_penalty: number;
  risk_threshold_min: number;
  min_net_improvement: number;
}

export interface AWSServiceStatus {
  service: string;
  mode: 'CONNECTED' | 'LOCAL_FALLBACK' | 'NOT_CONFIGURED' | string;
  configured: boolean;
  detail: string;
}

export interface CustomerNotification {
  notification_id: string;
  parcel_id: string;
  customer_name: string;
  previous_eta_min: number | null;
  previous_eta_clock: string;
  updated_eta_min: number | null;
  updated_eta_clock: string;
  reason: string;
  message: string;
  generator_mode: string;
  delivery_status: string;
  created_at_min: number;
}

export interface SimulationSummary {
  total_parcels: number;
  completed_deliveries: number;
  remaining_deliveries: number;
  on_track_parcels: number;
  at_risk_parcels: number;
  likely_to_miss_parcels: number;
  unreachable_parcels: number;
  disruption_level: string;
}

export interface CourierPosition {
  node_id: string;
  x_km: number;
  y_km: number;
  latitude: number;
  longitude: number;
}

export interface SimulationState {
  scenario_id: string;
  is_simulated_data: boolean;
  shift_start_label: string;
  current_time_min: number;
  current_clock: string;
  courier_position: CourierPosition;
  depot: Depot;
  corridors: Corridor[];
  summary: SimulationSummary;
  original_route: string[];
  current_route: string[];
  completed_stops: string[];
  current_destination: string | null;
  active_disruptions: DisruptionEvent[];
  affected_segments: AffectedSegment[];
  current_evaluation: RouteEvaluation;
  baseline_evaluation: RouteEvaluation;
  parcels: ParcelDetail[];
  priority_ranking: PriorityScoreItem[];
  alerts: OperationalAlert[];
  latest_decision: OptimizationDecision | null;
  weights: OptimizationWeights;
  aws_services: AWSServiceStatus[];
  notifications: CustomerNotification[];
}

export interface PlanMetrics {
  plan_name: string;
  on_time_count: number;
  late_count: number;
  unreachable_count: number;
  on_time_percentage: number;
  total_travel_time: number;
  total_travel_distance_km: number;
  total_delay_penalty: number;
  total_delay_minutes: number;
  route_modifications: number;
  affected_customers: number;
  notifications_generated: number;
  objective_score: number;
}

export interface ComparisonReport {
  original_baseline_plan: PlanMetrics;
  disrupted_original_plan: PlanMetrics;
  lantern_optimized_plan: PlanMetrics;
  on_time_delta_vs_disrupted: number;
  penalty_delta_vs_disrupted: number;
  travel_time_delta_vs_disrupted: number;
  honest_assessment: string;
}

export interface ScenarioPresetInfo {
  scenario_id: string;
  name: string;
  description: string;
  advance_stops: number;
}

export interface LaboratoryResponse {
  pre_optimization_state: SimulationState;
  post_optimization_state: SimulationState;
  decision: OptimizationDecision;
  analytics: ComparisonReport;
}
