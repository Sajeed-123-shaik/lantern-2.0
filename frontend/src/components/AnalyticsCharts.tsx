import React from 'react';
import type { ComparisonReport } from '../types/lantern';

interface AnalyticsChartsProps {
  report: ComparisonReport;
}

export const AnalyticsCharts: React.FC<AnalyticsChartsProps> = ({ report }) => {
  const plans = [
    {
      label: 'Original (Normal)',
      short: 'Original',
      data: report.original_baseline_plan,
      color: '#64748b',
    },
    {
      label: 'Disrupted Original',
      short: 'Disrupted',
      data: report.disrupted_original_plan,
      color: '#ef4444',
    },
    {
      label: 'Lantern Optimized',
      short: 'Lantern',
      data: report.lantern_optimized_plan,
      color: '#f59e0b',
    },
  ];

  const maxPenalty = Math.max(
    100,
    ...plans.map((p) => p.data.total_delay_penalty)
  );
  const maxTravel = Math.max(60, ...plans.map((p) => p.data.total_travel_time));

  return (
    <div className="two-col">
      {/* Chart 1: Delivery SLA Outcome */}
      <div className="panel">
        <div className="panel-header">
          <span className="panel-title">SLA Delivery Outcome Comparison</span>
          <span className="mono" style={{ fontSize: 11.5, color: '#98a2b3' }}>
            Remaining Stops
          </span>
        </div>
        <svg viewBox="0 0 420 210" style={{ width: '100%', height: 210 }}>
          {plans.map((p, idx) => {
            const total = Math.max(1, p.data.on_time_count + p.data.late_count);
            const y = 26 + idx * 60;
            const barMax = 250;
            const onW = (p.data.on_time_count / total) * barMax;
            const lateW = (p.data.late_count / total) * barMax;

            return (
              <g key={p.short}>
                <text x={8} y={y + 14} fill="#e2e8f0" fontSize="11.5" fontWeight="600">
                  {p.short}
                </text>
                <rect
                  x={92}
                  y={y}
                  width={barMax}
                  height={22}
                  rx={4}
                  fill="#171c26"
                  stroke="#232a36"
                />
                <rect x={92} y={y} width={onW} height={22} rx={3} fill="#10b981" />
                {lateW > 0 && (
                  <rect
                    x={92 + onW}
                    y={y}
                    width={lateW}
                    height={22}
                    rx={2}
                    fill="#ef4444"
                  />
                )}
                <text
                  x={350}
                  y={y + 15}
                  fill="#f3f5f8"
                  fontSize="11.5"
                  fontFamily="JetBrains Mono, monospace"
                >
                  {p.data.on_time_percentage.toFixed(0)}% ({p.data.on_time_count}/{total})
                </text>
              </g>
            );
          })}
          <g transform="translate(92, 194)">
            <rect width="10" height="10" rx="2" fill="#10b981" />
            <text x="15" y="9" fill="#98a2b3" fontSize="11">
              On-Time
            </text>
            <rect x="85" width="10" height="10" rx="2" fill="#ef4444" />
            <text x="100" y="9" fill="#98a2b3" fontSize="11">
              Late / Unreachable
            </text>
          </g>
        </svg>
      </div>

      {/* Chart 2: Delay Penalty & Travel Time */}
      <div className="panel">
        <div className="panel-header">
          <span className="panel-title">Late Penalty vs Travel Time Trade-Off</span>
          <span className="mono" style={{ fontSize: 11.5, color: '#98a2b3' }}>
            Computed Metrics
          </span>
        </div>
        <svg viewBox="0 0 420 210" style={{ width: '100%', height: 210 }}>
          {plans.map((p, idx) => {
            const groupX = 48 + idx * 124;
            const penH = Math.max(2, (p.data.total_delay_penalty / maxPenalty) * 120);
            const ttH = Math.max(4, (p.data.total_travel_time / maxTravel) * 120);
            return (
              <g key={p.short}>
                {/* Penalty bar */}
                <rect
                  x={groupX}
                  y={155 - penH}
                  width={34}
                  height={penH}
                  rx={3}
                  fill="#ef4444"
                  fillOpacity="0.88"
                />
                <text
                  x={groupX + 17}
                  y={149 - penH}
                  textAnchor="middle"
                  fill="#fca5a5"
                  fontSize="10"
                  fontFamily="JetBrains Mono, monospace"
                >
                  {p.data.total_delay_penalty.toFixed(0)}
                </text>

                {/* Travel time bar */}
                <rect
                  x={groupX + 42}
                  y={155 - ttH}
                  width={34}
                  height={ttH}
                  rx={3}
                  fill="#f59e0b"
                  fillOpacity="0.9"
                />
                <text
                  x={groupX + 59}
                  y={149 - ttH}
                  textAnchor="middle"
                  fill="#fcd34d"
                  fontSize="10"
                  fontFamily="JetBrains Mono, monospace"
                >
                  {p.data.total_travel_time.toFixed(0)}m
                </text>

                <text
                  x={groupX + 38}
                  y={175}
                  textAnchor="middle"
                  fill="#e2e8f0"
                  fontSize="11.5"
                  fontWeight="600"
                >
                  {p.short}
                </text>
              </g>
            );
          })}
          <line x1={28} y1={155} x2={398} y2={155} stroke="#323c4e" strokeWidth="1" />
          <g transform="translate(86, 194)">
            <rect width="10" height="10" rx="2" fill="#ef4444" />
            <text x="15" y="9" fill="#98a2b3" fontSize="11">
              Delay Penalty
            </text>
            <rect x="115" width="10" height="10" rx="2" fill="#f59e0b" />
            <text x="130" y="9" fill="#98a2b3" fontSize="11">
              Travel Time (min)
            </text>
          </g>
        </svg>
      </div>
    </div>
  );
};
