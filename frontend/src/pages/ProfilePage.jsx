import { useState } from 'react'
import FieldError from '../components/FieldError.jsx'
import { useAuth } from '../context/AuthContext.js'
import { splitErrors } from '../utils/errors.js'
import { useDocumentTitle } from '../hooks/useDocumentTitle.js'

const FIELD_MAP = {
  first_name: 'first_name',
  last_name: 'last_name',
  email: 'email',
  phone: 'phone',
}

function ProfilePage() {
  useDocumentTitle('Профиль')
  const { user, updateProfile } = useAuth()
  const [form, setForm] = useState(() => ({
    first_name: user.first_name,
    last_name: user.last_name,
    email: user.email,
    phone: user.phone,
  }))
  const [fieldErrors, setFieldErrors] = useState({})
  const [error, setError] = useState(null)
  const [saved, setSaved] = useState(false)
  const [isSubmitting, setIsSubmitting] = useState(false)

  function handleChange(e) {
    const { name, value } = e.target
    setForm((prev) => ({ ...prev, [name]: value }))
    setFieldErrors((prev) => ({ ...prev, [name]: '' }))
    setSaved(false)
  }

  async function handleSubmit(e) {
    e.preventDefault()
    setIsSubmitting(true)
    setError(null)
    setFieldErrors({})
    setSaved(false)
    try {
      await updateProfile(form)
      setSaved(true)
    } catch (error) {
      const { fields, message } = splitErrors(error, FIELD_MAP)
      setFieldErrors(fields)
      setError(message)
    }
    setIsSubmitting(false)
  }

  return (
    <form className="checkout narrow" onSubmit={handleSubmit}>
      <h2>Профиль</h2>
      <p>
        Имя пользователя: <b>{user.username}</b>
      </p>
      <label>
        Имя
        <input name="first_name" value={form.first_name} onChange={handleChange} />
      </label>
      <FieldError message={fieldErrors.first_name} />
      <label>
        Фамилия
        <input name="last_name" value={form.last_name} onChange={handleChange} />
      </label>
      <FieldError message={fieldErrors.last_name} />
      <label>
        Электронная почта
        <input name="email" type="email" value={form.email} onChange={handleChange} />
      </label>
      <FieldError message={fieldErrors.email} />
      <label>
        Телефон
        <input name="phone" type="tel" value={form.phone} onChange={handleChange} />
      </label>
      <FieldError message={fieldErrors.phone} />
      {error && <p className="error">{error}</p>}
      {saved && <p className="success">Профиль сохранён.</p>}
      <div className="cart-actions">
        <button type="submit" disabled={isSubmitting}>
          {isSubmitting ? 'Сохраняем…' : 'Сохранить'}
        </button>
      </div>
    </form>
  )
}

export default ProfilePage
