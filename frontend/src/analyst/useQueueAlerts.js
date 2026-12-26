import { useCallback, useEffect, useMemo, useState } from 'react'
import { apiJson } from '../api/client'

export function useQueueAlerts() {
  const [alerts, setAlerts] = useState([])
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)

  const reload = useCallback(async () => {
    try {
      const data = await apiJson('/api/alerts?limit=500')
      setAlerts(Array.isArray(data) ? data : [])
      setError('')
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    let cancelled = false
    ;(async () => {
      try {
        const data = await apiJson('/api/alerts?limit=500')
        if (!cancelled) setAlerts(Array.isArray(data) ? data : [])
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

  const summary = useMemo(() => {
    const bySev = { critical: 0, high: 0, medium: 0, low: 0 }
    let open = 0
    let inReview = 0
    for (const a of alerts) {
      if (bySev[a.severity] != null) bySev[a.severity] += 1
      if (!['classified', 'closed'].includes(a.status)) open += 1
      if (a.status === 'in_review') inReview += 1
    }
    return { total: alerts.length, open, inReview, ...bySev }
  }, [alerts])

  return { alerts, error, loading, summary, reload }
}
