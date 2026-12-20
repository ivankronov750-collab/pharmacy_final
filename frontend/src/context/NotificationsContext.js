import { createContext, useContext } from 'react'

export const NotificationsContext = createContext(null)

export function useNotifications() {
  const context = useContext(NotificationsContext)
  if (context === null) {
    throw new Error('useNotifications можно вызывать только внутри NotificationsProvider')
  }
  return context
}
