import { useEffect, useState } from 'react'
import { Link } from 'react-router'
import { fetchOrders } from '../api.js'
import { formatPrice } from '../utils/format.js'
import { useDocumentTitle } from '../hooks/useDocumentTitle.js'

const dateFormat = new Intl.DateTimeFormat('ru-RU', { dateStyle: 'medium', timeStyle: 'short' })

function MyOrdersPage() {
  useDocumentTitle('Мои заказы')
  const [orders, setOrders] = useState(null)
  const [error, setError] = useState(null)

  useEffect(() => {
    let ignore = false
    fetchOrders()
      .then((data) => {
        if (!ignore) {
          setOrders(data)
        }
      })
      .catch((error) => {
        if (!ignore) {
          setError(error.message)
        }
      })
    return () => {
      ignore = true
    }
  }, [])

  if (error) {
    return <p className="error">Не удалось загрузить заказы: {error}</p>
  }
  if (orders === null) {
    return <p className="empty">Загрузка…</p>
  }

  return (
    <section className="details">
      <h2>Мои заказы</h2>
      {orders.length === 0 ? (
        <p className="empty">
          Заказов пока нет. <Link to="/">Перейти в каталог</Link>
        </p>
      ) : (
        <table className="order-items">
          <tbody>
            {orders.map((order) => (
              <tr key={order.id}>
                <td>
                  <Link to={`/orders/${order.id}`}>Заказ №{order.id}</Link>
                </td>
                <td>{dateFormat.format(new Date(order.created_at))}</td>
                <td>{order.delivery_method_display}</td>
                <td>{order.status_display}</td>
                <td>{formatPrice(order.total_price)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  )
}

export default MyOrdersPage
