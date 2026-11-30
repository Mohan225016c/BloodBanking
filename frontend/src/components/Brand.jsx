import { Droplet } from 'lucide-react'
import { Link } from 'react-router-dom'

export default function Brand({ light = false }) {
  return (
    <Link className={`brand${light ? ' brand-light' : ''}`} to="/" aria-label="GoodLink home">
      <span className="brand-mark"><Droplet size={20} fill="currentColor" /></span>
      <span>good<span className="brand-accent">link</span><small> a life-saving network</small></span>
    </Link>
  )
}
