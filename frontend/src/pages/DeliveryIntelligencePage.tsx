import React from 'react';
import { Anchor, BrainCircuit, ShieldCheck } from 'lucide-react';
import type { SimulationState } from '../types/lantern';

interface DeliveryIntelligencePageProps {
  state: SimulationState;
  busy: boolean;
  onOptimize: () => Promise<void>;
}

export const DeliveryIntelligencePage: React.FC<DeliveryIntelligencePageProps> = ({
  state,
  busy,
  onOptimize,
}) => {
  const decision = state.latest_decision;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      {/* Objective Formula Header */}
      <div
        className="panel"
        style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          flexWrap: 'wrap',
          gap: 12,
        }}
      >
        <div>
          <div className="panel-title">Weighted Optimization Objective</div>
          <div className="mono" style={{ marginTop: 6, fontSize: 14, color: '#fcd34d' }}>
            J = {state.weights.alpha_late_penalty} × LatePenalty + {state.weights.beta_travel_time}{' '}
            × TravelTime + {state.weights.gamma_route_change} × ChangedStops
          </div>
          <div style={{ marginTop: 4, fontSize: 12, color: 'var(--text-secondary)' }}>
            Current Active Objective J ={' '}
            <span className="mono" style={{ color: '#fff', fontWeight: 700 }}>
              {state.current_evaluation.objective_score.toFixed(2)}
            </span>{' '}
            · Min Net Benefit Gate:{' '}
            <span className="mono">{state.weights.min_net_improvement.toFixed(1)}</span>
          </div>
        </div>
        <button className="btn btn-primary" disabled={busy} onClick={() => onOptimize()}>
          Re-Evaluate &amp; Optimize Now
        </button>
      </div>

      {/* Module 1: Deadline Protection Intelligence */}
      <div className="panel">
        <div className="panel-header">
          <span className="panel-title">
            <ShieldCheck size={15} color="#10b981" /> Module 1: Deadline Protection Intelligence
          </span>
          <span className="mono" style={{ fontSize: 11.5, color: 'var(--text-secondary)' }}>
            Top {Math.min(12, state.priority_ranking.length)} Remaining Parcels by Computed Score
          </span>
        </div>
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Rank</th>
                <th>Parcel</th>
                <th>Total Score</th>
                <th>Urgency</th>
                <th>Delay Press.</th>
                <th>Penalty Wt.</th>
                <th>Travel Eff.</th>
                <th>Feasibility</th>
                <th>ETA / Deadline</th>
                <th>Factual Priority Rationale</th>
              </tr>
            </thead>
            <tbody>
              {state.priority_ranking.slice(0, 12).map((item, idx) => (
                <tr key={item.parcel_id}>
                  <td className="mono">#{idx + 1}</td>
                  <td className="mono" style={{ fontWeight: 700 }}>
                    {item.parcel_id}
                  </td>
                  <td className="mono" style={{ color: 'var(--accent-amber)', fontWeight: 700 }}>
                    {item.total_score.toFixed(1)}
                  </td>
                  <td className="mono">{item.urgency_component.toFixed(1)}</td>
                  <td className="mono">{item.delay_component.toFixed(1)}</td>
                  <td className="mono">{item.penalty_component.toFixed(1)}</td>
                  <td className="mono">{item.travel_efficiency_component.toFixed(1)}</td>
                  <td>
                    <span className={`pill ${item.is_feasible ? 'pill-green' : 'pill-red'}`}>
                      {item.is_feasible ? 'RESCUABLE' : 'CONSTRAINED'}
                    </span>
                  </td>
                  <td className="mono">
                    {item.predicted_arrival !== null ? `${item.predicted_arrival.toFixed(1)}m` : 'INF'}{' '}
                    / {item.time_window_end.toFixed(0)}m
                  </td>
                  <td style={{ fontSize: 12, color: 'var(--text-secondary)', maxWidth: 320 }}>
                    {item.explanation}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Module 2 & Module 3 Side-by-Side */}
      <div className="two-col">
        {/* Module 2: Route Stability Intelligence */}
        <div className="panel">
          <div className="panel-header">
            <span className="panel-title">
              <Anchor size={15} color="#38bdf8" /> Module 2: Route Stability Intelligence
            </span>
            {decision && (
              <span className={`pill ${decision.stability.accepted ? 'pill-green' : 'pill-amber'}`}>
                {decision.stability.accepted ? 'ACCEPTED' : 'REJECTED / RETAINED'}
              </span>
            )}
          </div>

          {!decision ? (
            <div style={{ fontSize: 12.5, color: 'var(--text-muted)' }}>
              Run the Lantern Optimizer to inspect stability gate metrics between the previous
              route and candidate sequence.
            </div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 12, fontSize: 12.5 }}>
              <div
                style={{
                  display: 'grid',
                  gridTemplateColumns: 'repeat(3, 1fr)',
                  gap: 8,
                }}
              >
                <div className="kpi-card">
                  <div className="kpi-label">Changed Stops</div>
                  <div className="kpi-value">{decision.stability.changed_stops_count}</div>
                </div>
                <div className="kpi-card">
                  <div className="kpi-label">Stability Penalty</div>
                  <div className="kpi-value" style={{ color: 'var(--status-amber)' }}>
                    {decision.stability.route_change_penalty.toFixed(1)}
                  </div>
                </div>
                <div className="kpi-card">
                  <div className="kpi-label">Net Benefit</div>
                  <div
                    className="kpi-value"
                    style={{
                      color:
                        decision.stability.net_improvement >= state.weights.min_net_improvement
                          ? 'var(--status-green)'
                          : 'var(--status-red)',
                    }}
                  >
                    {decision.stability.net_improvement >= 0 ? '+' : ''}
                    {decision.stability.net_improvement.toFixed(1)}
                  </div>
                </div>
              </div>

              <div
                style={{
                  padding: 10,
                  borderRadius: 6,
                  background: 'var(--bg-surface-elevated)',
                  border: '1px solid var(--border-subtle)',
                  lineHeight: 1.45,
                }}
              >
                {decision.stability.reason}
              </div>

              <div>
                <div style={{ color: 'var(--text-secondary)', marginBottom: 4, fontSize: 11.5 }}>
                  Preserved Completed Prefix ({decision.stability.completed_stops.length}) &amp;
                  Locked Next Destination ({decision.stability.current_destination || 'None'})
                </div>
                <div className="route-chip-list">
                  {decision.stability.completed_stops.map((pid) => (
                    <span key={pid} className="route-chip completed">
                      {pid}
                    </span>
                  ))}
                  {decision.stability.current_destination && (
                    <span className="route-chip current-dest">
                      {decision.stability.current_destination} (LOCKED)
                    </span>
                  )}
                </div>
              </div>

              <div>
                <div style={{ color: 'var(--text-secondary)', marginBottom: 4, fontSize: 11.5 }}>
                  Proposed Remaining Sequence
                </div>
                <div className="route-chip-list">
                  {decision.stability.proposed_remaining_route.map((pid) => {
                    const isMoved = decision.stability.moved_parcels.some(
                      (m) => m.parcel_id === pid
                    );
                    return (
                      <span
                        key={pid}
                        className={`route-chip ${
                          pid === decision.stability.current_destination
                            ? 'current-dest'
                            : isMoved
                            ? 'moved'
                            : ''
                        }`}
                      >
                        {pid}
                      </span>
                    );
                  })}
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Module 3: Explainable Decision Intelligence */}
        <div className="panel">
          <div className="panel-header">
            <span className="panel-title">
              <BrainCircuit size={15} color="#f59e0b" /> Module 3: Explainable Decision Intelligence
            </span>
            {decision && <span className="mono pill pill-neutral">{decision.decision_id}</span>}
          </div>
          {!decision ? (
            <div style={{ fontSize: 12.5, color: 'var(--text-muted)' }}>
              No optimization run recorded yet in this session.
            </div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 9 }}>
              {decision.explanations.map((exp, i) => (
                <div
                  key={i}
                  style={{
                    padding: '10px 12px',
                    borderRadius: 6,
                    background: 'var(--bg-surface-elevated)',
                    borderLeft: '3px solid var(--accent-amber)',
                    fontSize: 12.5,
                    lineHeight: 1.45,
                    color: 'var(--text-primary)',
                  }}
                >
                  {exp}
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
