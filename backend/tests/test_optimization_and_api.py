"""Comprehensive automated tests for Lantern 2.0 optimization engine and FastAPI API."""

from __future__ import annotations

import math
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.optimization.eta_calculator import evaluate_route
from app.optimization.models import (
    Depot,
    DisruptionEvent,
    DisruptionType,
    OptimizationWeights,
    Parcel,
    RiskLevel,
)
from app.optimization.performance_metrics import compute_performance_comparison
from app.optimization.priority_engine import score_remaining_parcels
from app.optimization.risk_assessment import classify_parcel_risk
from app.optimization.route_generator import generate_initial_route
from app.optimization.route_optimizer import optimize_remaining_route
from app.optimization.travel_time import build_travel_time_matrix
from app.simulation.city_network import build_simulated_corridors, build_simulated_depot
from app.simulation.parcel_dataset import build_simulated_parcels
from app.simulation.simulation_engine import LanternSimulationEngine


def _make_small_setup():
    depot = build_simulated_depot()
    corridors = build_simulated_corridors()
    parcels = [
        Parcel("T1", 37.56, -121.96, 5.5, 5.0, "CENTRAL_FOG_BELT", "1 Main", "A", 0.0, 40.0, 4.0, 2, 100.0),
        Parcel("T2", 37.58, -121.95, 6.2, 5.8, "CENTRAL_FOG_BELT", "2 Main", "B", 30.0, 75.0, 5.0, 3, 140.0),
        Parcel("T3", 37.59, -121.93, 7.5, 7.2, "EAST_INDUSTRIAL", "3 Main", "C", 25.0, 90.0, 4.0, 1, 60.0),
    ]
    matrix = build_travel_time_matrix(depot, parcels, corridors)
    return depot, corridors, parcels, matrix


# 1. Initial route generation
def test_initial_route_generation_feasible_and_deterministic():
    depot = build_simulated_depot()
    corridors = build_simulated_corridors()
    parcels = build_simulated_parcels()
    matrix = build_travel_time_matrix(depot, parcels, corridors)

    ev1 = generate_initial_route(depot, parcels, matrix)
    ev2 = generate_initial_route(depot, parcels, matrix)

    assert len(ev1.route_sequence) == 30
    assert set(ev1.route_sequence) == {p.parcel_id for p in parcels}
    assert ev1.route_sequence == ev2.route_sequence
    assert ev1.is_feasible is True
    assert ev1.likely_to_miss_count == 0


# 2. ETA calculation
def test_eta_calculation_exact_formula():
    depot, corridors, parcels, matrix = _make_small_setup()
    p_map = {p.parcel_id: p for p in parcels}
    ev = evaluate_route(["T1", "T2"], depot, p_map, matrix, use_baseline_times=True)

    t_depot_t1 = matrix.get_time("DEPOT", "T1", use_baseline=True)
    t_t1_t2 = matrix.get_time("T1", "T2", use_baseline=True)

    s1 = ev.stop_etas[0]
    expected_arr1 = round(depot.shift_start_min + t_depot_t1, 3)
    expected_dep1 = round(max(expected_arr1, p_map["T1"].time_window_start) + p_map["T1"].service_time, 3)
    assert math.isclose(s1.arrival_time, expected_arr1, abs_tol=1e-3)
    assert math.isclose(s1.departure_time, expected_dep1, abs_tol=1e-3)

    s2 = ev.stop_etas[1]
    expected_arr2 = round(expected_dep1 + t_t1_t2, 3)
    expected_wait2 = round(max(0.0, p_map["T2"].time_window_start - expected_arr2), 3)
    expected_dep2 = round(max(expected_arr2, p_map["T2"].time_window_start) + p_map["T2"].service_time, 3)
    assert math.isclose(s2.arrival_time, expected_arr2, abs_tol=1e-3)
    assert math.isclose(s2.waiting_time, expected_wait2, abs_tol=1e-3)
    assert math.isclose(s2.departure_time, expected_dep2, abs_tol=1e-3)


