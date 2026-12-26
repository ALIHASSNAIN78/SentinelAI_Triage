import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { apiJson } from '../api/client'
import { SeverityBadge, StatusBadge, formatClock, scoreClass } from '../components/Badges'

export default function L1Queue() {
  const [alerts, setAlerts] = useState([])
  const [error, setError] = useState('')
  const [q, setQ] = useState('')
  const [severity, setSeverity] = useState('')
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let cancelled = false
    ;(async () => {
      try {
        const data = await apiJson('/api/alerts?limit=500')
        if (!cancelled) setAlerts(data)
      } catch (err) {
        if (!cancelled) setError(err.message)
      } finally {
        if (!cancelled) setLoading(false)
      }
    })()
    return () => {
      cancelled = true
    }
  }, [])

  const sorted = useMemo(() => {
    return [...alerts].sort((a, b) => (b.ai_score || 0) - (a.ai_score || 0))
  }, [alerts])

  const filtered = useMemo(() => {
    const needle = q.trim().toLowerCase()
    return sorted.filter((a) => {
      const matchS = !severity || a.severity === severity
      if (!matchS) return false
      if (!needle) return true
      const hay = `${a.event_type} ${a.source_ip || ''} ${a.hostname || ''} ${a.external_id || ''}`.toLowerCase()
      return hay.includes(needle)
    })
  }, [sorted, q, severity])

  const summary = useMemo(() => {
    const bySev = { high: 0, medium: 0, low: 0, critical: 0 }
    let inReview = 0
    for (const a of alerts) {
      if (bySev[a.severity] != null) bySev[a.severity] += 1
      if (a.status === 'in_review') inReview += 1
    }
    return {
      total: alerts.length,
      high: bySev.high + bySev.critical,
      medium: bySev.medium,
      low: bySev.low,
      inReview,
    }
  }, [alerts])

  return (
    <>
      <div className="topbar">
        <div>
          <p className="eyebrow">Signal desk</p>
          <h2>
            Alerts
            <span className="live-pill">
              <span className="pulse" />
              Live monitoring
            </span>
          </h2>
          <p>{summary.total} alerts in the L1 triage queue · ranked by AI confidence</p>
        </div>
        <div className="topbar-actions">
          <div className="pill-group" role="group" aria-label="Severity filter">
            <button type="button" className={`pill ${severity === '' ? 'active' : ''}`} onClick={() => setSeverity('')}>
              All severities
            </button>
            <button type="button" className={`pill ${severity === 'high' ? 'active' : ''}`} onClick={() => setSeverity('high')}>
              High
            </button>
            <button type="button" className={`pill ${severity === 'medium' ? 'active' : ''}`} onClick={() => setSeverity('medium')}>
              Medium
            </button>
            <button type="button" className={`pill ${severity === 'low' ? 'active' : ''}`} onClick={() => setSeverity('low')}>
              Low
            </button>
          </div>
        </div>
      </div>

      <div className="queue-summary">
        <div className="queue-chip">
          <div className="label">Open in queue</div>
          <div className="value" style={{ color: 'var(--accent-strong)' }}>{summary.total}</div>
        </div>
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

      <div className="filters">
        <input
          placeholder="Search events…"
          value={q}
          onChange={(e) => setQ(e.target.value)}
          aria-label="Filter alerts"
        />
        <span className="result-count">
          Showing {filtered.length} of {alerts.length}
        </span>
      </div>

      {error && <div className="error">{error}</div>}

      <div className="panel">
        <table>
          <thead>
            <tr>
              <th>Event</th>
              <th>Severity</th>
              <th>Host</th>
              <th>Source IP</th>
              <th>AI Score</th>
              <th>Status</th>
              <th>Detected</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {loading && (
              <tr>
                <td colSpan={8}>Loading queue…</td>
              </tr>
            )}
            {!loading && filtered.length === 0 && (
              <tr>
                <td colSpan={8}>No open L1 alerts match this filter.</td>
              </tr>
            )}
            {filtered.map((a) => (
              <tr key={a.id} className={`alert-row sev-edge-${a.severity}`}>
                <td>
                  <span className="event-title">{a.event_type}</span>
                  <span className="event-sub">
                    #{a.id} · {a.source_engine || 'ingest'} · {a.ai_recommendation || 'pending'}
                  </span>
                </td>
                <td>
                  <SeverityBadge value={a.severity} />
                </td>
                <td className="mono">{a.hostname || '—'}</td>
                <td className="mono">{a.source_ip || '—'}</td>
                <td className={`score ${scoreClass(a.ai_score)}`}>
                  {Math.round(a.ai_score || 0)}%
                </td>
                <td>
                  <StatusBadge value={a.status} />
                </td>
                <td className="mono">{formatClock(a.created_at)}</td>
                <td>
                  <Link className="btn btn-sm" to={`/alerts/${a.id}`}>
                    Triage
                  </Link>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  )
}
