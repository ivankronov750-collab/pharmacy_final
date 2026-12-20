import { lazy } from 'react'
import { Navigate, Route, Routes } from 'react-router'
import Layout from './components/Layout.jsx'
import RequireAuth from './components/RequireAuth.jsx'
import RequireManager from './components/RequireManager.jsx'
import StaffLayout from './components/StaffLayout.jsx'
import CartPage from './pages/CartPage.jsx'
import CatalogPage from './pages/CatalogPage.jsx'
import LoginPage from './pages/LoginPage.jsx'
import NotFoundPage from './pages/NotFoundPage.jsx'
import ProductPage from './pages/ProductPage.jsx'
import RegisterPage from './pages/RegisterPage.jsx'
import './App.css'

// Расширение Р6: страницы, нужные не всем, загружаются отдельными файлами по требованию.
// Покупатель, который ни разу не открыл рабочее место персонала, не скачивает его код.
const CheckoutPage = lazy(() => import('./pages/CheckoutPage.jsx'))
const MyOrdersPage = lazy(() => import('./pages/MyOrdersPage.jsx'))
const OrderPage = lazy(() => import('./pages/OrderPage.jsx'))
const ProfilePage = lazy(() => import('./pages/ProfilePage.jsx'))
const FavoritesPage = lazy(() => import('./pages/FavoritesPage.jsx'))
const NotificationsPage = lazy(() => import('./pages/NotificationsPage.jsx'))
const StaffOrdersPage = lazy(() => import('./pages/StaffOrdersPage.jsx'))
const StaffProductsPage = lazy(() => import('./pages/StaffProductsPage.jsx'))
const StaffProductFormPage = lazy(() => import('./pages/StaffProductFormPage.jsx'))

function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<CatalogPage />} />
        <Route path="products/:productId" element={<ProductPage />} />
        <Route path="cart" element={<CartPage />} />
        <Route path="login" element={<LoginPage />} />
        <Route path="register" element={<RegisterPage />} />

        <Route element={<RequireAuth />}>
          <Route path="checkout" element={<CheckoutPage />} />
          <Route path="orders" element={<MyOrdersPage />} />
          <Route path="orders/:orderId" element={<OrderPage />} />
          <Route path="favorites" element={<FavoritesPage />} />
          <Route path="notifications" element={<NotificationsPage />} />
          <Route path="profile" element={<ProfilePage />} />
        </Route>

        <Route path="staff" element={<RequireManager />}>
          <Route element={<StaffLayout />}>
            <Route index element={<Navigate to="orders" replace />} />
            <Route path="orders" element={<StaffOrdersPage />} />
            <Route path="products" element={<StaffProductsPage />} />
            <Route path="products/new" element={<StaffProductFormPage />} />
            <Route path="products/:productId/edit" element={<StaffProductFormPage />} />
          </Route>
        </Route>

        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  )
}

export default App
