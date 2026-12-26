import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { apiJson } from '../api/client'
import { SeverityBadge, StatusBadge, scoreClass } from '../components/Badges'

export default function L2Queue() {
  const [alerts, setAlerts] = useState([])
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const [severity, setSeverity] = useState('')

  useEffect(() => {
    let cancelled = false
    ;(async () => {
      try {
        const data = await apiJson('/api/alerts?limit=100')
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

  const filtered = useMemo(() => {
    if (!severity) return alerts
    return alerts.filter((a) => a.severity === severity)
  }, [alerts, severity])

  return (
    <>
      <div className="topbar">
        <div>
          <p className="eyebrow">Investigation</p>
          <h2>Events</h2>
          <p>
            {filtered.length} escalated cases match the current filters · deep correlation required
          </p>
        </div>
        <div className="topbar-actions">
          <div className="pill-group" role="group" aria-label="Severity filter">
            <button type="button" className={`pill ${severity === '' ? 'active' : ''}`} onClick={() => setSeverity('')}>
              All risk levels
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

      {error && <div className="error">{error}</div>}

      <div className="panel">
        <table>
          <thead>
            <tr>
              <th>Event</th>
              <th>Engine</th>
              <th>Risk</th>
              <th>Source → Dest</th>
              <th>AI Score</th>
              <th>Status</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {loading && (
              <tr>
                <td colSpan={7}>Loading…</td>
              </tr>
            )}
            {!loading && filtered.length === 0 && (
              <tr>
                <td colSpan={7}>No escalated alerts in L2 queue.</td>
              </tr>
            )}
            {filtered.map((a) => (
              <tr key={a.id} className={`alert-row sev-edge-${a.severity}`}>
                <td>
                  <span className="event-title">{a.event_type}</span>
                  <span className="event-sub">#{a.id} · {a.hostname || 'unknown host'}</span>
                </td>
                <td>{a.source_engine}</td>
                <td>
                  <SeverityBadge value={a.severity} />
                </td>
                <td className="mono">
                  {a.source_ip || '?'} → {a.dest_ip || '?'}
                </td>
                <td className={`score ${scoreClass(a.ai_score)}`}>
                  {Math.round(a.ai_score || 0)}%
                </td>
                <td>
                  <StatusBadge value={a.status} />
                </td>
                <td>
                  <Link className="btn btn-sm" to={`/alerts/${a.id}`}>
                    Investigate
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
