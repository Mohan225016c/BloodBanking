import { useEffect, useState } from 'react'
import { Navigate, Route, Routes, useNavigate, useParams } from 'react-router-dom'
import { Activity, ArrowRight, ArrowUpRight, Bell, CalendarDays, Check, ChevronDown, Clock3, Droplet, Heart, HeartHandshake, Menu, Search, ShieldCheck, Sparkles, Users, Warehouse, X } from 'lucide-react'
import Brand from './components/Brand.jsx'
import Navbar from './components/Navbar.jsx'
import Footer from './components/Footer.jsx'
import BloodGroupCard from './components/BloodGroupCard.jsx'
import DashboardCard from './components/DashboardCard.jsx'
import ChartCard from './components/ChartCard.jsx'
import Sidebar from './components/Sidebar.jsx'
import StatusBadge from './components/StatusBadge.jsx'
import LoadingSpinner from './components/LoadingSpinner.jsx'
import ThemeToggle from './components/ThemeToggle.jsx'
import NotificationsPanel from './components/NotificationsPanel.jsx'
import ReportsPanel from './components/ReportsPanel.jsx'
import ProfilePanel from './components/ProfilePanel.jsx'
import SecuritySettingsPanel from './components/SecuritySettingsPanel.jsx'
import AdminManagementPanel from './components/AdminManagementPanel.jsx'
import NearbyBloodBanks from './pages/NearbyBloodBanks.jsx'
import { API_BASE_URL, createAppointment, createBloodRequest, getAppointments, getDashboard, getDonations, getProfile, getProfilePhotoUrl, getRequests, getVerifiedHospitals, searchBlood, signIn, signUp, updateAppointment, updateRequestStatus } from './services/api.js'

const groups = ['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-']
function SiteLayout({ children }) {
  return <><Navbar />{children}<Footer /></>
}

function Home() {
  const navigate = useNavigate()
  const [group, setGroup] = useState('')
  const [availability, setAvailability] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const availableUnits = availability?.reduce((total, item) => total + item.units, 0) ?? 0
  async function handleSearch(e) {
    e.preventDefault()
    if (!group) { setError('Choose a blood type to search.'); return }
    setLoading(true); setError(''); setAvailability(null)
    try { setAvailability(await searchBlood({ bloodGroup: group, component: 'Whole Blood' })) }
    catch { setError('Availability could not be loaded. Please try again when the service is available.') }
    finally { setLoading(false) }
  }
  function chooseGroup(value) { setGroup(value); document.getElementById('availability')?.scrollIntoView({ behavior: 'smooth' }) }
  return <SiteLayout>
    <main>
      <section className="hero"><div className="hero-glow" /><div className="hero-content"><div className="eyebrow"><span className="live-dot" /> A GLOBAL COMMUNITY OF GIVERS <ArrowUpRight size={13} /></div><h1>Donate blood.<br /><span>Save lives.</span><br />Instantly.</h1><p className="hero-copy">Connect with blood donors worldwide through our community platform. Every donation can support patients in need.</p><div className="hero-actions"><a className="button button-primary" href="#availability"><Heart size={16} /> I need blood <ArrowRight size={16} /></a><button className="button button-outline" onClick={() => navigate('/register')}><Users size={16} /> I want to donate <ArrowRight size={16} /></button></div><div className="hero-trust"><span><i className="trust-green">✓</i> 100% free to use</span><span><ShieldCheck size={14} /> Safe &amp; verified</span><span><Sparkles size={14} /> Smart matching</span></div></div><div className="hero-visual" aria-label="Illustration of connected blood donors"><div className="orbit orbit-one" /><div className="orbit orbit-two" /><div className="hero-cross"><span /><i /></div><div className="hero-drop"><Droplet size={86} fill="currentColor" strokeWidth={0.8} /></div><div className="floating-note note-top"><div className="note-icon"><HeartHandshake size={18} /></div><div><b>A little kindness</b><small>goes a long way</small></div><span className="note-heart">♥</span></div><div className="floating-note note-bottom"><span className="avatar-stack"><i>✓</i><i>✓</i><i>✓</i></span><div><b>Verified</b><small>donor community</small></div><span className="note-pulse"><Activity size={18} /></span></div><div className="hero-sparkle sparkle-a">✳</div><div className="hero-sparkle sparkle-b">✦</div><div className="hero-blob" /></div><div className="hero-bottom-line"><span>Give blood. Give hope.</span><span>Scroll to discover ↓</span></div></section>
      <section className="availability-section" id="availability"><div className="section-intro"><span className="eyebrow-text">FIND THE MATCH</span><h2>Every second counts.<br /><span>Let's find your match.</span></h2><p>Search verified blood availability near you. Our network connects you with trusted blood banks and generous donors.</p></div><form className="availability-search" onSubmit={handleSearch}><label htmlFor="blood-group">I’m looking for</label><div className="search-fields"><div className="select-wrap"><Droplet size={17} /><select id="blood-group" value={group} onChange={(e) => setGroup(e.target.value)}><option value="">Select blood type</option>{groups.map((item) => <option key={item}>{item}</option>)}</select><ChevronDown size={15} /></div><button className="button button-primary" type="submit"><Search size={16} /> Find blood</button></div><div className="availability-feedback" aria-live="polite">{loading ? <LoadingSpinner label="Checking availability" /> : error ? <span className="form-error">{error}</span> : availability ? <span className="form-success">{availableUnits} screened Whole Blood unit(s) currently listed for {group}. See all components <a href="/availability">here</a>.</span> : <span><ShieldCheck size={14} /> Availability reflects current screened, unexpired inventory only.</span>}</div></form></section>
      <section className="blood-groups-section"><div className="section-heading-row"><div><span className="eyebrow-text">THE RIGHT TYPE, RIGHT HERE</span><h2>Eight types. <span>One purpose.</span></h2></div><a className="text-link" href="/availability">See all availability <ArrowRight size={15} /></a></div><div className="blood-grid">{groups.map((blood) => <BloodGroupCard key={blood} group={blood} onSelect={chooseGroup} />)}</div><p className="clinical-note"><ShieldCheck size={15} /> Blood availability does not guarantee compatibility. All transfusions require clinical review and crossmatching.</p></section>
      <section className="impact-section"><div className="impact-copy"><span className="eyebrow-text eyebrow-white">SMALL ACT, BIG IMPACT</span><h2>One donation.<br /><em>Three new chances.</em></h2><p>Blood cannot be made in a lab. It can only come from people like you. A single donation can support patients through surgery, childbirth, cancer care, and emergencies.</p><a className="button button-white" href="/become-a-donor">Your first step starts here <ArrowRight size={16} /></a></div><div className="impact-stats"><div><strong>3<span>×</span></strong><p>lives helped with<br />one donation</p></div><div><strong>10<span>min</span></strong><p>to book your first<br />appointment</p></div><div><strong>24<span>/7</span></strong><p>support when<br />it matters most</p></div></div><div className="impact-decoration">✳</div></section>
      <section className="how-section"><div className="section-heading-row"><div><span className="eyebrow-text">SIMPLE. SAFE. HUMAN.</span><h2>Good things happen <span>in three steps.</span></h2></div><a className="text-link" href="/process">Learn how it works <ArrowRight size={15} /></a></div><div className="steps-grid">{[['01', 'Find your match', 'Search verified availability or register as a donor. We’ll help you find the right connection.', Search], ['02', 'Connect with care', 'Hospitals and licensed blood banks coordinate every request with compassion and care.', HeartHandshake], ['03', 'Change a life', 'Qualified professionals verify every donation and request. You help make the next chapter possible.', Heart]].map(([num, title, copy, Icon]) => <article className="step-card" key={num}><div className="step-top"><span>{num}</span><Icon size={21} /></div><h3>{title}</h3><p>{copy}</p><span className="step-link">A better way forward <ArrowUpRight size={14} /></span></article>)}</div></section>
      <section className="donor-cta"><div className="cta-icon"><Heart size={27} fill="currentColor" /></div><div><span className="eyebrow-text">YOUR KINDNESS IS SOMEONE'S MIRACLE</span><h2>Be the reason someone <span>gets another tomorrow.</span></h2><p>Join thousands of donors building a more connected, caring community.</p></div><a className="button button-primary" href="/register">Become a donor <ArrowRight size={16} /></a></section>
    </main>
  </SiteLayout>
}

