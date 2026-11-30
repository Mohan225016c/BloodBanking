import { ArrowUpRight, Droplet } from 'lucide-react'

export default function BloodGroupCard({ group, units, onSelect }) {
  return (
    <button className="blood-card" onClick={() => onSelect?.(group)}>
      <span className="blood-icon"><Droplet size={17} fill="currentColor" /></span>
      <span className="blood-group">{group}</span>
      <span className="blood-units">{units == null ? 'Check availability' : `${units} units available`}</span>
      <ArrowUpRight className="blood-arrow" size={16} />
    </button>
  )
}
