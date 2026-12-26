import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import {
  apiFetch,
  apiJson,
  clearAccessToken,
  getAccessToken,
  setAccessToken,
} from '../api/client'

const AuthContext = createContext(null)

const ROLE_HOME = {
  l1: '/l1',
  l2: '/l2',
  l3: '/l3',
  admin: '/gm',
  auditor: '/auditor',
}

export function homeForRole(role) {
  return ROLE_HOME[role] || '/login'
}

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)

  const refresh = useCallback(async () => {
    try {
      if (!getAccessToken()) {
        setUser(null)
        return null
      }
      const me = await apiJson('/api/me')
      setUser(me)
      return me
    } catch {
      clearAccessToken()
      setUser(null)
      return null
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    refresh()
  }, [refresh])

  const login = useCallback(
    async (username, password) => {
      const body = new URLSearchParams()
      body.set('username', username)
      body.set('password', password)

      const res = await apiFetch('/api/auth/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
        body,
      })
      const data = await res.json().catch(() => ({}))
      if (!res.ok) {
        throw new Error(typeof data.detail === 'string' ? data.detail : 'Invalid credentials')
      }
      if (!data.access_token) {
        throw new Error('Login succeeded but no access token was returned')
      }
      setAccessToken(data.access_token)
      const me = await refresh()
      return (
        me || {
          username: data.username,
          full_name: data.full_name,
          role: data.role,
        }
      )
    },
    [refresh],
  )

  const logout = useCallback(async () => {
    try {
      await apiFetch('/api/auth/logout', { method: 'POST' })
    } catch {
      /* ignore network errors on logout */
    } finally {
      clearAccessToken()
      setUser(null)
    }
  }, [])

  const value = useMemo(
    () => ({ user, loading, login, logout, refresh, role: user?.role }),
    [user, loading, login, logout, refresh],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used within AuthProvider')
  return ctx
}
