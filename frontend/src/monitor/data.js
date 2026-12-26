/** Demo dataset shaped like SENTINEL GLOBAL MONITOR screenshots */

export const RISK = {
  high: { label: 'High', color: '#ff4d4d' },
  medium: { label: 'Medium', color: '#f0a83a' },
  low: { label: 'Low', color: '#e8c84a' },
  monitoring: { label: 'Under monitoring', color: '#4ea1ff' },
}

export const METRICS = {
  activeEvents: 54,
  newEvents7d: 0,
  totalAlerts: 12,
  affectedAreas: 0,
  underMonitoring: 27,
  totalEvents: 96,
  byRisk: { high: 28, medium: 40, low: 19, monitoring: 9 },
  reportedCases: 0,
}

export const TREND_7D = [
  { day: '10 Dec', value: 0 },
  { day: '11 Dec', value: 0 },
  { day: '12 Dec', value: 0 },
  { day: '13 Dec', value: 0 },
  { day: '14 Dec', value: 0 },
  { day: '15 Dec', value: 0 },
  { day: '16 Dec', value: 0 },
]

export const HOTSPOTS = [
  { city: 'Dhaka', region: 'South-East Asia', risk: 'high', cases: 607, count: 3, lat: 23.81, lng: 90.41 },
  { city: 'Manila', region: 'Western Pacific', risk: 'high', cases: 482, count: 3, lat: 14.6, lng: 120.98 },
  { city: 'Lima', region: 'Americas', risk: 'high', cases: 418, count: 3, lat: -12.05, lng: -77.04 },
  { city: 'São Paulo', region: 'Americas', risk: 'medium', cases: 356, count: 3, lat: -23.55, lng: -46.63 },
  { city: 'Sydney', region: 'Western Pacific', risk: 'medium', cases: 290, count: 3, lat: -33.87, lng: 151.21 },
  { city: 'Delhi', region: 'South-East Asia', risk: 'high', cases: 252, count: 3, lat: 28.61, lng: 77.21 },
  { city: 'Bangkok', region: 'South-East Asia', risk: 'medium', cases: 210, count: 3, lat: 13.76, lng: 100.5 },
  { city: 'Hanoi', region: 'Western Pacific', risk: 'medium', cases: 188, count: 3, lat: 21.03, lng: 105.85 },
  { city: 'Kinshasa', region: 'Africa', risk: 'high', cases: 218, count: 2, lat: -4.32, lng: 15.31 },
]

export const MAP_BUBBLES = [
  ...HOTSPOTS,
  { city: 'Lagos', risk: 'medium', cases: 140, lat: 6.52, lng: 3.38 },
  { city: 'Cairo', risk: 'low', cases: 90, lat: 30.04, lng: 31.24 },
  { city: 'London', risk: 'monitoring', cases: 45, lat: 51.5, lng: -0.12 },
  { city: 'New York', risk: 'medium', cases: 160, lat: 40.71, lng: -74.0 },
  { city: 'Tokyo', risk: 'low', cases: 70, lat: 35.68, lng: 139.69 },
  { city: 'Jakarta', risk: 'high', cases: 320, lat: -6.2, lng: 106.85 },
  { city: 'Nairobi', risk: 'medium', cases: 110, lat: -1.29, lng: 36.82 },
  { city: 'Mexico City', risk: 'low', cases: 95, lat: 19.43, lng: -99.13 },
]

