import { useState } from 'react'
import { Navigate, useNavigate } from 'react-router-dom'
import { homeForRole, useAuth } from '../auth/AuthContext'

export default function Login() {
  const { user, loading, login } = useAuth()
  const navigate = useNavigate()
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  if (!loading && user) {
    return <Navigate to={homeForRole(user.role)} replace />
  }

  async function onSubmit(e) {
    e.preventDefault()
    setError('')
    setBusy(true)
    try {
      const me = await login(username.trim(), password)
      navigate(homeForRole(me.role), { replace: true })
    } catch (err) {
      setError(err.message || 'Login failed')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="login-wrap">
      <form className="login-card" onSubmit={onSubmit} autoComplete="off">
        <div className="login-icon" aria-hidden="true">
          <svg viewBox="0 0 24 24">
            <path d="M12 3l7 3v5c0 5-3.5 8.5-7 10-3.5-1.5-7-5-7-10V6l7-3z" />
            <path d="M9 12l2 2 4-4" />
          </svg>
        </div>
        <h1>Welcome to SentinelAI_Triage</h1>
        <p className="subtitle">Sign in to continue</p>

        {error && <div className="error">{error}</div>}

        <div className="form-row">
          <label htmlFor="username">Username</label>
          <div className="input-wrap">
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <path d="M4 6h16v12H4z" />
              <path d="M4 7l8 6 8-6" />
            </svg>
            <input
              id="username"
              name="sentinel-username"
              autoComplete="off"
              autoCorrect="off"
              autoCapitalize="none"
              spellCheck={false}
              required
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              placeholder="you@example.com"
            />
          </div>
        </div>

        <div className="form-row">
          <label htmlFor="password">Password</label>
          <div className="input-wrap">
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <rect x="5" y="11" width="14" height="10" rx="2" />
              <path d="M8 11V8a4 4 0 0 1 8 0v3" />
            </svg>
            <input
              id="password"
              name="sentinel-password"
              type="password"
              autoComplete="new-password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
            />
          </div>
        </div>

        <button className="btn btn-primary" type="submit" style={{ width: '100%', padding: '0.75rem' }} disabled={busy}>
          {busy ? 'Signing in…' : 'Continue'}
        </button>

        <div className="demo-accounts">
          <strong>Demo accounts</strong> (temporary)
          <br />
          <code>admin</code> / admin
          <br />
          <code>l1</code> / l1
          <br />
          <code>l2</code> / l2
          <br />
          <code>l3</code> / l3
        </div>
      </form>
    </div>
  )
}
