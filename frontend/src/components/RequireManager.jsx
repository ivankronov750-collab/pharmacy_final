import { Navigate, Outlet, useLocation } from 'react-router'
import { useAuth } from '../context/AuthContext.js'
import ForbiddenPage from '../pages/ForbiddenPage.jsx'

// Рабочее место персонала: гостя отправляем на вход, покупателю показываем «нет доступа».
// Как и RequireAuth, это удобство интерфейса: настоящую проверку делает сервер (403).
function RequireManager() {
  const { user, status } = useAuth()
  const location = useLocation()

  if (status === 'checking') {
    return <p className="empty">Проверяем вход…</p>
  }
  if (user === null) {
    return <Navigate to="/login" replace state={{ from: location.pathname }} />
  }
  if (!user.is_manager) {
    return <ForbiddenPage />
  }
  return <Outlet />
}

export default RequireManager
