# LANTERN 2.0 — Complete Project Explanation, User Guide & Hackathon Video Recording Script

> **Tagline:** *"When the plan breaks, intelligence takes over."*  
> **Document Purpose:** Explains everything built in Lantern 2.0, how the website and optimization engine work together, how to operate every screen, and provides a ready-to-use video recording script on the final section.

---

## 1. What Is Lantern 2.0?

Most delivery apps only *track* parcels after something goes wrong. **Lantern 2.0 (Resilience Control Tower)** is a **disruption-aware delivery decision intelligence platform** built to actively **protect customer delivery promises** when real-world disruptions hit mid-shift.

Imagine a delivery partner starting a shift at **08:00** from the central hub (**Meridian Central Hub**) with **30 parcels (`P01`–`P30`)**, each with its own promised delivery time window, service duration, priority tier (`P1`, `P2`, `P3`), and late-delivery SLA penalty.

Under normal road conditions, all 30 deliveries follow an efficient baseline route with **0 late parcels**. Suddenly, mid-shift—after 5 deliveries are already completed and stop #6 is in transit—**dense fog**, **traffic congestion**, or a **road closure** hits selected corridors. Travel times jump, promised ETAs slip, and multiple parcels become **At-Risk** or **Likely-to-Miss**.

Lantern 2.0 answers six operational questions automatically using a **real Python optimization engine**:
1. **Which parcels are at risk** or likely to miss their promised deadlines?
2. **Which deliveries should receive priority** based on urgency, delay, penalty exposure, proximity, and feasibility?
3. **Which revised delivery sequence** produces the best feasible outcome?
4. **How do we avoid chaotic, unnecessary route changes** (Route Stability Intelligence)?
5. **What are the exact updated ETAs** for every customer?
6. **Why did the system make each decision** in plain, auditable numbers?

---

## 2. What We Built (Architecture & Components)

Lantern 2.0 is divided into four clean, independent layers inside `lantern-2/`:

### A. Pure Python Optimization Engine (`backend/app/optimization/`)
- **No AI hallucinations in routing:** Generative AI never invents routes or ETAs. All calculations are deterministic Python math.
- **Corridor-Aware Travel-Time Matrix (`travel_time.py`):** Models a `10km × 10km` simulated city divided into **6 named corridors** (`Central Fog Belt`, `Northbound Harbor Arterial`, `Eastside Industrial Parkway`, `Midtown Ridge Corridor`, `Southgate Express Loop`, `Westbridge Canal Road`). Each route leg samples 7 points across corridors so disruptions accurately slow only the legs passing through affected zones. Road closures assign `+∞` travel time to blocked parcels so they are isolated cleanly.
- **Exact ETA & Waiting-Time Math (`eta_calculator.py`):**
  - `Arrival Time = Previous Departure Time + Travel Time`
  - `Waiting Time = max(0, Window Start − Arrival Time)`
  - `Departure Time = max(Arrival Time, Window Start) + Service Time`
- **Risk Assessment (`risk_assessment.py`):**
  - `ON-TRACK` (Green): Predicted arrival leaves more than `12 min` slack before deadline.
  - `AT-RISK` (Amber): Predicted arrival is within `0–12 min` of deadline.
  - `LIKELY-TO-MISS` (Red): Predicted arrival exceeds the deadline (or parcel is unreachable).
- **Deadline-Aware Priority Scoring (`priority_engine.py`):** Scores remaining parcels across 5 real inputs: Urgency, Predicted Delay Pressure, Penalty Exposure, Travel Efficiency from the courier's current position, and Direct Feasibility.
- **Dynamic Optimizer & Stability Gate (`route_optimizer.py`, `route_stability.py`):**
  - Minimizes weighted objective:  
    `J = α × Total Late Penalty + β × Total Travel Time + γ × Changed Stops`
  - **Hard Invariants:** Never modifies already-completed stops and never alters the courier's current in-transit destination.
  - Uses multi-seed **Or-opt** (single-stop relocation) and **2-opt** (segment reversal) local search.
  - Rejects minor route swaps if the stability cost (`γ × Changed Stops`) outweighs the operational benefit.

