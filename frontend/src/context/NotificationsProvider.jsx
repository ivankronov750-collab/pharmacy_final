import { useCallback, useEffect, useState } from 'react'
import { fetchUnreadCount } from '../api.js'
import { useInterval } from '../hooks/useInterval.js'
import { useAuth } from './AuthContext.js'
import { NotificationsContext } from './NotificationsContext.js'

const POLL_INTERVAL = 30_000

function NotificationsProvider({ children }) {
  const { user } = useAuth()
  const userId = user?.id ?? null
  const [unread, setUnread] = useState(0)

  const refresh = useCallback(async () => {
    try {
      const data = await fetchUnreadCount()
      setUnread(data.count)
    } catch {
      // сеть или сервер недоступны: значок обновится при следующем опросе
    }
  }, [])

  // Счётчик при входе и затем каждые 30 секунд, пока вкладка видна
  useEffect(() => {
    if (userId !== null) {
      refresh()
    }
  }, [userId, refresh])

  useInterval(
    () => {
      if (document.visibilityState === 'visible') {
        refresh()
      }
    },
    userId === null ? null : POLL_INTERVAL,
  )

  // Вернулись на вкладку — не ждём очередного тика
  useEffect(() => {
    if (userId === null) {
      return
    }
    function handleVisibility() {
      if (document.visibilityState === 'visible') {
        refresh()
      }
    }
    document.addEventListener('visibilitychange', handleVisibility)
    return () => document.removeEventListener('visibilitychange', handleVisibility)
  }, [userId, refresh])

  const value = { unread: userId === null ? 0 : unread, setUnread, refresh }

  return <NotificationsContext.Provider value={value}>{children}</NotificationsContext.Provider>
}

export default NotificationsProvider
