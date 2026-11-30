import { useEffect, useState } from 'react'
import { Camera, Pencil, ShieldCheck, X } from 'lucide-react'
import { getProfile, getProfilePhotoUrl, updateProfile, uploadProfilePhoto } from '../services/api.js'
import LoadingSpinner from './LoadingSpinner.jsx'

const emptyForm = {
  full_name: '',
  phone: '',
  gender: '',
  date_of_birth: '',
  address: '',
  city: '',
  state: '',
  pincode: '',
  blood_group: '',
}

function toForm(profile) {
  return {
    full_name: profile.full_name || '',
    phone: profile.phone || '',
    gender: profile.gender || '',
    date_of_birth: profile.date_of_birth || '',
    address: profile.address || '',
    city: profile.city || '',
    state: profile.state || '',
    pincode: profile.pincode || '',
    blood_group: profile.blood_group || '',
  }
}

function display(value) {
  return value || 'Not provided'
}

export default function ProfilePanel() {
  const [profile, setProfile] = useState(null)
  const [form, setForm] = useState(emptyForm)
  const [photo, setPhoto] = useState(null)
  const [preview, setPreview] = useState('')
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [editing, setEditing] = useState(false)
  const [error, setError] = useState('')
  const [photoError, setPhotoError] = useState('')
  const [toast, setToast] = useState('')

  useEffect(() => {
    getProfile().then((data) => {
      setProfile(data)
      setForm(toForm(data))
    }).catch((requestError) => {
      setError(requestError.response?.data?.message || 'Your profile could not be loaded.')
    }).finally(() => setLoading(false))
  }, [])

  useEffect(() => {
    if (!preview) return undefined
    return () => URL.revokeObjectURL(preview)
  }, [preview])

  function closeEditor() {
    setForm(toForm(profile))
    setPhoto(null)
    setPreview('')
    setPhotoError('')
    setError('')
    setEditing(false)
  }

  function selectPhoto(event) {
    setPhotoError('')
    const file = event.target.files?.[0]
    if (!file) return
    const allowed = ['image/jpeg', 'image/png', 'image/webp']
    if (!allowed.includes(file.type)) {
      setPhotoError('Choose a JPG, JPEG, PNG, or WEBP image.')
      event.target.value = ''
      return
    }
    if (file.size > 5 * 1024 * 1024) {
      setPhotoError('The image must be 5 MB or smaller.')
      event.target.value = ''
      return
    }
    setPhoto(file)
    setPreview(URL.createObjectURL(file))
  }

  async function submit(event) {
    event.preventDefault()
    setError('')
    setPhotoError('')
    setToast('')
    setSaving(true)
    let profileSaved = false
    let photoSaved = !photo
    try {
      const payload = {
        ...form,
        gender: form.gender || null,
        date_of_birth: form.date_of_birth || null,
        address: form.address || null,
        city: form.city || null,
        state: form.state || null,
        pincode: form.pincode || null,
      }
      if (profile.role === 'donor') payload.blood_group = form.blood_group
      await updateProfile(payload)
      profileSaved = true
      if (photo) {
        await uploadProfilePhoto(photo)
        photoSaved = true
      }
      const refreshed = await getProfile()
      setProfile(refreshed)
      setForm(toForm(refreshed))
      setPhoto(null)
      setPreview('')
      setEditing(false)
      setToast('Profile saved successfully.')
    } catch (requestError) {
      const fieldError = Object.values(requestError.response?.data?.errors || {}).flat()[0]
      const message = fieldError || requestError.response?.data?.message
      if (profileSaved && !photoSaved) {
        try {
          const refreshed = await getProfile()
          setProfile(refreshed)
          setForm(toForm(refreshed))
        } catch (refreshError) {
          setError(refreshError.response?.data?.message || 'Profile details were saved, but the latest profile could not be loaded.')
        }
        setPhotoError(message || 'Profile details were saved, but the picture was not updated. Check the image and retry.')
      } else if (profileSaved) {
        setError('Your changes were saved, but the refreshed profile could not be loaded. Reload the page to see them.')
      } else {
        setError(message || 'Your profile could not be saved. Please try again.')
      }
    } finally {
      setSaving(false)
    }
  }

  if (loading) return <LoadingSpinner label="Loading your profile" />
  if (!profile) return <p className="form-error" role="alert">{error || 'Your profile is unavailable.'}</p>

  const initials = (profile.full_name || 'U').split(/\s+/).slice(0, 2).map((part) => part[0]).join('').toUpperCase()
  const photoUrl = preview || getProfilePhotoUrl(profile.profile_photo)
  const roleLabel = profile.role === 'admin' ? 'Administrator' : profile.role === 'donor' ? 'Blood donor' : profile.role === 'hospital' ? 'Hospital' : 'Recipient'

  return <section className="profile-page">
    {toast && <div className="profile-toast" role="status"><ShieldCheck size={17} />{toast}<button aria-label="Dismiss message" onClick={() => setToast('')}><X size={15} /></button></div>}
    {error && <p className="form-error profile-error" role="alert">{error}</p>}
    <article className="profile-hero glass-card">
      <div className="profile-identity">
        <div className="profile-avatar">
          {photoUrl ? <img src={photoUrl} alt={`${profile.full_name} profile`} /> : <span>{initials}</span>}
        </div>
        <div>
          <span className="eyebrow-text">ACCOUNT PROFILE</span>
          <h2>{profile.full_name}</h2>
          <p>{roleLabel} <span>·</span> Member since {profile.created_at ? new Date(profile.created_at).toLocaleDateString() : 'date unavailable'}</p>
        </div>
      </div>
      <button className="button button-primary profile-edit-trigger" onClick={() => { setError(''); setPhotoError(''); setForm(toForm(profile)); setEditing(true) }}><Pencil size={15} /> Edit profile</button>
    </article>

    <section className="profile-details-grid">
      <article className="profile-details-card glass-card">
        <div className="section-card-heading"><div><h3>Personal information</h3><p>Your verified account contact details</p></div></div>
        <dl className="profile-detail-list">
          <div><dt>Email address</dt><dd>{profile.email}</dd></div>
          <div><dt>Phone number</dt><dd>{display(profile.phone)}</dd></div>
          <div><dt>Gender</dt><dd>{display(profile.gender?.replaceAll('_', ' '))}</dd></div>
          <div><dt>Date of birth</dt><dd>{display(profile.date_of_birth ? new Date(`${profile.date_of_birth}T00:00:00`).toLocaleDateString() : '')}</dd></div>
          <div><dt>Address</dt><dd>{display(profile.address)}</dd></div>
          <div><dt>City</dt><dd>{display(profile.city)}</dd></div>
          <div><dt>State</dt><dd>{display(profile.state)}</dd></div>
          <div><dt>PIN code</dt><dd>{display(profile.pincode)}</dd></div>
        </dl>
      </article>
      <aside className="profile-side-card glass-card">
        <div className="profile-role-icon"><ShieldCheck size={20} /></div>
        <span className="eyebrow-text">ACCOUNT ROLE</span>
        <h3>{roleLabel}</h3>
        <p>Your role and email address are protected and cannot be changed through profile editing.</p>
        {profile.role === 'donor' && <div className="profile-blood-group"><span>Blood group</span><strong>{display(profile.blood_group)}</strong></div>}
        {profile.hospital && <div className="profile-hospital-status"><span>Hospital verification</span><b>{profile.hospital.verification_status}</b></div>}
      </aside>
    </section>

    {editing && <div className="profile-modal-backdrop" role="presentation">
      <section className="profile-edit-modal glass-card" role="dialog" aria-modal="true" aria-labelledby="profile-edit-heading">
        <header className="profile-modal-heading"><div><span className="eyebrow-text">YOUR DETAILS</span><h2 id="profile-edit-heading">Edit profile</h2></div><button type="button" className="icon-button" aria-label="Close profile editor" onClick={closeEditor}><X size={18} /></button></header>
        <form className="profile-edit-form" onSubmit={submit}>
          <label className="profile-photo-picker">
            <span className="profile-photo-preview">{preview ? <img src={preview} alt="Selected profile preview" /> : <Camera size={22} />}</span>
            <span><b>Change profile picture</b><small>JPG, PNG, WEBP · 5 MB max</small></span>
            <input type="file" accept=".jpg,.jpeg,.png,.webp,image/jpeg,image/png,image/webp" onChange={selectPhoto} />
          </label>
          {photoError && <p className="form-error" role="alert">{photoError}</p>}
          <div className="profile-edit-fields">
            <label>Full name<input required maxLength="120" value={form.full_name} onChange={(event) => setForm((current) => ({ ...current, full_name: event.target.value }))} /></label>
            <label>Email address<input disabled value={profile.email || ''} /><small>Email changes require secure verification.</small></label>
            <label>Phone number<input required type="tel" maxLength="24" value={form.phone} onChange={(event) => setForm((current) => ({ ...current, phone: event.target.value }))} /></label>
            <label>Gender<select value={form.gender} onChange={(event) => setForm((current) => ({ ...current, gender: event.target.value }))}><option value="">Prefer not to say</option><option value="female">Female</option><option value="male">Male</option><option value="non-binary">Non-binary</option><option value="other">Other</option></select></label>
            <label>Date of birth<input type="date" max={new Date(Date.now() - new Date().getTimezoneOffset() * 60000).toISOString().slice(0, 10)} value={form.date_of_birth} onChange={(event) => setForm((current) => ({ ...current, date_of_birth: event.target.value }))} /></label>
            {profile.role === 'donor' && <label>Blood group<select required value={form.blood_group} onChange={(event) => setForm((current) => ({ ...current, blood_group: event.target.value }))}><option value="">Choose blood group</option>{['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-'].map((group) => <option key={group}>{group}</option>)}</select></label>}
            <label className="profile-field-wide">Address<input maxLength="255" value={form.address} onChange={(event) => setForm((current) => ({ ...current, address: event.target.value }))} /></label>
            <label>City<input maxLength="100" value={form.city} onChange={(event) => setForm((current) => ({ ...current, city: event.target.value }))} /></label>
            <label>State<input maxLength="100" value={form.state} onChange={(event) => setForm((current) => ({ ...current, state: event.target.value }))} /></label>
            <label>PIN code<input maxLength="12" pattern="[A-Za-z0-9][A-Za-z0-9 -]{1,10}[A-Za-z0-9]" value={form.pincode} onChange={(event) => setForm((current) => ({ ...current, pincode: event.target.value }))} /></label>
          </div>
          {error && <p className="form-error" role="alert">{error}</p>}
          <footer className="profile-modal-actions"><button type="button" className="button button-outline" onClick={closeEditor} disabled={saving}>Cancel</button><button type="submit" className="button button-primary" disabled={saving}>{saving ? 'Saving changes…' : 'Save changes'}</button></footer>
        </form>
      </section>
    </div>}
  </section>
}
