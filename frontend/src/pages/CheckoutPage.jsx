import { useEffect, useState } from 'react'
import { Navigate, useNavigate } from 'react-router'
import { createOrder, fetchPickupPoints } from '../api.js'
import CheckoutForm from '../components/CheckoutForm.jsx'
import { useAuth } from '../context/AuthContext.js'
import { useCart } from '../context/CartContext.js'
import { splitErrors } from '../utils/errors.js'
import { useDocumentTitle } from '../hooks/useDocumentTitle.js'

// Имя поля в API -> имя поля в форме
const FIELD_MAP = {
  full_name: 'name',
  phone: 'phone',
  address: 'address',
  pickup_point: 'pickupPoint',
  comment: 'comment',
}

function CheckoutPage() {
  useDocumentTitle('Оформление заказа')
  const { user } = useAuth()
  const { lines, total, hasPrescription, status, error, retry, clearCart } = useCart()
  const navigate = useNavigate()
  const [pickupPoints, setPickupPoints] = useState(null)
  const [pointsError, setPointsError] = useState(null)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [submitError, setSubmitError] = useState(null)
  const [serverErrors, setServerErrors] = useState({})
  const [placedOrderId, setPlacedOrderId] = useState(null)

  useEffect(() => {
    let ignore = false
    fetchPickupPoints()
      .then((data) => {
        if (!ignore) {
          setPickupPoints(data)
        }
      })
      .catch((error) => {
        if (!ignore) {
          setPointsError(error.message)
        }
      })
    return () => {
      ignore = true
    }
  }, [])

  async function placeOrder(customer) {
    setIsSubmitting(true)
    setSubmitError(null)
    setServerErrors({})
    try {
      const order = await createOrder({
        delivery_method: customer.delivery,
        pickup_point: customer.delivery === 'pickup' ? Number(customer.pickupPoint) : null,
        full_name: customer.name,
        phone: customer.phone,
        address: customer.delivery === 'delivery' ? customer.address : '',
        comment: customer.comment,
        // Только препарат и количество: цену и название сервер возьмёт из базы
        items: lines.map((line) => ({ product_id: line.productId, quantity: line.quantity })),
      })
      setPlacedOrderId(order.id)
      clearCart()
    } catch (error) {
      const { fields, message } = splitErrors(error, FIELD_MAP)
      setServerErrors(fields)
      setSubmitError(message)
      setIsSubmitting(false)
    }
  }

  if (placedOrderId !== null) {
    return <Navigate to={`/orders/${placedOrderId}`} replace state={{ justPlaced: true }} />
  }

  if (status === 'error') {
    return (
      <section className="details narrow">
        <p className="error">Не удалось загрузить корзину: {error}</p>
        <button type="button" onClick={retry}>
          Повторить
        </button>
      </section>
    )
  }

  if (pointsError) {
    return <p className="error">Не удалось загрузить пункты выдачи: {pointsError}</p>
  }

  if (status !== 'success' || pickupPoints === null) {
    return <p className="empty">Загрузка…</p>
  }

  if (lines.length === 0) {
    return <Navigate to="/cart" replace />
  }

  const initialName = [user.first_name, user.last_name].filter(Boolean).join(' ')

  return (
    <div className="narrow">
      <CheckoutForm
        total={total}
        pickupOnly={hasPrescription}
        pickupPoints={pickupPoints}
        initialValues={{ name: initialName, phone: user.phone ?? '' }}
        isSubmitting={isSubmitting}
        submitError={submitError}
        serverErrors={serverErrors}
        onClearServerError={(name) => setServerErrors((prev) => ({ ...prev, [name]: '' }))}
        onSubmit={placeOrder}
        onCancel={() => navigate('/cart')}
      />
    </div>
  )
}

export default CheckoutPage
