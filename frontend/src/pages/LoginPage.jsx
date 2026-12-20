import { useState } from 'react'
import { Link, Navigate, useLocation, useNavigate } from 'react-router'
import FieldError from '../components/FieldError.jsx'
import { useAuth } from '../context/AuthContext.js'
import { useDocumentTitle } from '../hooks/useDocumentTitle.js'

function validate(form) {
  const errors = {}
  if (form.username.trim() === '') {
    errors.username = 'Введите имя пользователя'
  }
  if (form.password === '') {
    errors.password = 'Введите пароль'
  }
  return errors
}

function LoginPage() {
  useDocumentTitle('Вход')
  const { user, login } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [form, setForm] = useState({ username: '', password: '' })
  const [submitted, setSubmitted] = useState(false)
  const [error, setError] = useState(null)
  const [isSubmitting, setIsSubmitting] = useState(false)

  // откуда пришёл пользователь: RequireAuth кладёт сюда адрес закрытой страницы
  const from = location.state?.from ?? '/'
  const errors = validate(form)

  // Уже вошедшему делать на странице входа нечего. Во время отправки не перенаправляем,
  // чтобы после входа сработал navigate(from).
  if (user !== null && !isSubmitting) {
    return <Navigate to="/" replace />
  }

  function handleChange(e) {
    setForm((prev) => ({ ...prev, [e.target.name]: e.target.value }))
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
    try {
      await login(form.username.trim(), form.password)
      navigate(from, { replace: true })
    } catch (error) {
      setError(error.status === 401 ? 'Неверное имя пользователя или пароль' : error.message)
      setIsSubmitting(false)
    }
  }

  return (
    <form className="checkout narrow" onSubmit={handleSubmit} noValidate>
      <h2>Вход</h2>
      {location.state?.from && <p>Чтобы продолжить, войдите в аптеку.</p>}
      <label>
        Имя пользователя
        <input
          name="username"
          autoComplete="username"
          value={form.username}
          onChange={handleChange}
        />
      </label>
      <FieldError message={submitted && errors.username} />
      <label>
        Пароль
        <input
          name="password"
          type="password"
          autoComplete="current-password"
          value={form.password}
          onChange={handleChange}
        />
      </label>
      <FieldError message={submitted && errors.password} />
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      <div className="cart-actions">
        <button type="submit" disabled={isSubmitting}>
          {isSubmitting ? 'Входим…' : 'Войти'}
        </button>
      </div>
      <p>
        Нет учётной записи?{' '}
        <Link to="/register" state={location.state}>
          Зарегистрироваться
        </Link>
      </p>
    </form>
  )
}

export default LoginPage
