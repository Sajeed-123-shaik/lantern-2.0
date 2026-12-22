import React, { useCallback, useEffect, useState } from 'react';
import {
  Activity,
  BarChart3,
  BrainCircuit,
  FlaskConical,
  History,
  LayoutDashboard,
  Radio,
  RefreshCw,
  Settings,
} from 'lucide-react';
import { CommandCenterPage } from './pages/CommandCenterPage';
import { DecisionHistoryPage } from './pages/DecisionHistoryPage';
import { DeliveryIntelligencePage } from './pages/DeliveryIntelligencePage';
import { LiveOperationsPage } from './pages/LiveOperationsPage';
import { PerformanceAnalyticsPage } from './pages/PerformanceAnalyticsPage';
import { RouteLaboratoryPage } from './pages/RouteLaboratoryPage';
import { SystemConfigurationPage } from './pages/SystemConfigurationPage';
import { lanternApi } from './services/api';
import type {
  ComparisonReport,
  DisruptionType,
  OptimizationDecision,
  OptimizationWeights,
  ScenarioPresetInfo,
  SimulationState,
} from './types/lantern';

type NavTab =
  | 'command'
  | 'operations'
  | 'intelligence'
  | 'laboratory'
  | 'history'
  | 'analytics'
  | 'config';

const NAV_ITEMS: Array<{ id: NavTab; label: string; icon: React.ReactNode }> = [
  { id: 'command', label: 'Command Center', icon: <LayoutDashboard size={16} /> },
  { id: 'operations', label: 'Live Operations', icon: <Activity size={16} /> },
  { id: 'intelligence', label: 'Delivery Intelligence', icon: <BrainCircuit size={16} /> },
  { id: 'laboratory', label: 'Route Laboratory', icon: <FlaskConical size={16} /> },
  { id: 'history', label: 'Decision History', icon: <History size={16} /> },
  { id: 'analytics', label: 'Performance Analytics', icon: <BarChart3 size={16} /> },
  { id: 'config', label: 'System Configuration', icon: <Settings size={16} /> },
];

