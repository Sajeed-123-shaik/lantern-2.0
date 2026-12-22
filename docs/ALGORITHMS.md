# Lantern 2.0 — Optimization & Mathematical Algorithms

## 1. Corridor-Aware Travel Time Model

Locations in Meridian Metro (`10km x 10km`) have planar coordinates `(x_km, y_km)` and simulated `(latitude, longitude)`. Road distance between nodes `u` and `v` applies an urban circuity factor of `1.18`:

```
D(u, v) = 1.18 * sqrt((x_v - x_u)^2 + (y_v - y_u)^2)
```

Along each leg `(u, v)`, 7 evenly spaced sample points determine which of the 6 named road corridors the leg traverses and in what coverage fraction `f_c`. Baseline travel time averages corridor speeds with a `1.2 min` minimum dispatch turn floor. Under active disruptions, corridor excess slowdown `e_c = sum(multiplier - 1.0)` scales leg travel time by:

```
T_current(u, v) = T_base(u, v) * (1 + sum_c e_c * (0.35 + 0.65 * f_c))
```

Road closures affecting parcel `p` set `T_current(*, p) = +inf`, preventing unreachable stops from corrupting downstream reachable ETAs.

## 2. Exact Stop ETA & Waiting Time Calculation

Given previous node `u` with departure clock `D_prev`:

```
Arrival(v)   = D_prev + T_current(u, v)
Waiting(v)   = max(0, WindowStart(v) - Arrival(v))
Departure(v) = max(Arrival(v), WindowStart(v)) + ServiceTime(v)
Lateness(v)  = max(0, Arrival(v) - WindowEnd(v))
Slack(v)     = WindowEnd(v) - Arrival(v)
```

## 3. Risk Classification

Each remaining stop is classified strictly from its calculated ETA:

- `LIKELY-TO-MISS`: `Arrival(v) = +inf` or `Arrival(v) > WindowEnd(v)`
- `AT-RISK`: `0 <= WindowEnd(v) - Arrival(v) <= risk_threshold_min` (default `12.0` min)
- `ON-TRACK`: `WindowEnd(v) - Arrival(v) > risk_threshold_min`

## 4. Deadline-Aware Priority Scoring

Remaining parcels are ranked by a deterministic composite score across 5 operational factors:

1. **Urgency** (`0..40`): `min(40, 900 / (max(1, WindowEnd - current_time) + 15))`
2. **Predicted Delay Pressure** (`0..35`): scales up when projected ETA already exceeds or nears deadline.
3. **Penalty Exposure** (`0..30`): `(late_delivery_penalty / 6) + (priority_tier - 1) * 5`
4. **Travel Efficiency** (`0..15` or `-25` if unreachable): proximity from courier's current node.
5. **Direct Feasibility** (`+12`, `-8`, or `-50`): whether serving the parcel immediately satisfies both its deadline and courier shift end (`480 min`).

## 5. Weighted Optimization Objective & Hard Constraints

Candidate sequences minimize:

```
J = alpha * TotalLatePenalty + beta * TotalTravelTime + gamma * ChangedStops
```

Default weights: `alpha = 1.0`, `beta = 0.45`, `gamma = 14.0`, `lateness_per_min_penalty = 1.5`, `min_net_improvement = 8.0`.

Hard operational invariants enforced independently of `J`:
- Completed stops are frozen and never re-entered into the remaining route.
- The courier's current in-transit destination remains locked as the immediate next stop.
- Reachable deliveries must depart within the shift limit (`480 min`).
- Unreachable stops are isolated at the route tail.

## 6. Local Search & Route Stability Gate

`optimize_remaining_route` evaluates four distinct seeds (current order, priority-score order, earliest-deadline greedy insertion, penalty-weighted greedy insertion) and refines each via **Or-opt (single-stop relocation)** and **2-opt (segment reversal)** local search.

If stability-penalized search yields zero changes during an active disruption, the engine also computes the best unpenalized (`gamma = 0`) candidate so **Route Stability Intelligence** can inspect and explicitly reject marginal swaps whose net improvement fails the `min_net_improvement` threshold.
