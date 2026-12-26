import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { apiJson } from '../api/client'
import { SeverityBadge, StatusBadge, formatTime } from '../components/Badges'
import { PageHeader } from '../monitor/components'

export default function AnalystReports({ tier }) {
  const [report, setReport] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let cancelled = false
    ;(async () => {
      try {
        const data = await apiJson('/api/alerts/report-stats')
        if (!cancelled) setReport(data)
      } catch (err) {
        if (!cancelled) setError(err.message)
      } finally {
        if (!cancelled) setLoading(false)
      }
    })()
    return () => {
      cancelled = true
    }
  }, [tier])

  const solveRate =
    report && report.total > 0 ? Math.round((report.solved / report.total) * 100) : 0

  return (
    <div className="gm-page">
      <PageHeader
        eyebrow="Situation summaries"
        title="Reports"
        subtitle={`${tier.toUpperCase()} solved vs open by severity`}
      />

      {error && <div className="error">{error}</div>}
      {loading && <p style={{ color: 'var(--muted)' }}>Loading report…</p>}

      {report && (
        <>
          <div className="queue-summary">
            <div className="queue-chip">
              <div className="label">Total alerts</div>
              <div className="value">{report.total}</div>
            </div>
            <div className="queue-chip">
              <div className="label">Solved</div>
              <div className="value" style={{ color: 'var(--ok)' }}>{report.solved}</div>
            </div>
            <div className="queue-chip">
              <div className="label">Still open</div>
              <div className="value" style={{ color: 'var(--accent-strong)' }}>{report.open}</div>
            </div>
            <div className="queue-chip">
              <div className="label">Solve rate</div>
              <div className="value" style={{ color: 'var(--monitor)' }}>{solveRate}%</div>
            </div>
          </div>

          <div className="panel" style={{ marginBottom: '0.85rem' }}>
            <div className="panel-header">By severity — total vs solved</div>
            <div className="panel-body" style={{ padding: 0 }}>
              <table>
                <thead>
                  <tr>
                    <th>Severity</th>
                    <th>Total</th>
                    <th>Solved</th>
                    <th>Open</th>
                    <th>Solve rate</th>
                  </tr>
                </thead>
                <tbody>
                  {(report.by_severity || []).map((row) => {
                    const rate =
                      row.total > 0 ? Math.round((row.solved / row.total) * 100) : 0
                    return (
                      <tr key={row.severity}>
                        <td>
                          <SeverityBadge value={row.severity} />
                        </td>
                        <td className="mono">{row.total}</td>
                        <td className="mono" style={{ color: 'var(--ok)' }}>
                          {row.solved}
                        </td>
                        <td className="mono" style={{ color: 'var(--accent-strong)' }}>
                          {row.open}
                        </td>
                        <td className="mono">{rate}%</td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>
          </div>

          <div className="gm-report-grid">
            {(report.by_severity || []).map((row) => (
              <div key={row.severity} className="panel gm-report-card">
                <div className="gm-report-card-head">
                  <div>
                    <div className="eyebrow" style={{ margin: 0 }}>Severity</div>
                    <strong style={{ textTransform: 'capitalize' }}>{row.severity}</strong>
                  </div>
                  <SeverityBadge value={row.severity} />
                </div>
                <div className="gm-report-metrics">
                  <div>
                    <div className="label">Total</div>
                    <div className="value">{row.total}</div>
                  </div>
                  <div>
                    <div className="label">Solved</div>
                    <div className="value" style={{ color: 'var(--ok)' }}>
                      {row.solved}
                    </div>
                  </div>
                </div>
                <div className="gm-report-meta">
                  <div>
                    <span>Still open</span>
                    <strong>{row.open}</strong>
                  </div>
                </div>
              </div>
            ))}
          </div>

          <div className="panel" style={{ marginTop: '0.85rem' }}>
            <div className="panel-header">Recently solved</div>
            <div className="panel-body" style={{ padding: 0 }}>
              <table>
                <thead>
                  <tr>
                    <th>Alert</th>
                    <th>Severity</th>
                    <th>Status</th>
                    <th>Classified</th>
                    <th></th>
                  </tr>
                </thead>
                <tbody>
                  {(report.recent_solved || []).length === 0 && (
                    <tr>
                      <td colSpan={5}>No solved alerts yet — classify/resolve items from Alerts.</td>
                    </tr>
                  )}
                  {(report.recent_solved || []).map((a) => (
                    <tr key={a.id}>
                      <td>
                        <span className="event-title">{a.event_type}</span>
                        <span className="event-sub">
                          #{a.id} · {a.hostname || a.source_ip || '—'}
                        </span>
                      </td>
                      <td>
                        <SeverityBadge value={a.severity} />
                      </td>
                      <td>
                        <StatusBadge value={a.status} />
                      </td>
                      <td className="mono">
                        {formatTime(a.classified_at || a.updated_at).slice(0, 16)}
                      </td>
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
        </>
      )}
    </div>
  )
}
