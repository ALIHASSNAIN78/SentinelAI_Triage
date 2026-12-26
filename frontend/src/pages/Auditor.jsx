import { useEffect, useState } from 'react'
import { apiJson } from '../api/client'
import { formatTime } from '../components/Badges'

export default function Auditor() {
  const [logs, setLogs] = useState([])
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let cancelled = false
    ;(async () => {
      try {
        const data = await apiJson('/api/audit?limit=300')
        if (!cancelled) setLogs(data)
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

  return (
    <>
      <div className="topbar">
        <div>
          <p className="eyebrow">Situation summaries</p>
          <h2>Reports</h2>
          <p>Read-only WORM history of alert state changes and user actions.</p>
        </div>
      </div>

      {error && <div className="error">{error}</div>}

      <div className="panel">
        <table>
          <thead>
            <tr>
              <th>Timestamp (UTC)</th>
              <th>Actor</th>
              <th>Role</th>
              <th>Action</th>
              <th>Resource</th>
              <th>Details</th>
              <th>IP</th>
            </tr>
          </thead>
          <tbody>
            {loading && (
              <tr>
                <td colSpan={7}>Loading…</td>
              </tr>
            )}
            {!loading && logs.length === 0 && (
              <tr>
                <td colSpan={7}>No audit records.</td>
              </tr>
            )}
            {logs.map((log) => (
              <tr key={log.id}>
                <td className="mono">{formatTime(log.timestamp)}</td>
                <td>{log.actor_username || 'system'}</td>
                <td>{log.actor_role || '—'}</td>
                <td className="mono">{log.action}</td>
                <td className="mono">
                  {log.resource_type}
                  {log.resource_id ? ` #${log.resource_id}` : ''}
                </td>
                <td
                  className="mono"
                  style={{ maxWidth: 280, overflow: 'hidden', textOverflow: 'ellipsis' }}
                >
                  {typeof log.details === 'string' ? log.details : JSON.stringify(log.details)}
                </td>
                <td className="mono">{log.ip_address || '—'}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  )
}
