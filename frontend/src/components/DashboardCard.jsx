import { ArrowUpRight } from 'lucide-react'

export default function DashboardCard({ label, value, change, icon: Icon, tone = 'red' }) {
  return <article className="metric-card"><div className={`metric-icon metric-${tone}`}><Icon size={19} /></div><div className="metric-change"><ArrowUpRight size={13} /> {change}</div><p>{label}</p><strong>{value}</strong></article>
}
