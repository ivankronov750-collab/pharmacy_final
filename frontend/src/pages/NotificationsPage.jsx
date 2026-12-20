import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router'
import {
  fetchNotifications,
  markAllNotificationsRead,
  markNotificationRead,
} from '../api.js'
import { useNotifications } from '../context/NotificationsContext.js'
import { useDocumentTitle } from '../hooks/useDocumentTitle.js'

const dateFormat = new Intl.DateTimeFormat('ru-RU', { dateStyle: 'medium', timeStyle: 'short' })

function NotificationsPage() {
  useDocumentTitle('Уведомления')
  const navigate = useNavigate()
  const { refresh } = useNotifications()
  const [state, setState] = useState({ items: null, count: 0, page: 1, error: null })
  const [busy, setBusy] = useState(false)
  const [actionError, setActionError] = useState(null)
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    let ignore = false
    fetchNotifications(1)
      .then((data) => {
        if (!ignore) {
          setState({ items: data.results, count: data.count, page: 1, error: null })
        }
      })
      .catch((error) => {
        if (!ignore) {
          setState({ items: null, count: 0, page: 1, error: error.message })
        }
      })
    return () => {
      ignore = true
    }
  }, [attempt])

  async function loadMore() {
    setBusy(true)
    setActionError(null)
    try {
      const data = await fetchNotifications(state.page + 1)
      setState((prev) => ({
        ...prev,
        items: [...prev.items, ...data.results],
        page: prev.page + 1,
      }))
    } catch (error) {
      setActionError(error.message)
    }
    setBusy(false)
  }

  async function markAllRead() {
    setBusy(true)
    setActionError(null)
    try {
      await markAllNotificationsRead()
      setState((prev) => ({
        ...prev,
        items: prev.items.map((item) => ({ ...item, is_read: true })),
      }))
      refresh()
    } catch (error) {
      setActionError(error.message)
    }
    setBusy(false)
  }

  async function open(item) {
    if (!item.is_read) {
      try {
        await markNotificationRead(item.id)
        setState((prev) => ({
          ...prev,
          items: prev.items.map((other) =>
            other.id === item.id ? { ...other, is_read: true } : other,
          ),
        }))
        refresh()
      } catch (error) {
        setActionError(error.message)
        return
      }
    }
    if (item.product_id) {
      navigate(`/products/${item.product_id}`)
    }
  }

  if (state.error) {
    return (
      <div role="alert">
        <p className="error">Не удалось загрузить уведомления: {state.error}</p>
        <button type="button" onClick={() => setAttempt((value) => value + 1)}>
          Повторить
        </button>
      </div>
    )
  }
  if (state.items === null) {
    return <p className="empty">Загрузка…</p>
  }

  const hasUnread = state.items.some((item) => !item.is_read)

  return (
    <section className="details narrow">
      <h2>Уведомления</h2>
      {state.items.length === 0 ? (
        <p className="empty">
          Уведомлений пока нет. Добавьте препарат в избранное — мы напишем, когда он снова
          появится в наличии.
        </p>
      ) : (
        <>
          <div className="cart-actions">
            <button type="button" className="secondary" disabled={busy || !hasUnread} onClick={markAllRead}>
              Прочитать все
            </button>
          </div>
          <ul className="notifications">
            {state.items.map((item) => (
              <li key={item.id} className={item.is_read ? 'read' : 'unread'}>
                <button type="button" className="notification" onClick={() => open(item)}>
                  <span>{item.text}</span>
                  <time dateTime={item.created_at}>{dateFormat.format(new Date(item.created_at))}</time>
                </button>
              </li>
            ))}
          </ul>
          {state.items.length < state.count && (
            <button type="button" className="secondary" disabled={busy} onClick={loadMore}>
              Показать ещё
            </button>
          )}
        </>
      )}
      {actionError && (
        <p className="error" role="alert">
          {actionError}
        </p>
      )}
    </section>
  )
}

export default NotificationsPage
