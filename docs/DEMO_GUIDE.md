# Lantern 2.0 — Live Hackathon Demonstration Guide

Follow this reproducible end-to-end walkthrough without modifying code or data:

1. **Start Backend & Frontend** (see `README.md` commands) and open **Command Center** (`http://localhost:5173`).
2. **Baseline Normal Conditions**:
   - Confirm 30 parcels are loaded on the **Meridian Metro (Simulated)** interactive map (`On-Track` / `At-Risk`, `0` Late, `NORMAL`).
   - Click any parcel pin (e.g., `P10` or `P14`) to inspect its deadline, predicted ETA, priority score, and route position.
3. **Mid-Shift Progression**:
   - Click **Advance +5 Stops** (or select **Scenario C: Severe Fog Outbreak** in the top scenario bar). Notice 5 stops become `COMPLETED` (grey) and stop #6 (`P06`) is locked as `IN_TRANSIT`.
4. **Inject Severe Fog**:
   - Click **Severe Fog** in the Disruption Injector (if starting from Normal + 5 stops).
   - Observe affected corridors (`Central Fog Belt`, `North Harbor`, `Eastside Industrial`) turn amber/red dashed on the map, operational alerts flag exposed deadlines, and `Likely-to-Miss` count rises from `0` to `4` (penalty `393.0`).
5. **Run Lantern Optimizer**:
   - Click **Run Lantern Optimizer**.
   - Watch the solid amber revised route update on the map while the dashed grey original route remains visible for comparison.
6. **Inspect Intelligence Modules**:
   - Open **Delivery Intelligence** to show:
     - **Module 1 (Deadline Protection)**: exact 5-factor priority score breakdown.
     - **Module 2 (Route Stability)**: 5 completed stops preserved, current destination `P06` locked, changed stops count, and net objective improvement.
     - **Module 3 (Explainable Decision Intelligence)**: factual numbers-backed explanation of moved parcels and rescued deadlines.
7. **Demonstrate Stability Rejection**:
   - Switch top scenario selector to **Scenario E: Minor Localized Slowdown (Stability Gate)** and click **Run Lantern Optimizer**.
   - Show that Lantern evaluates a 2-stop candidate swap and **rejects** it because the `28.0` stability penalty outweighs the `0.1` raw savings.
8. **Customer Notifications & Three-Way Analytics**:
   - Switch back to **Scenario C: Severe Fog Outbreak**, optimize, open **Live Operations**, and click **Generate Customer Notifications** to display engine-verified ETA messages.
   - Open **Performance Analytics** to show the 3-way comparison chart and table (**Original Normal** vs **Disrupted Original** vs **Lantern Optimized**).
   - Open **Route Laboratory** to experiment with **Scenario D: Fog + Traffic** or custom multi-disruption stacks.
9. **Reset Anytime**: Click **Reset Simulation** in Command Center to return cleanly to `Scenario A: Normal`.
