import React, { useEffect, useState } from 'react';
import { Cloud, Settings } from 'lucide-react';
import type { OptimizationWeights, SimulationState } from '../types/lantern';

interface SystemConfigurationPageProps {
  state: SimulationState;
  busy: boolean;
  onSaveWeights: (weights: OptimizationWeights) => Promise<void>;
}

const DEFAULT_WEIGHTS: OptimizationWeights = {
  alpha_late_penalty: 1.0,
  beta_travel_time: 0.45,
  gamma_route_change: 14.0,
  lateness_per_min_penalty: 1.5,
  risk_threshold_min: 12.0,
  min_net_improvement: 8.0,
};

export const SystemConfigurationPage: React.FC<SystemConfigurationPageProps> = ({
  state,
  busy,
  onSaveWeights,
}) => {
  const [form, setForm] = useState<OptimizationWeights>(state.weights);
  const [savedFlag, setSavedFlag] = useState(false);

  useEffect(() => {
    setForm(state.weights);
  }, [state.weights]);

  const handleApply = async (e: React.FormEvent) => {
    e.preventDefault();
    await onSaveWeights(form);
    setSavedFlag(true);
    setTimeout(() => setSavedFlag(false), 2500);
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      <div className="two-col">
        {/* Optimization Objective & Stability Tuning */}
        <div className="panel">
          <div className="panel-header">
            <span className="panel-title">
              <Settings size={15} color="#f59e0b" /> Objective &amp; Stability Parameters
            </span>
            {savedFlag && <span className="pill pill-green">Applied to Engine</span>}
          </div>

          <form onSubmit={handleApply} style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
            <div className="two-col">
              <label style={{ display: 'flex', flexDirection: 'column', gap: 4, fontSize: 12 }}>
                <span style={{ color: 'var(--text-secondary)' }}>α (Late Penalty Weight)</span>
                <input
                  type="number"
                  step="0.05"
                  min="0"
                  max="10"
                  className="text-input mono"
                  value={form.alpha_late_penalty}
                  onChange={(e) =>
                    setForm({ ...form, alpha_late_penalty: parseFloat(e.target.value) || 0 })
                  }
                />
              </label>
              <label style={{ display: 'flex', flexDirection: 'column', gap: 4, fontSize: 12 }}>
                <span style={{ color: 'var(--text-secondary)' }}>β (Travel Time Weight)</span>
                <input
                  type="number"
                  step="0.05"
                  min="0"
                  max="10"
                  className="text-input mono"
                  value={form.beta_travel_time}
                  onChange={(e) =>
                    setForm({ ...form, beta_travel_time: parseFloat(e.target.value) || 0 })
                  }
                />
              </label>
              <label style={{ display: 'flex', flexDirection: 'column', gap: 4, fontSize: 12 }}>
                <span style={{ color: 'var(--text-secondary)' }}>γ (Route Change Penalty)</span>
                <input
                  type="number"
                  step="1"
                  min="0"
                  max="100"
                  className="text-input mono"
                  value={form.gamma_route_change}
                  onChange={(e) =>
                    setForm({ ...form, gamma_route_change: parseFloat(e.target.value) || 0 })
                  }
                />
              </label>
              <label style={{ display: 'flex', flexDirection: 'column', gap: 4, fontSize: 12 }}>
                <span style={{ color: 'var(--text-secondary)' }}>Min Net Improvement Gate</span>
                <input
                  type="number"
                  step="1"
                  min="0"
                  max="200"
                  className="text-input mono"
                  value={form.min_net_improvement}
                  onChange={(e) =>
                    setForm({ ...form, min_net_improvement: parseFloat(e.target.value) || 0 })
                  }
                />
              </label>
              <label style={{ display: 'flex', flexDirection: 'column', gap: 4, fontSize: 12 }}>
                <span style={{ color: 'var(--text-secondary)' }}>Risk Threshold (minutes)</span>
                <input
                  type="number"
                  step="1"
                  min="1"
                  max="60"
                  className="text-input mono"
                  value={form.risk_threshold_min}
                  onChange={(e) =>
                    setForm({ ...form, risk_threshold_min: parseFloat(e.target.value) || 1 })
                  }
                />
              </label>
              <label style={{ display: 'flex', flexDirection: 'column', gap: 4, fontSize: 12 }}>
                <span style={{ color: 'var(--text-secondary)' }}>Lateness Rate (/min)</span>
                <input
                  type="number"
                  step="0.25"
                  min="0"
                  max="20"
                  className="text-input mono"
                  value={form.lateness_per_min_penalty}
                  onChange={(e) =>
                    setForm({ ...form, lateness_per_min_penalty: parseFloat(e.target.value) || 0 })
                  }
                />
              </label>
            </div>

            <div style={{ display: 'flex', gap: 10, marginTop: 4 }}>
              <button type="submit" className="btn btn-primary" disabled={busy}>
                Apply Weights to Optimization Engine
              </button>
              <button
                type="button"
                className="btn"
                disabled={busy}
                onClick={() => {
                  setForm(DEFAULT_WEIGHTS);
                  onSaveWeights(DEFAULT_WEIGHTS);
                }}
              >
                Reset Defaults
              </button>
            </div>
          </form>
        </div>

        {/* Honest AWS Cloud Status */}
        <div className="panel">
          <div className="panel-header">
            <span className="panel-title">
              <Cloud size={15} color="#38bdf8" /> AWS Cloud Integration Status
            </span>
            <span className="pill pill-neutral">Live Environment Probe</span>
          </div>
          <p style={{ margin: '0 0 12px', fontSize: 12.5, color: 'var(--text-secondary)' }}>
            Lantern inspects IAM/environment credentials and resource variables directly. Unconfigured
            services transparently operate in local deterministic fallback mode.
          </p>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 9 }}>
            {state.aws_services.map((svc) => (
              <div
                key={svc.service}
                style={{
                  padding: '10px 12px',
                  borderRadius: 6,
                  background: 'var(--bg-surface-elevated)',
                  border: '1px solid var(--border-subtle)',
                }}
              >
                <div
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    marginBottom: 4,
                  }}
                >
                  <span style={{ fontWeight: 600, fontSize: 13 }}>{svc.service}</span>
                  <span
                    className={`pill ${svc.mode === 'CONNECTED' ? 'pill-green' : 'pill-amber'}`}
                  >
                    {svc.mode}
                  </span>
                </div>
                <div style={{ fontSize: 12, color: 'var(--text-secondary)' }}>{svc.detail}</div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};
