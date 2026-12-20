import { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router'
import { changeOrderStatus, fetchStaffOrders } from '../api.js'
import Pagination from '../components/Pagination.jsx'
import { useDocumentTitle } from '../hooks/useDocumentTitle.js'
import { ORDER_STATUSES, STATUS_ACTIONS } from '../utils/catalog.js'
import { formatPrice } from '../utils/format.js'

const PAGE_SIZE = 10
const dateFormat = new Intl.DateTimeFormat('ru-RU', { dateStyle: 'medium', timeStyle: 'short' })

function StaffOrdersPage() {
  useDocumentTitle('Заказы — персонал')
  const [params, setParams] = useSearchParams()
  const status = params.get('status') ?? ''
  const page = Math.max(1, Number.parseInt(params.get('page') ?? '1', 10) || 1)
  const requestKey = `${status}|${page}`

  const [result, setResult] = useState({ key: null, data: null, error: null })
  const [attempt, setAttempt] = useState(0)
  // Результат смены статуса по заказам: { [id]: { busy, error } }
  const [rowState, setRowState] = useState({})

  useEffect(() => {
    let ignore = false
    fetchStaffOrders({ status, page: page > 1 ? page : '' })
      .then((data) => {
        if (!ignore) {
          setResult({ key: requestKey, data, error: null })
        }
      })
      .catch((error) => {
        if (!ignore) {
          setResult({ key: requestKey, data: null, error })
        }
      })
    return () => {
      ignore = true
    }
  }, [status, page, requestKey, attempt])

  function updateParams(changes) {
    const next = new URLSearchParams(params)
    for (const [name, value] of Object.entries({ page: '', ...changes })) {
      if (value === '' || value === null) {
        next.delete(name)
      } else {
        next.set(name, String(value))
      }
    }
    setParams(next)
  }

  async function handleStatus(order, newStatus) {
    if (rowState[order.id]?.busy) {
      return
    }
    setRowState((prev) => ({ ...prev, [order.id]: { busy: true, error: null } }))
    try {
      // Ответ — заказ с новым статусом и новым списком допустимых переходов
      const updated = await changeOrderStatus(order.id, newStatus)
      setResult((prev) => ({
        ...prev,
        data: {
          ...prev.data,
          results: prev.data.results.map((item) => (item.id === updated.id ? updated : item)),
        },
      }))
      setRowState((prev) => ({ ...prev, [order.id]: { busy: false, error: null } }))
    } catch (error) {
      // например, заказ уже изменил другой сотрудник: сервер вернёт 400 с пояснением
      setRowState((prev) => ({ ...prev, [order.id]: { busy: false, error: error.message } }))
    }
  }

  const isLoading = result.key !== requestKey
  let content
  if (isLoading) {
    content = <p className="empty">Загрузка…</p>
  } else if (result.error) {
    content = (
      <div role="alert">
        <p className="error">Не удалось загрузить заказы: {result.error.message}</p>
        <button type="button" onClick={() => setAttempt((value) => value + 1)}>
          Повторить
        </button>
      </div>
    )
  } else if (result.data.results.length === 0) {
    content = <p className="empty">Заказов с таким статусом нет.</p>
  } else {
    content = (
      <>
        <ul className="staff-orders">
          {result.data.results.map((order) => (
            <li key={order.id} className="card">
              <div className="staff-order-head">
                <strong>Заказ №{order.id}</strong>
                <span className={`status status-${order.status}`}>{order.status_display}</span>
                <span className="muted">{dateFormat.format(new Date(order.created_at))}</span>
              </div>
              <p>
                {order.full_name}, {order.phone} (логин: {order.customer})
              </p>
              <p>
                {order.delivery_method_display}:{' '}
                {order.delivery_method === 'pickup' ? order.pickup_point_display : order.address}
              </p>
              {order.comment && <p className="muted">Комментарий: {order.comment}</p>}
              <ul className="staff-items">
                {order.items.map((item) => (
                  <li key={item.product_id}>
                    {item.title} × {item.quantity}
                  </li>
                ))}
              </ul>
              <p className="cart-total">{formatPrice(order.total_price)}</p>
              <div className="cart-actions">
                {order.allowed_transitions.map((next) => (
                  <button
                    key={next}
                    type="button"
                    className={next === 'cancelled' ? 'secondary' : ''}
                    disabled={rowState[order.id]?.busy}
                    onClick={() => handleStatus(order, next)}
                  >
                    {STATUS_ACTIONS[next] ?? next}
                  </button>
                ))}
                {order.allowed_transitions.length === 0 && (
                  <span className="muted">Дальнейшие переходы недоступны</span>
                )}
              </div>
              {rowState[order.id]?.error && (
                <p className="error" role="alert">
                  {rowState[order.id].error}
                </p>
              )}
            </li>
          ))}
        </ul>
        <Pagination
          page={page}
          pages={Math.ceil(result.data.count / PAGE_SIZE)}
          onChange={(number) => updateParams({ page: number > 1 ? number : '' })}
        />
      </>
    )
  }

  return (
    <section>
      <h2>Заказы</h2>
      <div className="filters">
        <select
          aria-label="Статус заказа"
          value={status}
          onChange={(e) => updateParams({ status: e.target.value })}
        >
          <option value="">Все статусы</option>
          {ORDER_STATUSES.map((item) => (
            <option key={item.value} value={item.value}>
              {item.label}
            </option>
          ))}
        </select>
        {!isLoading && !result.error && <span className="found">Найдено: {result.data.count}</span>}
      </div>
      {content}
    </section>
  )
}

export default StaffOrdersPage
