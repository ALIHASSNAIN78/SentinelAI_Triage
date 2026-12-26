import { useCallback, useEffect, useState } from 'react'
import { apiJson } from '../api/client'
import { useAuth } from '../auth/AuthContext'
import { formatTime } from '../components/Badges'

function OsBadge({ osType }) {
  if (osType === 'windows_server') return <span className="badge sev-high">Windows Server</span>
  if (osType === 'windows_11') return <span className="badge sev-medium">Windows 11</span>
  return <span className="badge sev-low">{osType}</span>
}

function MachineStatus({ status }) {
  if (status === 'online') return <span className="badge status-classified">online</span>
  if (status === 'degraded') return <span className="badge status-in_review">degraded</span>
  return <span className="badge status-escalated">{status || 'offline'}</span>
}

export default function Admin() {
  const { user } = useAuth()
  const [users, setUsers] = useState([])
  const [machines, setMachines] = useState([])
  const [auditLogs, setAuditLogs] = useState([])
  const [error, setError] = useState('')
  const [msg, setMsg] = useState('')
  const [form, setForm] = useState({
    username: '',
    email: '',
    full_name: '',
    password: '',
    role: 'l1',
  })

  const load = useCallback(async () => {
    try {
      const [u, m, a] = await Promise.all([
        apiJson('/api/admin/users'),
        apiJson('/api/admin/machines'),
        apiJson('/api/audit?limit=50'),
      ])
      setUsers(u)
      setMachines(m)
      setAuditLogs(a)
      setError('')
    } catch (err) {
      setError(err.message)
    }
  }, [])

  useEffect(() => {
    load()
  }, [load])

  const online = machines.filter((m) => m.status === 'online').length

  async function createUser(e) {
    e.preventDefault()
    setMsg('')
    try {
      await apiJson('/api/admin/users', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(form),
      })
      setMsg('User created.')
      setForm({ username: '', email: '', full_name: '', password: '', role: 'l1' })
      await load()
    } catch (err) {
      setMsg(err.message)
    }
  }

  async function toggleUser(id) {
    try {
      await apiJson(`/api/admin/users/${id}/toggle`, { method: 'POST' })
      await load()
    } catch (err) {
      alert(err.message)
    }
  }

  return (
    <>
      <div className="topbar">
        <div>
          <p className="eyebrow">Ingestion</p>
          <h2>Data Feeds</h2>
          <p>
            {machines.length} connected sources · manage users, machines, and auth activity
          </p>
        </div>
      </div>

      {error && <div className="error">{error}</div>}

      <div className="metrics">
        <div className="metric-card">
          <div className="label">Feeds</div>
          <div className="value">{machines.length}</div>
        </div>
        <div className="metric-card">
          <div className="label">Connected</div>
          <div className="value" style={{ color: 'var(--ok)' }}>
            {online}
          </div>
        </div>
        <div className="metric-card">
          <div className="label">Needs attention</div>
          <div className="value" style={{ color: 'var(--warn)' }}>
            {machines.length - online}
          </div>
        </div>
        <div className="metric-card">
          <div className="label">Users</div>
          <div className="value" style={{ color: 'var(--monitor)' }}>
            {users.length}
          </div>
        </div>
      </div>

      <div className="panel" style={{ marginBottom: '1rem' }}>
        <div className="panel-header">Machine Connections — Windows Server, Windows 11 & endpoints</div>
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
                  <td colSpan={9}>No machines registered.</td>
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

      <div className="detail-grid">
        <div className="panel">
          <div className="panel-header">Users & Roles</div>
          <div className="panel-body" style={{ padding: 0 }}>
            <table>
              <thead>
                <tr>
                  <th>Username</th>
                  <th>Name</th>
                  <th>Role</th>
                  <th>Active</th>
                  <th>Last Login</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {users.map((u) => (
                  <tr key={u.id}>
                    <td className="mono">{u.username}</td>
                    <td>{u.full_name}</td>
                    <td>
                      <span className="role-pill">{u.role}</span>
                    </td>
                    <td>{u.is_active ? 'Yes' : 'No'}</td>
                    <td className="mono">{formatTime(u.last_login).slice(0, 16)}</td>
                    <td>
                      {u.id !== user.id && (
                        <button className="btn btn-sm" type="button" onClick={() => toggleUser(u.id)}>
                          Toggle
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="panel">
          <div className="panel-header">Create User</div>
          <div className="panel-body">
            <form onSubmit={createUser}>
              <div className="form-row">
                <label>Username</label>
                <input
                  required
                  minLength={3}
                  value={form.username}
                  onChange={(e) => setForm({ ...form, username: e.target.value })}
                />
              </div>
              <div className="form-row">
                <label>Email</label>
                <input
                  type="email"
                  required
                  value={form.email}
                  onChange={(e) => setForm({ ...form, email: e.target.value })}
                />
              </div>
              <div className="form-row">
                <label>Full name</label>
                <input
                  required
                  value={form.full_name}
                  onChange={(e) => setForm({ ...form, full_name: e.target.value })}
                />
              </div>
              <div className="form-row">
                <label>Password</label>
                <input
                  type="password"
                  required
                  minLength={8}
                  value={form.password}
                  onChange={(e) => setForm({ ...form, password: e.target.value })}
                />
              </div>
              <div className="form-row">
                <label>Role</label>
                <select value={form.role} onChange={(e) => setForm({ ...form, role: e.target.value })}>
                  <option value="l1">L1 Analyst</option>
                  <option value="l2">L2 Analyst</option>
                  <option value="l3">L3 Manager</option>
                  <option value="auditor">Auditor</option>
                  <option value="admin">Admin</option>
                </select>
              </div>
              <button className="btn btn-primary" type="submit">
                Create user
              </button>
              {msg && <p className="subtitle" style={{ marginTop: '0.75rem' }}>{msg}</p>}
            </form>
          </div>
        </div>
      </div>

      <div className="panel" style={{ marginTop: '1rem' }}>
        <div className="panel-header">Recent Auth / Admin Audit</div>
        <div className="panel-body" style={{ padding: 0 }}>
          <table>
            <thead>
              <tr>
                <th>Time</th>
                <th>Actor</th>
                <th>Action</th>
                <th>Resource</th>
                <th>IP</th>
              </tr>
            </thead>
            <tbody>
              {auditLogs.length === 0 && (
                <tr>
                  <td colSpan={5}>No audit entries yet.</td>
                </tr>
              )}
              {auditLogs.map((log) => (
                <tr key={log.id}>
                  <td className="mono">{formatTime(log.timestamp)}</td>
                  <td>
                    {log.actor_username || 'system'}{' '}
                    <span style={{ color: 'var(--muted)' }}>({log.actor_role || '—'})</span>
                  </td>
                  <td className="mono">{log.action}</td>
                  <td className="mono">
                    {log.resource_type}
                    {log.resource_id ? `:${log.resource_id}` : ''}
                  </td>
                  <td className="mono">{log.ip_address || '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </>
  )
}
