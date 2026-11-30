import { useEffect, useState } from 'react'
import { Bell, Check, Circle, RefreshCw } from 'lucide-react'
import { getNotifications, markNotificationRead } from '../services/api.js'
import LoadingSpinner from './LoadingSpinner.jsx'

export default function NotificationsPanel() {
  const [notifications, setNotifications] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  async function loadNotifications() {
    setError('')
    setLoading(true)
    try {
      setNotifications(await getNotifications())
    } catch (requestError) {
      setError(requestError.response?.data?.message || 'Notifications could not be loaded.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadNotifications()
  }, [])

  async function markRead(notificationId) {
    setError('')
    try {
      const updated = await markNotificationRead(notificationId)
      setNotifications((current) => current.map((item) => item.id === notificationId ? updated : item))
    } catch (requestError) {
      setError(requestError.response?.data?.message || 'Notification could not be marked as read.')
    }
  }

  const unreadCount = notifications.filter((item) => !item.is_read).length

  return <section className="table-card notification-panel">
    <div className="section-card-heading"><div><h3>Notifications</h3><p>{unreadCount} unread · updates for your account</p></div><button className="button button-outline button-small" onClick={loadNotifications} disabled={loading}><RefreshCw size={14} /> Refresh</button></div>
    {loading && <LoadingSpinner label="Loading notifications" />}
    {error && <p className="form-error" role="alert">{error}</p>}
    {!loading && !error && !notifications.length && <div className="notification-empty"><Bell size={22} /><p>You’re all caught up. New account updates will appear here.</p></div>}
    {!loading && notifications.map((item) => <article className={item.is_read ? 'notification-row is-read' : 'notification-row'} key={item.id}>
      <span className="notification-mark">{item.is_read ? <Check size={15} /> : <Circle size={12} fill="currentColor" />}</span>
      <div className="notification-copy"><b>{item.title}</b><p>{item.message}</p><small>{item.created_at ? new Date(item.created_at).toLocaleString() : item.notification_type}</small></div>
      {!item.is_read && <button className="notification-action" onClick={() => markRead(item.id)}>Mark read</button>}
    </article>)}
  </section>
}
