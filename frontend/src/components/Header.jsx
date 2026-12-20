import { Link, NavLink } from 'react-router'
import { useAuth } from '../context/AuthContext.js'
import { useCart } from '../context/CartContext.js'
import { useNotifications } from '../context/NotificationsContext.js'
import { formatPrice } from '../utils/format.js'
import ThemeToggle from './ThemeToggle.jsx'

function Header() {
  const { count, total } = useCart()
  const { user, logout } = useAuth()
  const { unread } = useNotifications()

  return (
    <header className="header">
      <Link to="/" className="brand">
        Аптека
      </Link>
      <nav className="nav" aria-label="Основная навигация">
        <NavLink to="/" end>
          Каталог
        </NavLink>
        <NavLink to="/cart">
          {count > 0 ? `Корзина: ${count} шт. на ${formatPrice(total)}` : 'Корзина'}
        </NavLink>
        {user ? (
          <>
            <NavLink to="/favorites">Избранное</NavLink>
            <NavLink to="/notifications">
              Уведомления
              {unread > 0 && (
                <span className="counter" aria-label={`Непрочитанных: ${unread}`}>
                  {unread}
                </span>
              )}
            </NavLink>
            <NavLink to="/orders">Мои заказы</NavLink>
            {user.is_manager && <NavLink to="/staff">Рабочее место</NavLink>}
            <NavLink to="/profile" className="nav-user">
              {user.username}
            </NavLink>
            <button type="button" className="nav-logout" onClick={logout}>
              Выйти
            </button>
          </>
        ) : (
          <NavLink to="/login">Войти</NavLink>
        )}
        <ThemeToggle />
      </nav>
    </header>
  )
}

export default Header
