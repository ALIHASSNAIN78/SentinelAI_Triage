const TOKEN_KEY = 'sentinel_access_token'

export function getAccessToken() {
  try {
    return localStorage.getItem(TOKEN_KEY) || ''
  } catch {
    return ''
  }
}

export function setAccessToken(token) {
  try {
    if (token) localStorage.setItem(TOKEN_KEY, token)
    else localStorage.removeItem(TOKEN_KEY)
  } catch {
    /* ignore quota / private mode */
  }
}

export function clearAccessToken() {
  setAccessToken('')
}

function readCookie(name) {
  const parts = (document.cookie || '').split(';')
  for (const part of parts) {
    const [k, ...rest] = part.trim().split('=')
    if (k === name) return decodeURIComponent(rest.join('=') || '')
  }
  return ''
}

export function getCsrfToken() {
  return readCookie('csrf_token')
}

/** Optional CSRF cookie bootstrap — not required for Bearer SPA auth. */
export async function ensureCsrf() {
  const existing = getCsrfToken()
  if (existing) return existing
  try {
    const res = await fetch('/api/auth/csrf', {
      method: 'GET',
      credentials: 'include',
      headers: { Accept: 'application/json' },
    })
    if (!res.ok) return null
    const data = await res.json().catch(() => ({}))
    return data.csrf_token || getCsrfToken() || null
  } catch {
    return null
  }
}

export async function apiFetch(url, options = {}) {
  const opts = { credentials: 'include', ...options }
  const method = (opts.method || 'GET').toUpperCase()
  const headers = new Headers(opts.headers || {})
  if (!headers.has('Accept')) headers.set('Accept', 'application/json')

  const bearer = getAccessToken()
  if (bearer && !headers.has('Authorization')) {
    headers.set('Authorization', `Bearer ${bearer}`)
  }

  // Only attach CSRF when we are not using Bearer (legacy cookie session)
  if (!bearer && method !== 'GET' && method !== 'HEAD') {
    const token = getCsrfToken() || (await ensureCsrf())
    if (token) headers.set('X-CSRF-Token', token)
  }

  opts.headers = headers

  let res
  try {
    res = await fetch(url, opts)
  } catch {
    const err = new Error(
      'Cannot reach backend API. Start it on :8080 (uvicorn / docker compose), then retry.',
    )
    err.status = 0
    throw err
  }

  if (res.status === 502 || res.status === 503 || res.status === 504) {
    const err = new Error(
      'Backend API is not running. Start Python on :8080 (uvicorn / docker compose).',
    )
    err.status = res.status
    throw err
  }
  return res
}

export async function apiJson(url, options = {}) {
  const res = await apiFetch(url, options)
  const data = await res.json().catch(() => ({}))
  if (!res.ok) {
    const detail =
      typeof data.detail === 'string'
        ? data.detail
        : data.detail?.message || data.message || 'Request failed'
    const err = new Error(detail)
    err.status = res.status
    err.data = data
    throw err
  }
  return data
}
