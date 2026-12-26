import { useCallback, useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { apiJson } from '../api/client'
import { SeverityBadge, StatusBadge, formatTime, scoreClass } from '../components/Badges'
import { PageHeader } from './components'

export default function Alerts() {
  const [alerts, setAlerts] = useState([])
  const [error, setError] = useState('')
  const [q, setQ] = useState('')
  const [sev, setSev] = useState('all')
  const [statusFilter, setStatusFilter] = useState('all')
  const [source, setSource] = useState('all')
  const [visible, setVisible] = useState(25)

  const load = useCallback(async () => {
    try {
      const rows = await apiJson('/api/alerts?limit=250')
      setAlerts(rows)
      setError('')
    } catch (err) {
      setError(err.message)
    }
  }, [])

  useEffect(() => {
    load()
    const timer = setInterval(load, 5000)
    return () => clearInterval(timer)
  }, [load])

  const counts = useMemo(() => {
    const c = { total: alerts.length, critical: 0, high: 0, medium: 0, low: 0 }
    for (const a of alerts) {
      if (a.severity in c) c[a.severity] += 1
    }
    return c
  }, [alerts])

  const filtered = useMemo(() => {
    const needle = q.trim().toLowerCase()
    return alerts.filter((a) => {
      if (sev !== 'all' && a.severity !== sev) return false
      if (statusFilter !== 'all' && a.status !== statusFilter) return false
      if (source !== 'all' && a.source_engine !== source) return false
      if (!needle) return true
      return `${a.id} ${a.event_type} ${a.hostname || ''} ${a.source_ip || ''} ${a.source_engine || ''} ${a.queue || ''}`
        .toLowerCase()
        .includes(needle)
    })
  }, [alerts, q, sev, statusFilter, source])

  const rows = filtered.slice(0, visible)

  return (
    <div className="gm-page">
      <PageHeader
        eyebrow="Live Events & Signals"
        title="Alerts"
        subtitle={`${filtered.length} of ${alerts.length} alerts match current filters`}
      >
        <input
          className="gm-search"
          placeholder="Search events, host, IP…"
          value={q}
          onChange={(e) => setQ(e.target.value)}
        />
        <select className="gm-select" value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
          <option value="all">All statuses</option>
          <option value="new">New</option>
          <option value="in_review">In Review</option>
          <option value="escalated">Escalated</option>
          <option value="classified">Classified</option>
          <option value="closed">Closed</option>
        </select>
        <select className="gm-select" value={source} onChange={(e) => setSource(e.target.value)}>
          <option value="all">All sources</option>
          <option value="wazuh">Wazuh / Agents</option>
          <option value="suricata">Suricata</option>
        </select>
      </PageHeader>

      {error && <div className="error">{error}</div>}

      <div className="metrics">
        <div className="metric-card">
          <div className="label">Total</div>
          <div className="value">{counts.total}</div>
        </div>
        <div className="metric-card">
          <div className="label">Critical</div>
          <div className="value" style={{ color: 'var(--danger)' }}>{counts.critical}</div>
        </div>
        <div className="metric-card">
          <div className="label">High</div>
          <div className="value" style={{ color: 'var(--accent-strong)' }}>{counts.high}</div>
        </div>
        <div className="metric-card">
          <div className="label">Medium</div>
          <div className="value" style={{ color: 'var(--warn)' }}>{counts.medium}</div>
        </div>
        <div className="metric-card">
          <div className="label">Low</div>
          <div className="value" style={{ color: 'var(--ok)' }}>{counts.low}</div>
        </div>
      </div>

      <div className="pill-group" style={{ marginBottom: '1rem' }}>
        {[
          { id: 'all', label: 'All Severities' },
          { id: 'critical', label: 'Critical' },
          { id: 'high', label: 'High' },
          { id: 'medium', label: 'Medium' },
          { id: 'low', label: 'Low' },
        ].map((p) => (
          <button
            key={p.id}
            type="button"
            className={`pill ${sev === p.id ? 'active' : ''}`}
            onClick={() => setSev(p.id)}
          >
            {p.label}
          </button>
        ))}
      </div>

      <div className="panel">
        <div className="panel-body" style={{ padding: 0 }}>
          <table className="gm-events-table">
            <thead>
              <tr>
                <th>Event / Alert</th>
                <th>Severity</th>
                <th>Host / IP</th>
                <th>Queue</th>
                <th>AI Score</th>
                <th>Status</th>
                <th>Detected</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {rows.length === 0 && (
                <tr>
                  <td colSpan={8}>No alerts match the current filters.</td>
                </tr>
              )}
              {rows.map((a) => (
                <tr key={a.id} className={`alert-row sev-edge-${a.severity}`}>
                  <td>
                    <span className="event-title">{a.event_type}</span>
                    <span className="event-sub">
                      #{a.id} · {a.source_engine || 'ingest'} · {a.ai_recommendation || 'pending'}
                    </span>
                  </td>
                  <td><SeverityBadge value={a.severity} /></td>
                  <td className="mono">
                    {a.hostname || '—'}
                    <br />
                    {a.source_ip || '—'}
                  </td>
                  <td className="mono" style={{ textTransform: 'uppercase' }}>{a.queue || '—'}</td>
                  <td className={`score ${scoreClass(a.ai_score)}`}>{Math.round(a.ai_score || 0)}%</td>
                  <td><StatusBadge value={a.status} /></td>
                  <td className="mono">{formatTime(a.created_at).slice(0, 16)}</td>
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

      {visible < filtered.length && (
        <div className="gm-load-more">
          <button type="button" className="btn" onClick={() => setVisible((v) => v + 25)}>
            Load more alerts
          </button>
        </div>
      )}
    </div>
  )
}
