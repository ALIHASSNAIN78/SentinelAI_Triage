import { useState } from 'react'
import { HOTSPOTS, MAP_BUBBLES, METRICS } from './data'
import { PageHeader, RiskLabel, WorldMap } from './components'

export default function MapView() {
  const [region, setRegion] = useState('All Regions')

  const hotspots = HOTSPOTS.filter(
    (h) => region === 'All Regions' || h.region === region,
  )

  return (
    <div className="gm-page gm-map-page">
      <PageHeader
        eyebrow="Geospatial view"
        title="Event map"
        subtitle={`${METRICS.totalEvents} located events · bubble size reflects case volume`}
      />

      <div className="gm-map-layout">
        <div className="panel gm-map-panel">
          <WorldMap bubbles={MAP_BUBBLES} />
        </div>

        <aside className="panel gm-hotspots">
          <div className="gm-hotspots-head">
            <select className="gm-select" value={region} onChange={(e) => setRegion(e.target.value)}>
              <option>All Regions</option>
              <option>South-East Asia</option>
              <option>Western Pacific</option>
              <option>Americas</option>
              <option>Africa</option>
            </select>
            <button type="button" className="btn btn-sm">Filters</button>
          </div>
          <div className="gm-hotspots-label">Hotspots</div>
          <ul className="gm-hotspot-list">
            {hotspots.map((h) => (
              <li key={h.city}>
                <div>
                  <strong>{h.city}</strong>
                  <div className="gm-hotspot-meta">
                    <RiskLabel risk={h.risk} />
                    <span className="gm-muted"> · {h.region}</span>
                  </div>
                  <div className="gm-muted">{h.cases} reported cases</div>
                </div>
                <span className="gm-hotspot-count">{h.count}</span>
              </li>
            ))}
          </ul>
        </aside>
      </div>
    </div>
  )
}
