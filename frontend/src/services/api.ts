import type {
  ComparisonReport,
  CustomerNotification,
  DisruptionType,
  LaboratoryResponse,
  OptimizationDecision,
  OptimizationWeights,
  ScenarioPresetInfo,
  SimulationState,
} from '../types/lantern';

const API_BASE = import.meta.env.VITE_API_BASE_URL || '/api';

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: {
      'Content-Type': 'application/json',
      ...(init?.headers || {}),
    },
    ...init,
  });

  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const payload = await res.json();
      if (payload?.detail) {
        detail = typeof payload.detail === 'string' ? payload.detail : JSON.stringify(payload.detail);
      }
    } catch {
      // ignore non-json body
    }
    throw new Error(detail);
  }

  return res.json() as Promise<T>;
}

export const lanternApi = {
  getState: () => request<SimulationState>('/simulation/state'),
  listScenarios: () => request<ScenarioPresetInfo[]>('/scenarios'),
  startSimulation: (scenario_id = 'NORMAL', advance_stops?: number) =>
    request<SimulationState>('/simulation/start', {
      method: 'POST',
      body: JSON.stringify({ scenario_id, advance_stops }),
    }),
  advanceCourier: (stops = 1) =>
    request<SimulationState>('/simulation/advance', {
      method: 'POST',
      body: JSON.stringify({ stops }),
    }),
  injectDisruption: (payload: {
    disruption_type: DisruptionType;
    affected_corridors?: string[];
    speed_multiplier?: number;
    description?: string;
    blocked_parcel_ids?: string[];
  }) =>
    request<{ event: unknown; state: SimulationState }>('/disruptions/inject', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  optimizeRoute: (trigger_reason = 'Dispatcher command center optimization') =>
    request<OptimizationDecision>('/routes/optimize', {
      method: 'POST',
      body: JSON.stringify({ trigger_reason }),
    }),
  getHistory: () => request<OptimizationDecision[]>('/routes/history'),
  getAnalytics: () => request<ComparisonReport>('/analytics'),
  generateNotifications: (parcel_ids?: string[], publish_via_sns = false) =>
    request<CustomerNotification[]>('/notifications/generate', {
      method: 'POST',
      body: JSON.stringify({ parcel_ids, publish_via_sns }),
    }),
  updateWeights: (weights: OptimizationWeights) =>
    request<OptimizationWeights>('/config/weights', {
      method: 'POST',
      body: JSON.stringify(weights),
    }),
  runLaboratory: (payload: {
    scenario_id?: string;
    advance_stops: number;
    disruptions: Array<{
      disruption_type: DisruptionType;
      affected_corridors?: string[];
      speed_multiplier?: number;
      description?: string;
    }>;
  }) =>
    request<LaboratoryResponse>('/laboratory/run', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
};
