import { useEffect, useRef, useState } from 'react'
import { Link, useParams, useSearchParams } from 'react-router-dom'
import { FitAddon } from '@xterm/addon-fit'
import { Terminal } from '@xterm/xterm'
import '@xterm/xterm/css/xterm.css'
import { apiJson, getAccessToken } from '../api/client'
import { formatTime } from '../components/Badges'
import { PageHeader } from './components'

export default function SshConsole() {
  const { hostname } = useParams()
  const [searchParams] = useSearchParams()
  const [machine, setMachine] = useState(null)
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [port, setPort] = useState('22')
  const [status, setStatus] = useState('disconnected') // disconnected | connecting | connected
  const [error, setError] = useState('')

  const termContainerRef = useRef(null)
  const termRef = useRef(null)
  const fitRef = useRef(null)
  const wsRef = useRef(null)

  const ip = machine?.ip_address || searchParams.get('ip') || ''

  useEffect(() => {
    let cancelled = false
    apiJson('/api/admin/machines')
      .then((rows) => {
        if (cancelled) return
        const found = rows.find((m) => m.hostname === hostname)
        if (found) setMachine(found)
        else setError(`Machine "${hostname}" not found in inventory.`)
      })
      .catch((err) => {
        if (!cancelled) setError(err.message)
      })
    return () => {
      cancelled = true
    }
  }, [hostname])

  // Initialize xterm.js terminal once
  useEffect(() => {
    const term = new Terminal({
      cursorBlink: true,
      fontFamily: '"JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, monospace',
      fontSize: 13,
      theme: {
        background: '#0b0e14',
        foreground: '#e5e7eb',
        cursor: '#ef4444',
        selectionBackground: 'rgba(239, 68, 68, 0.35)',
      },
    })
    const fitAddon = new FitAddon()
    term.loadAddon(fitAddon)
    if (termContainerRef.current) {
      term.open(termContainerRef.current)
      fitAddon.fit()
    }
    term.writeln('\x1b[90mSentinelAI In-Browser OpenSSH Console\x1b[0m')
    term.writeln('\x1b[90mEnter your Windows username & password above and click Connect.\x1b[0m\r\n')

    term.onData((data) => {
      if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
        wsRef.current.send(data)
      }
    })

    termRef.current = term
    fitRef.current = fitAddon

    const onResize = () => {
      fitAddon.fit()
      if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
        wsRef.current.send(JSON.stringify({ type: 'resize', cols: term.cols, rows: term.rows }))
      }
    }
    window.addEventListener('resize', onResize)

    return () => {
      window.removeEventListener('resize', onResize)
      if (wsRef.current) {
        wsRef.current.close()
        wsRef.current = null
      }
      term.dispose()
    }
  }, [])

  function disconnect() {
    if (wsRef.current) {
      wsRef.current.close()
      wsRef.current = null
    }
    setStatus('disconnected')
  }

  function connect(e) {
    e.preventDefault()
    setError('')
    if (!machine?.id) {
      setError('Machine is still loading or not found.')
      return
    }
    if (!username.trim() || !password) {
      setError('Windows SSH username and password are required.')
      return
    }

    disconnect()
    const term = termRef.current
    const fit = fitRef.current
    if (fit) fit.fit()
    if (term) {
      term.clear()
      term.writeln(`\x1b[36mOpening WebSocket to ${machine.hostname} (${machine.ip_address})...\x1b[0m`)
    }

    const proto = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
    const token = encodeURIComponent(getAccessToken())
    const wsUrl = `${proto}//${window.location.host}/api/admin/ssh/${machine.id}?token=${token}`

    setStatus('connecting')
    const ws = new WebSocket(wsUrl)
    wsRef.current = ws

    ws.onopen = () => {
      ws.send(
        JSON.stringify({
          username: username.trim(),
          password,
          port: Number(port) || 22,
          cols: term?.cols || 120,
          rows: term?.rows || 32,
        }),
      )
      setStatus('connected')
      setPassword('') // Clear password from React state after sending
      if (term) term.focus()
    }

    ws.onmessage = (event) => {
      if (term) term.write(event.data)
    }

    ws.onerror = () => {
      setError('WebSocket connection failed. Ensure backend container is rebuilt with paramiko.')
      setStatus('disconnected')
    }

    ws.onclose = () => {
      if (term) term.writeln('\r\n\x1b[90m[Session closed]\x1b[0m')
      setStatus('disconnected')
      wsRef.current = null
    }
  }

  return (
    <div className="gm-page">
      <PageHeader
        eyebrow="In-Browser OpenSSH Console"
        title={machine?.display_name || hostname}
        subtitle={`${hostname} · ${ip || 'unknown IP'}`}
      >
        <Link className="btn" to="/gm/feeds">Back to Data Feeds</Link>
      </PageHeader>

      {error && <div className="error">{error}</div>}

      <div className="panel" style={{ marginBottom: '0.85rem' }}>
        <div className="panel-body" style={{ padding: '0.85rem 1rem' }}>
          <form
            onSubmit={connect}
            style={{ display: 'flex', gap: '0.75rem', alignItems: 'end', flexWrap: 'wrap' }}
          >
            <div className="form-row" style={{ marginBottom: 0, flex: '1 1 180px' }}>
              <label htmlFor="ssh-user">Windows Username</label>
              <input
                id="ssh-user"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                placeholder="e.g. alihussnain"
                disabled={status !== 'disconnected'}
                required
              />
            </div>
            <div className="form-row" style={{ marginBottom: 0, flex: '1 1 180px' }}>
              <label htmlFor="ssh-pass">Password</label>
              <input
                id="ssh-pass"
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Windows login password"
                disabled={status !== 'disconnected'}
                required
              />
            </div>
            <div className="form-row" style={{ marginBottom: 0, width: '90px' }}>
              <label htmlFor="ssh-port">Port</label>
              <input
                id="ssh-port"
                value={port}
                onChange={(e) => setPort(e.target.value.replace(/[^\d]/g, ''))}
                disabled={status !== 'disconnected'}
              />
            </div>
            {status === 'disconnected' ? (
              <button type="submit" className="btn btn-primary" style={{ height: '38px' }}>
                Connect SSH
              </button>
            ) : (
              <button type="button" className="btn" onClick={disconnect} style={{ height: '38px' }}>
                Disconnect
              </button>
            )}
            <span
              className={`badge ${status === 'connected' ? 'status-classified' : status === 'connecting' ? 'status-in_review' : 'status-escalated'}`}
              style={{ marginBottom: '0.55rem' }}
            >
              {status}
            </span>
          </form>
        </div>
      </div>

      <div className="panel">
        <div className="panel-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <span>Live Terminal — {ip || hostname}:{port || '22'}</span>
          <span className="mono" style={{ fontSize: '0.78rem', color: 'var(--muted)' }}>
            {machine?.last_seen ? `Last seen ${formatTime(machine.last_seen).slice(0, 16)}` : ''}
          </span>
        </div>
        <div
          ref={termContainerRef}
          style={{
            height: '62vh',
            minHeight: '380px',
            background: '#0b0e14',
            padding: '0.5rem',
          }}
        />
      </div>
    </div>
  )
}
