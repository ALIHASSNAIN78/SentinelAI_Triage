import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { apiJson } from '../api/client'
import { useAuth } from '../auth/AuthContext'
import { SeverityBadge, StatusBadge, formatTime, scoreClass } from '../components/Badges'

export default function AlertDetail() {
  const { alertId } = useParams()
  const { role } = useAuth()
  const navigate = useNavigate()
  const [alert, setAlert] = useState(null)
  const [notes, setNotes] = useState([])
  const [error, setError] = useState('')
  const [msg, setMsg] = useState('')
  const [classification, setClassification] = useState('TP')
  const [classifyNote, setClassifyNote] = useState('')
  const [escalateNote, setEscalateNote] = useState('')

  async function load() {
    try {
      const [a, n] = await Promise.all([
        apiJson(`/api/alerts/${alertId}`),
        apiJson(`/api/alerts/${alertId}/notes`),
      ])
      setAlert(a)
      setNotes(n)
      setError('')
    } catch (err) {
      setError(err.message)
    }
  }

  useEffect(() => {
    load()
  }, [alertId])

  const canAct =
    ['l1', 'l2', 'admin'].includes(role) &&
    alert &&
    !['classified', 'closed'].includes(alert.status)

  const backTo =
    role === 'l2' ? '/l2/alerts' : role === 'l3' ? '/l3' : role === 'l1' ? '/l1/alerts' : '/'

  const escalateTarget =
    role === 'l2' || alert?.queue === 'l2' ? 'L3' : 'L2'

  async function claim() {
    setMsg('')
    try {
      await apiJson(`/api/alerts/${alertId}/claim`, { method: 'POST' })
      await load()
      setMsg('Alert claimed.')
    } catch (err) {
      setMsg(err.message)
    }
  }

  async function classify(e) {
    e.preventDefault()
    setMsg('')
    try {
      await apiJson(`/api/alerts/${alertId}/classify`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ classification, note: classifyNote }),
      })
      setMsg('Resolved / classified.')
      await load()
    } catch (err) {
      setMsg(err.message)
    }
  }

  async function escalate(e) {
    e.preventDefault()
    setMsg('')
    try {
      await apiJson(`/api/alerts/${alertId}/escalate`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ note: escalateNote }),
      })
      setMsg(`Escalated to ${escalateTarget}.`)
      const home = role === 'l2' ? '/l2/alerts' : '/l1/alerts'
      setTimeout(() => navigate(home), 600)
    } catch (err) {
      setMsg(err.message)
    }
  }

  if (error && !alert) {
    return (
      <>
        <div className="topbar">
          <h2>Alert</h2>
        </div>
        <div className="error">{error}</div>
        <Link className="btn" to="/">
          ← Back
        </Link>
      </>
    )
  }

  if (!alert) {
    return <p style={{ color: 'var(--muted)' }}>Loading alert…</p>
  }

  const showEscalateL1 = ['l1', 'admin'].includes(role) && alert.queue === 'l1'
  const showEscalateL2 = ['l2', 'admin'].includes(role) && alert.queue === 'l2'

  return (
    <>
      <div className="topbar">
        <div>
          <p className="eyebrow">Alert detail</p>
          <h2>Alert #{alert.id}</h2>
          <p>
            {alert.event_type} · {alert.source_engine} · queue {String(alert.queue).toUpperCase()}
          </p>
        </div>
        <div className="topbar-actions">
          <Link className="btn" to={backTo}>
            ← Back to queue
          </Link>
        </div>
      </div>

      <div className="detail-grid">
        <div className="panel">
          <div className="panel-header">Investigation</div>
          <div className="panel-body">
            <dl className="kv">
              <dt>Status</dt>
              <dd>
                <StatusBadge value={alert.status} />
              </dd>
              <dt>Severity</dt>
              <dd>
                <SeverityBadge value={alert.severity} />
              </dd>
              <dt>Source IP</dt>
              <dd className="mono">{alert.source_ip || '—'}</dd>
              <dt>Dest IP</dt>
              <dd className="mono">{alert.dest_ip || '—'}</dd>
              <dt>Hostname</dt>
              <dd className="mono">{alert.hostname || '—'}</dd>
              <dt>External ID</dt>
              <dd className="mono">{alert.external_id || '—'}</dd>
              <dt>Created</dt>
              <dd className="mono">{formatTime(alert.created_at)} UTC</dd>
              <dt>Classification</dt>
              <dd className="mono">{alert.classification || '—'}</dd>
            </dl>

            <h3 style={{ margin: '1.25rem 0 0.5rem', fontSize: '0.95rem' }}>AI Triage Worker</h3>
            <dl className="kv">
              <dt>Confidence</dt>
              <dd className={`score ${scoreClass(alert.ai_score)}`}>
                {(alert.ai_score ?? 0).toFixed(1)}%
              </dd>
              <dt>Recommendation</dt>
              <dd className="mono">{alert.ai_recommendation || '—'}</dd>
              <dt>Reasoning</dt>
              <dd>{alert.ai_reasoning || 'Pending worker analysis'}</dd>
            </dl>

            <h3 style={{ margin: '1.25rem 0 0.5rem', fontSize: '0.95rem' }}>Raw JSON Payload</h3>
            <pre className="payload mono">{JSON.stringify(alert.raw_payload || {}, null, 2)}</pre>

            {canAct && (
              <>
                <div className="actions">
                  <button className="btn" type="button" onClick={claim}>
                    Claim
                  </button>
                </div>

                <h3 style={{ margin: '1.5rem 0 0.5rem', fontSize: '0.95rem' }}>
                  Resolve / classify (note required)
                </h3>
                <form onSubmit={classify}>
                  <div className="form-row">
                    <label>Classification</label>
                    <select
                      value={classification}
                      onChange={(e) => setClassification(e.target.value)}
                      required
                    >
                      <option value="TP">True Positive (TP)</option>
                      <option value="FP">False Positive (FP)</option>
                      <option value="TN">True Negative (TN)</option>
                      <option value="FN">False Negative (FN)</option>
                    </select>
                  </div>
                  <div className="form-row">
                    <label>Justification note (min 10 chars)</label>
                    <textarea
                      rows={3}
                      required
                      minLength={10}
                      value={classifyNote}
                      onChange={(e) => setClassifyNote(e.target.value)}
                      placeholder="Document why this classification was chosen…"
                    />
                  </div>
                  <button className="btn btn-primary" type="submit">
                    Save & resolve
                  </button>
                </form>

                {showEscalateL1 && (
                  <>
                    <h3 style={{ margin: '1.5rem 0 0.5rem', fontSize: '0.95rem' }}>
                      Send to L2
                    </h3>
                    <form onSubmit={escalate}>
                      <div className="form-row">
                        <label>Escalation note</label>
                        <textarea
                          rows={2}
                          required
                          minLength={10}
                          value={escalateNote}
                          onChange={(e) => setEscalateNote(e.target.value)}
                          placeholder="Why does this need L2 investigation?"
                        />
                      </div>
                      <button className="btn btn-warn" type="submit">
                        Escalate to L2
                      </button>
                    </form>
                  </>
                )}

                {showEscalateL2 && (
                  <>
                    <h3 style={{ margin: '1.5rem 0 0.5rem', fontSize: '0.95rem' }}>
                      Send to L3
                    </h3>
                    <form onSubmit={escalate}>
                      <div className="form-row">
                        <label>Escalation note</label>
                        <textarea
                          rows={2}
                          required
                          minLength={10}
                          value={escalateNote}
                          onChange={(e) => setEscalateNote(e.target.value)}
                          placeholder="Why does this need L3 command attention?"
                        />
                      </div>
                      <button className="btn btn-warn" type="submit">
                        Escalate to L3
                      </button>
                    </form>
                  </>
                )}
                {msg && <p style={{ marginTop: '0.75rem', color: 'var(--muted)' }}>{msg}</p>}
              </>
            )}

            {role === 'auditor' && (
              <p style={{ color: 'var(--muted)', marginTop: '1rem' }}>
                Read-only auditor view — classifications cannot be modified.
              </p>
            )}
            {role === 'l3' && (
              <p style={{ color: 'var(--muted)', marginTop: '1rem' }}>
                L3 command view — cases escalated from L2 appear here for oversight.
              </p>
            )}
          </div>
        </div>

        <div className="panel">
          <div className="panel-header">Analyst Notes</div>
          <div className="panel-body">
            <ul className="note-list">
              {notes.length === 0 && <li style={{ color: 'var(--muted)' }}>No notes yet.</li>}
              {notes.map((n) => (
                <li key={n.id}>
                  <div className="meta">
                    {n.author_name || 'Unknown'} · {formatTime(n.created_at).slice(0, 16)} UTC
                  </div>
                  <div>{n.body}</div>
                </li>
              ))}
            </ul>
          </div>
        </div>
      </div>
    </>
  )
}