export const EVENTS = [
  { id: 1, title: 'Influenza-like illness rise — Lima', place: 'Lima, Peru', source: 'Community reports', region: 'Americas', type: 'Respiratory', risk: 'high', status: 'Active', cases: 253, detected: '17 Nov' },
  { id: 2, title: 'Undifferentiated fever cluster — Manila', place: 'Manila, Philippines', source: 'Clinic network', region: 'Western Pacific', type: 'Other', risk: 'medium', status: 'Monitoring', cases: 180, detected: '16 Nov' },
  { id: 3, title: 'Foodborne illness spike — Bangkok', place: 'Bangkok, Thailand', source: 'Verified media', region: 'South-East Asia', type: 'Foodborne', risk: 'high', status: 'Active', cases: 305, detected: '16 Nov' },
  { id: 4, title: 'Water quality anomaly — Lagos', place: 'Lagos, Nigeria', source: 'Sensor network', region: 'Africa', type: 'Waterborne', risk: 'low', status: 'Monitoring', cases: 86, detected: '16 Nov' },
  { id: 5, title: 'Vector-borne rise — São Paulo', place: 'São Paulo, Brazil', source: 'Hospital feeds', region: 'Americas', type: 'Vector-borne', risk: 'medium', status: 'Active', cases: 142, detected: '15 Nov' },
  { id: 6, title: 'Respiratory cluster — Hanoi', place: 'Hanoi, Vietnam', source: 'Community reports', region: 'Western Pacific', type: 'Respiratory', risk: 'high', status: 'Active', cases: 210, detected: '15 Nov' },
  { id: 7, title: 'Signal anomaly — Cairo', place: 'Cairo, Egypt', source: 'Syndromic sensors', region: 'Eastern Mediterranean', type: 'Other', risk: 'monitoring', status: 'Monitoring', cases: 34, detected: '14 Nov' },
  { id: 8, title: 'Gastrointestinal outbreak — Jakarta', place: 'Jakarta, Indonesia', source: 'Verified media', region: 'South-East Asia', type: 'Foodborne', risk: 'high', status: 'Active', cases: 276, detected: '14 Nov' },
  { id: 9, title: 'Waterborne outbreak — Delhi', place: 'Delhi, India', source: 'Verified media', region: 'South-East Asia', type: 'Waterborne', risk: 'high', status: 'Active', cases: 252, detected: '13 Nov' },
  { id: 10, title: 'Vector-borne rise — Nairobi', place: 'Nairobi, Kenya', source: 'Clinic network', region: 'Africa', type: 'Vector-borne', risk: 'medium', status: 'Monitoring', cases: 120, detected: '12 Nov' },
  { id: 11, title: 'Respiratory rise — Sydney', place: 'Sydney, Australia', source: 'Hospital feeds', region: 'Western Pacific', type: 'Respiratory', risk: 'low', status: 'Resolved', cases: 64, detected: '12 Nov' },
  { id: 12, title: 'Foodborne cluster — Mexico City', place: 'Mexico City, Mexico', source: 'Community reports', region: 'Americas', type: 'Foodborne', risk: 'medium', status: 'Active', cases: 98, detected: '11 Nov' },
]

export const ALERTS = [
  { id: 1, severity: 'HIGH', title: 'Respiratory cluster crosses alert threshold', detail: 'Respiratory cluster flagged for South-East Asia after consecutive clinic spikes.', status: 'OPEN', when: '16 Nov, 07:37', region: 'South-East Asia', type: 'Respiratory cluster' },
  { id: 2, severity: 'MEDIUM', title: 'Vector-borne rise exceeds weekly baseline', detail: 'Western Pacific vector-borne indicators above 7-day moving average.', status: 'ACKNOWLEDGED', when: '15 Nov, 15:02', region: 'Western Pacific', type: 'Vector-borne rise' },
  { id: 3, severity: 'HIGH', title: 'Waterborne outbreak signal confirmed', detail: 'Africa waterborne outbreak confirmed across multiple sensor feeds.', status: 'OPEN', when: '15 Nov, 11:45', region: 'Africa', type: 'Waterborne outbreak' },
  { id: 4, severity: 'LOW', title: 'Signal anomaly in Eastern Mediterranean', detail: 'Low-confidence anomaly detected; monitoring for corroboration.', status: 'ACKNOWLEDGED', when: '14 Nov, 18:23', region: 'Eastern Mediterranean', type: 'Signal anomaly' },
  { id: 5, severity: 'HIGH', title: 'Foodborne cluster crosses alert threshold', detail: 'South-East Asia foodborne cluster volume exceeds alert rule.', status: 'OPEN', when: '14 Nov, 09:12', region: 'South-East Asia', type: 'Foodborne cluster' },
  { id: 6, severity: 'MEDIUM', title: 'Community reports surge — Americas', detail: 'Americas community channel volume elevated for respiratory signals.', status: 'OPEN', when: '13 Nov, 21:04', region: 'Americas', type: 'Community surge' },
  { id: 7, severity: 'LOW', title: 'Delayed feed sync — border screening', detail: 'Border health screening feed delayed beyond SLA window.', status: 'ACKNOWLEDGED', when: '13 Nov, 08:40', region: 'Europe', type: 'Feed delay' },
  { id: 8, severity: 'MEDIUM', title: 'Clinic network backlog warning', detail: 'Clinic network backlog may under-report new events for 24h.', status: 'OPEN', when: '12 Nov, 16:18', region: 'Africa', type: 'Data quality' },
  { id: 9, severity: 'HIGH', title: 'Multi-city respiratory correlation', detail: 'Correlated respiratory signals across Manila, Hanoi, and Bangkok.', status: 'OPEN', when: '12 Nov, 05:55', region: 'Western Pacific', type: 'Respiratory cluster' },
  { id: 10, severity: 'LOW', title: 'Historical archive ingest pause', detail: 'Historical outbreak archive paused; no live impact.', status: 'ACKNOWLEDGED', when: '11 Nov, 12:01', region: 'Global', type: 'Ingest pause' },
  { id: 11, severity: 'MEDIUM', title: 'Environmental probe spike', detail: 'Air & water quality probes reported correlated anomaly cluster.', status: 'OPEN', when: '10 Nov, 19:33', region: 'Americas', type: 'Environmental' },
  { id: 12, severity: 'HIGH', title: 'Undifferentiated fever — Dhaka threshold', detail: 'Dhaka fever cluster crossed high-severity case volume threshold.', status: 'OPEN', when: '10 Nov, 06:20', region: 'South-East Asia', type: 'Fever cluster' },
]

