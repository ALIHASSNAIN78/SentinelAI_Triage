import { useState } from 'react'
import {
  ALERTS,
  MAP_BUBBLES,
  METRICS,
  RISK,
  TREND_7D,
} from './data'
import { DonutChart, PageHeader, SevBadge, TrendChart, WorldMap } from './components'

export default function Overview() {
  const [range, setRange] = useState('7d')
  const [region, setRegion] = useState('All Regions')

  const donutParts = [
    { key: 'high', label: 'High', value: METRICS.byRisk.high, color: RISK.high.color },
    { key: 'medium', label: 'Medium', value: METRICS.byRisk.medium, color: RISK.medium.color },
    { key: 'low', label: 'Low', value: METRICS.byRisk.low, color: RISK.low.color },
    { key: 'monitoring', label: 'Under monitoring', value: METRICS.byRisk.monitoring, color: RISK.monitoring.color },
  ]

  return (
    <div className="gm-page">
      <PageHeader
        title="Sentinel Overview"
        subtitle={null}
        live
      >
        <select className="gm-select" value={region} onChange={(e) => setRegion(e.target.value)}>
          <option>All Regions</option>
          <option>Africa</option>
          <option>Americas</option>
          <option>South-East Asia</option>
          <option>Western Pacific</option>
          <option>Europe</option>
          <option>Eastern Mediterranean</option>
        </select>
        <div className="pill-group">
          {['7d', '30d', '90d'].map((r) => (
            <button key={r} type="button" className={`pill ${range === r ? 'active' : ''}`} onClick={() => setRange(r)}>
              {r.toUpperCase()}
            </button>
          ))}
        </div>
        <button type="button" className="btn btn-sm">10 Dec – 16 Dec</button>
        <button type="button" className="btn btn-sm">Filters</button>
      </PageHeader>

      <div className="queue-summary">
        <div className="queue-chip">
          <div className="label">Active Events</div>
          <div className="value" style={{ color: 'var(--accent-strong)' }}>{METRICS.activeEvents}</div>
        </div>
        <div className="queue-chip">
          <div className="label">New Events (7D)</div>
          <div className="value" style={{ color: 'var(--medium)' }}>{METRICS.newEvents7d}</div>
        </div>
        <div className="queue-chip">
          <div className="label">Total Alerts</div>
          <div className="value" style={{ color: 'var(--accent-strong)' }}>{METRICS.totalAlerts}</div>
        </div>
        <div className="queue-chip">
          <div className="label">Affected Areas</div>
          <div className="value" style={{ color: 'var(--monitor)' }}>{METRICS.affectedAreas}</div>
        </div>
        <div className="queue-chip">
          <div className="label">Under Monitoring</div>
          <div className="value" style={{ color: 'var(--ok)' }}>{METRICS.underMonitoring}</div>
        </div>
      </div>

      <div className="gm-overview-grid">
        <div className="panel gm-map-panel">
          <WorldMap
            bubbles={MAP_BUBBLES}
            tooltip={{ lat: -4.32, lng: 15.31, text: 'Artificial Intelligence Triage' }}
          />
        </div>

        <div className="gm-overview-side">
          <div className="panel">
            <div className="panel-header">Events by risk level</div>
            <div className="panel-body">
              <DonutChart total={METRICS.totalEvents} parts={donutParts} />
            </div>
          </div>

          <div className="panel">
            <div className="panel-header">Trend of new events (7D)</div>
            <div className="panel-body">
              <TrendChart points={TREND_7D} />
            </div>
          </div>

          <div className="panel">
            <div className="panel-header">Top monitoring locations</div>
            <div className="panel-body">
              <p className="gm-empty">No location activity in this range.</p>
            </div>
          </div>
        </div>
      </div>

      <div className="gm-overview-bottom">
        <div className="panel">
          <div className="panel-header">New events by type (7D)</div>
          <div className="panel-body">
            <p className="gm-empty">No events in this range.</p>
          </div>
        </div>
        <div className="panel">
          <div className="panel-header">Recent alerts</div>
          <div className="panel-body" style={{ padding: 0 }}>
            <table>
              <thead>
                <tr>
                  <th>Severity</th>
                  <th>Region</th>
                  <th>Type</th>
                  <th>Detected</th>
                </tr>
              </thead>
              <tbody>
                {ALERTS.slice(0, 4).map((a) => (
                  <tr key={a.id}>
                    <td><SevBadge severity={a.severity} /></td>
                    <td>{a.region}</td>
                    <td>{a.type}</td>
                    <td className="mono">{a.when}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
        <div className="panel">
          <div className="panel-header">Events by detection source</div>
          <div className="panel-body">
            <p className="gm-empty">No signals in this range.</p>
          </div>
        </div>
      </div>
    </div>
  )
}
