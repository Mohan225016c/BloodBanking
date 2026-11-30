import { useEffect, useState } from 'react'
import { Download, FileText, Printer, RefreshCw } from 'lucide-react'
import { getAdminReport } from '../services/api.js'
import LoadingSpinner from './LoadingSpinner.jsx'

function localDate(date) {
  const offset = date.getTimezoneOffset()
  return new Date(date.getTime() - offset * 60000).toISOString().slice(0, 10)
}

function csvCell(value) {
  return `"${String(value ?? '').replaceAll('"', '""')}"`
}

export default function ReportsPanel() {
  const today = new Date()
  const thirtyDaysAgo = new Date(today)
  thirtyDaysAgo.setDate(today.getDate() - 29)
  const [startDate, setStartDate] = useState(localDate(thirtyDaysAgo))
  const [endDate, setEndDate] = useState(localDate(today))
  const [report, setReport] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  async function loadReport(event) {
    event?.preventDefault()
    setError('')
    setLoading(true)
    try {
      setReport(await getAdminReport({ startDate, endDate }))
    } catch (requestError) {
      setReport(null)
      setError(requestError.response?.data?.message || 'Report data could not be loaded.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadReport()
  }, [])

  function downloadCsv() {
    if (!report) return
    const rows = [
      ['Blood bank activity report'],
      ['Start date', report.start_date],
      ['End date', report.end_date],
      ['Donations', report.donations],
      ['Blood requests', report.requests],
      [],
      ['Request status', 'Count'],
      ...(report.requests_by_status || []).map((item) => [item.status, item.count]),
    ]
    const csv = rows.map((row) => row.map(csvCell).join(',')).join('\r\n')
    const url = URL.createObjectURL(new Blob([`\uFEFF${csv}`], { type: 'text/csv;charset=utf-8' }))
    const link = document.createElement('a')
    link.href = url
    link.download = `blood-bank-report-${report.start_date}-to-${report.end_date}.csv`
    link.click()
    URL.revokeObjectURL(url)
  }

  return <section className="table-card report-panel">
    <div className="section-card-heading"><div><h3>Reports &amp; analytics</h3><p>Live totals from the database for the selected date range</p></div><FileText size={19} /></div>
    <form className="report-filters" onSubmit={loadReport}>
      <label>From<input type="date" value={startDate} max={endDate} onChange={(event) => setStartDate(event.target.value)} required /></label>
      <label>To<input type="date" value={endDate} min={startDate} max={localDate(today)} onChange={(event) => setEndDate(event.target.value)} required /></label>
      <button className="button button-primary button-small" type="submit" disabled={loading}><RefreshCw size={14} /> Generate report</button>
    </form>
    {loading && <LoadingSpinner label="Generating report" />}
    {error && <p className="form-error" role="alert">{error}</p>}
    {report && !loading && <div className="report-results">
      <div className="report-summary">
        <article><span>Donations recorded</span><strong>{report.donations}</strong></article>
        <article><span>Blood requests</span><strong>{report.requests}</strong></article>
      </div>
      <div className="section-card-heading"><div><h3>Requests by status</h3><p>{report.start_date} through {report.end_date}</p></div></div>
      {report.requests_by_status?.length ? <div className="table-scroll"><table><thead><tr><th>STATUS</th><th>REQUESTS</th></tr></thead><tbody>{report.requests_by_status.map((item) => <tr key={item.status}><td>{item.status.replaceAll('_', ' ')}</td><td>{item.count}</td></tr>)}</tbody></table></div> : <p>No requests were recorded in this period.</p>}
      <div className="report-actions"><button className="button button-outline button-small" onClick={downloadCsv}><Download size={14} /> Download CSV</button><button className="button button-outline button-small" onClick={() => window.print()}><Printer size={14} /> Print / Save PDF</button></div>
    </div>}
  </section>
}
