import { useState } from 'react'
import { formatPrice } from '../utils/format.js'
import FieldError from './FieldError.jsx'

function validate(form, delivery) {
  const errors = {}
  if (form.name.trim().length < 2) {
    errors.name = 'Укажите имя'
  }
  if (form.phone.replace(/\D/g, '').length !== 11) {
    errors.phone = 'Номер телефона должен содержать 11 цифр'
  }
  if (delivery === 'delivery' && form.address.trim() === '') {
    errors.address = 'Укажите адрес доставки'
  }
  if (delivery === 'pickup' && form.pickupPoint === '') {
    errors.pickupPoint = 'Выберите пункт выдачи'
  }
  if (!form.agree) {
    errors.agree = 'Нужно согласие на обработку персональных данных'
  }
  return errors
}

function CheckoutForm({
  total,
  pickupOnly,
  pickupPoints,
  initialValues,
  isSubmitting,
  submitError,
  serverErrors,
  onClearServerError,
  onSubmit,
  onCancel,
}) {
  const [form, setForm] = useState(() => ({
    name: initialValues.name,
    phone: initialValues.phone,
    delivery: 'delivery',
    address: '',
    pickupPoint: '',
    comment: '',
    agree: false,
  }))
  const [submitted, setSubmitted] = useState(false)

  // Рецептурный препарат в корзине: доставка недоступна, способ получения один — самовывоз.
  const delivery = pickupOnly ? 'pickup' : form.delivery
  const errors = validate(form, delivery)
  const hasErrors = Object.keys(errors).length > 0

  function handleChange(e) {
    const { name, value, type, checked } = e.target
    setForm((prev) => ({ ...prev, [name]: type === 'checkbox' ? checked : value }))
    onClearServerError(name)
  }

  function handleSubmit(e) {
    e.preventDefault()
    setSubmitted(true)
    if (hasErrors) {
      return
    }
    onSubmit({ ...form, delivery })
  }

  // Ошибка браузера (после первой попытки отправки) или ошибка, пришедшая с сервера
  function fieldError(field) {
    return <FieldError message={(submitted && errors[field]) || serverErrors[field]} />
  }

  return (
    <form className="checkout" onSubmit={handleSubmit} noValidate>
      <h2>Оформление заказа</h2>

      <label>
        Имя *
        <input name="name" value={form.name} onChange={handleChange} />
      </label>
      {fieldError('name')}

      <label>
        Телефон *
        <input
          name="phone"
          type="tel"
          placeholder="+7 900 123-45-67"
          value={form.phone}
          onChange={handleChange}
        />
      </label>
      {fieldError('phone')}

      <fieldset>
        <legend>Способ получения</legend>
        <label className="inline">
          <input
            type="radio"
            name="delivery"
            value="delivery"
            checked={delivery === 'delivery'}
            disabled={pickupOnly}
            onChange={handleChange}
          />
          Доставка
        </label>
        <label className="inline">
          <input
            type="radio"
            name="delivery"
            value="pickup"
            checked={delivery === 'pickup'}
            onChange={handleChange}
          />
          Самовывоз из пункта выдачи
        </label>
        {pickupOnly && (
          <p className="warning">
            В заказе рецептурный препарат: доставка недоступна, выберите самовывоз.
          </p>
        )}
      </fieldset>

      {delivery === 'delivery' ? (
        <>
          <label>
            Адрес доставки *
            <input name="address" value={form.address} onChange={handleChange} />
          </label>
          {fieldError('address')}
        </>
      ) : (
        <>
          <label>
            Пункт выдачи *
            <select name="pickupPoint" value={form.pickupPoint} onChange={handleChange}>
              <option value="">— не выбран —</option>
              {pickupPoints.map((point) => (
                <option key={point.id} value={point.id}>
                  {point.name}, {point.address} ({point.working_hours})
                </option>
              ))}
            </select>
          </label>
          {fieldError('pickupPoint')}
        </>
      )}

      <label>
        Комментарий к заказу
        <textarea name="comment" rows={3} value={form.comment} onChange={handleChange} />
      </label>
      {fieldError('comment')}

      <label className="inline">
        <input type="checkbox" name="agree" checked={form.agree} onChange={handleChange} />
        Согласен на обработку персональных данных *
      </label>
      {fieldError('agree')}

      <p className="cart-total">К оплате: {formatPrice(total)}</p>
      {submitError && <p className="error">Не удалось оформить заказ: {submitError}</p>}
      <div className="cart-actions">
        <button type="submit" disabled={isSubmitting || (submitted && hasErrors)}>
          {isSubmitting ? 'Отправляем…' : 'Подтвердить заказ'}
        </button>
        <button type="button" className="secondary" onClick={onCancel}>
          Назад
        </button>
      </div>
    </form>
  )
}

export default CheckoutForm