function SimplePage({ title, kicker, description, children }) {
  return <SiteLayout><main className="simple-page"><div className="simple-hero"><span className="eyebrow-text">{kicker}</span><h1>{title}</h1><p>{description}</p></div>{children}</main></SiteLayout>
}

function InformationPage({ page }) {
  const contents = {
    about: ['A better way to give.', 'OUR MISSION', 'We bring donors, hospitals, and blood banks together so every person can find the care they need, when they need it.', 'GoodLink is a community-first platform that helps coordinate blood donation and requests. We believe access to safe blood starts with making it easier for people to help one another. Every listing is subject to verification by authorized blood-bank professionals.'],
    process: ['Care, at every step.', 'HOW IT WORKS', 'From your first search to a completed donation, we make the journey simple, safe, and transparent.', 'Find a blood type, connect with a verified hospital or blood bank, and let qualified professionals coordinate the next steps. Donors can register interest and book an appointment; medical eligibility is always determined in person by blood-bank staff.'],
    'become-a-donor': ['Your next good thing.', 'BECOME A DONOR', 'A few minutes to sign up could help make a lifetime of difference.', 'Create an account to share your blood group and contact details, then request an appointment at a participating center. A qualified professional will discuss your health history and confirm eligibility before any donation.'],
    contact: ['We’re here for you.', 'CONTACT GOODLINK', 'Questions about a request, a donation, or getting started? Our team can help.', 'Reach us at support@goodlink.example or call +1 (800) 555-LIFE. For urgent medical needs, contact your local emergency services or hospital directly.'],
  }
  const [title, kicker, description, body] = contents[page]
  return <SimplePage title={title} kicker={kicker} description={description}><section className="info-panel"><div className="info-panel-icon"><HeartHandshake size={25} /></div><h2>Built around care, and the people who give it.</h2><p>{body}</p><a className="button button-primary" href={page === 'become-a-donor' ? '/register' : '/availability'}>{page === 'become-a-donor' ? 'Create your donor account' : 'Explore blood availability'} <ArrowRight size={16} /></a></section><div className="simple-feature-row">{[['People first', 'A caring community for donors and recipients.', Users], ['Safety always', 'Clinical decisions stay with qualified professionals.', ShieldCheck], ['Here to help', 'Support when you need a hand.', HeartHandshake]].map(([t, d, Icon]) => <div key={t}><Icon size={21} /><h3>{t}</h3><p>{d}</p></div>)}</div></SimplePage>
}

