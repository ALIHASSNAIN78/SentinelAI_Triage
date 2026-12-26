import { useCallback, useEffect, useState } from 'react'
import { apiJson } from '../api/client'
import { useAuth } from '../auth/AuthContext'
import { formatTime } from '../components/Badges'
import { PageHeader } from './components'

const ROLES = [
  { value: 'l1', label: 'L1 Analyst' },
  { value: 'l2', label: 'L2 Analyst' },
  { value: 'l3', label: 'L3 Manager' },
  { value: 'auditor', label: 'Auditor' },
  { value: 'admin', label: 'Admin' },
]

const emptyForm = {
  username: '',
  email: '',
  full_name: '',
  password: '',
  role: 'l1',
}

export default function Users() {
  const { user } = useAuth()
  const [users, setUsers] = useState([])
  const [error, setError] = useState('')
  const [msg, setMsg] = useState('')
  const [busy, setBusy] = useState(false)
  const [form, setForm] = useState(emptyForm)
  const [promoteId, setPromoteId] = useState(null)
  const [promoteRole, setPromoteRole] = useState('l2')

  const load = useCallback(async () => {
    try {
      const rows = await apiJson('/api/admin/users')
      setUsers(rows)
      setError('')
    } catch (err) {
      setError(err.message)
    }
  }, [])

  useEffect(() => {
    load()
  }, [load])

  async function createUser(e) {
    e.preventDefault()
    setMsg('')
    setBusy(true)
    try {
      await apiJson('/api/admin/users', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(form),
      })
      setMsg('User created.')
      setForm(emptyForm)
      await load()
    } catch (err) {
      setMsg(err.message)
    } finally {
      setBusy(false)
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

  async function promoteUser(e) {
    e.preventDefault()
    if (!promoteId) return
    setBusy(true)
    setMsg('')
    try {
      await apiJson(`/api/admin/users/${promoteId}/role`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ role: promoteRole }),
      })
      setMsg('Role updated.')
      setPromoteId(null)
      await load()
    } catch (err) {
      setMsg(err.message)
    } finally {
      setBusy(false)
    }
  }

  function startPromote(u) {
    setPromoteId(u.id)
    setPromoteRole(u.role === 'admin' ? 'l1' : u.role === 'l1' ? 'l2' : u.role)
    setMsg('')
  }

  return (
    <div className="gm-page">
      <PageHeader
        eyebrow="Access control"
        title="Users"
        subtitle="Create accounts and promote analysts across L1 → L2 → L3"
      />

      {error && <div className="error">{error}</div>}
      {msg && <p className="subtitle" style={{ color: 'var(--ok)', marginTop: 0 }}>{msg}</p>}

      <div className="detail-grid">
        <div className="panel">
          <div className="panel-header">Directory · {users.length} users</div>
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
                    <td style={{ whiteSpace: 'nowrap' }}>
                      {u.id !== user.id && (
                        <>
                          <button
                            className="btn btn-sm"
                            type="button"
                            onClick={() => startPromote(u)}
                            disabled={busy}
                          >
                            Promote
                          </button>{' '}
                          <button
                            className="btn btn-sm"
                            type="button"
                            onClick={() => toggleUser(u.id)}
                            disabled={busy}
                          >
                            {u.is_active ? 'Disable' : 'Enable'}
                          </button>
                        </>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="panel">
          <div className="panel-header">Add user</div>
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
                  {ROLES.map((r) => (
                    <option key={r.value} value={r.value}>
                      {r.label}
                    </option>
                  ))}
                </select>
              </div>
              <button className="btn btn-primary" type="submit" disabled={busy}>
                {busy ? 'Saving…' : 'Create user'}
              </button>
            </form>

            {promoteId && (
              <form onSubmit={promoteUser} style={{ marginTop: '1.25rem', paddingTop: '1rem', borderTop: '1px solid var(--border)' }}>
                <h4 style={{ margin: '0 0 0.75rem', fontSize: '0.95rem' }}>Promote / change role</h4>
                <p className="event-sub" style={{ marginTop: 0 }}>
                  User #{promoteId} · pick a new role then confirm
                </p>
                <div className="form-row">
                  <label>New role</label>
                  <select value={promoteRole} onChange={(e) => setPromoteRole(e.target.value)}>
                    {ROLES.map((r) => (
                      <option key={r.value} value={r.value}>
                        {r.label}
                      </option>
                    ))}
                  </select>
                </div>
                <div style={{ display: 'flex', gap: '0.5rem' }}>
                  <button className="btn btn-primary" type="submit" disabled={busy}>
                    Apply role
                  </button>
                  <button className="btn btn-sm" type="button" onClick={() => setPromoteId(null)} disabled={busy}>
                    Cancel
                  </button>
                </div>
              </form>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
