import { useCallback, useEffect, useState } from 'react'
import { apiJson } from '../api/client'
import { formatTime } from '../components/Badges'
import { PageHeader } from './components'

function OsBadge({ osType }) {
  if (osType === 'windows_server') return <span className="badge sev-high">Windows Server</span>
  if (osType === 'windows_11') return <span className="badge sev-medium">Windows 11</span>
  if (osType === 'linux') return <span className="badge sev-low">Linux</span>
  return <span className="badge sev-low">{osType}</span>
}

function MachineStatus({ status }) {
  if (status === 'online') return <span className="badge status-classified">online</span>
  if (status === 'degraded') return <span className="badge status-in_review">degraded</span>
  return <span className="badge status-escalated">{status || 'offline'}</span>
}

function FeedStatus({ status }) {
  const label = (status || 'offline').toUpperCase()
  const cls =
    label === 'ONLINE'
      ? 'gm-feed-ok'
      : label === 'DEGRADED'
        ? 'gm-feed-warn'
        : 'gm-feed-paused'
  return <span className={`gm-feed-status ${cls}`}>{label}</span>
}

export default function DataFeeds() {
  const [machines, setMachines] = useState([])
  const [error, setError] = useState('')

  const online = machines.filter((m) => m.status === 'online').length
  const degraded = machines.filter((m) => m.status === 'degraded').length
  const offline = machines.filter((m) => m.status === 'offline' || !m.status).length

  const load = useCallback(async () => {
    try {
      const rows = await apiJson('/api/admin/machines')
      setMachines(rows)
      setError('')
    } catch (err) {
      setError(err.message)
    }
  }, [])

  useEffect(() => {
    load()
    const timer = setInterval(load, 1500)
    return () => clearInterval(timer)
  }, [load])

  return (
    <div className="gm-page">
      <PageHeader
        eyebrow="Ingestion"
        title="Data Feeds"
        subtitle={`${machines.length} machines connected`}
      />

      {error && <div className="error">{error}</div>}

      <div className="metrics">
        <div className="metric-card">
          <div className="label">Machines</div>
          <div className="value">{machines.length}</div>
        </div>
        <div className="metric-card">
          <div className="label">Online</div>
          <div className="value" style={{ color: 'var(--ok)' }}>{online}</div>
        </div>
        <div className="metric-card">
          <div className="label">Degraded</div>
          <div className="value" style={{ color: 'var(--warn)' }}>{degraded}</div>
        </div>
        <div className="metric-card">
          <div className="label">Offline</div>
          <div className="value" style={{ color: 'var(--danger)' }}>{offline}</div>
        </div>
      </div>

      <div className="panel" style={{ marginBottom: '1rem' }}>
        <div className="panel-header">Machine inventory</div>
        <div className="panel-body" style={{ padding: 0 }}>
          <table>
            <thead>
              <tr>
                <th>Hostname</th>
                <th>Display Name</th>
                <th>OS</th>
                <th>Version</th>
                <th>IP</th>
                <th>Agent</th>
                <th>Dept</th>
                <th>Status</th>
                <th>Last Seen</th>
              </tr>
            </thead>
            <tbody>
              {machines.length === 0 && (
                <tr>
                  <td colSpan={9}>No live machines connected yet. Run scripts/windows11_agent.ps1 on your Windows 11 host to connect.</td>
                </tr>
              )}
              {machines.map((m) => (
                <tr key={m.id}>
                  <td className="mono">{m.hostname}</td>
                  <td>{m.display_name}</td>
                  <td>
                    <OsBadge osType={m.os_type} />
                  </td>
                  <td>{m.os_version || '—'}</td>
                  <td className="mono">{m.ip_address}</td>
                  <td className="mono">{m.agent_id || '—'}</td>
                  <td>{m.department || '—'}</td>
                  <td>
                    <MachineStatus status={m.status} />
                  </td>
                  <td className="mono">{formatTime(m.last_seen).slice(0, 16)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {machines.length > 0 && (
        <div className="gm-feed-grid">
          {machines.map((m) => (
            <a
              key={m.id}
              className="panel gm-feed-card"
              href={`/gm/ssh/${encodeURIComponent(m.hostname)}?ip=${encodeURIComponent(m.ip_address || '')}`}
              target="_blank"
              rel="noopener noreferrer"
              style={{ textDecoration: 'none', color: 'inherit', cursor: 'pointer' }}
            >
              <div className="gm-feed-card-head">
                <div>
                  <strong>{m.display_name}</strong>
                  <div className="event-sub">
                    {m.hostname} · {m.os_type} · {m.department || '—'}
                  </div>
                </div>
                <FeedStatus status={m.status} />
              </div>
              <div className="gm-feed-records">
                <div className="label">IP / Agent</div>
                <div className="value mono" style={{ fontSize: '1.15rem' }}>{m.ip_address}</div>
                <div className="event-sub mono" style={{ marginTop: '0.2rem' }}>{m.agent_id || '—'}</div>
              </div>
              <div className="gm-feed-foot">
                <span>Version: {m.os_version || '—'}</span>
                <span>Click to open SSH →</span>
              </div>
            </a>
          ))}
        </div>
      )}
    </div>
  )
}
