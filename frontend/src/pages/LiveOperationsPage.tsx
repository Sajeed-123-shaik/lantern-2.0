import React, { useMemo, useState } from 'react';
import { Bell, Search } from 'lucide-react';
import type { SimulationState } from '../types/lantern';

interface LiveOperationsPageProps {
  state: SimulationState;
  busy: boolean;
  onGenerateNotifications: () => Promise<void>;
}

export const LiveOperationsPage: React.FC<LiveOperationsPageProps> = ({
  state,
  busy,
  onGenerateNotifications,
}) => {
  const [filter, setFilter] = useState<string>('ALL');
  const [search, setSearch] = useState('');

  const filteredParcels = useMemo(() => {
    return state.parcels
      .filter((p) => {
        if (filter === 'COMPLETED') return p.delivery_status === 'COMPLETED';
        if (filter === 'IN_TRANSIT') return p.delivery_status === 'IN_TRANSIT';
        if (filter === 'ON-TRACK') return p.risk_level === 'ON-TRACK';
        if (filter === 'AT-RISK') return p.risk_level === 'AT-RISK';
        if (filter === 'LIKELY-TO-MISS') return p.risk_level === 'LIKELY-TO-MISS';
        return true;
      })
      .filter((p) => {
        const q = search.trim().toLowerCase();
        if (!q) return true;
        return (
          p.parcel_id.toLowerCase().includes(q) ||
          p.customer_name.toLowerCase().includes(q) ||
          p.zone.toLowerCase().includes(q)
        );
      })
      .sort((a, b) => (a.route_position ?? 999) - (b.route_position ?? 999));
  }, [state.parcels, filter, search]);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      {/* Manifest Filters */}
      <div className="panel">
        <div
          style={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            flexWrap: 'wrap',
            gap: 12,
            marginBottom: 14,
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: 6, flexWrap: 'wrap' }}>
            {['ALL', 'IN_TRANSIT', 'ON-TRACK', 'AT-RISK', 'LIKELY-TO-MISS', 'COMPLETED'].map(
              (key) => (
                <button
                  key={key}
                  className={`btn btn-sm ${filter === key ? 'btn-primary' : ''}`}
                  onClick={() => setFilter(key)}
                >
                  {key}
                </button>
              )
            )}
          </div>
          <div style={{ position: 'relative', minWidth: 230 }}>
            <Search
              size={14}
              style={{
                position: 'absolute',
                left: 10,
                top: 9,
                color: 'var(--text-muted)',
              }}
            />
            <input
              className="text-input"
              style={{ paddingLeft: 30, width: '100%' }}
              placeholder="Search parcel, customer, zone..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
        </div>

        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Seq</th>
                <th>Parcel</th>
                <th>Customer &amp; Corridor</th>
                <th>Window</th>
                <th>ETA</th>
                <th>Wait</th>
                <th>Slack / Delay</th>
                <th>Risk</th>
                <th>Priority</th>
                <th>Penalty</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {filteredParcels.map((p) => {
                const moved =
                  p.route_position &&
                  p.original_route_position &&
                  p.route_position !== p.original_route_position;
                return (
                  <tr
                    key={p.parcel_id}
                    className={
                      p.delivery_status === 'IN_TRANSIT' ? 'selected-row' : undefined
                    }
                  >
                    <td className="mono">
                      #{p.route_position ?? '-'}
                      {moved && (
                        <span
                          style={{
                            marginLeft: 5,
                            fontSize: 10,
                            color: 'var(--accent-amber)',
                          }}
                        >
                          (was #{p.original_route_position})
                        </span>
                      )}
                    </td>
                    <td className="mono" style={{ fontWeight: 700 }}>
                      {p.parcel_id}
                    </td>
                    <td>
                      <div style={{ fontWeight: 600 }}>{p.customer_name}</div>
                      <div style={{ fontSize: 11, color: 'var(--text-secondary)' }}>
                        {p.zone} · {p.address_label}
                      </div>
                    </td>
                    <td className="mono">
                      {p.window_start_clock}–{p.window_end_clock}
                    </td>
                    <td className="mono" style={{ fontWeight: 600 }}>
                      {p.predicted_arrival_clock}
                    </td>
                    <td className="mono">
                      {p.waiting_time_min !== null ? `${p.waiting_time_min.toFixed(1)}m` : '-'}
                    </td>
                    <td className="mono">
                      {p.delivery_status === 'COMPLETED' ? (
                        <span style={{ color: 'var(--text-muted)' }}>Delivered</span>
                      ) : p.lateness_minutes !== null && p.lateness_minutes > 0 ? (
                        <span style={{ color: 'var(--status-red)' }}>
                          +{p.lateness_minutes.toFixed(1)}m late
                        </span>
                      ) : p.slack_minutes !== null ? (
                        <span style={{ color: 'var(--status-green)' }}>
                          {p.slack_minutes.toFixed(1)}m slack
                        </span>
                      ) : (
                        <span style={{ color: 'var(--status-red)' }}>Unreachable</span>
                      )}
                    </td>
                    <td>
                      {p.risk_level ? (
                        <span
                          className={`pill ${
                            p.risk_level === 'ON-TRACK'
                              ? 'pill-green'
                              : p.risk_level === 'AT-RISK'
                              ? 'pill-amber'
                              : 'pill-red'
                          }`}
                        >
                          {p.risk_level}
                        </span>
                      ) : (
                        <span className="pill pill-neutral">DONE</span>
                      )}
                    </td>
                    <td className="mono" style={{ color: 'var(--accent-amber)' }}>
                      {p.priority_score !== null ? p.priority_score.toFixed(1) : '-'}
                    </td>
                    <td className="mono">{p.late_delivery_penalty.toFixed(0)}</td>
                    <td>
                      <span
                        className={`pill ${
                          p.delivery_status === 'IN_TRANSIT'
                            ? 'pill-blue'
                            : p.delivery_status === 'UNREACHABLE'
                            ? 'pill-red'
                            : 'pill-neutral'
                        }`}
                      >
                        {p.delivery_status}
                      </span>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>

      {/* Customer Communication Module */}
      <div className="panel">
        <div className="panel-header">
          <span className="panel-title">
            <Bell size={14} color="#f59e0b" /> Customer Communication Module (Engine-Verified ETAs)
          </span>
          <button
            className="btn btn-primary btn-sm"
            disabled={busy}
            onClick={() => onGenerateNotifications()}
          >
            Generate Customer Notifications
          </button>
        </div>
        <p style={{ margin: '0 0 12px', fontSize: 12.5, color: 'var(--text-secondary)' }}>
          ETAs are computed strictly by the Python optimization engine. Messages are rendered via
          Amazon Bedrock when credentials are active, or via the deterministic local fallback
          template without external transmission.
        </p>

        {state.notifications.length === 0 ? (
          <div
            style={{
              padding: 18,
              borderRadius: 6,
              border: '1px dashed var(--border-strong)',
              color: 'var(--text-muted)',
              fontSize: 12.5,
              textAlign: 'center',
            }}
          >
            No customer notifications generated yet. Inject a disruption or optimize the route,
            then click &ldquo;Generate Customer Notifications&rdquo;.
          </div>
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Parcel</th>
                  <th>Prev ETA</th>
                  <th>Updated ETA</th>
                  <th>Reason</th>
                  <th>Generated Notification</th>
                  <th>Mode / Status</th>
                </tr>
              </thead>
              <tbody>
                {state.notifications.map((n) => (
                  <tr key={n.notification_id}>
                    <td className="mono" style={{ fontWeight: 700 }}>
                      {n.parcel_id}
                      <div style={{ fontSize: 11, fontWeight: 400, color: 'var(--text-secondary)' }}>
                        {n.customer_name}
                      </div>
                    </td>
                    <td className="mono">{n.previous_eta_clock}</td>
                    <td className="mono" style={{ color: 'var(--accent-amber)', fontWeight: 600 }}>
                      {n.updated_eta_clock}
                    </td>
                    <td style={{ maxWidth: 210, fontSize: 12, color: 'var(--text-secondary)' }}>
                      {n.reason}
                    </td>
                    <td style={{ maxWidth: 380, fontSize: 12.5, lineHeight: 1.4 }}>{n.message}</td>
                    <td>
                      <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
                        <span className="pill pill-neutral">{n.generator_mode}</span>
                        <span
                          className={`pill ${
                            n.delivery_status === 'SENT_VIA_SNS' ? 'pill-green' : 'pill-amber'
                          }`}
                        >
                          {n.delivery_status}
                        </span>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};
