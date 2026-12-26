import { Link } from 'react-router-dom'
import { SeverityBadge, StatusBadge, formatClock, scoreClass } from '../components/Badges'
import { PageHeader, SevBadge } from '../monitor/components'
import { useQueueAlerts } from './useQueueAlerts'

export default function AnalystOverview({ tier }) {
  const { alerts, error, loading, summary } = useQueueAlerts()
  const base = `/${tier}`
  const title = tier === 'l1' ? 'L1 Overview' : 'L2 Overview'
  const subtitle =
    tier === 'l1'
      ? 'Low / medium / high alerts in your triage queue. Escalate to L2 when needed.'
      : 'Critical + escalated investigations. Resolve or send to L3.'

  const recent = alerts.slice(0, 6)

  return (
    <div className="gm-page">
      <PageHeader eyebrow="Workspace" title={title} subtitle={subtitle} live>
        <Link className="btn btn-sm btn-primary" to={`${base}/alerts`}>
          Open alerts
        </Link>
      </PageHeader>

      {error && <div className="error">{error}</div>}

      <div className="queue-summary">
        <div className="queue-chip">
          <div className="label">Open in queue</div>
          <div className="value" style={{ color: 'var(--accent-strong)' }}>{summary.open}</div>
        </div>
        {tier === 'l2' && (
          <div className="queue-chip">
            <div className="label">Critical</div>
            <div className="value" style={{ color: 'var(--critical)' }}>{summary.critical}</div>
          </div>
        )}
        <div className="queue-chip">
          <div className="label">High</div>
          <div className="value" style={{ color: 'var(--high)' }}>{summary.high}</div>
        </div>
        <div className="queue-chip">
          <div className="label">Medium</div>
          <div className="value" style={{ color: 'var(--medium)' }}>{summary.medium}</div>
        </div>
        <div className="queue-chip">
          <div className="label">Low</div>
          <div className="value" style={{ color: 'var(--low)' }}>{summary.low}</div>
        </div>
        <div className="queue-chip">
          <div className="label">In review</div>
          <div className="value" style={{ color: 'var(--monitor)' }}>{summary.inReview}</div>
        </div>
      </div>

      <div className="detail-grid">
        <div className="panel">
          <div className="panel-header">Recent queue activity</div>
          <div className="panel-body" style={{ padding: 0 }}>
            <table>
              <thead>
                <tr>
                  <th>Severity</th>
                  <th>Event</th>
                  <th>Status</th>
                  <th>AI</th>
                  <th>Time</th>
                </tr>
              </thead>
              <tbody>
                {loading && (
                  <tr>
                    <td colSpan={5}>Loading…</td>
                  </tr>
                )}
                {!loading && recent.length === 0 && (
                  <tr>
                    <td colSpan={5}>No open items in this queue.</td>
                  </tr>
                )}
                {recent.map((a) => (
                  <tr key={a.id}>
                    <td>
                      <SevBadge severity={a.severity} />
                    </td>
                    <td>
                      <Link to={`/alerts/${a.id}`}>
                        <span className="event-title">{a.event_type}</span>
                      </Link>
                      <span className="event-sub">
                        #{a.id} · {a.hostname || a.source_ip || '—'}
                      </span>
                    </td>
                    <td>
                      <StatusBadge value={a.status} />
                    </td>
                    <td className={`score ${scoreClass(a.ai_score)}`}>
                      {Math.round(a.ai_score || 0)}%
                    </td>
                    <td className="mono">{formatClock(a.created_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="panel">
          <div className="panel-header">Routing rules</div>
          <div className="panel-body">
            <ul style={{ margin: 0, paddingLeft: '1.1rem', color: 'var(--muted)', lineHeight: 1.7 }}>
              {tier === 'l1' ? (
                <>
                  <li>
                    <SeverityBadge value="low" /> <SeverityBadge value="medium" />{' '}
                    <SeverityBadge value="high" /> land on L1
                  </li>
                  <li>
                    <SeverityBadge value="critical" /> auto-routes to L2
                  </li>
                  <li>Classify / resolve here, or escalate any case to L2</li>
                </>
              ) : (
                <>
                  <li>
                    <SeverityBadge value="critical" /> arrives here automatically
                  </li>
                  <li>L1 escalations also appear in this queue</li>
                  <li>Resolve here, or escalate to L3 command</li>
                </>
              )}
            </ul>
          </div>
        </div>
      </div>
    </div>
  )
}
