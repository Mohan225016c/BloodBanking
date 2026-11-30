import { useState } from 'react'
import { ArrowDown, MapPin, Menu, X } from 'lucide-react'
import { Link, NavLink } from 'react-router-dom'
import Brand from './Brand.jsx'
import ThemeToggle from './ThemeToggle.jsx'

const links = [
  ['Nearby blood banks', '/nearby'],
  ['Services', '/availability'],
  ['How it works', '/process'],
  ['Get involved', '/become-a-donor'],
  ['About', '/about'],
]

export default function Navbar() {
  const [open, setOpen] = useState(false)
  return (
    <header className="site-header">
      <div className="nav-wrap">
        <Brand />
        <button className="mobile-menu" onClick={() => setOpen(!open)} aria-label={open ? 'Close menu' : 'Open menu'}>
          {open ? <X size={21} /> : <Menu size={21} />}
        </button>
        <nav className={`main-nav${open ? ' nav-open' : ''}`}>
          {links.map(([label, path]) => <NavLink key={label} to={path} onClick={() => setOpen(false)}>{label === 'Nearby blood banks' && <MapPin size={13} />}{label}{label === 'Services' && <ArrowDown size={12} />}</NavLink>)}
          <Link className="nav-login" to="/login" onClick={() => setOpen(false)}>Log in</Link>
          <ThemeToggle />
          <Link className="button button-primary button-small" to="/register" onClick={() => setOpen(false)}>Donate blood <span>↗</span></Link>
          <Link className="button button-navy button-small" to="/availability" onClick={() => setOpen(false)}>Request blood</Link>
        </nav>
      </div>
    </header>
  )
}
