import React from 'react';
import type {
  AffectedSegment,
  Corridor,
  CourierPosition,
  Depot,
  ParcelDetail,
} from '../types/lantern';

interface CityMapProps {
  depot: Depot;
  corridors: Corridor[];
  affectedSegments: AffectedSegment[];
  parcels: ParcelDetail[];
  originalRoute: string[];
  currentRoute: string[];
  completedStops: string[];
  currentDestination: string | null;
  courierPosition: CourierPosition;
  selectedParcelId: string | null;
  onSelectParcel: (parcelId: string) => void;
  showOriginalRoute?: boolean;
  showRevisedRoute?: boolean;
  compact?: boolean;
  titleLabel?: string;
}

const SVG_W = 720;
const SVG_H = 520;
const PAD = 38;

function toSvg(xKm: number, yKm: number): { x: number; y: number } {
  const x = PAD + (xKm / 10) * (SVG_W - PAD * 2);
  const y = SVG_H - PAD - (yKm / 10) * (SVG_H - PAD * 2);
  return { x, y };
}

function parcelMarkerColor(parcel: ParcelDetail): string {
  if (parcel.delivery_status === 'COMPLETED') return '#475467';
  if (parcel.delivery_status === 'UNREACHABLE') return '#dc2626';
  if (parcel.risk_level === 'LIKELY-TO-MISS') return '#ef4444';
  if (parcel.risk_level === 'AT-RISK') return '#f59e0b';
  return '#10b981';
}

