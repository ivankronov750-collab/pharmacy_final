import { Link } from 'react-router'
import { formatPrice } from '../utils/format.js'

function Cart({
  lines,
  total,
  hasPrescription,
  onChangeQuantity,
  onSetQuantity,
  onRemove,
  onClear,
  onCheckout,
}) {
  if (lines.length === 0) {
    return (
      <section className="cart">
        <h2>Корзина</h2>
        <p className="empty">
          Корзина пуста. <Link to="/">Перейти в каталог</Link>
        </p>
      </section>
    )
  }

  return (
    <section className="cart">
      <h2>Корзина</h2>
      <ul className="cart-lines">
        {lines.map((line) => (
          <li key={line.productId} className="cart-line">
            <Link to={`/products/${line.productId}`} className="cart-title title-link">
              {line.product.title}
            </Link>
            <div className="cart-controls">
              <button type="button" onClick={() => onChangeQuantity(line.productId, -1)}>
                −
              </button>
              <input
                type="number"
                className="cart-qty"
                min="1"
                max={line.product.stock}
                value={line.quantity}
                aria-label={`Количество: ${line.product.title}`}
                onFocus={(e) => e.target.select()}
                onChange={(e) => onSetQuantity(line.productId, e.target.valueAsNumber)}
              />
              <button
                type="button"
                disabled={line.quantity >= line.product.stock}
                onClick={() => onChangeQuantity(line.productId, 1)}
              >
                +
              </button>
              <span className="cart-sum">{formatPrice(line.product.price * line.quantity)}</span>
              <button type="button" className="link" onClick={() => onRemove(line.productId)}>
                Удалить
              </button>
            </div>
          </li>
        ))}
      </ul>
      <p className="cart-total">Итого: {formatPrice(total)}</p>
      {hasPrescription && (
        <p className="warning">
          В корзине есть рецептурный препарат: доставка недоступна, заказ можно получить только
          самовывозом из пункта выдачи.
        </p>
      )}
      <div className="cart-actions">
        <button type="button" onClick={onCheckout}>
          Оформить заказ
        </button>
        <button type="button" className="secondary" onClick={onClear}>
          Очистить
        </button>
      </div>
    </section>
  )
}

export default Cart
