# Lantern 2.0 — System Architecture

## Architectural Separation of Concerns

Lantern 2.0 separates **mathematical route decision intelligence**, **simulation state management**, **cloud integration**, and **operator visualization** into four independent layers:

1. **Optimization Core (`backend/app/optimization/`)**:
   - Pure Python standard-library + dataclass domain logic with zero dependency on FastAPI, Pydantic, React, or AWS SDKs.
   - Modules:
     - `models.py`: Domain types (`Depot`, `Parcel`, `RoadCorridor`, `DisruptionEvent`, `StopETA`, `RouteEvaluation`, `OptimizationWeights`, `StabilityAssessment`, `OptimizationDecision`).
     - `travel_time.py`: Corridor-aware urban circuity distance & travel-time matrix with cumulative disruption multipliers and road-closure isolation.
     - `eta_calculator.py`: Deterministic arrival, waiting, departure, slack, lateness, and weighted objective `J` evaluator.
     - `risk_assessment.py`: ETA-derived risk classification (`ON-TRACK`, `AT-RISK`, `LIKELY-TO-MISS`).
     - `priority_engine.py`: Five-factor deadline-aware parcel priority scoring engine.
     - `route_generator.py`: Baseline feasible route construction (deadline-ordered greedy insertion + 2-opt polish).
     - `route_stability.py`: Invariant guard (completed prefix + current in-transit destination locked) and route-change stability gate.
     - `route_optimizer.py`: Multi-seed Or-opt + 2-opt local search with factual explanation synthesis.
     - `performance_metrics.py`: Three-way operational comparison engine (Original Baseline vs Disrupted Original vs Lantern Optimized).

2. **Simulation Engine (`backend/app/simulation/`)**:
   - `city_network.py`: Explicitly simulated 10km x 10km Meridian Metro grid partitioned into 6 named road corridors.
   - `parcel_dataset.py`: Deterministic 30-parcel dataset (`P01`..`P30`) with calibrated delivery windows, service times, priority tiers, and SLA penalties.
   - `simulation_engine.py`: Stateful shift orchestrator supporting courier progression, live disruption injection, preset scenarios (`NORMAL`, `MODERATE_FOG`, `SEVERE_FOG`, `FOG_AND_TRAFFIC`, `MINOR_SLOWDOWN`), alert generation, and optimization execution.

3. **Backend API & AWS Integration Layer (`backend/app/api/`, `services/`, `integrations/`)**:
   - FastAPI + Pydantic v2 REST endpoints validating all inputs and sanitizing non-finite values (`inf` for unreachable road closures).
   - `AWSIntegrationManager` probes real `boto3` credentials and environment variables, connecting to DynamoDB, Bedrock, Location Service, and SNS only when configured and falling back transparently to local execution otherwise.

4. **Frontend Control Tower (`frontend/src/`)**:
   - React + TypeScript + Vite single-page operational console (`LANTERN RESILIENCE CONTROL TOWER`) featuring 7 functional modules: Command Center, Live Operations, Delivery Intelligence, Route Laboratory, Decision History, Performance Analytics, and System Configuration.

## Data Flow During Disruption Response

```
Dispatcher / Scenario Preset
        │
        ▼
[SimulationEngine.inject_disruption] ──► Recomputes TravelTimeMatrix & StopETAs
        │
        ▼
[optimize_remaining_route]
   ├── Locks completed_stops + current_destination
   ├── Computes 5-factor ParcelPriorityScore ranking
   ├── Generates 4 candidate seeds + Or-opt / 2-opt local search minimizing J
   └── Evaluates StabilityAssessment (changed stops vs net improvement)
        │
        ├── Accepted? ──► Updates current_route & persists decision (DynamoDB if enabled)
        └── Rejected? ──► Retains active route & records stability explanation
```