### B. Deterministic 30-Parcel Simulation (`backend/app/simulation/`)
- Reproducible 30-parcel dataset (`P01`–`P30`) and 5 ready-to-run scenarios (`NORMAL`, `MODERATE_FOG`, `SEVERE_FOG`, `FOG_AND_TRAFFIC`, `MINOR_SLOWDOWN`).

### C. FastAPI REST Backend & Honest AWS Adapters (`backend/app/api/`, `backend/app/integrations/`)
- Exposes REST endpoints (`/api/simulation/start`, `/api/simulation/advance`, `/api/disruptions/inject`, `/api/routes/optimize`, `/api/deliveries`, `/api/analytics`, `/api/notifications/generate`, `/api/laboratory/run`, `/api/config/weights`, `/api/health`) and serves the compiled React frontend directly at `http://127.0.0.1:8000/`.
- Includes real `boto3` integration code for **Amazon DynamoDB**, **Amazon Bedrock**, **Amazon Location Service**, and **Amazon SNS**, plus an AWS SAM template (`infrastructure/template.yaml`) and Lambda handler (`infrastructure/lambda_handler.py`).
- When AWS credentials are not configured in the environment, the backend transparently reports `LOCAL_FALLBACK` mode rather than faking cloud connectivity.

### D. React + TypeScript Frontend — *LANTERN RESILIENCE CONTROL TOWER* (`frontend/src/`)
Designed with a high-contrast dark charcoal and warm amber operations-center theme, featuring **7 functional pages**:

1. **Command Center** — Primary live operations cockpit:
   - **KPI Summary Strip:** Total Parcels (`30`), Completed, Remaining, On-Track, At-Risk, Likely-to-Miss, and Disruption Level.
   - **Central Interactive Simulated Map:** Clearly labelled `LOCAL SIMULATED CITY NETWORK — MERIDIAN METRO (10km × 10km)`. Shows the Depot, live Courier beacon, 6 road corridors (turning amber/red dashed when disrupted), dashed Original Route, solid amber Revised Route, and 30 clickable color-coded parcel pins. Clicking any parcel opens the **Parcel Telemetry Inspector**.
   - **Action Bar:** `Run Lantern Optimizer`, `Advance +1 Stop`, `Advance +5 Stops`, `Reset Simulation`, and `Overlay Original Route` toggle.
   - **Disruption Injector & Operational Alerts:** One-click buttons for Normal Conditions, Moderate Fog, Severe Fog, Traffic Jam, Custom Road Corridor Slowdown slider, and Road Closure, paired with live engine-generated Operational Alerts.
2. **Live Operations** — Complete 30-parcel delivery manifest table (searchable and filterable by status/risk) + **Customer Communication Module** (`Generate Customer Notifications` button creating grounded ETA update messages from Python outputs via Amazon Bedrock or local fallback).
3. **Delivery Intelligence** — Visualizes Lantern's 3 core intelligence modules:
   - **Module 1: Deadline Protection Intelligence** (5-factor score breakdown per parcel).
   - **Module 2: Route Stability Intelligence** (preserved completed stops, locked destination, changed stops count, stability penalty, and Accepted/Rejected verdict).
   - **Module 3: Explainable Decision Intelligence** (plain-English, numbers-backed explanations of every route adjustment).
4. **Route Laboratory** — Experiment sandbox for judges and dispatchers. Pick any preset scenario (`A`–`E`) or build a custom multi-disruption stack with a completed-stops slider, then view **3 synchronized maps side by side**: *Baseline Plan* vs *Disrupted Original* vs *Lantern Optimized*.
5. **Decision History** — Expandable audit log of every optimization run (`OPT-...`), trigger reason, stability verdict, penalty delta, and factual explanations.
6. **Performance Analytics** — Three-way comparison charts and full metrics table (**Original Normal** vs **Disrupted Original** vs **Lantern Optimized**) plus an honest trade-off summary.
7. **System Configuration** — Live sliders/inputs to tune optimization weights (`α`, `β`, `γ`, risk threshold, minimum net improvement) in real time, plus live AWS service connection diagnostics.

