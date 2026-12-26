import { useState } from 'react'
import { METRICS, RISK, TREND_7D } from './data'
import { DonutChart, PageHeader, TrendChart } from './components'

export default function Analytics() {
  const [range, setRange] = useState('7d')

  const donutParts = [
    { key: 'high', label: 'High', value: METRICS.byRisk.high, color: RISK.high.color },
    { key: 'medium', label: 'Medium', value: METRICS.byRisk.medium, color: RISK.medium.color },
    { key: 'low', label: 'Low', value: METRICS.byRisk.low, color: RISK.low.color },
    { key: 'monitoring', label: 'Under monitoring', value: METRICS.byRisk.monitoring, color: RISK.monitoring.color },
  ]

  return (
    <div className="gm-page">
      <PageHeader
        eyebrow="Signal analysis"
        title="Analytics"
        subtitle="10 Dec – 16 Dec"
      >
        <div className="pill-group">
          {['7d', '30d', '90d'].map((r) => (
            <button key={r} type="button" className={`pill ${range === r ? 'active' : ''}`} onClick={() => setRange(r)}>
              {r.toUpperCase()}
            </button>
          ))}
        </div>
      </PageHeader>

      <div className="metrics">
        <div className="metric-card">
          <div className="label">New Events (7D)</div>
          <div className="value">{METRICS.newEvents7d}</div>
          <div className="sub">0/day average</div>
        </div>
        <div className="metric-card">
          <div className="label">Active Events</div>
          <div className="value">{METRICS.activeEvents}</div>
          <div className="sub">{METRICS.underMonitoring} under monitoring</div>
        </div>
        <div className="metric-card">
          <div className="label">Affected Areas</div>
          <div className="value">{METRICS.affectedAreas}</div>
          <div className="sub">Distinct locations</div>
        </div>
        <div className="metric-card">
          <div className="label">Reported Cases</div>
          <div className="value">{METRICS.reportedCases}</div>
          <div className="sub">In selected period</div>
        </div>
      </div>

      <div className="gm-analytics-mid">
        <div className="panel">
          <div className="panel-header">Daily new events (7d)</div>
          <div className="panel-body">
            <TrendChart points={TREND_7D} />
          </div>
        </div>
        <div className="panel">
          <div className="panel-header">Events by risk level</div>
          <div className="panel-body">
            <DonutChart total={METRICS.totalEvents} parts={donutParts} />
          </div>
        </div>
      </div>

      <div className="gm-analytics-bottom">
        <div className="panel">
          <div className="panel-header">Events by Region</div>
          <div className="panel-body"><p className="gm-empty">—</p></div>
        </div>
        <div className="panel">
          <div className="panel-header">Events by Type</div>
          <div className="panel-body"><p className="gm-empty">0 NEW</p></div>
        </div>
        <div className="panel">
          <div className="panel-header">Detection Source</div>
          <div className="panel-body"><p className="gm-empty">0 SIGNALS</p></div>
        </div>
      </div>

      <div className="panel" style={{ marginTop: '0.85rem' }}>
        <div className="panel-header">Top Monitoring Locations</div>
        <div className="panel-body">
          <p className="gm-empty">No location activity in this range.</p>
        </div>
      </div>
    </div>
  )
}
