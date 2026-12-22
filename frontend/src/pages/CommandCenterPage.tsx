import React, { useState } from 'react';
import {
  AlertTriangle,
  CloudFog,
  Cpu,
  Navigation,
  Play,
  RotateCcw,
  ShieldAlert,
  Sliders,
  TrafficCone,
  Zap,
} from 'lucide-react';
import { CityMap } from '../components/CityMap';
import type { DisruptionType, SimulationState } from '../types/lantern';

interface CommandCenterPageProps {
  state: SimulationState;
  busy: boolean;
  onInjectDisruption: (payload: {
    disruption_type: DisruptionType;
    affected_corridors?: string[];
    speed_multiplier?: number;
    description?: string;
  }) => Promise<void>;
  onOptimize: () => Promise<void>;
  onAdvance: (stops: number) => Promise<void>;
  onReset: (scenarioId?: string) => Promise<void>;
}

export const CommandCenterPage: React.FC<CommandCenterPageProps> = ({
  state,
  busy,
  onInjectDisruption,
  onOptimize,
  onAdvance,
  onReset,
}) => {
  const [selectedParcelId, setSelectedParcelId] = useState<string | null>(
    state.current_destination || 'P06'
  );
  const [showOriginal, setShowOriginal] = useState(true);
  const [customCorridor, setCustomCorridor] = useState(
    state.corridors[0]?.corridor_id || 'CENTRAL_FOG_BELT'
  );
  const [customMultiplier, setCustomMultiplier] = useState(1.75);

  const selectedParcel =
    state.parcels.find((p) => p.parcel_id === selectedParcelId) || null;

  const disruptionPillClass =
    state.summary.disruption_level === 'NORMAL'
      ? 'pill-green'
      : state.summary.disruption_level === 'MODERATE' || state.summary.disruption_level === 'LOW'
      ? 'pill-amber'
      : 'pill-red';

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      {/* Operational Summary Strip */}
      <div className="kpi-grid">
        <div className="kpi-card">
          <div className="kpi-label">Total Parcels</div>
          <div className="kpi-value">{state.summary.total_parcels}</div>
          <div className="kpi-sub">Meridian Metro Shift</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Completed</div>
          <div className="kpi-value" style={{ color: '#94a3b8' }}>
            {state.summary.completed_deliveries}
          </div>
          <div className="kpi-sub">Preserved prefix</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Remaining</div>
          <div className="kpi-value">{state.summary.remaining_deliveries}</div>
          <div className="kpi-sub">
            Next: {state.current_destination || 'Shift Done'}
          </div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">On-Track</div>
          <div className="kpi-value" style={{ color: 'var(--status-green)' }}>
            {state.summary.on_track_parcels}
          </div>
          <div className="kpi-sub">Slack &gt; {state.weights.risk_threshold_min}m</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">At-Risk</div>
          <div className="kpi-value" style={{ color: 'var(--status-amber)' }}>
            {state.summary.at_risk_parcels}
          </div>
          <div className="kpi-sub">Near deadline</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Likely-to-Miss</div>
          <div className="kpi-value" style={{ color: 'var(--status-red)' }}>
            {state.summary.likely_to_miss_parcels}
          </div>
          <div className="kpi-sub">
            Penalty {state.current_evaluation.total_late_penalty.toFixed(0)}
          </div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Disruption Level</div>
          <div style={{ marginTop: 8 }}>
            <span className={`pill ${disruptionPillClass}`}>
              {state.summary.disruption_level}
            </span>
          </div>
          <div className="kpi-sub" style={{ marginTop: 6 }}>
            {state.active_disruptions.length} active event(s)
          </div>
        </div>
      </div>

      {/* Central Map + Controls Side Stack */}
      <div className="command-grid">
        <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
          {/* Interactive Map Controls Bar */}
          <div
            className="panel"
            style={{
              padding: '10px 14px',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              flexWrap: 'wrap',
              gap: 10,
            }}
          >
            <div style={{ display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>
              <button
                className="btn btn-primary"
                disabled={busy}
                onClick={() => onOptimize()}
              >
                <Cpu size={14} /> Run Lantern Optimizer
              </button>
              <button
                className="btn"
                disabled={busy || state.summary.remaining_deliveries === 0}
                onClick={() => onAdvance(1)}
              >
                <Play size={13} /> Advance +1 Stop
              </button>
              <button
                className="btn"
                disabled={busy || state.summary.remaining_deliveries === 0}
                onClick={() => onAdvance(5)}
              >
                <Navigation size={13} /> Advance +5 Stops
              </button>
              <button
                className="btn"
                disabled={busy}
                onClick={() => onReset('NORMAL')}
              >
                <RotateCcw size={13} /> Reset Simulation
              </button>
            </div>
            <label
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: 6,
                fontSize: 12,
                color: '#98a2b3',
                cursor: 'pointer',
              }}
            >
              <input
                type="checkbox"
                checked={showOriginal}
                onChange={(e) => setShowOriginal(e.target.checked)}
              />
              Overlay Original Route
            </label>
          </div>

          <CityMap
            depot={state.depot}
            corridors={state.corridors}
            affectedSegments={state.affected_segments}
            parcels={state.parcels}
            originalRoute={state.original_route}
            currentRoute={state.current_route}
            completedStops={state.completed_stops}
            currentDestination={state.current_destination}
            courierPosition={state.courier_position}
            selectedParcelId={selectedParcelId}
            onSelectParcel={setSelectedParcelId}
            showOriginalRoute={showOriginal}
            showRevisedRoute={true}
          />

          {/* Selected Parcel Inspector */}
          {selectedParcel && (
            <div className="panel">
              <div className="panel-header" style={{ marginBottom: 8 }}>
                <span className="panel-title">
                  Parcel Telemetry Inspector — {selectedParcel.parcel_id}
                </span>
                <div style={{ display: 'flex', gap: 6 }}>
                  <span className="pill pill-neutral">{selectedParcel.delivery_status}</span>
                  {selectedParcel.risk_level && (
                    <span
                      className={`pill ${
                        selectedParcel.risk_level === 'ON-TRACK'
                          ? 'pill-green'
                          : selectedParcel.risk_level === 'AT-RISK'
                          ? 'pill-amber'
                          : 'pill-red'
                      }`}
                    >
                      {selectedParcel.risk_level}
                    </span>
                  )}
                </div>
              </div>
              <div
                style={{
                  display: 'grid',
                  gridTemplateColumns: 'repeat(6, minmax(0, 1fr))',
                  gap: 10,
                  fontSize: 12.5,
                }}
              >
                <div>
                  <div style={{ color: 'var(--text-muted)', fontSize: 11 }}>Customer</div>
                  <div style={{ fontWeight: 600 }}>{selectedParcel.customer_name}</div>
                  <div style={{ fontSize: 11, color: 'var(--text-secondary)' }}>
                    {selectedParcel.address_label}
                  </div>
                </div>
                <div>
                  <div style={{ color: 'var(--text-muted)', fontSize: 11 }}>Deadline Window</div>
                  <div className="mono" style={{ fontWeight: 600 }}>
                    {selectedParcel.window_start_clock}–{selectedParcel.window_end_clock}
                  </div>
                  <div className="mono" style={{ fontSize: 11, color: 'var(--text-secondary)' }}>
                    t={selectedParcel.time_window_end}m
                  </div>
                </div>
                <div>
                  <div style={{ color: 'var(--text-muted)', fontSize: 11 }}>Predicted Arrival</div>
                  <div className="mono" style={{ fontWeight: 600 }}>
                    {selectedParcel.predicted_arrival_clock}
                  </div>
                  <div className="mono" style={{ fontSize: 11, color: 'var(--text-secondary)' }}>
                    {selectedParcel.predicted_arrival_min !== null
                      ? `${selectedParcel.predicted_arrival_min.toFixed(1)}m`
                      : 'N/A'}
                  </div>
                </div>
                <div>
                  <div style={{ color: 'var(--text-muted)', fontSize: 11 }}>Priority Score</div>
                  <div className="mono" style={{ fontWeight: 600, color: 'var(--accent-amber)' }}>
                    {selectedParcel.priority_score !== null
                      ? selectedParcel.priority_score.toFixed(1)
                      : 'Completed'}
                  </div>
                  <div style={{ fontSize: 11, color: 'var(--text-secondary)' }}>
                    Tier P{selectedParcel.delivery_priority} · Pen {selectedParcel.late_delivery_penalty}
                  </div>
                </div>
                <div>
                  <div style={{ color: 'var(--text-muted)', fontSize: 11 }}>Route Position</div>
                  <div className="mono" style={{ fontWeight: 600 }}>
                    #{selectedParcel.route_position ?? '-'} / 30
                  </div>
                  <div style={{ fontSize: 11, color: 'var(--text-secondary)' }}>
                    Orig #{selectedParcel.original_route_position ?? '-'}
                  </div>
                </div>
                <div>
                  <div style={{ color: 'var(--text-muted)', fontSize: 11 }}>Corridor Zone</div>
                  <div style={{ fontWeight: 600 }}>{selectedParcel.zone}</div>
                  <div className="mono" style={{ fontSize: 11, color: 'var(--text-secondary)' }}>
                    ({selectedParcel.latitude.toFixed(4)}, {selectedParcel.longitude.toFixed(4)})
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Right Side Column: Disruption Controls + Operational Alerts */}
        <div className="command-side-stack">
          <div className="panel">
            <div className="panel-header">
              <span className="panel-title">
                <Zap size={14} color="#f59e0b" /> Disruption Injector
              </span>
              <span className="mono" style={{ fontSize: 11, color: 'var(--text-muted)' }}>
                Clock {state.current_clock}
              </span>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 8 }}>
              <button
                className="btn btn-sm"
                disabled={busy}
                onClick={() => onInjectDisruption({ disruption_type: 'NORMAL' })}
              >
                Normal Conditions
              </button>
              <button
                className="btn btn-sm"
                disabled={busy}
                onClick={() =>
                  onInjectDisruption({
                    disruption_type: 'MODERATE_FOG',
                    affected_corridors: ['CENTRAL_FOG_BELT', 'NORTH_HARBOR'],
                    speed_multiplier: 1.65,
                  })
                }
              >
                <CloudFog size={13} color="#f59e0b" /> Moderate Fog
              </button>
              <button
                className="btn btn-sm btn-danger"
                disabled={busy}
                onClick={() =>
                  onInjectDisruption({
                    disruption_type: 'SEVERE_FOG',
                    affected_corridors: [
                      'CENTRAL_FOG_BELT',
                      'NORTH_HARBOR',
                      'EAST_INDUSTRIAL',
                    ],
                    speed_multiplier: 2.35,
                  })
                }
              >
                <CloudFog size={13} /> Severe Fog
              </button>
              <button
                className="btn btn-sm"
                disabled={busy}
                onClick={() =>
                  onInjectDisruption({
                    disruption_type: 'TRAFFIC_CONGESTION',
                    affected_corridors: ['SOUTHGATE_LOOP', 'WESTBRIDGE_CANAL'],
                    speed_multiplier: 1.85,
                  })
                }
              >
                <TrafficCone size={13} color="#f59e0b" /> Traffic Jam
              </button>
            </div>

            {/* Custom Road Slowdown */}
            <div
              style={{
                marginTop: 12,
                paddingTop: 12,
                borderTop: '1px solid var(--border-subtle)',
                display: 'flex',
                flexDirection: 'column',
                gap: 8,
              }}
            >
              <div
                style={{
                  fontSize: 11.5,
                  fontWeight: 600,
                  color: 'var(--text-secondary)',
                  display: 'flex',
                  alignItems: 'center',
                  gap: 6,
                }}
              >
                <Sliders size={12} /> Custom Road Corridor Slowdown
              </div>
              <select
                className="select-input"
                value={customCorridor}
                onChange={(e) => setCustomCorridor(e.target.value)}
              >
                {state.corridors.map((c) => (
                  <option key={c.corridor_id} value={c.corridor_id}>
                    {c.name}
                  </option>
                ))}
              </select>
              <div
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between',
                  fontSize: 12,
                }}
              >
                <span style={{ color: 'var(--text-secondary)' }}>Travel Multiplier</span>
                <span className="mono" style={{ color: 'var(--accent-amber)', fontWeight: 600 }}>
                  {customMultiplier.toFixed(2)}x
                </span>
              </div>
              <input
                type="range"
                min={1.1}
                max={3.5}
                step={0.05}
                value={customMultiplier}
                onChange={(e) => setCustomMultiplier(parseFloat(e.target.value))}
                style={{ width: '100%', accentColor: '#f59e0b' }}
              />
              <div style={{ display: 'flex', gap: 8 }}>
                <button
                  className="btn btn-sm"
                  style={{ flex: 1 }}
                  disabled={busy}
                  onClick={() =>
                    onInjectDisruption({
                      disruption_type: 'CUSTOM_SLOWDOWN',
                      affected_corridors: [customCorridor],
                      speed_multiplier: customMultiplier,
                    })
                  }
                >
                  Apply Slowdown
                </button>
                <button
                  className="btn btn-sm btn-danger"
                  disabled={busy}
                  onClick={() =>
                    onInjectDisruption({
                      disruption_type: 'ROAD_CLOSURE',
                      affected_corridors: [customCorridor],
                    })
                  }
                >
                  Closure
                </button>
              </div>
            </div>
          </div>

          {/* Operational Alerts */}
          <div className="panel">
            <div className="panel-header">
              <span className="panel-title">
                <ShieldAlert size={14} color="#f59e0b" /> Operational Alerts
              </span>
              <span className="pill pill-neutral">{state.alerts.length}</span>
            </div>
            <div className="alert-list">
              {state.alerts.map((alert) => (
                <div key={alert.alert_id} className={`alert-item ${alert.severity}`}>
                  <div
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      gap: 8,
                    }}
                  >
                    <span className="alert-title">{alert.title}</span>
                    <span className="mono" style={{ fontSize: 10.5, color: 'var(--text-muted)' }}>
                      {alert.source}
                    </span>
                  </div>
                  <div className="alert-msg">{alert.message}</div>
                </div>
              ))}
            </div>
          </div>

          {/* Quick Latest Optimization Outcome */}
          {state.latest_decision && (
            <div className="panel">
              <div className="panel-header" style={{ marginBottom: 6 }}>
                <span className="panel-title">
                  <AlertTriangle size={14} color="#f59e0b" /> Latest Engine Verdict
                </span>
                <span
                  className={`pill ${
                    state.latest_decision.accepted ? 'pill-green' : 'pill-amber'
                  }`}
                >
                  {state.latest_decision.accepted ? 'ACCEPTED' : 'RETAINED'}
                </span>
              </div>
              <div style={{ fontSize: 12, color: 'var(--text-secondary)', lineHeight: 1.45 }}>
                {state.latest_decision.stability.reason}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