# 3. Waiting-time calculation
def test_waiting_time_when_arriving_before_window_start():
    depot = build_simulated_depot()
    corridors = build_simulated_corridors()
    early_parcel = Parcel(
        "W1", 37.56, -121.96, 5.2, 5.1, "CENTRAL_FOG_BELT",
        "10 Wait Ave", "Early Co", 45.0, 90.0, 5.0, 2, 80.0
    )
    matrix = build_travel_time_matrix(depot, [early_parcel], corridors)
    ev = evaluate_route(["W1"], depot, {"W1": early_parcel}, matrix)

    stop = ev.stop_etas[0]
    assert stop.arrival_time < 45.0
    assert math.isclose(stop.waiting_time, round(45.0 - stop.arrival_time, 3), abs_tol=1e-3)
    assert math.isclose(stop.departure_time, 50.0, abs_tol=1e-3)


# 4. Delivery-window validation
def test_invalid_delivery_window_raises_value_error():
    bad = Parcel(
        "BAD", 37.56, -121.96, 5.0, 5.0, "CENTRAL_FOG_BELT",
        "0 Bad St", "Nobody", 60.0, 45.0, 3.0, 1, 50.0
    )
    with pytest.raises(ValueError, match="must exceed time_window_start"):
        bad.validate()

    bad_priority = Parcel(
        "BADP", 37.56, -121.96, 5.0, 5.0, "CENTRAL_FOG_BELT",
        "0 Bad St", "Nobody", 10.0, 45.0, 3.0, 5, 50.0
    )
    with pytest.raises(ValueError, match="delivery_priority"):
        bad_priority.validate()


# 5. Risk classification
def test_risk_classification_thresholds():
    assert classify_parcel_risk(20.0, 60.0, risk_threshold_min=12.0) == RiskLevel.ON_TRACK
    assert classify_parcel_risk(48.0, 60.0, risk_threshold_min=12.0) == RiskLevel.AT_RISK
    assert classify_parcel_risk(55.0, 60.0, risk_threshold_min=12.0) == RiskLevel.AT_RISK
    assert classify_parcel_risk(60.5, 60.0, risk_threshold_min=12.0) == RiskLevel.LIKELY_TO_MISS
    assert classify_parcel_risk(math.inf, 60.0, risk_threshold_min=12.0) == RiskLevel.LIKELY_TO_MISS


# 6. Parcel priority calculation
def test_parcel_priority_calculation_reflects_urgency_and_penalty():
    eng = LanternSimulationEngine()
    eng.reset("SEVERE_FOG")
    scores = eng.get_priority_scores()
    assert len(scores) == 25  # 30 total - 5 completed
    assert all(scores[i].total_score >= scores[i + 1].total_score for i in range(len(scores) - 1))
    # Verify non-arbitrary component breakdown sums to total_score
    for s in scores:
        expected = round(
            s.urgency_component
            + s.delay_component
            + s.penalty_component
            + s.travel_efficiency_component
            + s.feasibility_component,
            2,
        )
        assert math.isclose(s.total_score, expected, abs_tol=0.05)


# 7. Severe fog disruption
def test_severe_fog_increases_travel_times_and_exposes_deadlines():
    eng = LanternSimulationEngine()
    eng.reset("NORMAL", advance_stops=5)
    normal_tt = eng.current_evaluation.total_travel_time
    normal_late = eng.current_evaluation.likely_to_miss_count

    eng.inject_disruption(DisruptionType.SEVERE_FOG)
    fog_tt = eng.current_evaluation.total_travel_time
    fog_late = eng.current_evaluation.likely_to_miss_count

    assert fog_tt > normal_tt * 1.4
    assert fog_late > normal_late
    assert len(eng.matrix.affected_segments) >= 2


# 8. Traffic congestion disruption
def test_traffic_congestion_disruption_impacts_selected_corridors():
    eng = LanternSimulationEngine()
    eng.reset("NORMAL", advance_stops=5)
    before_tt = eng.current_evaluation.total_travel_time

    event = eng.inject_disruption(
        DisruptionType.TRAFFIC_CONGESTION,
        affected_corridors=["SOUTHGATE_LOOP", "WESTBRIDGE_CANAL"],
        speed_multiplier=2.0,
    )
    assert event.disruption_type == DisruptionType.TRAFFIC_CONGESTION
    assert eng.current_evaluation.total_travel_time > before_tt
    affected_ids = {s.corridor_id for s in eng.matrix.affected_segments}
    assert affected_ids == {"SOUTHGATE_LOOP", "WESTBRIDGE_CANAL"}


