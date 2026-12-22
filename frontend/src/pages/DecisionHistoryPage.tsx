import React, { useState } from 'react';
import { History } from 'lucide-react';
import type { OptimizationDecision } from '../types/lantern';

interface DecisionHistoryPageProps {
  history: OptimizationDecision[];
}

export const DecisionHistoryPage: React.FC<DecisionHistoryPageProps> = ({ history }) => {
  const [expandedId, setExpandedId] = useState<string | null>(
    history[0]?.decision_id || null
  );

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      <div className="panel">
        <div className="panel-header">
          <span className="panel-title">
            <History size={15} color="#f59e0b" /> Optimization Decision Audit Log
          </span>
          <span className="pill pill-neutral">{history.length} Recorded Run(s)</span>
        </div>

        {history.length === 0 ? (
          <div
            style={{
              padding: 28,
              borderRadius: 6,
              border: '1px dashed var(--border-strong)',
              textAlign: 'center',
              color: 'var(--text-secondary)',
              fontSize: 13,
            }}
          >
            No optimization decisions recorded yet in this session. Inject a disruption and run{' '}
            <strong>Run Lantern Optimizer</strong> from Command Center.
          </div>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
            {history.map((dec) => {
              const isOpen = expandedId === dec.decision_id;
              const penSaved =
                dec.previous_evaluation.total_late_penalty -
                dec.final_evaluation.total_late_penalty;
              return (
                <div
                  key={dec.decision_id}
                  style={{
                    border: '1px solid var(--border-subtle)',
                    borderRadius: 7,
                    background: 'var(--bg-surface-elevated)',
                    overflow: 'hidden',
                  }}
                >
                  <button
                    onClick={() => setExpandedId(isOpen ? null : dec.decision_id)}
                    style={{
                      width: '100%',
                      background: 'transparent',
                      border: 'none',
                      color: 'inherit',
                      padding: '12px 14px',
                      cursor: 'pointer',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      gap: 12,
                      textAlign: 'left',
                    }}
                  >
                    <div style={{ display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>
                      <span className="mono" style={{ fontWeight: 700, color: '#f59e0b' }}>
                        {dec.decision_id}
                      </span>
                      <span className="mono" style={{ fontSize: 11.5, color: 'var(--text-muted)' }}>
                        @ {dec.timestamp_clock}
                      </span>
                      <span className={`pill ${dec.accepted ? 'pill-green' : 'pill-amber'}`}>
                        {dec.accepted ? 'ACCEPTED' : 'REJECTED / RETAINED'}
                      </span>
                      <span style={{ fontSize: 12.5, color: 'var(--text-primary)' }}>
                        {dec.trigger_reason}
                      </span>
                    </div>
                    <div
                      className="mono"
                      style={{ fontSize: 12, color: 'var(--text-secondary)', whiteSpace: 'nowrap' }}
                    >
                      Stops: {dec.stability.changed_stops_count} · Penalty Δ:{' '}
                      {penSaved >= 0 ? `-${penSaved.toFixed(1)}` : `+${Math.abs(penSaved).toFixed(1)}`}
                    </div>
                  </button>

                  {isOpen && (
                    <div
                      style={{
                        borderTop: '1px solid var(--border-subtle)',
                        padding: '12px 14px',
                        background: 'var(--bg-surface)',
                        display: 'flex',
                        flexDirection: 'column',
                        gap: 10,
                      }}
                    >
                      <div style={{ fontSize: 12.5, color: 'var(--text-secondary)' }}>
                        <strong>Stability Assessment:</strong> {dec.stability.reason}
                      </div>
                      <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
                        {dec.explanations.map((line, i) => (
                          <div
                            key={i}
                            style={{
                              fontSize: 12,
                              padding: '6px 10px',
                              borderLeft: '2px solid var(--accent-amber)',
                              background: 'var(--bg-surface-elevated)',
                            }}
                          >
                            {line}
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
};
