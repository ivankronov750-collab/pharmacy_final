import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter } from 'react-router'
import AuthProvider from './context/AuthProvider.jsx'
import CatalogProvider from './context/CatalogProvider.jsx'
import CartProvider from './context/CartProvider.jsx'
import FavoritesProvider from './context/FavoritesProvider.jsx'
import NotificationsProvider from './context/NotificationsProvider.jsx'
import App from './App.jsx'

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <BrowserRouter>
      <AuthProvider>
        <CatalogProvider>
          <CartProvider>
            <FavoritesProvider>
              <NotificationsProvider>
                <App />
              </NotificationsProvider>
            </FavoritesProvider>
          </CartProvider>
        </CatalogProvider>
      </AuthProvider>
    </BrowserRouter>
  </StrictMode>,
)