# 9. Dynamic replanning
def test_dynamic_replanning_reduces_penalty_and_objective_under_severe_fog():
    eng = LanternSimulationEngine()
    eng.reset("SEVERE_FOG")
    pre_eval = eng.current_evaluation
    decision = eng.run_optimization("Severe fog replanning")

    assert decision.accepted is True
    assert decision.final_evaluation.total_late_penalty < pre_eval.total_late_penalty
    assert decision.final_evaluation.likely_to_miss_count < pre_eval.likely_to_miss_count
    assert decision.stability.net_improvement >= eng.weights.min_net_improvement
    assert len(decision.explanations) >= 3


# 10 & 11. Completed-stop preservation & Current-destination preservation
def test_completed_stops_and_current_destination_preserved():
    eng = LanternSimulationEngine()
    eng.reset("FOG_AND_TRAFFIC")
    completed_before = list(eng.completed_stops)
    current_dest_before = eng.current_destination

    assert len(completed_before) == 5
    assert current_dest_before is not None

    decision = eng.run_optimization("Verify preservation invariants")
    assert decision.final_route[: len(completed_before)] == completed_before
    assert decision.final_route[len(completed_before)] == current_dest_before
    # Ensure completed stops are never duplicated in remaining stops
    remaining = decision.final_route[len(completed_before) :]
    assert set(completed_before).isdisjoint(set(remaining))
    assert len(decision.final_route) == 30


# 12. Route stability rejects minor unnecessary changes
def test_route_stability_rejects_insignificant_changes():
    eng = LanternSimulationEngine()
    eng.reset("MINOR_SLOWDOWN")
    route_before = list(eng.current_route)
    decision = eng.run_optimization("Minor slowdown stability check")

    assert decision.accepted is False
    assert eng.current_route == route_before
    assert "Rejected" in decision.stability.reason or "No sequence change" in decision.stability.reason


# 13. Unreachable destinations handled gracefully
def test_unreachable_destination_road_closure_isolated_cleanly():
    eng = LanternSimulationEngine()
    eng.reset("NORMAL", advance_stops=5)
    target = eng.current_route[12]  # a mutable pending stop

    eng.inject_disruption(
        DisruptionType.ROAD_CLOSURE,
        affected_corridors=[eng.parcels_by_id[target].zone],
        blocked_parcel_ids=[target],
    )
    assert target in eng.current_evaluation.unreachable_parcel_ids

    decision = eng.run_optimization("Road closure isolation")
    # Unreachable stop must be pushed to tail so reachable stops keep finite ETAs
    assert decision.final_route[-1] == target or target in decision.final_evaluation.unreachable_parcel_ids
    reachable_etas = [s for s in decision.final_evaluation.stop_etas if s.parcel_id != target]
    assert all(s.is_reachable and math.isfinite(s.arrival_time) for s in reachable_etas)


# 14. Repeated disruption events compound cleanly without corrupting state
def test_repeated_disruption_events_remain_consistent():
    eng = LanternSimulationEngine()
    eng.reset("NORMAL", advance_stops=4)
    eng.inject_disruption(DisruptionType.MODERATE_FOG, ["CENTRAL_FOG_BELT"], 1.5)
    dec1 = eng.run_optimization("Wave 1 fog")

    eng.advance_courier(2)
    eng.inject_disruption(DisruptionType.TRAFFIC_CONGESTION, ["SOUTHGATE_LOOP"], 1.9)
    dec2 = eng.run_optimization("Wave 2 congestion")

    assert len(eng.completed_stops) == 6
    assert dec2.final_route[:6] == eng.completed_stops
    assert dec2.final_route[6] == eng.current_destination
    assert len(eng.decision_history) == 2
    assert len(set(eng.current_route)) == 30


# 15. Performance metric calculations
def test_performance_metrics_three_way_comparison():
    eng = LanternSimulationEngine()
    eng.reset("SEVERE_FOG")
    eng.run_optimization("Analytics verification")
    report = eng.get_performance_comparison()

    assert report.original_baseline_plan.on_time_count >= report.disrupted_original_plan.on_time_count
    assert report.lantern_optimized_plan.total_delay_penalty <= report.disrupted_original_plan.total_delay_penalty
    assert report.lantern_optimized_plan.route_modifications > 0
    assert report.penalty_delta_vs_disrupted <= 0


