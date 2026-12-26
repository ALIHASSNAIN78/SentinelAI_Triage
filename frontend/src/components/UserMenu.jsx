import { useEffect, useRef, useState } from 'react'
import { createPortal } from 'react-dom'
import { useNavigate } from 'react-router-dom'
import { apiFetch, apiJson } from '../api/client'
import { useAuth } from '../auth/AuthContext'

function initials(name) {
  const parts = String(name || '?').trim().split(/\s+/).slice(0, 2)
  return parts.map((p) => p[0]?.toUpperCase() || '').join('') || '?'
}

export default function UserMenu() {
  const { user, logout, refresh } = useAuth()
  const navigate = useNavigate()
  const [open, setOpen] = useState(false)
  const [mode, setMode] = useState(null) // 'profile' | 'password' | null
  const [msg, setMsg] = useState('')
  const [err, setErr] = useState('')
  const [busy, setBusy] = useState(false)
  const rootRef = useRef(null)

  const [jobTitle, setJobTitle] = useState('')
  const [department, setDepartment] = useState('')
  const [bio, setBio] = useState('')
  const [currentPassword, setCurrentPassword] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')

  useEffect(() => {
    if (!user) return
    setJobTitle(user.job_title || '')
    setDepartment(user.department || '')
    setBio(user.bio || '')
  }, [user])

  useEffect(() => {
    function onDoc(e) {
      if (!rootRef.current?.contains(e.target)) {
        setOpen(false)
      }
    }
    document.addEventListener('mousedown', onDoc)
    return () => document.removeEventListener('mousedown', onDoc)
  }, [])

  useEffect(() => {
    if (!mode) return undefined
    const prev = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    document.body.classList.add('modal-open')
    function onKey(e) {
      if (e.key === 'Escape' && !busy) setMode(null)
    }
    window.addEventListener('keydown', onKey)
    return () => {
      document.body.style.overflow = prev
      document.body.classList.remove('modal-open')
      window.removeEventListener('keydown', onKey)
    }
  }, [mode, busy])

  if (!user) return null

  async function onLogout() {
    await logout()
    navigate('/login', { replace: true })
  }

  function openProfile() {
    setErr('')
    setMsg('')
    setMode('profile')
    setOpen(false)
  }

  function openPassword() {
    setErr('')
    setMsg('')
    setCurrentPassword('')
    setNewPassword('')
    setConfirmPassword('')
    setMode('password')
    setOpen(false)
  }

  async function saveProfile(e) {
    e.preventDefault()
    setBusy(true)
    setErr('')
    setMsg('')
    try {
      await apiJson('/api/me/profile', {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          job_title: jobTitle,
          department,
          bio,
        }),
      })
      await refresh()
      setMsg('Profile saved.')
    } catch (ex) {
      setErr(ex.message)
    } finally {
      setBusy(false)
    }
  }

  async function savePassword(e) {
    e.preventDefault()
    setBusy(true)
    setErr('')
    setMsg('')
    if (newPassword !== confirmPassword) {
      setErr('New passwords do not match.')
      setBusy(false)
      return
    }
    try {
      await apiJson('/api/me/password', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          current_password: currentPassword,
          new_password: newPassword,
        }),
      })
      setMsg('Password updated.')
      setCurrentPassword('')
      setNewPassword('')
      setConfirmPassword('')
    } catch (ex) {
      setErr(ex.message)
    } finally {
      setBusy(false)
    }
  }

  async function onAvatar(e) {
    const file = e.target.files?.[0]
    if (!file) return
    setBusy(true)
    setErr('')
    setMsg('')
    try {
      const body = new FormData()
      body.append('file', file)
      const res = await apiFetch('/api/me/avatar', { method: 'POST', body })
      const data = await res.json().catch(() => ({}))
      if (!res.ok) {
        throw new Error(typeof data.detail === 'string' ? data.detail : 'Upload failed')
      }
      await refresh()
      setMsg('Profile photo updated.')
    } catch (ex) {
      setErr(ex.message)
    } finally {
      setBusy(false)
      e.target.value = ''
    }
  }

  return (
    <div className="user-menu" ref={rootRef}>
      <button
        type="button"
        className="user-chip user-chip-btn"
        onClick={() => setOpen((v) => !v)}
        aria-expanded={open}
        aria-haspopup="menu"
      >
        <span className="user-avatar" aria-hidden="true">
          {user.avatar_url ? (
            <img src={user.avatar_url} alt="" />
          ) : (
            initials(user.full_name)
          )}
        </span>
        <span className="user-chip-text">
          <strong>{user.full_name}</strong>
          <span className="user-chip-sub">{user.username}</span>
          <span className="role">{user.role}</span>
        </span>
      </button>

      {open && (
        <div className="user-menu-pop" role="menu">
          <button type="button" role="menuitem" onClick={openProfile}>
            Edit profile
          </button>
          <button type="button" role="menuitem" onClick={openPassword}>
            Reset password
          </button>
          <button type="button" role="menuitem" className="danger" onClick={onLogout}>
            Sign out
          </button>
        </div>
      )}

      {mode &&
        createPortal(
          <div
            className="modal-backdrop"
            role="presentation"
            onMouseDown={(e) => {
              if (e.target === e.currentTarget && !busy) setMode(null)
            }}
          >
            <div
              className="modal-card"
              role="dialog"
              aria-modal="true"
              aria-labelledby="profile-modal-title"
              onMouseDown={(e) => e.stopPropagation()}
            >
              <div className="modal-head">
                <h3 id="profile-modal-title">
                  {mode === 'profile' ? 'Edit profile' : 'Reset password'}
                </h3>
                <button type="button" className="btn btn-sm" onClick={() => setMode(null)} disabled={busy}>
                  Close
                </button>
              </div>

              {err && <div className="error">{err}</div>}
              {msg && <p style={{ color: 'var(--ok)', marginTop: 0 }}>{msg}</p>}

              {mode === 'profile' && (
                <form onSubmit={saveProfile}>
                  <div className="profile-avatar-row">
                    <span className="user-avatar lg" aria-hidden="true">
                      {user.avatar_url ? <img src={user.avatar_url} alt="" /> : initials(user.full_name)}
                    </span>
                    <div>
                      <label className="btn btn-sm" style={{ display: 'inline-block' }}>
                        Upload photo
                        <input
                          type="file"
                          accept="image/jpeg,image/png,image/webp"
                          hidden
                          onChange={onAvatar}
                          disabled={busy}
                        />
                      </label>
                      <p className="event-sub" style={{ marginTop: '0.35rem' }}>
                        JPEG / PNG / WebP · max 2MB
                      </p>
                    </div>
                  </div>

                  <div className="form-row">
                    <label>Full name (locked)</label>
                    <input value={user.full_name || ''} disabled readOnly />
                  </div>
                  <div className="form-row">
                    <label>Email (locked)</label>
                    <input value={user.email || ''} disabled readOnly />
                  </div>
                  <div className="form-row">
                    <label>Phone (locked)</label>
                    <input value={user.phone || '—'} disabled readOnly />
                  </div>
                  <div className="form-row">
                    <label>Job title</label>
                    <input
                      value={jobTitle}
                      onChange={(e) => setJobTitle(e.target.value)}
                      placeholder="e.g. L1 Analyst"
                    />
                  </div>
                  <div className="form-row">
                    <label>Department</label>
                    <input
                      value={department}
                      onChange={(e) => setDepartment(e.target.value)}
                      placeholder="e.g. SOC"
                    />
                  </div>
                  <div className="form-row">
                    <label>Bio</label>
                    <textarea
                      rows={3}
                      value={bio}
                      onChange={(e) => setBio(e.target.value)}
                      placeholder="Short intro…"
                    />
                  </div>
                  <button className="btn btn-primary" type="submit" disabled={busy}>
                    {busy ? 'Saving…' : 'Save profile'}
                  </button>
                </form>
              )}

              {mode === 'password' && (
                <form onSubmit={savePassword}>
                  <div className="form-row">
                    <label>Current password</label>
                    <input
                      type="password"
                      required
                      value={currentPassword}
                      onChange={(e) => setCurrentPassword(e.target.value)}
                      autoComplete="current-password"
                    />
                  </div>
                  <div className="form-row">
                    <label>New password</label>
                    <input
                      type="password"
                      required
                      minLength={4}
                      value={newPassword}
                      onChange={(e) => setNewPassword(e.target.value)}
                      autoComplete="new-password"
                    />
                  </div>
                  <div className="form-row">
                    <label>Confirm new password</label>
                    <input
                      type="password"
                      required
                      minLength={4}
                      value={confirmPassword}
                      onChange={(e) => setConfirmPassword(e.target.value)}
                      autoComplete="new-password"
                    />
                  </div>
                  <button className="btn btn-primary" type="submit" disabled={busy}>
                    {busy ? 'Updating…' : 'Update password'}
                  </button>
                </form>
              )}
            </div>
          </div>,
          document.body,
        )}
    </div>
  )
}
