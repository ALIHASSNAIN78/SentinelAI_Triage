import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { AuthProvider, useAuth } from './auth/AuthContext'
import Layout from './components/Layout'
import AlertDetail from './pages/AlertDetail'
import Auditor from './pages/Auditor'
import HomeRedirect from './pages/HomeRedirect'
import L3Metrics from './pages/L3Metrics'
import Login from './pages/Login'
import Overview from './monitor/Overview'
import MapView from './monitor/MapView'
import Alerts from './monitor/Alerts'
import Analytics from './monitor/Analytics'
import Reports from './monitor/Reports'
import DataFeeds from './monitor/DataFeeds'
import Users from './monitor/Users'
import Settings from './monitor/Settings'
import SshConsole from './monitor/SshConsole'
import AnalystOverview from './analyst/Overview'
import AnalystAlerts from './analyst/Alerts'
import AnalystReports from './analyst/Reports'

function RoleRoute({ allow, children }) {
  const { user, loading, role } = useAuth()
  if (loading) return null
  if (!user) return <Navigate to="/login" replace />
  if (!allow.includes(role)) {
    return <Navigate to="/" replace />
  }
  return children
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route element={<Layout />}>
            <Route path="/" element={<HomeRedirect />} />

            {/* Admin — full Global Monitor */}
            <Route path="/gm" element={<RoleRoute allow={['admin']}><Overview /></RoleRoute>} />
            <Route path="/gm/events" element={<Navigate to="/gm/alerts" replace />} />
            <Route path="/gm/map" element={<RoleRoute allow={['admin']}><MapView /></RoleRoute>} />
            <Route path="/gm/alerts" element={<RoleRoute allow={['admin']}><Alerts /></RoleRoute>} />
            <Route path="/gm/analytics" element={<RoleRoute allow={['admin']}><Analytics /></RoleRoute>} />
            <Route path="/gm/reports" element={<RoleRoute allow={['admin']}><Reports /></RoleRoute>} />
            <Route path="/gm/feeds" element={<RoleRoute allow={['admin']}><DataFeeds /></RoleRoute>} />
            <Route path="/gm/ssh/:hostname" element={<RoleRoute allow={['admin']}><SshConsole /></RoleRoute>} />
            <Route path="/gm/users" element={<RoleRoute allow={['admin']}><Users /></RoleRoute>} />
            <Route path="/gm/settings" element={<RoleRoute allow={['admin']}><Settings /></RoleRoute>} />

            {/* L1 — Overview, Alerts, Reports */}
            <Route path="/l1" element={<RoleRoute allow={['l1']}><AnalystOverview tier="l1" /></RoleRoute>} />
            <Route path="/l1/alerts" element={<RoleRoute allow={['l1']}><AnalystAlerts tier="l1" /></RoleRoute>} />
            <Route path="/l1/events" element={<Navigate to="/l1/alerts" replace />} />
            <Route path="/l1/reports" element={<RoleRoute allow={['l1']}><AnalystReports tier="l1" /></RoleRoute>} />

            {/* L2 — Overview, Alerts, Reports */}
            <Route path="/l2" element={<RoleRoute allow={['l2']}><AnalystOverview tier="l2" /></RoleRoute>} />
            <Route path="/l2/alerts" element={<RoleRoute allow={['l2']}><AnalystAlerts tier="l2" /></RoleRoute>} />
            <Route path="/l2/events" element={<Navigate to="/l2/alerts" replace />} />
            <Route path="/l2/reports" element={<RoleRoute allow={['l2']}><AnalystReports tier="l2" /></RoleRoute>} />

            <Route path="/l3" element={<RoleRoute allow={['l3']}><L3Metrics /></RoleRoute>} />
            <Route path="/auditor" element={<RoleRoute allow={['auditor']}><Auditor /></RoleRoute>} />
            <Route
              path="/alerts/:alertId"
              element={
                <RoleRoute allow={['admin', 'l1', 'l2', 'l3', 'auditor']}>
                  <AlertDetail />
                </RoleRoute>
              }
            />
          </Route>
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  )
}