# 16. Backend API validation & end-to-end REST flow
def test_fastapi_endpoints_and_validation():
    client = TestClient(app)

    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"
    assert health.json()["total_parcels"] == 30

    root_res = client.get("/")
    assert root_res.status_code == 200

    fav_res = client.get("/favicon.ico")
    assert fav_res.status_code == 204

    # Invalid scenario -> 400
    bad_start = client.post("/api/simulation/start", json={"scenario_id": "DOES_NOT_EXIST"})
    assert bad_start.status_code == 400

    # Invalid corridor -> 422
    bad_disrupt = client.post(
        "/api/disruptions/inject",
        json={"disruption_type": "SEVERE_FOG", "affected_corridors": ["FAKE_ZONE"]},
    )
    assert bad_disrupt.status_code == 422

    # Unknown parcel -> 404
    bad_parcel = client.get("/api/deliveries/P999")
    assert bad_parcel.status_code == 404

    # Full E2E flow via API
    start_res = client.post("/api/simulation/start", json={"scenario_id": "SEVERE_FOG"})
    assert start_res.status_code == 200
    state = start_res.json()
    assert state["summary"]["total_parcels"] == 30
    assert state["summary"]["completed_deliveries"] == 5
    assert state["summary"]["likely_to_miss_parcels"] > 0

    opt_res = client.post("/api/routes/optimize", json={"trigger_reason": "API E2E Test"})
    assert opt_res.status_code == 200
    opt = opt_res.json()
    assert opt["accepted"] is True

    notif_res = client.post("/api/notifications/generate", json={"publish_via_sns": False})
    assert notif_res.status_code == 200
    assert isinstance(notif_res.json(), list)
    assert len(notif_res.json()) > 0
    assert all(n["delivery_status"] == "LOCAL_PREVIEW_NOT_SENT" for n in notif_res.json())

    analytics_res = client.get("/api/analytics")
    assert analytics_res.status_code == 200
    assert analytics_res.json()["lantern_optimized_plan"]["on_time_count"] >= analytics_res.json()["disrupted_original_plan"]["on_time_count"]

    # Current route, history, deliveries, weights, and laboratory endpoints
    cur_route_res = client.get("/api/routes/current")
    assert cur_route_res.status_code == 200
    assert len(cur_route_res.json()["current_route"]) == 30

    hist_res = client.get("/api/routes/history")
    assert hist_res.status_code == 200
    assert len(hist_res.json()) >= 1

    deliv_res = client.get("/api/deliveries")
    assert deliv_res.status_code == 200
    assert len(deliv_res.json()) == 30

    one_res = client.get("/api/deliveries/P06")
    assert one_res.status_code == 200
    assert one_res.json()["parcel_id"] == "P06"

    weights_res = client.post(
        "/api/config/weights",
        json={
            "alpha_late_penalty": 1.2,
            "beta_travel_time": 0.45,
            "gamma_route_change": 14.0,
            "lateness_per_min_penalty": 1.5,
            "risk_threshold_min": 12.0,
            "min_net_improvement": 8.0,
        },
    )
    assert weights_res.status_code == 200
    assert weights_res.json()["alpha_late_penalty"] == 1.2

    lab_res = client.post(
        "/api/laboratory/run",
        json={
            "advance_stops": 5,
            "disruptions": [
                {
                    "disruption_type": "SEVERE_FOG",
                    "affected_corridors": ["CENTRAL_FOG_BELT", "NORTH_HARBOR"],
                    "speed_multiplier": 2.3,
                }
            ],
        },
    )
    assert lab_res.status_code == 200
    assert "decision" in lab_res.json()
    assert "analytics" in lab_res.json()


def test_aws_lambda_handler_invocation():
    import sys
    from pathlib import Path

    root_dir = Path(__file__).resolve().parents[2]
    if str(root_dir) not in sys.path:
        sys.path.insert(0, str(root_dir))
    from infrastructure.lambda_handler import handler

    resp = handler({"scenario_id": "SEVERE_FOG", "trigger_reason": "Pytest Lambda check"}, None)
    assert resp["statusCode"] == 200
    import json

    body = json.loads(resp["body"])
    assert body["accepted"] is True
    assert len(body["final_route"]) == 30