export const WEEKLY_REPORTS = [
  { label: 'CURRENT WEEK', range: '10 Dec – 16 Dec', events: 0, highRisk: 0, cases: 0, topRegion: '—', dominant: '—', sources: '—' },
  { label: 'WEEK 2', range: '3 Dec – 9 Dec', events: 0, highRisk: 0, cases: 0, topRegion: '—', dominant: '—', sources: '—' },
  { label: 'WEEK 3', range: '26 Nov – 2 Dec', events: 0, highRisk: 0, cases: 0, topRegion: '—', dominant: '—', sources: '—' },
  { label: 'WEEK 4', range: '19 Nov – 25 Nov', events: 12, highRisk: 4, cases: 890, topRegion: 'South-East Asia', dominant: 'Respiratory', sources: 'Clinic · Media' },
  { label: 'WEEK 5', range: '12 Nov – 18 Nov', events: 28, highRisk: 11, cases: 2140, topRegion: 'Western Pacific', dominant: 'Vector-borne', sources: 'Sensors · Hospital' },
  { label: 'WEEK 6', range: '5 Nov – 11 Nov', events: 22, highRisk: 8, cases: 1680, topRegion: 'Americas', dominant: 'Foodborne', sources: 'Community · Media' },
]

export const RISK_MIX = [
  { period: '10 Dec – 16 Dec', segments: [] },
  { period: '3 Dec – 9 Dec', segments: [] },
  { period: '26 Nov – 2 Dec', segments: [] },
  { period: '19 Nov – 25 Nov', segments: [28, 32, 18, 14, 8] },
  { period: '12 Nov – 18 Nov', segments: [35, 25, 15, 15, 10] },
  { period: '5 Nov – 11 Nov', segments: [30, 28, 20, 12, 10] },
]

export const FEEDS = [
  { name: 'Air & water quality probes', sub: 'Environmental network · Sensors', status: 'CONNECTED', records: 15230, coverage: 'Global coastal', lastSync: '16 Dec 17:20' },
  { name: 'Border health screening', sub: 'Ports & airports · Official', status: 'DELAYED', records: 1420, coverage: '6 hubs', lastSync: '16 Dec 14:02' },
  { name: 'Community reporting channel', sub: 'Crowdsourced · Mobile', status: 'CONNECTED', records: 2760, coverage: 'Urban clusters', lastSync: '16 Dec 17:28' },
  { name: 'Historical outbreak archive', sub: 'Research corpus · Batch', status: 'PAUSED', records: 4820, coverage: '2005–2024', lastSync: '12 Dec 09:11' },
  { name: 'Syndromic sensors network', sub: 'Clinic devices · Streaming', status: 'DELAYED', records: 48210, coverage: '42 countries', lastSync: '16 Dec 15:44' },
  { name: 'Verified media monitors', sub: 'News NLP · Near-real-time', status: 'CONNECTED', records: 9310, coverage: 'Global languages', lastSync: '16 Dec 17:29' },
  { name: 'Hospital admissions feed', sub: 'EHR adapters · Daily', status: 'CONNECTED', records: 12140, coverage: 'Regional partners', lastSync: '16 Dec 16:05' },
  { name: 'Lab confirmation pipeline', sub: 'Reference labs · Secure', status: 'CONNECTED', records: 9140, coverage: 'Priority pathogens', lastSync: '16 Dec 17:10' },
]

export function project(lat, lng, w = 100, h = 100) {
  const x = ((lng + 180) / 360) * w
  const y = ((90 - lat) / 180) * h
  return { x, y }
}