function AvailabilityPage() {
  const [group, setGroup] = useState('')
  const [component, setComponent] = useState('Whole Blood')
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  async function submit(e) { e.preventDefault(); if (!group) { setError('Select a blood group to continue.'); return } setError(''); setLoading(true); try { setResult(await searchBlood({ bloodGroup: group, component })) } catch { setError('Could not reach the blood availability service. Try again shortly.') } finally { setLoading(false) } }
  return <SimplePage title="Find the right blood." kicker="BLOOD AVAILABILITY" description="Search participating blood banks by blood type and component. Availability is subject to clinical verification."><form className="availability-page-form" onSubmit={submit}><label>Blood group<select value={group} onChange={(e) => setGroup(e.target.value)}><option value="">Choose a type</option>{groups.map((g) => <option key={g}>{g}</option>)}</select></label><label>Component<select value={component} onChange={(e) => setComponent(e.target.value)}>{['Whole Blood', 'Packed Red Blood Cells', 'Platelets', 'Plasma'].map((c) => <option key={c}>{c}</option>)}</select></label><button className="button button-primary" type="submit"><Search size={16} /> Search availability</button></form>{loading && <LoadingSpinner label="Searching blood banks" />}{error && <p className="form-error">{error}</p>}{result && <div className="availability-result"><Check size={18} /><div><b>Current issueable stock for {group} · {component}</b>{result.length ? result.map((row) => <p key={`${row.blood_group}-${row.component_type}`}>{row.units} screened unit(s) available.</p>) : <p>No screened, unexpired stock is currently listed for this selection.</p>}</div></div>}<div className="blood-grid page-blood-grid">{groups.map((g) => <BloodGroupCard key={g} group={g} onSelect={setGroup} />)}</div><p className="clinical-note"><ShieldCheck size={15} /> Search results are informational only. A qualified professional must confirm compatibility and availability.</p></SimplePage>
}

function AuthPage({ register = false }) {
  const navigate = useNavigate()
  const [form, setForm] = useState({
    full_name: '', email: '', phone: '', password: '', confirm_password: '',
    role: 'donor', blood_group: '', hospital_name: '', registration_number: '',
    contact_person: '', address: '', city: '',
  })
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  function update(e) { setForm((current) => ({ ...current, [e.target.name]: e.target.value })) }
  async function submit(e) {
    e.preventDefault()
    setError('')
    setMessage('')
    if (register && form.password !== form.confirm_password) {
      setError('Your passwords don’t match.')
      return
    }
    setLoading(true)
    try {
      if (register) {
        const details = {
          full_name: form.full_name,
          email: form.email,
          phone: form.phone,
          password: form.password,
          confirm_password: form.confirm_password,
          role: form.role,
        }
        if (form.role === 'donor') details.blood_group = form.blood_group
        if (form.role === 'hospital') {
          for (const field of ['hospital_name', 'registration_number', 'contact_person', 'address', 'city']) {
            details[field] = form[field]
          }
        }
        await signUp(details)
        setMessage(form.role === 'hospital'
          ? 'Your account is registered and awaiting hospital verification. Please log in to continue.'
          : 'Your account has been created. Please log in to continue.')
      } else {
        const result = await signIn({ email: form.email, password: form.password })
        navigate(`/app/${result.user?.role || form.role}`)
      }
    } catch (requestError) {
      const fieldError = Object.values(requestError.response?.data?.errors || {}).flat()[0]
      if (fieldError || requestError.response?.data?.message) {
        setError(fieldError || requestError.response.data.message)
      } else if (requestError.response) {
        setError(`Registration failed with HTTP ${requestError.response.status}.`)
      } else if (requestError.isAxiosError && ['ECONNABORTED', 'ETIMEDOUT'].includes(requestError.code)) {
        setError(`The account service at ${API_BASE_URL} timed out. Check that Flask is running.`)
      } else if (requestError.isAxiosError) {
        setError(`No response from ${API_BASE_URL}. Check the Flask server and its CORS setting for http://localhost:5173.`)
      } else {
        setError('An unexpected error occurred while creating the account.')
      }
    } finally {
      setLoading(false)
    }
  }
  return <div className="auth-page">
    <div className="auth-side"><Brand light /><div className="auth-art"><div className="auth-art-drop"><Droplet size={100} fill="currentColor" /></div><span className="auth-orbit auth-orbit-a" /><span className="auth-orbit auth-orbit-b" /></div><div className="auth-quote"><Heart size={18} fill="currentColor" /><p>“A generous heart is the most powerful thing in the world.”</p><span>THE GOODLINK COMMUNITY</span></div></div>
    <div className="auth-main"><a className="auth-back" href="/">← Back to home</a><div className="auth-form-wrap">
      <span className="eyebrow-text">{register ? 'JOIN OUR COMMUNITY' : 'WELCOME BACK'}</span><h1>{register ? 'Start with a little good.' : 'Good to see you again.'}</h1><p>{register ? 'Create your account to connect with your community.' : 'Sign in to your GoodLink workspace.'}</p>
      <form onSubmit={submit} className="auth-form">
        {register && <>
          <label>Full name<input required name="full_name" value={form.full_name} onChange={update} placeholder="Your full name" autoComplete="name" /></label>
          <label>Phone number<input required name="phone" type="tel" value={form.phone} onChange={update} placeholder="+1 (555) 000-0000" autoComplete="tel" /></label>
          <label>I’m joining as<select name="role" value={form.role} onChange={update}><option value="donor">Blood donor</option><option value="recipient">Recipient</option><option value="hospital">Hospital</option></select></label>
          {form.role === 'donor' && <label>Blood group<select required name="blood_group" value={form.blood_group} onChange={update}><option value="">Select blood group</option>{groups.map((blood) => <option key={blood}>{blood}</option>)}</select></label>}
          {form.role === 'hospital' && <>
            <label>Hospital name<input required name="hospital_name" value={form.hospital_name} onChange={update} /></label>
            <label>Registration number<input required name="registration_number" value={form.registration_number} onChange={update} /></label>
            <label>Contact person<input required name="contact_person" value={form.contact_person} onChange={update} /></label>
            <label>Address<input required name="address" value={form.address} onChange={update} /></label>
            <label>City<input required name="city" value={form.city} onChange={update} /></label>
          </>}
        </>}
        <label>Email address<input required type="email" name="email" value={form.email} onChange={update} placeholder="you@example.com" autoComplete="email" /></label>
        <label>Password<input required type="password" name="password" value={form.password} onChange={update} placeholder="At least 8 characters" minLength="8" autoComplete={register ? 'new-password' : 'current-password'} /></label>
        {register && <label>Confirm password<input required type="password" name="confirm_password" value={form.confirm_password} onChange={update} placeholder="Enter your password again" minLength="8" autoComplete="new-password" /></label>}
        <button className="button button-primary auth-submit" disabled={loading}>{loading ? 'Please wait…' : register ? 'Create your account' : 'Log in'} <ArrowRight size={16} /></button>
        {error && <p className="form-error" role="alert">{error}</p>}{message && <p className="form-success" role="status">{message}</p>}
      </form>
      <p className="auth-switch">{register ? 'Already part of GoodLink?' : 'New to GoodLink?'} <a href={register ? '/login' : '/register'}>{register ? 'Log in' : 'Create an account'}</a></p><p className="auth-legal">By continuing, you agree to our Terms of Service and Privacy Policy.</p>
    </div></div>
  </div>
}

