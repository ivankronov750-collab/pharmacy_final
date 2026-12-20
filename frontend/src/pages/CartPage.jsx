import { useNavigate } from 'react-router'
import Cart from '../components/Cart.jsx'
import { useCart } from '../context/CartContext.js'
import { useDocumentTitle } from '../hooks/useDocumentTitle.js'

function CartPage() {
  useDocumentTitle('Корзина')
  const cart = useCart()
  const navigate = useNavigate()

  if (cart.status === 'error') {
    return (
      <section className="details narrow">
        <p className="error">Не удалось загрузить корзину: {cart.error}</p>
        <button type="button" onClick={cart.retry}>
          Повторить
        </button>
      </section>
    )
  }

  if (cart.status === 'loading') {
    return <p className="empty">Загрузка корзины…</p>
  }

  return (
    <div className="narrow">
      <Cart
        lines={cart.lines}
        total={cart.total}
        hasPrescription={cart.hasPrescription}
        onChangeQuantity={cart.changeQuantity}
        onSetQuantity={cart.setQuantity}
        onRemove={cart.removeFromCart}
        onClear={cart.clearCart}
        onCheckout={() => navigate('/checkout')}
      />
    </div>
  )
}

export default CartPage
