import { NavLink, Outlet } from 'react-router'

function StaffLayout() {
  return (
    <>
      <nav className="staff-nav" aria-label="Рабочее место">
        <strong>Рабочее место</strong>
        <NavLink to="/staff/orders">Заказы</NavLink>
        <NavLink to="/staff/products" end>
          Препараты
        </NavLink>
        <NavLink to="/staff/products/new">Новый препарат</NavLink>
      </nav>
      <Outlet />
    </>
  )
}

export default StaffLayout