function DashboardLayout({ role, children }) {
  const [menuOpen, setMenuOpen] = useState(false)
  const [profile, setProfile] = useState(null)
  const [profileError, setProfileError] = useState('')
  const labels = { admin: 'Admin workspace', donor: 'Donor workspace', recipient: 'Recipient workspace', hospital: 'Hospital workspace' }
  useEffect(() => {
    getProfile().then(setProfile).catch((requestError) => {
      setProfileError(requestError.response?.data?.message || 'Could not load your profile.')
    })
  }, [])
  const name = profile?.hospital?.hospital_name || profile?.full_name || 'Account'
  const roleLabel = role === 'admin' ? 'Administrator' : role === 'donor' ? 'Blood donor' : role === 'hospital' ? 'Hospital' : 'Recipient'
  const initials = name.split(/\s+/).slice(0, 2).map((part) => part[0]).join('').toUpperCase()
  return <div className="dashboard-shell"><button className="dashboard-mobile-menu" onClick={() => setMenuOpen(!menuOpen)} aria-label="Toggle dashboard menu">{menuOpen ? <X /> : <Menu />}</button><div className={menuOpen ? 'dashboard-sidebar-wrap sidebar-visible' : 'dashboard-sidebar-wrap'}><Sidebar role={role} /></div><div className="dashboard-main"><header className="dashboard-topbar"><div className="dashboard-breadcrumb">{labels[role]} <span>/</span> <b>Overview</b></div><div className="dashboard-top-actions"><ThemeToggle /><button className="icon-button" aria-label="Notifications"><Bell size={18} /><i /></button><div className="user-chip"><span className="user-avatar">{getProfilePhotoUrl(profile?.profile_photo) ? <img src={getProfilePhotoUrl(profile.profile_photo)} alt="" /> : initials || 'U'}</span><div><b>{name}</b><small>{roleLabel}</small></div><ChevronDown size={14} /></div></div></header><main className="dashboard-content">{profileError && <p className="api-notice">{profileError}</p>}{children}</main></div></div>
}

