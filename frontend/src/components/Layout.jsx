import { Suspense } from 'react'
import { Outlet, useLocation } from 'react-router'
import { useFavorites } from '../context/FavoritesContext.js'
import ErrorBoundary from './ErrorBoundary.jsx'
import Footer from './Footer.jsx'
import Header from './Header.jsx'
import Toast from './Toast.jsx'

function Layout() {
  const location = useLocation()
  const { notice, clearNotice } = useFavorites()

  return (
    <>
      <a href="#content" className="skip-link">
        К содержимому
      </a>
      <Header />
      <main className="page" id="content">
        {/* key: при переходе на другой адрес граница ошибок сбрасывается */}
        <ErrorBoundary key={location.pathname}>
          {/* Suspense показывает заглушку, пока подгружается код «ленивой» страницы */}
          <Suspense fallback={<p className="empty">Загрузка…</p>}>
            <Outlet />
          </Suspense>
        </ErrorBoundary>
      </main>
      <Toast message={notice} onClose={clearNotice} />
      <Footer shopName="Аптека" year={new Date().getFullYear()} />
    </>
  )
}

export default Layout
