import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { apiJson } from '../api/client'
import { SeverityBadge, StatusBadge, formatClock } from '../components/Badges'

export default function L3Metrics() {
  const [metrics, setMetrics] = useState(null)
  const [queue, setQueue] = useState([])
  const [error, setError] = useState('')
  const [range, setRange] = useState('7d')

  useEffect(() => {
    let cancelled = false
    ;(async () => {
      try {
        const [data, alerts] = await Promise.all([
          apiJson('/api/metrics'),
          apiJson('/api/alerts?limit=100'),
        ])
        if (!cancelled) {
          setMetrics(data)
          setQueue(Array.isArray(alerts) ? alerts : [])
        }
      } catch (err) {
        if (!cancelled) setError(err.message)
      }
    })()
    return () => {
      cancelled = true
    }
  }, [])

  const bySev = metrics?.by_severity || {}
  const high = (bySev.high || 0) + (bySev.critical || 0)
  const medium = bySev.medium || 0
  const low = bySev.low || 0
  const totalSev = high + medium + low || 1

  return (
    <>
      <div className="topbar">
        <div>
          <p className="eyebrow">Signal analysis</p>
          <h2>
            Analytics
            <span className="live-pill">
              <span className="pulse" />
              Live
            </span>
          </h2>
          <p>Operational KPIs: open incidents, MTTR, and analyst utilization.</p>
        </div>
        <div className="topbar-actions">
          <div className="pill-group" role="group" aria-label="Time range">
            {['7d', '30d', '90d'].map((r) => (
              <button
                key={r}
                type="button"
                className={`pill ${range === r ? 'active' : ''}`}
                onClick={() => setRange(r)}
              >
                {r.toUpperCase()}
              </button>
            ))}
          </div>
        </div>
      </div>

      {error && <div className="error">{error}</div>}
      {!metrics && !error && <p style={{ color: 'var(--muted)' }}>Loading metrics…</p>}

      {metrics && (
        <>
          <div className="metrics">
            <div className="metric-card">
              <div className="label">Open incidents</div>
              <div className="value" style={{ color: 'var(--accent-strong)' }}>{metrics.open_incidents}</div>
              <div className="sub">Active in queues</div>
            </div>
            <div className="metric-card">
              <div className="label">Escalated</div>
              <div className="value" style={{ color: 'var(--medium)' }}>{metrics.escalated}</div>
              <div className="sub">Moved to L2</div>
            </div>
            <div className="metric-card">
              <div className="label">Classified today</div>
              <div className="value">{metrics.classified_today}</div>
              <div className="sub">In selected period</div>
            </div>
            <div className="metric-card">
              <div className="label">MTTR (min)</div>
              <div className="value">{metrics.mttr_minutes}</div>
              <div className="sub">Mean time to resolve</div>
            </div>
            <div className="metric-card">
              <div className="label">Total alerts</div>
              <div className="value" style={{ color: 'var(--monitor)' }}>{metrics.total_alerts}</div>
              <div className="sub">Under monitoring</div>
            </div>
          </div>

          <div className="detail-grid">
            <div className="panel">
              <div className="panel-header">Events by risk level</div>
              <div className="panel-body">
                <div style={{ display: 'flex', alignItems: 'center', gap: '1.5rem', flexWrap: 'wrap' }}>
                  <div
                    style={{
                      width: 120,
                      height: 120,
                      borderRadius: '50%',
                      background: `conic-gradient(
                        var(--high) 0 ${(high / totalSev) * 100}%,
                        var(--medium) ${(high / totalSev) * 100}% ${((high + medium) / totalSev) * 100}%,
                        var(--low) ${((high + medium) / totalSev) * 100}% 100%
                      )`,
                      display: 'grid',
                      placeItems: 'center',
                      flexShrink: 0,
                    }}
                  >
                    <div
                      style={{
                        width: 78,
                        height: 78,
                        borderRadius: '50%',
                        background: 'var(--bg-panel)',
                        display: 'grid',
                        placeItems: 'center',
                        textAlign: 'center',
                      }}
                    >
                      <div style={{ fontSize: '1.1rem', fontWeight: 700, fontFamily: 'var(--mono)' }}>
                        {metrics.total_alerts}
                      </div>
                      <div style={{ fontSize: '0.6rem', color: 'var(--muted)', letterSpacing: '0.06em' }}>
                        EVENTS
                      </div>
                    </div>
                  </div>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '0.55rem', minWidth: 140 }}>
                    {[
                      { label: 'High', n: high, c: 'var(--high)' },
                      { label: 'Medium', n: medium, c: 'var(--medium)' },
                      { label: 'Low', n: low, c: 'var(--low)' },
                    ].map((row) => (
                      <div key={row.label} style={{ display: 'flex', justifyContent: 'space-between', gap: '1rem', fontSize: '0.85rem' }}>
                        <span style={{ display: 'inline-flex', alignItems: 'center', gap: '0.45rem', color: 'var(--muted)' }}>
                          <span style={{ width: 8, height: 8, borderRadius: '50%', background: row.c }} />
                          {row.label}
                        </span>
                        <strong style={{ fontFamily: 'var(--mono)' }}>{row.n}</strong>
                      </div>
                    ))}
                  </div>
                </div>
                <table style={{ marginTop: '1.25rem' }}>
                  <thead>
                    <tr>
                      <th>Severity</th>
                      <th>Count</th>
                    </tr>
                  </thead>
                  <tbody>
                    {Object.entries(bySev).map(([k, v]) => (
                      <tr key={k}>
                        <td>
                          <SeverityBadge value={k} />
                        </td>
                        <td className="mono">{v}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            <div className="panel">
              <div className="panel-header">By classification</div>
              <div className="panel-body">
                <table>
                  <thead>
                    <tr>
                      <th>Label</th>
                      <th>Count</th>
                    </tr>
                  </thead>
                  <tbody>
                    {Object.entries(metrics.by_classification || {}).length === 0 && (
                      <tr>
                        <td colSpan={2}>No classifications yet.</td>
                      </tr>
                    )}
                    {Object.entries(metrics.by_classification || {}).map(([k, v]) => (
                      <tr key={k}>
                        <td className="mono">{k}</td>
                        <td className="mono">{v}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>

          <div className="panel" style={{ marginTop: '1rem' }}>
            <div className="panel-header">Escalated to L3 ({queue.length})</div>
            <div className="panel-body" style={{ padding: 0 }}>
              <table>
                <thead>
                  <tr>
                    <th>Event</th>
                    <th>Severity</th>
                    <th>Status</th>
                    <th>Time</th>
                    <th></th>
                  </tr>
                </thead>
                <tbody>
                  {queue.length === 0 && (
                    <tr>
                      <td colSpan={5}>No cases escalated from L2 yet.</td>
                    </tr>
                  )}
                  {queue.map((a) => (
                    <tr key={a.id}>
                      <td>
                        <span className="event-title">{a.event_type}</span>
                        <span className="event-sub">#{a.id} · {a.hostname || a.source_ip || '—'}</span>
                      </td>
                      <td>
                        <SeverityBadge value={a.severity} />
                      </td>
                      <td>
                        <StatusBadge value={a.status} />
                      </td>
                      <td className="mono">{formatClock(a.created_at)}</td>
                      <td>
                        <Link className="btn btn-sm" to={`/alerts/${a.id}`}>
                          Open
                        </Link>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          <div className="panel" style={{ marginTop: '1rem' }}>
            <div className="panel-header">Analyst utilization (7 days)</div>
            <div className="panel-body" style={{ padding: 0 }}>
              <table>
                <thead>
                  <tr>
                    <th>Analyst</th>
                    <th>Cases closed</th>
                  </tr>
                </thead>
                <tbody>
                  {Object.entries(metrics.analyst_utilization || {}).length === 0 && (
                    <tr>
                      <td colSpan={2}>No analyst activity yet.</td>
                    </tr>
                  )}
                  {Object.entries(metrics.analyst_utilization || {}).map(([name, count]) => (
                    <tr key={name}>
                      <td>{name}</td>
                      <td className="mono">{count}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}
    </>
  )
}