function Dashboard({ role }) {
  const [dashboard, setDashboard] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  async function refresh() {
    setLoading(true)
    setError('')
    try { setDashboard(await getDashboard(role)) }
    catch (requestError) { setError(requestError.response?.data?.message || 'Dashboard data could not be loaded.') }
    finally { setLoading(false) }
  }
  useEffect(() => { refresh() }, [role])
  const isAdmin = role === 'admin'
  const title = role === 'admin' ? 'Administration overview' : role === 'donor' ? 'Your donor dashboard' : role === 'hospital' ? dashboard?.hospital_name || 'Hospital dashboard' : 'Recipient dashboard'
  const requestPath = `/app/${role}/request`
  const stockRows = dashboard?.blood_group_distribution || []
  const maxStock = Math.max(1, ...stockRows.map((row) => row.units))
  return <DashboardLayout role={role}>
    <div className="dashboard-welcome"><div><span className="eyebrow-text">{role === 'hospital' && dashboard?.verification_status ? `HOSPITAL ${dashboard.verification_status.toUpperCase()}` : 'LIVE ACCOUNT DATA'}</span><h1>{title} <span>✦</span></h1><p>{isAdmin ? 'Live totals and activity from the blood-bank database.' : role === 'donor' ? 'Your donations and upcoming appointments from your account.' : 'Manage requests and review their current status.'}</p></div><div className="dashboard-welcome-actions"><button className="button button-outline button-small" onClick={refresh}><Activity size={15} /> Refresh data</button>{role === 'recipient' && <a className="button button-primary button-small" href={requestPath}>New blood request <ArrowRight size={15} /></a>}{role === 'hospital' && <a className="button button-primary button-small" href="/app/hospital/requests">View requests <ArrowRight size={15} /></a>}{role === 'donor' && <a className="button button-primary button-small" href="/app/donor/appointments">Book an appointment <ArrowRight size={15} /></a>}</div></div>
    {loading && <LoadingSpinner label="Loading dashboard" />}{error && <div className="api-notice">{error}</div>}
    {isAdmin && dashboard && <>
      <div className="metric-grid"><DashboardCard label="Registered users" value={dashboard.total_users} change="Database total" icon={Users} /><DashboardCard label="Registered donors" value={dashboard.total_donors} change="Database total" icon={HeartHandshake} tone="green" /><DashboardCard label="Recipients" value={dashboard.total_recipients} change="Database total" icon={Heart} tone="blue" /><DashboardCard label="Hospitals" value={dashboard.total_hospitals} change="Database total" icon={Warehouse} tone="orange" /><DashboardCard label="Completed donations" value={dashboard.total_donations} change="Staff-approved" icon={Droplet} tone="green" /><DashboardCard label="Blood requests" value={dashboard.total_requests} change="All statuses" icon={Activity} tone="blue" /><DashboardCard label="Pending requests" value={dashboard.pending_requests} change="Awaiting review" icon={Clock3} tone="orange" /><DashboardCard label="Issueable blood units" value={dashboard.total_units} change="Screened and unexpired" icon={Droplet} /></div>
      <div className="dashboard-chart-grid"><ChartCard title="Donation activity" subtitle="Recorded donations over the last six months" data={dashboard.monthly_donations || []} /><section className="blood-stock-card"><div className="section-card-heading"><div><h3>Issueable stock by component</h3><p>Only screened, available inventory</p></div><a href="/app/admin/inventory">View all ↗</a></div><div className="stock-list">{stockRows.length ? stockRows.map((row) => <div className="stock-row" key={`${row.blood_group}-${row.component_type}`}><span>{row.blood_group} · {row.component_type}</span><div className="stock-track"><i style={{ width: `${(row.units / maxStock) * 100}%` }} /></div><b>{row.units}</b><small>units</small></div>) : <p>No issueable inventory is currently listed.</p>}</div></section></div>
      <div className="dashboard-lower-grid"><section className="table-card"><div className="section-card-heading"><div><h3>Recent blood requests</h3><p>Latest records from the database</p></div><a href="/app/admin/requests">View all ↗</a></div><div className="table-scroll"><table><thead><tr><th>REQUEST</th><th>HOSPITAL</th><th>BLOOD TYPE</th><th>STATUS</th></tr></thead><tbody>{dashboard.recent_requests?.length ? dashboard.recent_requests.map((request) => <tr key={request.id}><td><b>{request.reference}</b><small>{request.created_at?.slice(0, 10)}</small></td><td>{request.hospital_name}</td><td><span className="table-blood">{request.blood_group}</span></td><td><StatusBadge>{request.status}</StatusBadge></td></tr>) : <tr><td colSpan="4">No blood requests have been recorded.</td></tr>}</tbody></table></div></section><section className="appointments-card"><div className="section-card-heading"><div><h3>Appointments today</h3><p>Scheduled donor visits</p></div><CalendarDays size={18} /></div>{dashboard.appointments_today?.length ? dashboard.appointments_today.map((appointment) => <div className="appointment-row" key={appointment.id}><span className="person-avatar">{appointment.donor_name.slice(0, 1)}</span><div><b>{appointment.donor_name}</b><small><Clock3 size={12} /> {appointment.time}</small></div><span className="table-blood">{appointment.blood_group}</span></div>) : <p>No appointments are scheduled today.</p>}</section></div>
      <div className="dashboard-alert-grid"><section className="table-card"><div className="section-card-heading"><div><h3>Low-stock alerts</h3><p>Issueable stock at or below the configured threshold</p></div><Activity size={18} /></div>{dashboard.low_stock_alerts?.length ? dashboard.low_stock_alerts.map((row) => <div className="alert-row" key={`${row.blood_group}-${row.component_type}`}><b>{row.blood_group} · {row.component_type}</b><span>{row.units} unit(s) · threshold {row.threshold}</span></div>) : <p>No low-stock alerts.</p>}</section><section className="table-card"><div className="section-card-heading"><div><h3>Expiring within 7 days</h3><p>Review and handle according to blood-bank procedures</p></div><CalendarDays size={18} /></div>{dashboard.expiring_batches?.length ? dashboard.expiring_batches.map((batch) => <div className="alert-row" key={batch.id}><b>{batch.batch_id} · {batch.blood_group}</b><span>{batch.component_type} · {batch.units} unit(s) · expires {batch.expiry_date}</span></div>) : <p>No near-expiry batches.</p>}</section></div>
    </>}
    {role === 'donor' && dashboard && <>
      <div className="metric-grid donor-metrics"><DashboardCard label="Approved donations" value={dashboard.donations} change="From your verified history" icon={Heart} /><DashboardCard label="Blood group" value={dashboard.blood_group || 'Not set'} change="From your donor profile" icon={Droplet} tone="green" /><DashboardCard label="Next appointment" value={dashboard.next_appointment || 'Not booked'} change="Upcoming appointment" icon={CalendarDays} tone="blue" /></div>
      <div className="dashboard-chart-grid"><section className="donor-journey-card"><span className="eyebrow-text">YOUR DONOR JOURNEY</span><h2>Donation history</h2><p>Records entered and reviewed by blood-bank staff.</p><div className="journey-timeline">{dashboard.donation_history?.length ? dashboard.donation_history.map((item) => <div className="journey-event" key={item.id}><i /><div><small>{item.donation_date}</small><b>{item.component}</b><span>{item.location} · {item.status}</span></div><Check size={16} /></div>) : <p>No donation history is recorded yet.</p>}</div></section><section className="eligibility-card"><div className="eligibility-icon"><ShieldCheck size={23} /></div><span className="eyebrow-text">DONATION READINESS</span><h3>Check in with our team.</h3><p>Only qualified blood-bank professionals can determine whether you’re eligible to donate.</p><a href="/app/donor/appointments">Schedule a visit <ArrowRight size={15} /></a></section></div>
    </>}
    {(role === 'recipient' || role === 'hospital') && dashboard && <>
      <div className="metric-grid"><DashboardCard label="Active requests" value={dashboard.active_requests} change="Pending, under review, or approved" icon={Activity} /><DashboardCard label="Requests fulfilled" value={dashboard.fulfilled_requests} change="Completed requests" icon={Check} tone="green" /><DashboardCard label="Total requests" value={dashboard.total_requests} change="All statuses" icon={Heart} tone="blue" /></div>
      <section className="request-empty-card"><div className="empty-icon"><Droplet size={28} /></div><span className="eyebrow-text">REQUEST MANAGEMENT</span><h2>Find a match for your patient.</h2><p>Search availability by blood group and component, then submit a request for qualified staff review.</p><a className="button button-primary" href={requestPath}>Start a blood request <ArrowRight size={16} /></a><div className="safety-inline"><ShieldCheck size={15} /> Compatibility and crossmatching are determined by qualified professionals.</div></section>
    </>}
  </DashboardLayout>
}

