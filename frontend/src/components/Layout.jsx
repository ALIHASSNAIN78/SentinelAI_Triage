import { NavLink, Outlet, Navigate } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'
import UserMenu from './UserMenu'

function navClass({ isActive }) {
  return isActive ? 'active' : undefined
}

function IconOverview() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <rect x="3" y="3" width="7" height="7" rx="1.5" />
      <rect x="14" y="3" width="7" height="7" rx="1.5" />
      <rect x="3" y="14" width="7" height="7" rx="1.5" />
      <rect x="14" y="14" width="7" height="7" rx="1.5" />
    </svg>
  )
}
function IconEvents() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="M8 6h13M8 12h13M8 18h13" />
      <path d="M3 6h.01M3 12h.01M3 18h.01" />
    </svg>
  )
}
function IconMap() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="M3 6l6-2 6 2 6-2v14l-6 2-6-2-6 2V6z" />
      <path d="M9 4v14M15 6v14" />
    </svg>
  )
}
function IconAlerts() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="M12 3l8 4v5c0 5-3.5 8.5-8 10-4.5-1.5-8-5-8-10V7l8-4z" />
    </svg>
  )
}
function IconAnalytics() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="M4 19V5M4 19h16" />
      <path d="M8 16v-5M12 16V8M16 16v-8" />
    </svg>
  )
}
function IconReports() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="M8 4h8a2 2 0 0 1 2 2v14l-6-3-6 3V6a2 2 0 0 1 2-2z" />
    </svg>
  )
}
function IconFeeds() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="M5 19a2 2 0 1 0 0.01 0" />
      <path d="M5 13a6 6 0 0 1 6 6" />
      <path d="M5 7a12 12 0 0 1 12 12" />
    </svg>
  )
}
function IconUsers() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <circle cx="9" cy="8" r="3.5" />
      <path d="M3 19c0-3 2.5-5 6-5s6 2 6 5" />
      <circle cx="17" cy="9" r="2.5" />
      <path d="M15.5 19c.4-1.8 1.8-3 3.5-3 1.2 0 2.2.5 2.8 1.2" />
    </svg>
  )
}
function IconSettings() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <circle cx="12" cy="12" r="3" />
      <path d="M12 2v3M12 19v3M4.9 4.9l2.1 2.1M17 17l2.1 2.1M2 12h3M19 12h3M4.9 19.1L7 17M17 7l2.1-2.1" />
    </svg>
  )
}
function IconMetrics() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="M4 19V5M4 19h16" />
      <path d="M8 16v-5M12 16V8M16 16v-8" />
    </svg>
  )
}
function IconAudit() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="M9 5H7a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V7a2 2 0 0 0-2-2h-2" />
      <rect x="9" y="3" width="6" height="4" rx="1" />
      <path d="M9 12h6M9 16h4" />
    </svg>
  )
}

function BrandMark() {
  return (
    <div className="brand-mark" aria-hidden="true">
      <svg viewBox="0 0 24 24" className="brand-crown">
        <path d="M4 16l2.5-7 3.5 4L12 5l2 8 3.5-4L20 16H4z" fill="#fff" stroke="none" />
        <path d="M5 18h14" stroke="#fff" strokeWidth="1.8" />
      </svg>
    </div>
  )
}

const ADMIN_NAV = [
  { to: '/gm', end: true, label: 'Overview', Icon: IconOverview },
  { to: '/gm/map', label: 'Map', Icon: IconMap },
  { to: '/gm/alerts', label: 'Alerts', Icon: IconAlerts },
  { to: '/gm/analytics', label: 'Analytics', Icon: IconAnalytics },
  { to: '/gm/reports', label: 'Reports', Icon: IconReports },
  { to: '/gm/feeds', label: 'Data Feeds', Icon: IconFeeds },
  { to: '/gm/users', label: 'Users', Icon: IconUsers },
  { to: '/gm/settings', label: 'Settings', Icon: IconSettings },
]

function analystNav(tier) {
  return [
    { to: `/${tier}`, end: true, label: 'Overview', Icon: IconOverview },
    { to: `/${tier}/alerts`, label: 'Alerts', Icon: IconAlerts },
    { to: `/${tier}/reports`, label: 'Reports', Icon: IconReports },
  ]
}

export default function Layout() {
  const { user, loading, role } = useAuth()
  const isAdmin = role === 'admin'
  const isAnalyst = role === 'l1' || role === 'l2'

  if (loading) {
    return (
      <div className="login-wrap">
        <p style={{ color: 'var(--muted)' }}>Loading session…</p>
      </div>
    )
  }

  if (!user) return <Navigate to="/login" replace />

  const brandSub = isAdmin
    ? 'Artificial Intelligence Triage'
    : role === 'l1'
      ? 'L1 Triage'
      : role === 'l2'
        ? 'L2 Investigation'
        : 'AI Triage'

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <BrandMark />
          <div>
            <h1>SENTINEL</h1>
            <span>{brandSub}</span>
          </div>
        </div>

        <div style={{ flex: 1, minHeight: 0, display: 'flex', flexDirection: 'column' }}>
          <div className="nav-section-label">Workspace</div>
          <nav className="nav">
            {isAdmin &&
              ADMIN_NAV.map(({ to, end, label, Icon }) => (
                <NavLink key={to} to={to} end={end} className={navClass}>
                  <Icon />
                  {label}
                </NavLink>
              ))}

            {isAnalyst &&
              analystNav(role).map(({ to, end, label, Icon }) => (
                <NavLink key={to} to={to} end={end} className={navClass}>
                  <Icon />
                  {label}
                </NavLink>
              ))}

            {role === 'l3' && (
              <NavLink to="/l3" className={navClass}>
                <IconMetrics />
                L3 Command Metrics
              </NavLink>
            )}
            {role === 'auditor' && (
              <NavLink to="/auditor" className={navClass}>
                <IconAudit />
                Audit Trail
              </NavLink>
            )}
          </nav>
        </div>

        <div className="sidebar-footer">
          <UserMenu />
        </div>
      </aside>
      <main className="main">
        <Outlet />
      </main>
    </div>
  )
}
