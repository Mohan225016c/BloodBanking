import { useEffect, useState } from 'react'
import { ShieldCheck } from 'lucide-react'
import {
  addInventoryBatch,
  createDonation,
  deactivateDonor,
  deactivateRecipient,
  getAdminDonations,
  getAdminDonors,
  getAdminHospitals,
  getAdminInventory,
  getAdminRecipients,
  getAppointments,
  getProfile,
  reviewDonation,
  reviewInventoryBatch,
  updateHospital,
} from '../services/api.js'
import LoadingSpinner from './LoadingSpinner.jsx'
import StatusBadge from './StatusBadge.jsx'

const bloodGroups = ['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-']
const components = ['Whole Blood', 'Packed Red Blood Cells', 'Platelets', 'Plasma']

const sectionTitles = {
  donors: 'Donor management',
  recipients: 'Recipient management',
  hospitals: 'Hospital management',
  inventory: 'Blood inventory',
  donations: 'Donation management',
}

const loaders = {
  donors: getAdminDonors,
  recipients: getAdminRecipients,
  hospitals: getAdminHospitals,
  inventory: getAdminInventory,
  donations: getAdminDonations,
}

export default function AdminManagementPanel({ section }) {
  const [records, setRecords] = useState([])
  const [donors, setDonors] = useState([])
  const [appointments, setAppointments] = useState([])
  const [selectedDonorId, setSelectedDonorId] = useState('')
  const [profile, setProfile] = useState(null)
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [expiryDates, setExpiryDates] = useState({})

  async function loadRecords() {
    setError('')
    setLoading(true)
    try {
      setRecords(await loaders[section]())
    } catch (requestError) {
      setError(requestError.response?.data?.message || `${sectionTitles[section]} could not be loaded.`)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadRecords()
    if (section === 'donations') {
      Promise.all([getAdminDonors(), getAppointments()]).then(([donorRows, appointmentRows]) => {
        setDonors(donorRows)
        setAppointments(appointmentRows)
      }).catch((requestError) => {
        setError(requestError.response?.data?.message || 'Donation form details could not be loaded.')
      })
    }
    getProfile().then(setProfile).catch((requestError) => {
      setError(requestError.response?.data?.message || 'Account permissions could not be loaded.')
    })
  }, [section])

  async function runAction(action, successMessage) {
    setError('')
    setMessage('')
    setSaving(true)
    try {
      await action()
      setMessage(successMessage)
      await loadRecords()
    } catch (requestError) {
      setError(requestError.response?.data?.message || 'The requested change could not be saved.')
    } finally {
      setSaving(false)
    }
  }

  async function receiveInventory(event) {
    event.preventDefault()
    const formElement = event.currentTarget
    const values = new FormData(formElement)
    const batch = {
      batch_id: values.get('batch_id'),
      blood_group: values.get('blood_group'),
      component_type: values.get('component_type'),
      units: Number(values.get('units')),
      collection_date: values.get('collection_date'),
      expiry_date: values.get('expiry_date'),
    }
    await runAction(async () => {
      await addInventoryBatch(batch)
      formElement.reset()
    }, 'Batch received into quarantine pending qualified screening.')
  }

  async function recordDonation(event) {
    event.preventDefault()
    const formElement = event.currentTarget
    const values = new FormData(formElement)
    const donor = donors.find((item) => String(item.id) === selectedDonorId)
    if (!donor) {
      setError('Select a donor before recording a donation.')
      return
    }
    const appointmentId = values.get('appointment_id')
    await runAction(async () => {
      await createDonation({
        donor_id: donor.id,
        appointment_id: appointmentId ? Number(appointmentId) : null,
        blood_group: donor.blood_group,
        component_type: values.get('component_type'),
        units: Number(values.get('units')),
        donation_date: values.get('donation_date'),
      })
      formElement.reset()
      setSelectedDonorId('')
    }, 'Donation recorded and held pending clinical screening.')
  }

  function confirmDeactivation(label) {
    return window.confirm(`Deactivate ${label}? Existing donation or request records will be retained.`)
  }

  function renderTable() {
    if (section === 'donors') return <div className="table-scroll"><table><thead><tr><th>DONOR</th><th>BLOOD GROUP</th><th>CITY</th><th>CONTACT</th><th>ACCOUNT</th></tr></thead><tbody>{records.map((item) => <tr key={item.id}><td><b>{item.full_name}</b><small>{item.email}</small></td><td>{item.blood_group}</td><td>{item.city || '—'}</td><td>{item.phone || '—'}</td><td><button className="button button-outline button-small" disabled={saving} onClick={() => confirmDeactivation(item.full_name) && runAction(() => deactivateDonor(item.id), 'Donor account deactivated; history retained.')}>Deactivate</button></td></tr>)}</tbody></table></div>
    if (section === 'recipients') return <div className="table-scroll"><table><thead><tr><th>RECIPIENT</th><th>CITY</th><th>CONTACT</th><th>REGISTERED</th><th>ACCOUNT</th></tr></thead><tbody>{records.map((item) => <tr key={item.id}><td><b>{item.full_name}</b><small>{item.email}</small></td><td>{item.city || '—'}</td><td>{item.phone || '—'}</td><td>{item.created_at?.slice(0, 10)}</td><td><button className="button button-outline button-small" disabled={saving} onClick={() => confirmDeactivation(item.full_name) && runAction(() => deactivateRecipient(item.id), 'Recipient account deactivated; request history retained.')}>Deactivate</button></td></tr>)}</tbody></table></div>
    if (section === 'hospitals') return <div className="table-scroll"><table><thead><tr><th>HOSPITAL</th><th>CONTACT</th><th>CITY</th><th>STATUS</th><th>REVIEW</th></tr></thead><tbody>{records.map((item) => <tr key={item.id}><td><b>{item.hospital_name}</b><small>{item.registration_number}</small></td><td>{item.contact_person}<small>{item.email}</small></td><td>{item.city}</td><td><StatusBadge>{item.verification_status}</StatusBadge></td><td>{item.verification_status !== 'verified' && <button className="button button-outline button-small" disabled={saving} onClick={() => runAction(() => updateHospital(item.id, { verification_status: 'verified' }), 'Hospital verified.')}>Verify</button>}{item.verification_status !== 'rejected' && <button className="button button-outline button-small" disabled={saving} onClick={() => runAction(() => updateHospital(item.id, { verification_status: 'rejected' }), 'Hospital marked rejected.')}>Reject</button>}</td></tr>)}</tbody></table></div>
    if (section === 'inventory') return <div className="table-scroll"><table><thead><tr><th>BATCH</th><th>BLOOD</th><th>UNITS</th><th>COLLECTED / EXPIRES</th><th>SCREENING / STORAGE</th><th>CLINICAL REVIEW</th></tr></thead><tbody>{records.map((item) => <tr key={item.id}><td><b>{item.batch_id}</b></td><td>{item.blood_group}<small>{item.component_type}</small></td><td>{item.units}<small>{item.available_units} issueable</small></td><td>{item.collection_date}<small>Expires {item.expiry_date}</small></td><td><StatusBadge>{item.screening_status}</StatusBadge><small>{item.storage_status}</small></td><td>{profile?.is_clinical_staff && item.screening_status === 'pending' && <><button className="button button-outline button-small" disabled={saving} onClick={() => runAction(() => reviewInventoryBatch(item.id, { screening_status: 'approved' }), 'Screening status approved.')}>Pass screening</button><button className="button button-outline button-small" disabled={saving} onClick={() => runAction(() => reviewInventoryBatch(item.id, { screening_status: 'rejected' }), 'Batch rejected during screening.')}>Reject</button></>}{profile?.is_clinical_staff && item.screening_status === 'approved' && item.storage_status === 'quarantined' && <button className="button button-outline button-small" disabled={saving} onClick={() => runAction(() => reviewInventoryBatch(item.id, { storage_status: 'available' }), 'Batch released to available stock.')}>Release stock</button>}</td></tr>)}</tbody></table></div>
    return <div className="table-scroll"><table><thead><tr><th>DONOR</th><th>DONATION</th><th>DATE</th><th>SCREENING</th><th>APPROVAL</th><th>CLINICAL REVIEW</th></tr></thead><tbody>{records.map((item) => <tr key={item.id}><td><b>{item.donor_name}</b><small>{item.blood_group}</small></td><td>{item.component_type}<small>{item.units} unit(s)</small></td><td>{item.donation_date}</td><td><StatusBadge>{item.screening_status}</StatusBadge></td><td><StatusBadge>{item.approval_status}</StatusBadge></td><td>{profile?.is_clinical_staff && item.approval_status === 'pending' && item.screening_status === 'pending' && <><button className="button button-outline button-small" disabled={saving} onClick={() => runAction(() => reviewDonation(item.id, { screening_status: 'approved' }), 'Donation screening approved; set an expiry date to issue inventory.')}>Pass screening</button><button className="button button-outline button-small" disabled={saving} onClick={() => runAction(() => reviewDonation(item.id, { screening_status: 'rejected', approval_status: 'rejected' }), 'Donation rejected.')}>Reject</button></>}{profile?.is_clinical_staff && item.approval_status === 'pending' && item.screening_status === 'approved' && <div className="donation-approval"><label>Staff-verified expiry<input type="date" min={new Date().toISOString().slice(0, 10)} value={expiryDates[item.id] || ''} onChange={(event) => setExpiryDates((current) => ({ ...current, [item.id]: event.target.value }))} /></label><button className="button button-outline button-small" disabled={saving || !expiryDates[item.id]} onClick={() => runAction(() => reviewDonation(item.id, { screening_status: 'approved', approval_status: 'approved', expiry_date: expiryDates[item.id] }), 'Donation approved and received into screened inventory.')}>Approve &amp; stock</button></div>}</td></tr>)}</tbody></table></div>
  }

  return <section className="table-card admin-management">
    <div className="section-card-heading"><div><h3>{sectionTitles[section]}</h3><p>Live records from the blood-bank database</p></div><ShieldCheck size={18} /></div>
    {section === 'inventory' && <form className="inventory-receive-form" onSubmit={receiveInventory}>
      <h4>Receive a batch into quarantine</h4>
      <div className="request-fields">
        <label>Batch ID<input required name="batch_id" maxLength="64" /></label>
        <label>Blood group<select required name="blood_group">{bloodGroups.map((group) => <option key={group}>{group}</option>)}</select></label>
        <label>Component<select required name="component_type">{components.map((component) => <option key={component}>{component}</option>)}</select></label>
        <label>Units<input required name="units" type="number" min="1" max="10000" /></label>
        <label>Collection date<input required name="collection_date" type="date" max={new Date().toISOString().slice(0, 10)} /></label>
        <label>Expiry date<input required name="expiry_date" type="date" min={new Date().toISOString().slice(0, 10)} /></label>
      </div>
      <p className="clinical-note"><ShieldCheck size={15} /> New stock is quarantined and unavailable until qualified staff complete screening and release.</p>
      <button className="button button-primary button-small" disabled={saving}>Receive batch</button>
    </form>}
    {section === 'donations' && <p className="clinical-note"><ShieldCheck size={15} /> Record only a donation that has occurred. Screening, eligibility, and inventory approval are restricted to qualified clinical staff.</p>}
    {section === 'donations' && profile?.is_clinical_staff && <form className="inventory-receive-form" onSubmit={recordDonation}>
      <h4>Record a completed donation</h4>
      <div className="request-fields">
        <label>Donor<select required value={selectedDonorId} onChange={(event) => setSelectedDonorId(event.target.value)}><option value="">Select a donor</option>{donors.map((donor) => <option key={donor.id} value={donor.id}>{donor.full_name} · {donor.blood_group}</option>)}</select></label>
        <label>Confirmed appointment<select name="appointment_id" defaultValue=""><option value="">No linked appointment</option>{appointments.filter((item) => String(item.donor_id) === selectedDonorId && ['confirmed', 'completed'].includes(item.status)).map((item) => <option key={item.id} value={item.id}>{item.appointment_date} · {item.appointment_time}</option>)}</select></label>
        <label>Component<select required name="component_type">{components.map((component) => <option key={component}>{component}</option>)}</select></label>
        <label>Units collected<input required name="units" type="number" min="1" max="10" /></label>
        <label>Donation date<input required name="donation_date" type="date" max={new Date(Date.now() - new Date().getTimezoneOffset() * 60000).toISOString().slice(0, 10)} /></label>
      </div>
      <button className="button button-primary button-small" disabled={saving || !selectedDonorId}>Record donation</button>
    </form>}
    {error && <p className="form-error" role="alert">{error}</p>}
    {message && <p className="form-success" role="status">{message}</p>}
    {loading && <LoadingSpinner label={`Loading ${sectionTitles[section].toLowerCase()}`} />}
    {!loading && !error && !records.length && <div className="notification-empty"><p>No {sectionTitles[section].toLowerCase()} records are available.</p></div>}
    {!loading && records.length > 0 && renderTable()}
  </section>
}