function DashboardDetail({ role, section }) {
  const title = section === 'inventory' ? 'Blood inventory' : section === 'requests' || section === 'request' ? 'Blood requests' : section === 'donations' ? 'Donations' : section === 'appointments' ? 'Appointments' : section === 'donors' ? 'Donor management' : section === 'recipients' ? 'Recipient management' : section === 'hospitals' ? 'Hospital management' : section === 'reports' ? 'Reports & analytics' : section === 'notifications' ? 'Notifications' : section === 'settings' ? 'Security settings' : 'Your profile'
  const isRequestForm = section === 'request' && (role === 'recipient' || role === 'hospital')
  const [hospitals, setHospitals] = useState([])
  const [profile, setProfile] = useState(null)
  const [requests, setRequests] = useState([])
  const [appointments, setAppointments] = useState([])
  const [donations, setDonations] = useState([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')

  useEffect(() => {
    if (isRequestForm) {
      const hospitalList = role === 'recipient' ? getVerifiedHospitals() : Promise.resolve([])
      Promise.all([getProfile(), hospitalList]).then(([userProfile, verifiedHospitals]) => {
        setProfile(userProfile)
        setHospitals(verifiedHospitals)
      }).catch((requestError) => {
        setError(requestError.response?.data?.message || 'Request form information could not be loaded.')
      })
    } else if (section === 'requests' && ['admin', 'recipient', 'hospital'].includes(role)) {
      setLoading(true)
      getRequests().then(setRequests).catch((requestError) => {
        setError(requestError.response?.data?.message || 'Request history could not be loaded.')
      }).finally(() => setLoading(false))
    } else if (section === 'appointments' && ['admin', 'donor'].includes(role)) {
      setLoading(true)
      getAppointments().then(setAppointments).catch((requestError) => {
        setError(requestError.response?.data?.message || 'Appointments could not be loaded.')
      }).finally(() => setLoading(false))
    } else if (section === 'donations' && role === 'donor') {
      setLoading(true)
      getDonations().then(setDonations).catch((requestError) => {
        setError(requestError.response?.data?.message || 'Your donation history could not be loaded.')
      }).finally(() => setLoading(false))
    }
  }, [isRequestForm, role, section])

  async function submitRequest(event) {
    event.preventDefault()
    setError('')
    setMessage('')
    const formElement = event.currentTarget
    const values = new FormData(formElement)
    const request = {
      hospital_id: role === 'hospital' ? profile?.hospital?.id : Number(values.get('hospital_id')),
      blood_group: values.get('blood_group'),
      component_type: values.get('component_type'),
      required_units: Number(values.get('required_units')),
      priority: values.get('priority'),
      patient_reference: values.get('patient_reference'),
    }
    setLoading(true)
    try {
      const created = await createBloodRequest(request)
      setMessage(`Request ${created.reference} submitted for review.`)
      formElement.reset()
    } catch (requestError) {
      setError(requestError.response?.data?.message || 'The blood request could not be submitted.')
    } finally {
      setLoading(false)
    }
  }

  async function reviewRequest(requestId, status) {
    setError('')
    setMessage('')
    setLoading(true)
    try {
      await updateRequestStatus(requestId, status)
      setRequests(await getRequests())
      setMessage(`Request status updated to ${status.replaceAll('_', ' ')}.`)
    } catch (requestError) {
      setError(requestError.response?.data?.message || 'The request status could not be updated.')
    } finally {
      setLoading(false)
    }
  }

  async function submitAppointment(event) {
    event.preventDefault()
    setError('')
    setMessage('')
    const formElement = event.currentTarget
    const values = new FormData(formElement)
    setLoading(true)
    try {
      const appointment = await createAppointment({
        appointment_date: values.get('appointment_date'),
        appointment_time: values.get('appointment_time'),
        donation_center: values.get('donation_center'),
      })
      setMessage(`Appointment request for ${appointment.appointment_date} submitted for confirmation.`)
      formElement.reset()
      setAppointments((current) => [...current, appointment])
    } catch (requestError) {
      setError(requestError.response?.data?.message || 'The appointment could not be booked.')
    } finally {
      setLoading(false)
    }
  }

  async function updateAppointmentStatus(appointmentId, status) {
    setError('')
    setMessage('')
    setLoading(true)
    try {
      await updateAppointment(appointmentId, { status })
      setAppointments(await getAppointments())
      setMessage(`Appointment ${status}.`)
    } catch (requestError) {
      setError(requestError.response?.data?.message || 'Appointment status could not be updated.')
    } finally {
      setLoading(false)
    }
  }

  return <DashboardLayout role={role}>
    <div className="dashboard-welcome"><div><span className="eyebrow-text">GOODLINK WORKSPACE</span><h1>{title}</h1><p>Manage your {title.toLowerCase()} with your GoodLink team.</p></div></div>
    {isRequestForm ? <form className="request-form" onSubmit={submitRequest}>
      <h2>Request blood</h2><p>Share the details and authorized staff will review your request.</p>
      {role === 'hospital' && profile?.hospital?.verification_status !== 'verified' && <p className="api-notice">Your hospital must be verified by an administrator before it can request blood.</p>}
      <div className="request-fields">
        <label>Blood group<select required name="blood_group" defaultValue=""><option value="">Select blood group</option>{groups.map((g) => <option key={g}>{g}</option>)}</select></label>
        <label>Blood component<select required name="component_type">{['Whole Blood', 'Packed Red Blood Cells', 'Platelets', 'Plasma'].map((c) => <option key={c}>{c}</option>)}</select></label>
        <label>Units required<input required name="required_units" type="number" min="1" max="1000" placeholder="e.g. 2" /></label>
        <label>Priority<select name="priority"><option value="routine">Routine</option><option value="urgent">Urgent</option><option value="emergency">Emergency</option></select></label>
        {role === 'recipient' && <label>Verified hospital<select required name="hospital_id" defaultValue=""><option value="">Choose a hospital</option>{hospitals.map((hospital) => <option key={hospital.id} value={hospital.id}>{hospital.hospital_name} · {hospital.city}</option>)}</select></label>}
        <label>Patient reference<input required name="patient_reference" maxLength="80" placeholder="Reference code only" /></label>
      </div>
      <div className="clinical-note"><ShieldCheck size={15} /> Do not enter patient names or sensitive medical details. Compatibility and crossmatching must be verified by qualified professionals.</div>
      {error && <p className="form-error" role="alert">{error}</p>}{message && <p className="form-success" role="status">{message}</p>}
      <button className="button button-primary" disabled={loading || (role === 'hospital' && profile?.hospital?.verification_status !== 'verified')}>{loading ? 'Submitting…' : 'Submit for review'} <ArrowRight size={16} /></button>
    </form> : section === 'requests' && ['admin', 'recipient', 'hospital'].includes(role) ? <section className="table-card"><div className="section-card-heading"><div><h3>{role === 'admin' ? 'Blood request review' : 'Request history'}</h3><p>{role === 'admin' ? 'Review submitted requests; approval does not release inventory.' : 'Live status from your account'}</p></div></div>{loading && <LoadingSpinner label="Loading requests" />}{error && <p className="form-error" role="alert">{error}</p>}{message && <p className="form-success" role="status">{message}</p>}{!loading && !requests.length && <p>No requests have been submitted.</p>}{requests.map((request) => <div className="appointment-row request-review-row" key={request.id}><div><b>{request.reference} · {request.blood_group} · {request.component_type}</b><small>{request.required_units} unit(s) · {request.hospital_name} · {request.priority}</small></div><StatusBadge>{request.status}</StatusBadge>{role === 'admin' && <div className="request-review-actions">{request.status === 'pending' && <button className="button button-outline button-small" disabled={loading} onClick={() => reviewRequest(request.id, 'under_review')}>Review</button>}{request.status === 'under_review' && <><button className="button button-outline button-small" disabled={loading} onClick={() => reviewRequest(request.id, 'approved')}>Approve</button><button className="button button-outline button-small" disabled={loading} onClick={() => reviewRequest(request.id, 'rejected')}>Reject</button></>}</div>}</div>)}</section> : section === 'donations' && role === 'donor' ? <section className="table-card"><div className="section-card-heading"><div><h3>Your donation history</h3><p>Verified donation records from the blood-bank database</p></div></div>{loading && <LoadingSpinner label="Loading donation history" />}{error && <p className="form-error" role="alert">{error}</p>}{!loading && !donations.length && <p>No donation history is recorded yet.</p>}{donations.map((donation) => <div className="appointment-row" key={donation.id}><div><b>{donation.donation_date} · {donation.component_type}</b><small>{donation.units} unit(s) · screening {donation.screening_status}</small></div><StatusBadge>{donation.approval_status}</StatusBadge></div>)}</section> : section === 'appointments' && role === 'donor' ? <><form className="request-form appointment-booking-form" onSubmit={submitAppointment}><h2>Request a donation appointment</h2><p>Your appointment will remain pending until confirmed by staff. Eligibility is assessed in person.</p><div className="request-fields"><label>Date<input required type="date" name="appointment_date" min={new Date(Date.now() - new Date().getTimezoneOffset() * 60000).toISOString().slice(0, 10)} /></label><label>Time<input required type="time" name="appointment_time" /></label><label>Donation center<input required name="donation_center" maxLength="160" placeholder="Choose or enter a center" /></label></div>{error && <p className="form-error" role="alert">{error}</p>}{message && <p className="form-success" role="status">{message}</p>}<button className="button button-primary" disabled={loading}>{loading ? 'Submitting…' : 'Request appointment'} <ArrowRight size={16} /></button></form><section className="table-card appointment-list"><div className="section-card-heading"><div><h3>Your appointments</h3><p>Appointment status from your account</p></div></div>{loading && <LoadingSpinner label="Loading appointments" />}{appointments.map((appointment) => <div className="appointment-row" key={appointment.id}><div><b>{appointment.appointment_date} · {appointment.appointment_time}</b><small>{appointment.donation_center}</small></div><StatusBadge>{appointment.status}</StatusBadge></div>)}{!loading && !appointments.length && <p>No appointments have been requested.</p>}</section></> : section === 'appointments' && role === 'admin' ? <section className="table-card"><div className="section-card-heading"><div><h3>Donor appointments</h3><p>Confirm or reject appointment requests. Medical eligibility remains a staff decision.</p></div></div>{loading && <LoadingSpinner label="Loading appointments" />}{error && <p className="form-error" role="alert">{error}</p>}{message && <p className="form-success" role="status">{message}</p>}{!loading && !appointments.length && <p>No appointments have been requested.</p>}{appointments.map((appointment) => <div className="appointment-row request-review-row" key={appointment.id}><div><b>{appointment.donor_name} · {appointment.blood_group}</b><small>{appointment.appointment_date} · {appointment.appointment_time} · {appointment.donation_center}</small></div><StatusBadge>{appointment.status}</StatusBadge>{appointment.status === 'pending' && <div className="request-review-actions"><button className="button button-outline button-small" disabled={loading} onClick={() => updateAppointmentStatus(appointment.id, 'confirmed')}>Confirm</button><button className="button button-outline button-small" disabled={loading} onClick={() => updateAppointmentStatus(appointment.id, 'rejected')}>Reject</button></div>}</div>)}</section> : section === 'notifications' ? <NotificationsPanel /> : section === 'reports' && role === 'admin' ? <ReportsPanel /> : section === 'profile' ? <ProfilePanel /> : section === 'settings' && role === 'admin' ? <SecuritySettingsPanel /> : role === 'admin' && ['donors', 'recipients', 'hospitals', 'inventory', 'donations'].includes(section) ? <AdminManagementPanel section={section} /> : <section className="dashboard-placeholder"><div className="empty-icon"><Sparkles size={25} /></div><h2>{title} at a glance</h2><p>No live management view is available for this section yet.</p><button className="button button-outline" onClick={() => window.location.assign('/app/' + role)}>Back to overview</button></section>}
  </DashboardLayout>
}

function App() {
  return <Routes><Route path="/" element={<Home />} /><Route path="/about" element={<InformationPage page="about" />} /><Route path="/process" element={<InformationPage page="process" />} /><Route path="/become-a-donor" element={<InformationPage page="become-a-donor" />} /><Route path="/contact" element={<InformationPage page="contact" />} /><Route path="/availability" element={<AvailabilityPage />} /><Route path="/nearby" element={<NearbyBloodBanks />} /><Route path="/login" element={<AuthPage />} /><Route path="/register" element={<AuthPage register />} /><Route path="/app/admin" element={<Dashboard role="admin" />} /><Route path="/app/donor" element={<Dashboard role="donor" />} /><Route path="/app/recipient" element={<Dashboard role="recipient" />} /><Route path="/app/hospital" element={<Dashboard role="hospital" />} /><Route path="/app/:role/:section" element={<DashboardDetailRoute />} /><Route path="*" element={<Navigate to="/" replace />} /></Routes>
}

function DashboardDetailRoute() {
  const { role: requestedRole, section } = useParams()
  const role = ['recipient', 'donor', 'hospital'].includes(requestedRole) ? requestedRole : 'admin'
  return <DashboardDetail role={role} section={section} />
}

export default App
