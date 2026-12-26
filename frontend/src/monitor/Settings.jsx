import { useState } from 'react'
import { PageHeader } from './components'

export default function Settings() {
  const [region, setRegion] = useState('All Regions')
  const [range, setRange] = useState('7d')
  const [autoRefresh, setAutoRefresh] = useState(true)
  const [compact, setCompact] = useState(false)
  const [saved, setSaved] = useState('')

  function save() {
    setSaved('Preferences saved for this device.')
    setTimeout(() => setSaved(''), 2500)
  }

  return (
    <div className="gm-page">
      <PageHeader
        title="Settings"
        subtitle="Defaults applied when you open the dashboard on this device."
      />

      <div className="gm-settings-grid">
        <div className="panel">
          <div className="panel-header">Dashboard defaults</div>
          <div className="panel-body">
            <div className="form-row">
              <label>Default region</label>
              <select value={region} onChange={(e) => setRegion(e.target.value)}>
                <option>All Regions</option>
                <option>Africa</option>
                <option>Americas</option>
                <option>South-East Asia</option>
                <option>Western Pacific</option>
                <option>Europe</option>
              </select>
            </div>

            <div className="form-row">
              <label>Default time range</label>
              <div className="pill-group" style={{ width: 'fit-content' }}>
                {['7d', '30d', '90d'].map((r) => (
                  <button key={r} type="button" className={`pill ${range === r ? 'active' : ''}`} onClick={() => setRange(r)}>
                    {r.toUpperCase()}
                  </button>
                ))}
              </div>
            </div>

            <div className="gm-toggle-row">
              <div>
                <strong>Auto refresh</strong>
                <p>Reload overview data every minute while the tab is open.</p>
              </div>
              <button
                type="button"
                className={`gm-toggle ${autoRefresh ? 'on' : ''}`}
                onClick={() => setAutoRefresh((v) => !v)}
                aria-pressed={autoRefresh}
              >
                <span />
              </button>
            </div>

            <div className="gm-toggle-row">
              <div>
                <strong>Compact density</strong>
                <p>Tighter spacing for data-dense screens.</p>
              </div>
              <button
                type="button"
                className={`gm-toggle ${compact ? 'on' : ''}`}
                onClick={() => setCompact((v) => !v)}
                aria-pressed={compact}
              >
                <span />
              </button>
            </div>

            <div className="actions">
              <button type="button" className="btn btn-primary" onClick={save}>
                Save preferences
              </button>
              <button type="button" className="btn">
                Open dashboard with these defaults
              </button>
            </div>
            {saved && <p style={{ color: 'var(--ok)', marginTop: '0.75rem' }}>{saved}</p>}
          </div>
        </div>

        <div className="panel">
          <div className="panel-header">Workspace</div>
          <div className="panel-body">
            <dl className="kv">
              <dt>Workspace</dt>
              <dd>Sentinel Artificial Intelligence Triage</dd>
              <dt>Regions tracked</dt>
              <dd>6</dd>
              <dt>Data refresh</dt>
              <dd>Streaming feeds, 60s rollups</dd>
              <dt>Access</dt>
              <dd>Public read · admin edits</dd>
            </dl>
          </div>
        </div>
      </div>
    </div>
  )
}
