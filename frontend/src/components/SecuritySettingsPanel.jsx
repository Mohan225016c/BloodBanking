import { useState } from 'react'
import { changePassword } from '../services/api.js'

export default function SecuritySettingsPanel() {
  const [currentPassword, setCurrentPassword] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')

  async function submit(event) {
    event.preventDefault()
    setError('')
    setMessage('')
    setSaving(true)
    try {
      await changePassword({ current_password: currentPassword, new_password: newPassword })
      setCurrentPassword('')
      setNewPassword('')
      setMessage('Password updated successfully.')
    } catch (requestError) {
      const fieldError = Object.values(requestError.response?.data?.errors || {}).flat()[0]
      setError(fieldError || requestError.response?.data?.message || 'Your password could not be updated.')
    } finally {
      setSaving(false)
    }
  }

  return <section className="request-form security-panel">
    <h2>Security settings</h2>
    <p>Choose a new password with at least 8 characters. Your current password is required to confirm the change.</p>
    <form className="profile-fields" onSubmit={submit}>
      <label>Current password<input required type="password" autoComplete="current-password" value={currentPassword} onChange={(event) => setCurrentPassword(event.target.value)} /></label>
      <label>New password<input required type="password" minLength="8" autoComplete="new-password" value={newPassword} onChange={(event) => setNewPassword(event.target.value)} /></label>
      {error && <p className="form-error" role="alert">{error}</p>}
      {message && <p className="form-success" role="status">{message}</p>}
      <button className="button button-primary" disabled={saving}>{saving ? 'Updating…' : 'Update password'}</button>
    </form>
  </section>
}
