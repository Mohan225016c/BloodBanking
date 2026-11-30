import { useState } from 'react'
import { Activity, Bell, CalendarDays, ChartNoAxesCombined, Droplets, HeartHandshake, LayoutDashboard, LogOut, Settings, Users, Warehouse } from 'lucide-react'
import { NavLink, useNavigate } from 'react-router-dom'
import Brand from './Brand.jsx'
import { signOut } from '../services/api.js'

const menus = {
  admin: [['Overview', '/app/admin', LayoutDashboard], ['Donors', '/app/admin/donors', Users], ['Recipients', '/app/admin/recipients', HeartHandshake], ['Blood inventory', '/app/admin/inventory', Droplets], ['Blood requests', '/app/admin/requests', Activity], ['Donations', '/app/admin/donations', HeartHandshake], ['Appointments', '/app/admin/appointments', CalendarDays], ['Hospitals', '/app/admin/hospitals', Warehouse], ['Reports', '/app/admin/reports', ChartNoAxesCombined], ['Notifications', '/app/admin/notifications', Bell], ['Settings', '/app/admin/settings', Settings]],
  donor: [['My overview', '/app/donor', LayoutDashboard], ['My donations', '/app/donor/donations', Droplets], ['Appointments', '/app/donor/appointments', CalendarDays], ['Notifications', '/app/donor/notifications', Bell], ['My profile', '/app/donor/profile', Settings]],
  recipient: [['My overview', '/app/recipient', LayoutDashboard], ['Request blood', '/app/recipient/request', Droplets], ['Request history', '/app/recipient/requests', Activity], ['Notifications', '/app/recipient/notifications', Bell], ['My profile', '/app/recipient/profile', Settings]],
  hospital: [['My overview', '/app/hospital', LayoutDashboard], ['Blood requests', '/app/hospital/requests', Activity], ['Notifications', '/app/hospital/notifications', Bell], ['Hospital profile', '/app/hospital/profile', Settings]],
}

export default function Sidebar({ role = 'admin' }) {
  const navigate = useNavigate()
  const [logoutError, setLogoutError] = useState('')
  const [loggingOut, setLoggingOut] = useState(false)

  async function handleLogout() {
    setLogoutError('')
    setLoggingOut(true)
    try {
      await signOut()
      navigate('/')
    } catch (error) {
      setLogoutError(error.response?.data?.message || 'Could not revoke your session. Check the backend connection and retry.')
    } finally {
      setLoggingOut(false)
    }
  }

  return <aside className="dashboard-sidebar"><Brand /><div className="sidebar-label">WORKSPACE</div><nav className="sidebar-nav">{menus[role].map(([label, href, Icon]) => <NavLink end={href === `/app/${role}`} to={href} key={href}><Icon size={17} /><span>{label}</span>{label === 'Blood requests' && <i className="sidebar-count">5</i>}</NavLink>)}</nav><div className="sidebar-help"><div className="help-heart">♡</div><strong>Here for you</strong><p>Our team is here to help, any time of day.</p><button onClick={() => navigate('/contact')}>Contact support →</button></div>{logoutError && <p className="form-error" role="alert">{logoutError}</p>}<button className="sidebar-logout" disabled={loggingOut} onClick={handleLogout}><LogOut size={17} /> {loggingOut ? 'Logging out…' : 'Log out'}</button></aside>
}
