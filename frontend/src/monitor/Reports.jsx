import { RISK_MIX, WEEKLY_REPORTS } from './data'
import { PageHeader } from './components'

const MIX_COLORS = ['#ff4d4d', '#f0a83a', '#e8c84a', '#7dd3fc', '#4ea1ff']

export default function Reports() {
  return (
    <div className="gm-page">
      <PageHeader
        eyebrow="Situation summaries"
        title="Reports"
      >
        <button type="button" className="btn btn-sm">Print summary</button>
      </PageHeader>

      <div className="gm-report-grid">
        {WEEKLY_REPORTS.map((w) => (
          <div key={w.label} className="panel gm-report-card">
            <div className="gm-report-card-head">
              <div>
                <div className="eyebrow" style={{ margin: 0 }}>{w.label}</div>
                <strong>{w.range}</strong>
              </div>
              <span className="gm-report-events">{w.events} EVENTS</span>
            </div>
            <div className="gm-report-metrics">
              <div>
                <div className="label">High risk</div>
                <div className="value" style={{ color: w.highRisk ? 'var(--accent-strong)' : 'var(--text)' }}>
                  {w.highRisk}
                </div>
              </div>
              <div>
                <div className="label">Reported cases</div>
                <div className="value">{w.cases || '—'}</div>
              </div>
            </div>
            <div className="gm-report-meta">
              <div><span>Top region</span><strong>{w.topRegion}</strong></div>
              <div><span>Dominant type</span><strong>{w.dominant}</strong></div>
              <div><span>Sources</span><strong>{w.sources}</strong></div>
            </div>
          </div>
        ))}
      </div>

      <div className="panel" style={{ marginTop: '1rem' }}>
        <div className="panel-header">Risk mix by week</div>
        <div className="panel-body" style={{ padding: 0 }}>
          <table>
            <thead>
              <tr>
                <th>Period</th>
                <th>Distribution</th>
              </tr>
            </thead>
            <tbody>
              {RISK_MIX.map((row) => {
                const total = row.segments.reduce((a, b) => a + b, 0) || 1
                return (
                  <tr key={row.period}>
                    <td className="mono">{row.period}</td>
                    <td>
                      <div className="gm-stack-bar">
                        {row.segments.length === 0 ? (
                          <div className="gm-stack-empty" />
                        ) : (
                          row.segments.map((seg, i) => (
                            <div
                              key={i}
                              style={{
                                width: `${(seg / total) * 100}%`,
                                background: MIX_COLORS[i % MIX_COLORS.length],
                              }}
                            />
                          ))
                        )}
                      </div>
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
