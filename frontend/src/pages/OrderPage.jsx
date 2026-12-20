import { useEffect, useState } from 'react'
import { Link, useLocation, useParams } from 'react-router'
import { cancelOrder, fetchOrder } from '../api.js'
import { useDocumentTitle } from '../hooks/useDocumentTitle.js'
import { formatPrice } from '../utils/format.js'

const dateFormat = new Intl.DateTimeFormat('ru-RU', { dateStyle: 'long', timeStyle: 'short' })

function OrderPage() {
  const { orderId } = useParams()
  const location = useLocation()
  const [result, setResult] = useState({ orderId: null, order: null, error: null })
  const [isCancelling, setIsCancelling] = useState(false)
  const [cancelError, setCancelError] = useState(null)

  useEffect(() => {
    let ignore = false

    fetchOrder(orderId)
      .then((order) => {
        if (!ignore) {
          setResult({ orderId, order, error: null })
        }
      })
      .catch((error) => {
        if (!ignore) {
          setResult({ orderId, order: null, error })
        }
      })

    return () => {
      ignore = true
    }
  }, [orderId])

  useDocumentTitle(`Заказ №${orderId}`)

  if (result.orderId !== orderId) {
    return <p className="empty">Загрузка…</p>
  }

  if (result.error) {
    return (
      <section className="details narrow">
        <h2>{result.error.status === 404 ? 'Заказ не найден' : 'Ошибка загрузки'}</h2>
        <Link to="/orders">← Мои заказы</Link>
      </section>
    )
  }

  const order = result.order

  async function handleCancel() {
    setIsCancelling(true)
    setCancelError(null)
    try {
      // Ответ — заказ с новым статусом: страница сразу его показывает
      const updated = await cancelOrder(order.id)
      setResult({ orderId, order: updated, error: null })
    } catch (error) {
      setCancelError(error.message)
    }
    setIsCancelling(false)
  }

  return (
    <section className="details narrow">
      {location.state?.justPlaced && (
        <p className="success">Спасибо, {order.full_name}! Заказ оформлен.</p>
      )}
      <h2>Заказ №{order.id}</h2>
      <p>
        {dateFormat.format(new Date(order.created_at))} · <b>{order.status_display}</b>
      </p>
      <p>
        {order.full_name}, {order.phone}
      </p>
      <p>
        {order.delivery_method_display}:{' '}
        {order.delivery_method === 'pickup' ? order.pickup_point_display : order.address}
      </p>
      {order.comment && <p>Комментарий: {order.comment}</p>}
      <table className="order-items">
        <tbody>
          {order.items.map((item) => (
            <tr key={item.product_id}>
              <td>{item.title}</td>
              <td>{item.quantity} шт.</td>
              <td>{formatPrice(item.price * item.quantity)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="cart-total">Итого: {formatPrice(order.total_price)}</p>
      {order.can_be_cancelled && (
        <div className="cart-actions">
          <button type="button" className="secondary" disabled={isCancelling} onClick={handleCancel}>
            {isCancelling ? 'Отменяем…' : 'Отменить заказ'}
          </button>
        </div>
      )}
      {cancelError && <p className="error">{cancelError}</p>}
      <Link to="/orders">← Мои заказы</Link>
    </section>
  )
}

export default OrderPage
