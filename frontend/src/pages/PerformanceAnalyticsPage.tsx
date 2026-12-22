import React from 'react';
import { BarChart3 } from 'lucide-react';
import { AnalyticsCharts } from '../components/AnalyticsCharts';
import type { ComparisonReport } from '../types/lantern';

interface PerformanceAnalyticsPageProps {
  analytics: ComparisonReport;
}

export const PerformanceAnalyticsPage: React.FC<PerformanceAnalyticsPageProps> = ({
  analytics,
}) => {
  const rows = [
    analytics.original_baseline_plan,
    analytics.disrupted_original_plan,
    analytics.lantern_optimized_plan,
  ];

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      {/* Honest Delta Summary */}
      <div className="panel">
        <div className="panel-header">
          <span className="panel-title">
            <BarChart3 size={15} color="#f59e0b" /> Honest Operational Comparison Assessment
          </span>
          <div style={{ display: 'flex', gap: 8 }}>
            <span
              className={`pill ${
                analytics.on_time_delta_vs_disrupted >= 0 ? 'pill-green' : 'pill-red'
              }`}
            >
              On-Time Δ: {analytics.on_time_delta_vs_disrupted >= 0 ? '+' : ''}
              {analytics.on_time_delta_vs_disrupted}
            </span>
            <span
              className={`pill ${
                analytics.penalty_delta_vs_disrupted <= 0 ? 'pill-green' : 'pill-red'
              }`}
            >
              Penalty Δ: {analytics.penalty_delta_vs_disrupted >= 0 ? '+' : ''}
              {analytics.penalty_delta_vs_disrupted.toFixed(1)}
            </span>
          </div>
        </div>
        <div
          style={{
            padding: '10px 13px',
            borderRadius: 6,
            background: 'var(--bg-surface-elevated)',
            borderLeft: '3px solid var(--accent-amber)',
            fontSize: 13,
            lineHeight: 1.5,
          }}
        >
          {analytics.honest_assessment}
        </div>
      </div>

      {/* Custom SVG Charts */}
      <AnalyticsCharts report={analytics} />

      {/* Full Metrics Comparison Table */}
      <div className="panel">
        <div className="panel-header">
          <span className="panel-title">Computed Plan Comparison Table</span>
          <span style={{ fontSize: 11.5, color: 'var(--text-muted)' }}>
            All metrics derived deterministically from simulation state
          </span>
        </div>
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Plan</th>
                <th>On-Time</th>
                <th>Late</th>
                <th>On-Time %</th>
                <th>Travel Time</th>
                <th>Distance</th>
                <th>Delay Penalty</th>
                <th>Delay Min</th>
                <th>Route Mods</th>
                <th>Affected Cust.</th>
                <th>Notifs</th>
                <th>Objective J</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.plan_name}>
                  <td style={{ fontWeight: 600 }}>{r.plan_name}</td>
                  <td className="mono" style={{ color: 'var(--status-green)' }}>
                    {r.on_time_count}
                  </td>
                  <td
                    className="mono"
                    style={{ color: r.late_count > 0 ? 'var(--status-red)' : 'var(--text-secondary)' }}
                  >
                    {r.late_count}
                  </td>
                  <td className="mono" style={{ fontWeight: 600 }}>
                    {r.on_time_percentage.toFixed(1)}%
                  </td>
                  <td className="mono">{r.total_travel_time.toFixed(1)}m</td>
                  <td className="mono">{r.total_travel_distance_km.toFixed(1)} km</td>
                  <td className="mono" style={{ fontWeight: 600 }}>
                    {r.total_delay_penalty.toFixed(1)}
                  </td>
                  <td className="mono">{r.total_delay_minutes.toFixed(1)}m</td>
                  <td className="mono">{r.route_modifications}</td>
                  <td className="mono">{r.affected_customers}</td>
                  <td className="mono">{r.notifications_generated}</td>
                  <td className="mono" style={{ color: 'var(--accent-amber)', fontWeight: 700 }}>
                    {r.objective_score.toFixed(1)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
