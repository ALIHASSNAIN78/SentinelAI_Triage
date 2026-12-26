export function SeverityBadge({ value }) {
  if (!value) return '—'
  return <span className={`badge sev-${value}`}>{value}</span>
}

export function StatusBadge({ value }) {
  if (!value) return '—'
  return <span className={`badge status-${value}`}>{value}</span>
}

export function scoreClass(score) {
  if (score == null) return 'low'
  if (score >= 70) return 'high'
  if (score >= 40) return 'mid'
  return 'low'
}

export function formatTime(iso) {
  if (!iso) return '—'
  try {
    return new Date(iso).toISOString().replace('T', ' ').slice(0, 19)
  } catch {
    return iso
  }
}

export function formatClock(iso) {
  if (!iso) return '—'
  try {
    return new Date(iso).toISOString().slice(11, 19)
  } catch {
    return iso
  }
}