export const CityMap: React.FC<CityMapProps> = ({
  depot,
  corridors,
  affectedSegments,
  parcels,
  originalRoute,
  currentRoute,
  completedStops,
  currentDestination,
  courierPosition,
  selectedParcelId,
  onSelectParcel,
  showOriginalRoute = true,
  showRevisedRoute = true,
  compact = false,
  titleLabel,
}) => {
  const parcelMap = new Map(parcels.map((p) => [p.parcel_id, p]));
  const affectedMap = new Map(affectedSegments.map((s) => [s.corridor_id, s]));
  const completedSet = new Set(completedStops);

  const buildPolyline = (seq: string[], startFromCourier: boolean): string => {
    const pts: string[] = [];
    if (startFromCourier) {
      const c = toSvg(courierPosition.x_km, courierPosition.y_km);
      pts.push(`${c.x.toFixed(1)},${c.y.toFixed(1)}`);
    } else {
      const d = toSvg(depot.x_km, depot.y_km);
      pts.push(`${d.x.toFixed(1)},${d.y.toFixed(1)}`);
    }
    for (const pid of seq) {
      const p = parcelMap.get(pid);
      if (!p) continue;
      if (startFromCourier && completedSet.has(pid)) continue;
      const pt = toSvg(p.x_km, p.y_km);
      pts.push(`${pt.x.toFixed(1)},${pt.y.toFixed(1)}`);
    }
    return pts.join(' ');
  };

  const depotSvg = toSvg(depot.x_km, depot.y_km);
  const courierSvg = toSvg(courierPosition.x_km, courierPosition.y_km);

  return (
    <div className="map-shell">
      <div className="map-banner">
        <span style={{ fontWeight: 600, color: '#e2e8f0' }}>
          {titleLabel || 'LOCAL SIMULATED CITY NETWORK — MERIDIAN METRO (10km × 10km)'}
        </span>
        <span className="pill pill-neutral">
          Simulated Coordinates (AWS Location Not Configured)
        </span>
      </div>

      <svg
        viewBox={`0 0 ${SVG_W} ${SVG_H}`}
        style={{
          width: '100%',
          height: compact ? '280px' : '460px',
          display: 'block',
          background: '#0b0e14',
        }}
        role="img"
        aria-label="Simulated City Delivery Network Map"
      >
        <defs>
          <pattern id="grid-1km" width="64.4" height="44.4" patternUnits="userSpaceOnUse">
            <path
              d="M 64.4 0 L 0 0 0 44.4"
              fill="none"
              stroke="#171d28"
              strokeWidth="1"
            />
          </pattern>
          <pattern
            id="hazard-stripes"
            width="10"
            height="10"
            patternTransform="rotate(45 0 0)"
            patternUnits="userSpaceOnUse"
          >
            <line x1="0" y1="0" x2="0" y2="10" stroke="#ef4444" strokeWidth="2.5" strokeOpacity="0.32" />
          </pattern>
        </defs>

        <rect x={0} y={0} width={SVG_W} height={SVG_H} fill="url(#grid-1km)" />

        {/* Urban Corridors */}
        {corridors.map((c) => {
          const topLeft = toSvg(c.x_min, c.y_max);
          const bottomRight = toSvg(c.x_max, c.y_min);
          const w = Math.max(10, bottomRight.x - topLeft.x);
          const h = Math.max(10, bottomRight.y - topLeft.y);
          const aff = affectedMap.get(c.corridor_id);
          const isHigh = aff && aff.travel_time_multiplier >= 1.75;
          return (
            <g key={c.corridor_id}>
              <rect
                x={topLeft.x}
                y={topLeft.y}
                width={w}
                height={h}
                rx={6}
                fill={
                  aff
                    ? isHigh
                      ? 'url(#hazard-stripes)'
                      : 'rgba(245, 158, 11, 0.08)'
                    : 'rgba(30, 41, 59, 0.16)'
                }
                stroke={aff ? (isHigh ? '#ef4444' : '#f59e0b') : '#1f2937'}
                strokeWidth={aff ? 1.4 : 0.8}
                strokeDasharray={aff ? '5 3' : undefined}
              />
              <text
                x={topLeft.x + 8}
                y={topLeft.y + 15}
                fill={aff ? (isHigh ? '#fca5a5' : '#fcd34d') : '#526075'}
                fontSize="10"
                fontWeight="600"
              >
                {c.name}
                {aff ? ` (${aff.travel_time_multiplier.toFixed(2)}x)` : ''}
              </text>
            </g>
          );
        })}

        {/* Completed prefix faint trail */}
        {completedStops.length > 0 && (
          <polyline
            points={buildPolyline(completedStops, false)}
            fill="none"
            stroke="#475467"
            strokeWidth="2"
            strokeOpacity="0.6"
          />
        )}

        {/* Original baseline route (dashed slate) */}
        {showOriginalRoute && (
          <polyline
            points={buildPolyline(originalRoute, false)}
            fill="none"
            stroke="#64748b"
            strokeWidth="2"
            strokeDasharray="6 5"
            strokeOpacity="0.75"
          />
        )}

        {/* Current / Revised remaining route (solid amber-orange) */}
        {showRevisedRoute && (
          <polyline
            points={buildPolyline(currentRoute, completedStops.length > 0)}
            fill="none"
            stroke="#f59e0b"
            strokeWidth="2.6"
            strokeOpacity="0.95"
          />
        )}

        {/* Depot */}
        <g>
          <rect
            x={depotSvg.x - 9}
            y={depotSvg.y - 9}
            width={18}
            height={18}
            rx={3}
            fill="#0f172a"
            stroke="#f59e0b"
            strokeWidth="2"
          />
          <text
            x={depotSvg.x}
            y={depotSvg.y + 21}
            textAnchor="middle"
            fill="#f59e0b"
            fontSize="10"
            fontWeight="700"
          >
            DEPOT
          </text>
        </g>

        {/* Parcel Markers */}
        {parcels.map((p) => {
          const pt = toSvg(p.x_km, p.y_km);
          const color = parcelMarkerColor(p);
          const isSelected = p.parcel_id === selectedParcelId;
          const isCurrentDest = p.parcel_id === currentDestination;

          return (
            <g
              key={p.parcel_id}
              onClick={() => onSelectParcel(p.parcel_id)}
              style={{ cursor: 'pointer' }}
            >
              {isCurrentDest && (
                <circle
                  cx={pt.x}
                  cy={pt.y}
                  r={14}
                  fill="none"
                  stroke="#38bdf8"
                  strokeWidth="2"
                  strokeDasharray="3 2"
                />
              )}
              {isSelected && (
                <circle
                  cx={pt.x}
                  cy={pt.y}
                  r={12}
                  fill="none"
                  stroke="#ffffff"
                  strokeWidth="2"
                />
              )}
              <circle
                cx={pt.x}
                cy={pt.y}
                r={p.delivery_priority === 3 ? 7.5 : 6}
                fill={color}
                stroke="#0a0d12"
                strokeWidth="1.5"
              />
              {!compact && (
                <text
                  x={pt.x + 9}
                  y={pt.y + 3}
                  fill={p.delivery_status === 'COMPLETED' ? '#64748b' : '#e2e8f0'}
                  fontSize="9.5"
                  fontFamily="JetBrains Mono, monospace"
                  fontWeight={isSelected || isCurrentDest ? '700' : '500'}
                >
                  {p.parcel_id}
                </text>
              )}
            </g>
          );
        })}

        {/* Courier Current Position Beacon */}
        <g>
          <circle
            cx={courierSvg.x}
            cy={courierSvg.y}
            r={12}
            fill="rgba(56, 189, 248, 0.2)"
            stroke="#38bdf8"
            strokeWidth="1.8"
          />
          <circle cx={courierSvg.x} cy={courierSvg.y} r={5} fill="#38bdf8" />
          <text
            x={courierSvg.x}
            y={courierSvg.y - 15}
            textAnchor="middle"
            fill="#7dd3fc"
            fontSize="10"
            fontWeight="700"
          >
            COURIER
          </text>
        </g>
      </svg>

      <div className="map-legend">
        <span className="legend-item">
          <span className="legend-dot" style={{ background: '#10b981' }} /> On-Track
        </span>
        <span className="legend-item">
          <span className="legend-dot" style={{ background: '#f59e0b' }} /> At-Risk
        </span>
        <span className="legend-item">
          <span className="legend-dot" style={{ background: '#ef4444' }} /> Likely-to-Miss / Blocked
        </span>
        <span className="legend-item">
          <span className="legend-dot" style={{ background: '#475467' }} /> Completed
        </span>
        <span className="legend-item">
          <span className="legend-dot" style={{ background: '#38bdf8' }} /> Courier / Active Stop
        </span>
        <span className="legend-item">
          <span
            style={{
              width: 18,
              height: 0,
              borderTop: '2px dashed #64748b',
              display: 'inline-block',
            }}
          />{' '}
          Original Route
        </span>
        <span className="legend-item">
          <span
            style={{
              width: 18,
              height: 0,
              borderTop: '2.5px solid #f59e0b',
              display: 'inline-block',
            }}
          />{' '}
          Active / Revised Route
        </span>
      </div>
    </div>
  );
};
