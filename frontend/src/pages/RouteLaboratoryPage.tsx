import React, { useState } from 'react';
import { FlaskConical, Play, Plus, Trash2 } from 'lucide-react';
import { CityMap } from '../components/CityMap';
import { lanternApi } from '../services/api';
import type {
  DisruptionType,
  LaboratoryResponse,
  ScenarioPresetInfo,
  SimulationState,
} from '../types/lantern';

interface RouteLaboratoryPageProps {
  baseState: SimulationState;
  scenarios: ScenarioPresetInfo[];
}

interface CustomLayer {
  disruption_type: DisruptionType;
  corridor: string;
  speed_multiplier: number;
}

export const RouteLaboratoryPage: React.FC<RouteLaboratoryPageProps> = ({
  baseState,
  scenarios,
}) => {
  const [selectedPreset, setSelectedPreset] = useState<string>('SEVERE_FOG');
  const [advanceStops, setAdvanceStops] = useState<number>(5);
  const [useCustomStack, setUseCustomStack] = useState(false);
  const [customLayers, setCustomLayers] = useState<CustomLayer[]>([
    { disruption_type: 'SEVERE_FOG', corridor: 'CENTRAL_FOG_BELT', speed_multiplier: 2.3 },
    { disruption_type: 'TRAFFIC_CONGESTION', corridor: 'SOUTHGATE_LOOP', speed_multiplier: 1.85 },
  ]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<LaboratoryResponse | null>(null);
  const [selectedParcelId, setSelectedParcelId] = useState<string | null>(null);

  const runExperiment = async (presetOverride?: string) => {
    setLoading(true);
    setError(null);
    try {
      const useCustom = useCustomStack && !presetOverride;
      const res = await lanternApi.runLaboratory({
        scenario_id: useCustom ? undefined : presetOverride || selectedPreset,
        advance_stops: advanceStops,
        disruptions: useCustom
          ? customLayers.map((l) => ({
              disruption_type: l.disruption_type,
              affected_corridors: [l.corridor],
              speed_multiplier: l.speed_multiplier,
            }))
          : [],
      });
      setResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Laboratory simulation failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      {/* Experiment Control Deck */}
      <div className="panel">
        <div className="panel-header">
          <span className="panel-title">
            <FlaskConical size={15} color="#f59e0b" /> Route Laboratory — Deterministic Scenario Sandbox
          </span>
          <span style={{ fontSize: 12, color: 'var(--text-secondary)' }}>
            Executes isolated Python optimization runs without altering live dispatch state
          </span>
        </div>

        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8, marginBottom: 14 }}>
          {scenarios.map((sc) => (
            <button
              key={sc.scenario_id}
              className={`btn btn-sm ${
                !useCustomStack && selectedPreset === sc.scenario_id ? 'btn-primary' : ''
              }`}
              disabled={loading}
              onClick={() => {
                setUseCustomStack(false);
                setSelectedPreset(sc.scenario_id);
                setAdvanceStops(sc.advance_stops);
                runExperiment(sc.scenario_id);
              }}
            >
              {sc.name}
            </button>
          ))}
          <button
            className={`btn btn-sm ${useCustomStack ? 'btn-primary' : ''}`}
            onClick={() => setUseCustomStack(true)}
          >
            Custom Multi-Disruption Stack
          </button>
        </div>

        <div
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: 18,
            flexWrap: 'wrap',
            paddingTop: 10,
            borderTop: '1px solid var(--border-subtle)',
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
            <span style={{ fontSize: 12, color: 'var(--text-secondary)' }}>
              Completed Stops Before Disruption:
            </span>
            <input
              type="range"
              min={0}
              max={15}
              value={advanceStops}
              onChange={(e) => setAdvanceStops(parseInt(e.target.value, 10))}
              style={{ accentColor: '#f59e0b' }}
            />
            <span className="mono" style={{ fontWeight: 700, color: 'var(--accent-amber)' }}>
              {advanceStops}
            </span>
          </div>

          <button
            className="btn btn-primary"
            disabled={loading}
            onClick={() => runExperiment()}
          >
            <Play size={13} /> {loading ? 'Executing Python Optimizer...' : 'Run Laboratory Experiment'}
          </button>
        </div>

        {useCustomStack && (
          <div
            style={{
              marginTop: 14,
              padding: 12,
              background: 'var(--bg-surface-elevated)',
              borderRadius: 6,
              border: '1px solid var(--border-subtle)',
              display: 'flex',
              flexDirection: 'column',
              gap: 8,
            }}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <span style={{ fontSize: 12, fontWeight: 600 }}>Stacked Corridor Disruptions</span>
              <button
                className="btn btn-sm"
                onClick={() =>
                  setCustomLayers((prev) => [
                    ...prev,
                    {
                      disruption_type: 'CUSTOM_SLOWDOWN',
                      corridor: 'NORTH_HARBOR',
                      speed_multiplier: 1.6,
                    },
                  ])
                }
              >
                <Plus size={12} /> Add Disruption Layer
              </button>
            </div>
            {customLayers.map((layer, idx) => (
              <div
                key={idx}
                style={{ display: 'flex', gap: 8, alignItems: 'center', flexWrap: 'wrap' }}
              >
                <select
                  className="select-input"
                  value={layer.disruption_type}
                  onChange={(e) => {
                    const v = e.target.value as DisruptionType;
                    setCustomLayers((prev) =>
                      prev.map((item, i) => (i === idx ? { ...item, disruption_type: v } : item))
                    );
                  }}
                >
                  <option value="MODERATE_FOG">Moderate Fog</option>
                  <option value="SEVERE_FOG">Severe Fog</option>
                  <option value="TRAFFIC_CONGESTION">Traffic Congestion</option>
                  <option value="CUSTOM_SLOWDOWN">Custom Slowdown</option>
                </select>
                <select
                  className="select-input"
                  value={layer.corridor}
                  onChange={(e) => {
                    const v = e.target.value;
                    setCustomLayers((prev) =>
                      prev.map((item, i) => (i === idx ? { ...item, corridor: v } : item))
                    );
                  }}
                >
                  {baseState.corridors.map((c) => (
                    <option key={c.corridor_id} value={c.corridor_id}>
                      {c.name}
                    </option>
                  ))}
                </select>
                <input
                  type="number"
                  step="0.1"
                  min="1.0"
                  max="5.0"
                  className="text-input mono"
                  style={{ width: 85 }}
                  value={layer.speed_multiplier}
                  onChange={(e) => {
                    const v = parseFloat(e.target.value) || 1.0;
                    setCustomLayers((prev) =>
                      prev.map((item, i) => (i === idx ? { ...item, speed_multiplier: v } : item))
                    );
                  }}
                />
                <button
                  className="btn btn-sm btn-danger"
                  onClick={() => setCustomLayers((prev) => prev.filter((_, i) => i !== idx))}
                >
                  <Trash2 size={12} />
                </button>
              </div>
            ))}
          </div>
        )}
      </div>

      {error && <div className="error-banner">{error}</div>}

      {!result && (
        <div className="panel" style={{ textAlign: 'center', padding: 36, color: 'var(--text-secondary)' }}>
          Select any preset scenario above or click <strong>Run Laboratory Experiment</strong> to
          visualize Baseline vs Disrupted vs Lantern Optimized routes side by side.
        </div>
      )}

      {result && (
        <>
          {/* Three-Way Visual Map Comparison */}
          <div className="three-col">
            <div className="panel" style={{ padding: 10 }}>
              <div className="panel-header" style={{ marginBottom: 8 }}>
                <span className="panel-title">1. Baseline Plan</span>
                <span className="pill pill-green">
                  {result.analytics.original_baseline_plan.on_time_count} On-Time
                </span>
              </div>
              <CityMap
                depot={result.pre_optimization_state.depot}
                corridors={result.pre_optimization_state.corridors}
                affectedSegments={[]}
                parcels={result.pre_optimization_state.parcels}
                originalRoute={result.pre_optimization_state.original_route}
                currentRoute={result.pre_optimization_state.original_route}
                completedStops={result.pre_optimization_state.completed_stops}
                currentDestination={result.pre_optimization_state.current_destination}
                courierPosition={result.pre_optimization_state.courier_position}
                selectedParcelId={selectedParcelId}
                onSelectParcel={setSelectedParcelId}
                showOriginalRoute={true}
                showRevisedRoute={false}
                compact={true}
                titleLabel="BASELINE (NORMAL)"
              />
            </div>

            <div className="panel" style={{ padding: 10 }}>
              <div className="panel-header" style={{ marginBottom: 8 }}>
                <span className="panel-title">2. Disrupted Original</span>
                <span className="pill pill-red">
                  {result.analytics.disrupted_original_plan.late_count} Late · Pen{' '}
                  {result.analytics.disrupted_original_plan.total_delay_penalty.toFixed(0)}
                </span>
              </div>
              <CityMap
                depot={result.pre_optimization_state.depot}
                corridors={result.pre_optimization_state.corridors}
                affectedSegments={result.pre_optimization_state.affected_segments}
                parcels={result.pre_optimization_state.parcels}
                originalRoute={result.pre_optimization_state.original_route}
                currentRoute={result.pre_optimization_state.original_route}
                completedStops={result.pre_optimization_state.completed_stops}
                currentDestination={result.pre_optimization_state.current_destination}
                courierPosition={result.pre_optimization_state.courier_position}
                selectedParcelId={selectedParcelId}
                onSelectParcel={setSelectedParcelId}
                showOriginalRoute={true}
                showRevisedRoute={false}
                compact={true}
                titleLabel="DISRUPTED ORIGINAL"
              />
            </div>

            <div className="panel" style={{ padding: 10 }}>
              <div className="panel-header" style={{ marginBottom: 8 }}>
                <span className="panel-title">3. Lantern Optimized</span>
                <span
                  className={`pill ${result.decision.accepted ? 'pill-green' : 'pill-amber'}`}
                >
                  {result.analytics.lantern_optimized_plan.late_count} Late · Pen{' '}
                  {result.analytics.lantern_optimized_plan.total_delay_penalty.toFixed(0)}
                </span>
              </div>
              <CityMap
                depot={result.post_optimization_state.depot}
                corridors={result.post_optimization_state.corridors}
                affectedSegments={result.post_optimization_state.affected_segments}
                parcels={result.post_optimization_state.parcels}
                originalRoute={result.post_optimization_state.original_route}
                currentRoute={result.post_optimization_state.current_route}
                completedStops={result.post_optimization_state.completed_stops}
                currentDestination={result.post_optimization_state.current_destination}
                courierPosition={result.post_optimization_state.courier_position}
                selectedParcelId={selectedParcelId}
                onSelectParcel={setSelectedParcelId}
                showOriginalRoute={true}
                showRevisedRoute={true}
                compact={true}
                titleLabel={
                  result.decision.accepted ? 'OPTIMIZED (ACCEPTED)' : 'STABILITY RETAINED'
                }
              />
            </div>
          </div>

          {/* Explanations & Top Prioritized Parcels */}
          <div className="two-col">
            <div className="panel">
              <div className="panel-header">
                <span className="panel-title">Optimization Reasoning &amp; Stability Verdict</span>
                <span className={`pill ${result.decision.accepted ? 'pill-green' : 'pill-amber'}`}>
                  {result.decision.accepted ? 'REPLANNING ACCEPTED' : 'STABILITY REJECTED'}
                </span>
              </div>
              <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                {result.decision.explanations.map((line, i) => (
                  <div
                    key={i}
                    style={{
                      padding: '8px 11px',
                      background: 'var(--bg-surface-elevated)',
                      borderLeft: '3px solid var(--accent-amber)',
                      borderRadius: 5,
                      fontSize: 12.5,
                    }}
                  >
                    {line}
                  </div>
                ))}
              </div>
            </div>

            <div className="panel">
              <div className="panel-header">
                <span className="panel-title">Top Prioritized Parcels in Experiment</span>
                <span className="mono" style={{ fontSize: 11.5, color: 'var(--text-secondary)' }}>
                  {result.analytics.honest_assessment}
                </span>
              </div>
              <div className="table-wrap">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Parcel</th>
                      <th>Score</th>
                      <th>Pre ETA</th>
                      <th>Deadline</th>
                      <th>Status</th>
                    </tr>
                  </thead>
                  <tbody>
                    {result.decision.priority_ranking.slice(0, 7).map((item) => (
                      <tr key={item.parcel_id}>
                        <td className="mono" style={{ fontWeight: 700 }}>
                          {item.parcel_id}
                        </td>
                        <td className="mono" style={{ color: 'var(--accent-amber)' }}>
                          {item.total_score.toFixed(1)}
                        </td>
                        <td className="mono">
                          {item.predicted_arrival !== null
                            ? `${item.predicted_arrival.toFixed(1)}m`
                            : 'INF'}
                        </td>
                        <td className="mono">{item.time_window_end.toFixed(0)}m</td>
                        <td>
                          <span className={`pill ${item.is_feasible ? 'pill-green' : 'pill-red'}`}>
                            {item.is_feasible ? 'RESCUABLE' : 'LATE / BLOCKED'}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  );
};
