import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { SeverityBadge, StatusBadge, formatClock, scoreClass } from '../components/Badges'
import { PageHeader } from '../monitor/components'
import { useQueueAlerts } from './useQueueAlerts'

export default function AnalystAlerts({ tier }) {
  const { alerts, error, loading, summary } = useQueueAlerts()
  const [q, setQ] = useState('')
  const [severity, setSeverity] = useState('all')

  const filtered = useMemo(() => {
    const needle = q.trim().toLowerCase()
    return alerts.filter((a) => {
      if (severity !== 'all' && a.severity !== severity) return false
      if (!needle) return true
      const hay = `${a.event_type} ${a.source_ip || ''} ${a.hostname || ''} ${a.external_id || ''} ${a.status || ''}`.toLowerCase()
      return hay.includes(needle)
    })
  }, [alerts, q, severity])

  const sevOptions =
    tier === 'l1'
      ? [
          { id: 'all', label: 'All Severities' },
          { id: 'high', label: 'High' },
          { id: 'medium', label: 'Medium' },
          { id: 'low', label: 'Low' },
        ]
      : [
          { id: 'all', label: 'All Severities' },
          { id: 'critical', label: 'Critical' },
          { id: 'high', label: 'High' },
          { id: 'medium', label: 'Medium' },
          { id: 'low', label: 'Low' },
        ]

  return (
    <div className="gm-page">
      <PageHeader
        eyebrow="Signal desk"
        title="Alerts"
        subtitle={`${filtered.length} alerts match · ${summary.open} open in queue`}
      >
        <input
          className="gm-search"
          placeholder="Search alerts…"
          value={q}
          onChange={(e) => setQ(e.target.value)}
          aria-label="Search alerts"
        />
      </PageHeader>

      <div className="pill-group" style={{ marginBottom: '1rem' }}>
        {sevOptions.map((p) => (
          <button
            key={p.id}
            type="button"
            className={`pill ${severity === p.id ? 'active' : ''}`}
            onClick={() => setSeverity(p.id)}
          >
            {p.label}
          </button>
        ))}
      </div>

      {error && <div className="error">{error}</div>}

      <div className="panel">
        <table className="gm-events-table">
          <thead>
            <tr>
              <th>Alert</th>
              <th>Severity</th>
              <th>Host / IP</th>
              <th>AI Score</th>
              <th>Status</th>
              <th>Detected</th>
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
                <td colSpan={7}>No alerts in this queue.</td>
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
                <td className="mono">
                  {a.hostname || '—'}
                  <br />
                  {a.source_ip || '—'}
                </td>
                <td className={`score ${scoreClass(a.ai_score)}`}>
                  {Math.round(a.ai_score || 0)}%
                </td>
                <td>
                  <StatusBadge value={a.status} />
                </td>
                <td className="mono">{formatClock(a.created_at)}</td>
                <td>
                  <Link className="btn btn-sm" to={`/alerts/${a.id}`}>
                    {tier === 'l1' ? 'Triage' : 'Investigate'}
                  </Link>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