---

## 3. How to Start & Use the Website

### Starting the Application
Open PowerShell in `lantern-2\backend` and run:
```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```
Then open **`http://127.0.0.1:8000/`** in your browser.  
*(If developing frontend code with Vite hot-reload, run `.\start_lantern.ps1` from `lantern-2\` and open `http://localhost:5173/`.)*

### Recommended 6-Step Operational Flow
1. Start on **Command Center** (`Scenario A: Normal`). Verify all 30 parcels are feasible with `0` late deliveries.
2. Click **Advance +5 Stops** (or pick **Scenario C: Severe Fog Outbreak** from the top-right dropdown). Notice 5 stops turn grey (`COMPLETED`) and stop #6 (`P10`) gets a blue ring (`IN_TRANSIT`).
3. If starting from Normal + 5 stops, click **Severe Fog** in the Disruption Injector. Watch corridors highlight red, alerts fire, and `Likely-to-Miss` jump to `4` (penalty `393.0`).
4. Click **Run Lantern Optimizer**. Watch the solid amber route adapt around high-penalty deadlines (`10` stops adjusted, `4` deadlines rescued, late penalty dropped to `0.0`).
5. Inspect **Delivery Intelligence**, **Live Operations** (click **Generate Customer Notifications**), **Performance Analytics**, and **Decision History**.
6. Switch the top scenario selector to **Scenario E: Minor Localized Slowdown** and click **Run Lantern Optimizer** to see **Route Stability Intelligence** reject an unnecessary 2-stop swap (`28.0` stability penalty vs `0.1` raw savings).

---

## 4. Video Recording Guide & Spoken Script (Prototype Demo)

Use this section as your **complete shot-by-shot recording blueprint** (target length: **3 to 4 minutes**). Record your screen at `1920×1080` (`100%` browser zoom) with `http://127.0.0.1:8000/` open on **Command Center**.

### Pre-Recording Checklist
- [ ] Start backend server (`uvicorn app.main:app --host 127.0.0.1 --port 8000`).
- [ ] Open `http://127.0.0.1:8000/` in browser, maximize window, hide bookmarks bar.
- [ ] Click **Reset Simulation** so you start cleanly at `Scenario A: Normal`, `Clock 08:00`, `0/30` done.

---

### Scene 1 — Introduction & Problem Statement (0:00 – 0:30)
- **On Screen:** Keep mouse steady over **Command Center** showing the full 30-parcel Meridian Metro map.
- **Voiceover Script:**
  > *"Hi everyone, this is **Lantern 2.0** — a disruption-aware delivery decision intelligence platform. Most delivery dashboards only show tracking dots after a parcel is already late. Lantern solves the harder operational problem: when unexpected fog, traffic congestion, or road closures break the original route mid-shift, how do we protect the maximum number of customer delivery promises without causing chaotic route changes? As our tagline says: **When the plan breaks, intelligence takes over.**"*

### Scene 2 — Baseline Normal Operations & Interactive Map (0:30 – 1:00)
- **Actions on Screen:**
  1. Point to the top KPI strip (`30 Total`, `0 Likely-to-Miss`, `NORMAL`).
  2. Click parcel **`P10`** or **`P14`** on the map so the **Parcel Telemetry Inspector** appears below the map.
  3. Click **Advance +5 Stops** to simulate mid-shift progress (`5/30` completed, `P10` locked in transit).
- **Voiceover Script:**
  > *"Here in the **Command Center**, we have a deterministic 30-parcel simulation across 6 urban corridors. Under normal conditions, our Python route generator builds a feasible baseline route with zero late deliveries. Clicking any stop opens its exact telemetry—promised window, predicted ETA, priority score, and SLA penalty. Now let's advance the courier 5 stops into the shift: 5 deliveries are completed in grey, and the courier's current in-transit destination is locked in blue."*

### Scene 3 — Injecting Severe Fog & Real-Time Risk Detection (1:00 – 1:35)
- **Actions on Screen:**
  1. Click **Severe Fog** in the **Disruption Injector** panel on the right.
  2. Hover over the red-hatched affected corridors (`Central Fog Belt`, `North Harbor`, `Eastside Industrial`) and point to the **Operational Alerts** panel and KPI strip (`4 Likely-to-Miss`, `Penalty 393`).
- **Voiceover Script:**
  > *"Suddenly, severe fog hits three major corridors, increasing travel time by 2.35x across legs passing through those zones. Immediately, Lantern's travel-time matrix and ETA calculator recompute every downstream stop. Four parcels become Likely-to-Miss and four become At-Risk, exposing nearly 393 SLA penalty units. Operational alerts flag the exact affected corridors and exposed deadlines."*

### Scene 4 — Running the Python Optimization Engine (1:35 – 2:15)
- **Actions on Screen:**
  1. Click **Run Lantern Optimizer** (amber button).
  2. Show the solid amber **Active / Revised Route** visibly diverging from the dashed grey **Original Route** while KPI `Likely-to-Miss` drops from `4` to `0`.
  3. Click **Delivery Intelligence** in the left sidebar and scroll briefly through **Module 1 (Deadline Protection)**, **Module 2 (Route Stability)**, and **Module 3 (Explainable Decision Intelligence)**.
- **Voiceover Script:**
  > *"Now I click **Run Lantern Optimizer**. Importantly, generative AI is never allowed to invent routes—a pure Python Or-opt and 2-opt optimizer evaluates our weighted objective balancing late penalties, travel time, and route-change stability. All 5 completed deliveries and the current in-transit destination remain strictly locked. In seconds, Lantern adjusts 10 remaining stops and rescues all 4 exposed deadlines—cutting late penalty from 393 down to zero. Inside **Delivery Intelligence**, dispatchers can inspect the 5-factor priority score for each parcel, verify Route Stability metrics, and read factual explanations generated directly from engine numbers."*

### Scene 5 — Route Stability Rejection Demo (2:15 – 2:45)
- **Actions on Screen:**
  1. In the top-right scenario dropdown, select **Scenario E: Minor Localized Slowdown (Stability Gate)**.
  2. Click **Run Lantern Optimizer** (either in Command Center or Delivery Intelligence) and show the **REJECTED / RETAINED** badge in Module 2.
- **Voiceover Script:**
  > *"Great optimization also means knowing when NOT to change the route. When I load Scenario E—a minor 12% slowdown—and run the optimizer, Lantern finds a 2-stop swap that saves almost nothing, and **Route Stability Intelligence rejects it** because the disruption cost of 28 points outweighs the tiny 0.1-point gain. The driver keeps the stable plan."*

### Scene 6 — Route Laboratory, Notifications, Analytics & AWS Architecture (2:45 – 3:35)
- **Actions on Screen:**
  1. Switch back to **Scenario C: Severe Fog Outbreak** in the top dropdown and click **Run Lantern Optimizer**.
  2. Open **Live Operations** → click **Generate Customer Notifications** to show grounded ETA messages (`LOCAL_FALLBACK` / `LOCAL_PREVIEW_NOT_SENT`).
  3. Open **Performance Analytics** to show the 3-way charts and comparison table (**Original Normal** vs **Disrupted Original** vs **Lantern Optimized**).
  4. Open **Route Laboratory** → click **Scenario D: Fog Followed by Traffic Congestion** to show the 3-map side-by-side comparison.
  5. Open **System Configuration** briefly to show live objective weights (`α, β, γ`) and AWS status (`DynamoDB`, `Bedrock`, `Location Service`, `SNS`).
- **Voiceover Script:**
  > *"In **Live Operations**, Lantern generates verified customer ETA notifications—using Amazon Bedrock when connected or our deterministic local fallback offline—without ever inventing delivery times. **Performance Analytics** honestly compares the original plan, disrupted plan, and Lantern's optimized plan side by side. **Route Laboratory** lets operators test stacked disruptions like fog plus traffic across three synchronized maps. Finally, **System Configuration** exposes live objective weights and transparent AWS integration status for DynamoDB, Bedrock, Location Service, and SNS, backed by our AWS SAM template and Lambda handler. Thank you for watching Lantern 2.0!"*
