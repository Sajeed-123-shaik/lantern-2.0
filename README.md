# LANTERN 2.0 — Disruption-Aware Delivery Decision Intelligence

> *"When the plan breaks, intelligence takes over."*

Lantern 2.0 is an original delivery resilience decision-support platform featuring a pure Python optimization engine, a deterministic 30-parcel urban disruption simulator, a FastAPI REST backend, optional AWS cloud adapters (DynamoDB, Bedrock, Location Service, SNS, Lambda/SAM), and a React + TypeScript **Resilience Control Tower** frontend.

## Key Capabilities

- **Pure Python Optimization Core**: Corridor-aware travel-time matrices, exact arrival/waiting/departure ETA math, ETA-derived risk classification, 5-factor deadline-aware parcel priority scoring, and multi-seed Or-opt + 2-opt local search minimizing `J = α·Penalty + β·TravelTime + γ·RouteChanges`.
- **Route Stability Intelligence**: Preserves completed deliveries and the courier's current in-transit destination as hard invariants, and rejects insignificant route changes whose disruption penalty exceeds net operational benefit.
- **Explainable Decision Intelligence**: Every optimization decision produces factual, metric-backed explanations directly from engine outputs.
- **Route Laboratory & Three-Way Analytics**: Compare **Original Plan (Normal)** vs **Disrupted Original Plan** vs **Lantern Optimized Plan** across preset scenarios or custom multi-disruption stacks.
- **Honest AWS Integration**: Real `boto3` integration for DynamoDB, Bedrock, Location Service, and SNS with automatic credential/environment detection and transparent local fallback mode.

## Project Structure

```text
lantern-2/
├── backend/
│   ├── app/
│   │   ├── api/            # FastAPI REST endpoints
│   │   ├── integrations/   # Honest boto3 AWS adapters + local fallback
│   │   ├── models/         # Pydantic v2 request/response schemas
│   │   ├── optimization/   # Pure Python VRP-TW disruption optimization core
│   │   ├── services/       # Service orchestration & notification generator
│   │   ├── simulation/     # Deterministic 30-parcel Meridian Metro simulation
│   │   └── main.py
│   ├── tests/              # 15+ automated pytest suites
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/     # Interactive simulated city map & SVG charts
│   │   ├── pages/          # 7 functional Control Tower sections
│   │   ├── services/       # Typed API client
│   │   ├── styles/         # Dark charcoal & warm amber design system
│   │   └── types/
│   └── package.json
├── infrastructure/         # AWS SAM template & Lambda handler
├── docs/                   # Architecture, Algorithms, AWS Setup, Originality, Demo Guide
├── .env.example
└── README.md
```

## Quick Start

### Option A: Single-Command Unified Server (Simplest)

Because the FastAPI backend serves the compiled `frontend/dist` app at `/`, you can run the entire platform in **one terminal**:

```powershell
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000/` in your browser.

### Option B: Two-Server Development Mode (Hot Reload)

If you use Vite dev mode (`npm run dev`), **keep the backend running in Terminal 1** and run the frontend in a **second separate terminal**, or run the launcher script from the repo root:

```powershell
.\start_lantern.ps1
```

Open `http://localhost:5173/` in your browser. Vite automatically proxies `/api` requests to `http://127.0.0.1:8000`.

### 3. Run Automated Tests & Build Checks

```powershell
# Backend tests
cd backend
.\.venv\Scripts\python.exe -m pytest -v

# Frontend TypeScript & production build check
cd frontend
npm run build
```

## Documentation

- [System Architecture](docs/ARCHITECTURE.md)
- [Optimization & Mathematical Algorithms](docs/ALGORITHMS.md)
- [AWS Setup & Integration Status](docs/AWS_SETUP.md)
- [Originality & Attribution Audit](docs/ORIGINALITY_AUDIT.md)
- [Hackathon Live Demo Guide](docs/DEMO_GUIDE.md)
- [Project Walkthrough & Video Recording Script](docs/PROJECT_WALKTHROUGH_AND_VIDEO_SCRIPT.md)
