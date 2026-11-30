import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'

export default function ChartCard({ title, subtitle, data, color = '#e64141', dataKey = 'donations' }) {
  return <section className="chart-card"><div className="section-card-heading"><div><h3>{title}</h3><p>{subtitle}</p></div><button className="period-button">Last 6 months⌄</button></div><div className="chart-area"><ResponsiveContainer width="100%" height="100%"><BarChart data={data} margin={{ top: 8, right: 4, left: -22, bottom: 0 }}><CartesianGrid stroke="#eef0f3" vertical={false} /><XAxis dataKey="month" axisLine={false} tickLine={false} tick={{ fill: '#8b909b', fontSize: 11 }} /><YAxis axisLine={false} tickLine={false} tick={{ fill: '#8b909b', fontSize: 11 }} /><Tooltip cursor={{ fill: '#fff3f2' }} /><Bar dataKey={dataKey} fill={color} radius={[5, 5, 0, 0]} barSize={25} /></BarChart></ResponsiveContainer></div></section>
}
