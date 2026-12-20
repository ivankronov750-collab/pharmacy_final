import { Navigate, Outlet, useLocation } from 'react-router'
import { useAuth } from '../context/AuthContext.js'

// Маршрут-каркас: вошедшему показывает вложенную страницу, остальных отправляет на /login.
// Это только удобство интерфейса: настоящую защиту данных обеспечивает сервер (401 без токена).
function RequireAuth() {
  const { user, status } = useAuth()
  const location = useLocation()

  // Пока идёт проверка сохранённого токена, решать рано: иначе вошедший пользователь
  // при обновлении страницы на мгновение считался бы гостем.
  if (status === 'checking') {
    return <p className="empty">Проверяем вход…</p>
  }

  if (user === null) {
    return <Navigate to="/login" replace state={{ from: location.pathname }} />
  }

  return <Outlet />
}

export default RequireAuth
