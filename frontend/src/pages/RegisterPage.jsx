import { useState } from 'react'
import { Link, Navigate, useLocation, useNavigate } from 'react-router'
import FieldError from '../components/FieldError.jsx'
import { useAuth } from '../context/AuthContext.js'
import { useDocumentTitle } from '../hooks/useDocumentTitle.js'
import { splitErrors } from '../utils/errors.js'

const initialForm = { username: '', email: '', password: '', password2: '' }

// Поля API и формы называются одинаково
const FIELD_MAP = { username: 'username', email: 'email', password: 'password' }

function validate(form) {
  const errors = {}
  if (form.username.trim() === '') {
    errors.username = 'Введите имя пользователя'
  }
  if (form.email !== '' && !/^\S+@\S+\.\S+$/.test(form.email)) {
    errors.email = 'Похоже, адрес почты введён неверно'
  }
  if (form.password.length < 8) {
    errors.password = 'Пароль должен быть не короче 8 символов'
  }
  if (form.password2 !== form.password) {
    errors.password2 = 'Пароли не совпадают'
  }
  return errors
}

function RegisterPage() {
  useDocumentTitle('Регистрация')
  const { user, register } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [form, setForm] = useState(initialForm)
  const [submitted, setSubmitted] = useState(false)
  const [serverErrors, setServerErrors] = useState({})
  const [error, setError] = useState(null)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const errors = validate(form)

  if (user !== null && !isSubmitting) {
    return <Navigate to="/" replace />
  }

  function handleChange(e) {
    const { name, value } = e.target
    setForm((prev) => ({ ...prev, [name]: value }))
    setServerErrors((prev) => ({ ...prev, [name]: '' }))
  }

  async function handleSubmit(e) {
    e.preventDefault()
    if (isSubmitting) {
      return
    }
    setSubmitted(true)
    if (Object.keys(errors).length > 0) {
      return
    }
    setIsSubmitting(true)
    setError(null)
    setServerErrors({})
    try {
      await register({
        username: form.username.trim(),
        email: form.email.trim(),
        password: form.password,
      })
      navigate(location.state?.from ?? '/', { replace: true })
    } catch (error) {
      // Ошибка каждого поля показывается под этим полем, введённые данные остаются в форме
      const { fields, message } = splitErrors(error, FIELD_MAP)
      setServerErrors(fields)
      setError(message)
      setIsSubmitting(false)
    }
  }

  function fieldError(name) {
    return <FieldError message={(submitted && errors[name]) || serverErrors[name]} />
  }

  return (
    <form className="checkout narrow" onSubmit={handleSubmit} noValidate>
      <h2>Регистрация</h2>
      <label>
        Имя пользователя
        <input
          name="username"
          autoComplete="username"
          value={form.username}
          onChange={handleChange}
        />
      </label>
      {fieldError('username')}
      <label>
        Электронная почта
        <input name="email" type="email" value={form.email} onChange={handleChange} />
      </label>
      {fieldError('email')}
      <label>
        Пароль
        <input
          name="password"
          type="password"
          autoComplete="new-password"
          value={form.password}
          onChange={handleChange}
        />
      </label>
      {fieldError('password')}
      <label>
        Пароль ещё раз
        <input
          name="password2"
          type="password"
          autoComplete="new-password"
          value={form.password2}
          onChange={handleChange}
        />
      </label>
      {fieldError('password2')}
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      <div className="cart-actions">
        <button type="submit" disabled={isSubmitting}>
          {isSubmitting ? 'Регистрируем…' : 'Зарегистрироваться'}
        </button>
      </div>
      <p>
        Уже есть учётная запись?{' '}
        <Link to="/login" state={location.state}>
          Войти
        </Link>
      </p>
    </form>
  )
}

export default RegisterPage
