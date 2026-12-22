# Lantern 2.0 — Originality & Attribution Audit

## Audit Scope

This audit documents every module, third-party dependency, dataset, and external integration in Lantern 2.0 as verified directly from the project repository.

## 1. Original Modules Developed Specifically for Lantern 2.0

### Optimization & Simulation Engine (`backend/app/optimization/`, `backend/app/simulation/`)
- `models.py`: Original domain dataclasses (`Parcel`, `Depot`, `RoadCorridor`, `DisruptionEvent`, `StopETA`, `RouteEvaluation`, `StabilityAssessment`, `OptimizationDecision`).
- `travel_time.py`: Original corridor-sampling circuity distance and cumulative disruption travel-time matrix.
- `eta_calculator.py`: Original arrival, waiting, departure, slack, penalty, and objective `J` evaluator.
- `risk_assessment.py`: Original ETA-derived risk classification thresholds.
- `priority_engine.py`: Original five-factor deadline-aware parcel priority scoring model.
- `route_generator.py`: Original deadline-ordered greedy insertion + 2-opt baseline route builder.
- `route_stability.py`: Original invariant enforcement (completed stops + in-transit destination preservation) and net-improvement stability gate.
- `route_optimizer.py`: Original multi-seed Or-opt + 2-opt local search with factual explanation synthesizer.
- `performance_metrics.py`: Original three-way comparison metrics engine.
- `city_network.py`, `parcel_dataset.py`, `simulation_engine.py`: Original deterministic 30-parcel Meridian Metro simulation dataset and state manager.

### Backend API, Services & Infrastructure (`backend/app/`, `infrastructure/`)
- `models/schemas.py`, `api/routes.py`, `main.py`, `services/simulation_service.py`, `services/notification_service.py`, `integrations/aws_adapter.py`, `infrastructure/template.yaml`, `infrastructure/lambda_handler.py`.

### Frontend Application (`frontend/src/`)
- Original dark-charcoal/amber **LANTERN RESILIENCE CONTROL TOWER** CSS design system (`styles/lantern.css`).
- Custom interactive SVG vector map (`components/CityMap.tsx`) and SVG performance charts (`components/AnalyticsCharts.tsx`).
- 7 original pages (`CommandCenterPage`, `LiveOperationsPage`, `DeliveryIntelligencePage`, `RouteLaboratoryPage`, `DecisionHistoryPage`, `PerformanceAnalyticsPage`, `SystemConfigurationPage`).

## 2. Third-Party Libraries (Used Strictly for Standard Infrastructure)

- **Backend**: `fastapi`, `uvicorn`, `pydantic`, `pytest`, `httpx`, `boto3`, `python-dotenv`.
- **Frontend**: `react`, `react-dom`, `lucide-react`, `typescript`, `vite`, `@vitejs/plugin-react`.
- **Fonts**: `Inter` and `JetBrains Mono` loaded via Google Fonts stylesheet in `frontend/index.html`.

## 3. External Templates / Copied Code

- **External application templates used**: None. All layouts, components, CSS, and algorithms were authored specifically for Lantern 2.0.
- **Reused repository code**: None.

## 4. Datasets & Telemetry Attribution

- All 30 parcels (`P01`–`P30`), customer labels, addresses, coordinates, and 6 road corridors are **100% synthetic/simulated** (`is_simulated_data = True`) created specifically for Lantern 2.0. No proprietary Amazon or third-party delivery dataset is used or claimed.

## 5. Similarity Check Statement

- No automated external plagiarism/similarity scanner (e.g., Turnitin/Moss/Copyleaks) is installed in this local environment; therefore, no synthetic plagiarism percentage is claimed or fabricated. All source files were authored from scratch for this project.