export default function App() {
  const [activeTab, setActiveTab] = useState<NavTab>('command');
  const [state, setState] = useState<SimulationState | null>(null);
  const [analytics, setAnalytics] = useState<ComparisonReport | null>(null);
  const [history, setHistory] = useState<OptimizationDecision[]>([]);
  const [scenarios, setScenarios] = useState<ScenarioPresetInfo[]>([]);
  const [selectedScenario, setSelectedScenario] = useState('NORMAL');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const refreshAll = useCallback(async () => {
    try {
      const [simState, report, hist, scList] = await Promise.all([
        lanternApi.getState(),
        lanternApi.getAnalytics(),
        lanternApi.getHistory(),
        lanternApi.listScenarios(),
      ]);
      setState(simState);
      setAnalytics(report);
      setHistory(hist);
      setScenarios(scList);
      setSelectedScenario(simState.scenario_id);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to reach Lantern backend API');
    }
  }, []);

  useEffect(() => {
    refreshAll();
  }, [refreshAll]);

  const runAction = async (fn: () => Promise<void>) => {
    setBusy(true);
    setError(null);
    try {
      await fn();
      await refreshAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Operation failed');
    } finally {
      setBusy(false);
    }
  };

  const handleLoadScenario = async (scenarioId = 'NORMAL') => {
    await runAction(async () => {
      await lanternApi.startSimulation(scenarioId);
    });
  };

  const handleInjectDisruption = async (payload: {
    disruption_type: DisruptionType;
    affected_corridors?: string[];
    speed_multiplier?: number;
    description?: string;
  }) => {
    await runAction(async () => {
      await lanternApi.injectDisruption(payload);
    });
  };

  const handleOptimize = async () => {
    await runAction(async () => {
      await lanternApi.optimizeRoute('Control Tower Optimization Trigger');
    });
  };

  const handleAdvance = async (stops: number) => {
    await runAction(async () => {
      await lanternApi.advanceCourier(stops);
    });
  };

  const handleGenerateNotifications = async () => {
    await runAction(async () => {
      await lanternApi.generateNotifications(undefined, false);
    });
  };

  const handleSaveWeights = async (weights: OptimizationWeights) => {
    await runAction(async () => {
      await lanternApi.updateWeights(weights);
    });
  };

  const activeNavMeta = NAV_ITEMS.find((n) => n.id === activeTab)!;

  return (
    <div className="app-shell">
      {/* Left Navigation Sidebar */}
      <aside className="sidebar">
        <div className="brand-block">
          <div className="brand-row">
            <div className="brand-beacon">
              <Radio size={17} />
            </div>
            <div>
              <div className="brand-title">LANTERN 2.0</div>
              <div className="brand-subtitle">RESILIENCE CONTROL TOWER</div>
            </div>
          </div>
          <div className="brand-tagline">
            &ldquo;When the plan breaks, intelligence takes over.&rdquo;
          </div>
        </div>

        <nav className="nav-list" aria-label="Primary Navigation">
          {NAV_ITEMS.map((item) => (
            <button
              key={item.id}
              className={`nav-item ${activeTab === item.id ? 'active' : ''}`}
              onClick={() => setActiveTab(item.id)}
            >
              {item.icon}
              <span>{item.label}</span>
            </button>
          ))}
        </nav>

        <div className="sidebar-footer">
          <div className="sim-badge">
            <div style={{ fontWeight: 600, color: '#e2e8f0', marginBottom: 2 }}>
              Simulated Telemetry Mode
            </div>
            <div>
              30-Parcel Meridian Metro dataset. Optimization executed strictly by Python engine.
            </div>
          </div>
        </div>
      </aside>

      {/* Main Content Shell */}
      <div className="main-content">
        <header className="topbar">
          <div className="topbar-left">
            <div className="topbar-title">{activeNavMeta.label}</div>
            {state && (
              <div className="topbar-meta">
                <span className="mono pill pill-neutral">Clock {state.current_clock}</span>
                <span className="mono pill pill-neutral">
                  Done {state.summary.completed_deliveries}/{state.summary.total_parcels}
                </span>
                <span
                  className={`pill ${
                    state.summary.disruption_level === 'NORMAL'
                      ? 'pill-green'
                      : state.summary.disruption_level === 'MODERATE'
                      ? 'pill-amber'
                      : 'pill-red'
                  }`}
                >
                  {state.summary.disruption_level}
                </span>
              </div>
            )}
          </div>

          <div className="topbar-actions">
            <select
              className="select-input"
              aria-label="Select Demo Scenario"
              value={selectedScenario}
              onChange={(e) => {
                setSelectedScenario(e.target.value);
                handleLoadScenario(e.target.value);
              }}
              disabled={busy}
            >
              {scenarios.length > 0 ? (
                scenarios.map((s) => (
                  <option key={s.scenario_id} value={s.scenario_id}>
                    {s.name}
                  </option>
                ))
              ) : (
                <option value="NORMAL">Scenario A: Normal</option>
              )}
            </select>
            <button className="btn btn-sm" onClick={() => refreshAll()} disabled={busy}>
              <RefreshCw size={13} /> Sync
            </button>
          </div>
        </header>

        <main className="page-body">
          {error && (
            <div className="error-banner" role="alert">
              <span>{error}</span>
              <button className="btn btn-sm" onClick={() => refreshAll()}>
                Retry
              </button>
            </div>
          )}

          {!state || !analytics ? (
            <div className="panel" style={{ padding: 36, textAlign: 'center', color: 'var(--text-secondary)' }}>
              Connecting to Lantern 2.0 Optimization Backend...
            </div>
          ) : (
            <>
              {activeTab === 'command' && (
                <CommandCenterPage
                  state={state}
                  busy={busy}
                  onInjectDisruption={handleInjectDisruption}
                  onOptimize={handleOptimize}
                  onAdvance={handleAdvance}
                  onReset={handleLoadScenario}
                />
              )}
              {activeTab === 'operations' && (
                <LiveOperationsPage
                  state={state}
                  busy={busy}
                  onGenerateNotifications={handleGenerateNotifications}
                />
              )}
              {activeTab === 'intelligence' && (
                <DeliveryIntelligencePage
                  state={state}
                  busy={busy}
                  onOptimize={handleOptimize}
                />
              )}
              {activeTab === 'laboratory' && (
                <RouteLaboratoryPage baseState={state} scenarios={scenarios} />
              )}
              {activeTab === 'history' && <DecisionHistoryPage history={history} />}
              {activeTab === 'analytics' && <PerformanceAnalyticsPage analytics={analytics} />}
              {activeTab === 'config' && (
                <SystemConfigurationPage
                  state={state}
                  busy={busy}
                  onSaveWeights={handleSaveWeights}
                />
              )}
            </>
          )}
        </main>
      </div>
    </div>
  );
}
