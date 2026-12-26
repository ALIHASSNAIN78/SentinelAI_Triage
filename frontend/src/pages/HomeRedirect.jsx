import { Navigate } from 'react-router-dom'
import { homeForRole, useAuth } from '../auth/AuthContext'

export default function HomeRedirect() {
  const { user, loading } = useAuth()
  if (loading) {
    return (
      <div className="login-wrap">
        <p style={{ color: 'var(--muted)' }}>Loading…</p>
      </div>
    )
  }
  if (!user) return <Navigate to="/login" replace />
  return <Navigate to={homeForRole(user.role)} replace />
}
