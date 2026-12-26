import { useMemo, useState } from 'react'
import { RISK, project } from './data'
import { bubbleStyle, landPathD } from './worldLand'

export function RiskDot({ risk }) {
  const c = RISK[risk]?.color || RISK.monitoring.color
  return <span className="gm-risk-dot" style={{ background: c }} />
}

export function RiskLabel({ risk }) {
  return (
    <span className="gm-risk-label">
      <RiskDot risk={risk} />
      {RISK[risk]?.label || risk}
    </span>
  )
}

export function StatusText({ status }) {
  const key = String(status || '').toLowerCase()
  const cls =
    key === 'active' || key === 'open'
      ? 'status-text-active'
      : key === 'monitoring' || key === 'acknowledged'
        ? 'status-text-monitoring'
        : key === 'resolved'
          ? 'status-text-resolved'
          : ''
  return <span className={cls}>{status}</span>
}

export function SevBadge({ severity }) {
  const s = String(severity || '').toUpperCase()
  const cls =
    s === 'CRITICAL' || s === 'HIGH'
      ? 'sev-high'
      : s === 'MEDIUM'
        ? 'sev-medium'
        : 'sev-low'
  return <span className={`badge ${cls}`}>{s}</span>
}

export function DonutChart({ total, parts }) {
  const sum = parts.reduce((a, p) => a + p.value, 0) || 1
  let acc = 0
  const stops = parts
    .map((p) => {
      const start = (acc / sum) * 100
      acc += p.value
      const end = (acc / sum) * 100
      return `${p.color} ${start}% ${end}%`
    })
    .join(', ')

  return (
    <div className="gm-donut-wrap">
      <div className="gm-donut" style={{ background: `conic-gradient(${stops})` }}>
        <div className="gm-donut-hole">
          <strong>{total}</strong>
          <span>EVENTS</span>
        </div>
      </div>
      <div className="gm-donut-legend">
        {parts.map((p) => (
          <div key={p.key} className="gm-donut-legend-row">
            <span>
              <RiskDot risk={p.key} />
              {p.label}
            </span>
            <strong>{p.value}</strong>
          </div>
        ))}
      </div>
    </div>
  )
}

export function TrendChart({ points }) {
  const w = 320
  const h = 120
  const pad = 16
  const max = Math.max(...points.map((p) => p.value), 1)
  const coords = points.map((p, i) => {
    const x = pad + (i / Math.max(points.length - 1, 1)) * (w - pad * 2)
    const y = h - pad - (p.value / max) * (h - pad * 2)
    return `${x},${y}`
  })
  const line = coords.join(' ')

  return (
    <svg className="gm-trend" viewBox={`0 0 ${w} ${h}`} role="img" aria-label="Trend chart">
      {[0.25, 0.5, 0.75].map((t) => (
        <line
          key={t}
          x1={pad}
          x2={w - pad}
          y1={pad + t * (h - pad * 2)}
          y2={pad + t * (h - pad * 2)}
          className="gm-trend-grid"
        />
      ))}
      <polyline points={line} className="gm-trend-line" />
      {points.map((p, i) => {
        const x = pad + (i / Math.max(points.length - 1, 1)) * (w - pad * 2)
        return (
          <text key={p.day} x={x} y={h - 2} className="gm-trend-label" textAnchor="middle">
            {p.day.replace(' Dec', '').trim()}
          </text>
        )
      })}
    </svg>
  )
}

export function WorldMap({ bubbles, tooltip }) {
  const [zoom, setZoom] = useState(1)
  const landD = useMemo(() => landPathD(1000, 480), [])
  const tipPos = useMemo(() => {
    if (!tooltip) return null
    if (tooltip.lat != null && tooltip.lng != null) return bubbleStyle(tooltip.lat, tooltip.lng)
    if (tooltip.left != null) return { left: tooltip.left, top: tooltip.top }
    return null
  }, [tooltip])

  return (
    <div className="gm-map">
      <div className="gm-map-live">
        <span className="pulse" /> LIVE
      </div>
      <div className="gm-map-zoom">
        <button type="button" aria-label="Zoom in" onClick={() => setZoom((z) => Math.min(2.4, z + 0.25))}>
          +
        </button>
        <button type="button" aria-label="Zoom out" onClick={() => setZoom((z) => Math.max(1, z - 0.25))}>
          −
        </button>
      </div>
      <div className="gm-map-stage" style={{ transform: `scale(${zoom})` }}>
        <svg viewBox="0 0 1000 480" className="gm-map-svg" preserveAspectRatio="xMidYMid meet">
          <defs>
            <radialGradient id="ocean" cx="50%" cy="40%" r="70%">
              <stop offset="0%" stopColor="#1a2330" />
              <stop offset="100%" stopColor="#0d1218" />
            </radialGradient>
            <filter id="landSoft">
              <feGaussianBlur stdDeviation="0.4" />
            </filter>
          </defs>
          <rect width="1000" height="480" fill="url(#ocean)" />
          {/* Grid for geographic reference */}
          <g stroke="#1e2a38" strokeWidth="0.6" opacity="0.55">
            {[-120, -60, 0, 60, 120].map((lng) => {
              const { x } = project(0, lng, 1000, 480)
              return <line key={`v${lng}`} x1={x} y1={0} x2={x} y2={480} />
            })}
            {[-60, -30, 0, 30, 60].map((lat) => {
              const { y } = project(lat, 0, 1000, 480)
              return <line key={`h${lat}`} x1={0} y1={y} x2={1000} y2={y} />
            })}
          </g>
          {/* Continents projected with the same lat/lng math as bubbles */}
          <path d={landD} fill="#2a3a4d" stroke="#3a4d63" strokeWidth="1.2" fillOpacity="0.95" />
          {bubbles.map((b) => {
            const { x, y } = project(b.lat, b.lng, 1000, 480)
            const r = Math.max(8, Math.min(28, Math.sqrt(b.cases || 50) * 0.9))
            const color = RISK[b.risk]?.color || RISK.monitoring.color
            return (
              <g key={`${b.city}-${b.lat}`} className="gm-bubble">
                <circle cx={x} cy={y} r={r} fill={color} fillOpacity="0.28" stroke={color} strokeWidth="1.5" />
                <circle cx={x} cy={y} r={4} fill={color} />
                <title>{`${b.city}${b.cases ? ` — ${b.cases} cases` : ''}`}</title>
              </g>
            )
          })}
        </svg>
      </div>
      {tooltip && tipPos && (
        <div className="gm-map-tooltip" style={tipPos}>
          {tooltip.text}
        </div>
      )}
      <div className="gm-map-legend">
        <div className="gm-map-legend-title">Risk level</div>
        {Object.entries(RISK).map(([k, v]) => (
          <div key={k} className="gm-map-legend-row">
            <span className="gm-risk-dot" style={{ background: v.color }} />
            {v.label}
          </div>
        ))}
      </div>
    </div>
  )
}

export function PageHeader({ eyebrow, title, subtitle, live, children }) {
  return (
    <div className="topbar">
      <div>
        {eyebrow && <p className="eyebrow">{eyebrow}</p>}
        <h2>
          {title}
          {live && (
            <span className="live-pill">
              <span className="pulse" />
              Live monitoring
            </span>
          )}
        </h2>
        {subtitle && <p>{subtitle}</p>}
      </div>
      {children && <div className="topbar-actions">{children}</div>}
    </div>
  )
}
