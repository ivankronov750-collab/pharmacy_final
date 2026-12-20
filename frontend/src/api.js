import {
  clearTokens,
  getAccessToken,
  getRefreshToken,
  saveTokens,
} from './utils/tokenStorage.js'

// Адрес API. Пусто — запросы идут на тот же источник (в разработке их проксирует Vite).
// Для другого сервера задайте VITE_API_URL в .env.local (см. .env.example).
const API_URL = (import.meta.env.VITE_API_URL ?? '').replace(/\/+$/, '')

// api.js — обычный модуль, а не компонент, и менять состояние React он не может.
// AuthProvider регистрирует здесь функцию, которую мы вызовем, когда пользователя «разлогинило».
let onUnauthorized = () => {}

export function setUnauthorizedHandler(handler) {
  onUnauthorized = handler
}

// Один HTTP-запрос. Адреса относительные: в разработке их проксирует Vite.
function send(path, { method = 'GET', body, auth = true } = {}) {
  const headers = {}
  const token = getAccessToken()
  // FormData (загрузка фото) браузер отправляет сам, вместе со своим Content-Type и границей.
  const isFormData = body instanceof FormData
  if (body !== undefined && !isFormData) {
    headers['Content-Type'] = 'application/json'
  }
  // Входу, регистрации и обновлению токен не нужен: просроченный токен в заголовке заставил бы
  // DRF ответить 401 даже на открытый адрес.
  if (auth && token) {
    headers.Authorization = `Bearer ${token}`
  }
  return fetch(`${API_URL}${path}`, {
    method,
    headers,
    body: body === undefined || isFormData ? body : JSON.stringify(body),
  })
}

async function refreshAccessToken() {
  const refresh = getRefreshToken()
  if (!refresh) {
    return false
  }
  const response = await send('/api/auth/token/refresh/', {
    method: 'POST',
    body: { refresh },
    auth: false,
  })
  if (!response.ok) {
    return false
  }
  saveTokens(await response.json())
  return true
}

// Самостоятельное задание 5: обновление токена выполняется один раз на всех.
// Пока оно идёт, остальные запросы с 401 ждут тот же Promise, а не шлют свой token/refresh/.
let refreshing = null

function refreshOnce() {
  refreshing ??= refreshAccessToken().finally(() => {
    refreshing = null
  })
  return refreshing
}

function flatten(value) {
  if (typeof value === 'string') {
    return [value]
  }
  if (Array.isArray(value)) {
    return value.flatMap(flatten)
  }
  if (value !== null && typeof value === 'object') {
    return Object.values(value).flatMap(flatten)
  }
  return []
}

// { field: ['текст', ...] | { ... } } -> { field: 'текст текст' }
function fieldErrors(data) {
  return Object.fromEntries(
    Object.entries(data).map(([field, messages]) => [field, flatten(messages).join(' ')]),
  )
}

function isObject(data) {
  return data !== null && typeof data === 'object' && !Array.isArray(data)
}

function errorMessage(data) {
  if (!isObject(data)) {
    return flatten(data).join(' ')
  }
  if (typeof data.detail === 'string') {
    return data.detail
  }
  return Object.entries(fieldErrors(data))
    .map(([field, message]) => `${field}: ${message}`)
    .join('; ')
}

async function request(path, options) {
  let response = await send(path, options)

  if (response.status === 401 && options?.auth !== false && getRefreshToken()) {
    if (await refreshOnce()) {
      response = await send(path, options)
    } else {
      clearTokens()
      onUnauthorized()
    }
  }

  if (!response.ok) {
    let message = `Сервер ответил ошибкой ${response.status}`
    let fields = {}
    try {
      const data = await response.json()
      message = errorMessage(data) || message
      // Самостоятельное задание 2: исходные ошибки по полям остаются в объекте ошибки,
      // форма покажет каждую под своим полем.
      if (isObject(data)) {
        fields = fieldErrors(data)
      }
    } catch {
      // тело ответа не JSON — оставляем общее сообщение
    }
    const error = new Error(message)
    error.status = response.status
    error.fields = fields
    throw error
  }
  // DELETE отвечает 204 без тела
  return response.status === 204 ? null : response.json()
}

function queryString(params) {
  const query = new URLSearchParams()
  for (const [name, value] of Object.entries(params)) {
    if (value !== '' && value !== null && value !== undefined) {
      query.set(name, value)
    }
  }
  const text = query.toString()
  return text === '' ? '' : `?${text}`
}

// Препараты в API называются products. Ответ постраничный: { count, results, ... }.
export function fetchProducts(params = {}) {
  return request(`/api/catalog/products/${queryString(params)}`, { auth: false })
}

export function fetchProduct(id) {
  return request(`/api/catalog/products/${id}/`, { auth: false })
}

export function fetchCategories() {
  return request('/api/catalog/categories/', { auth: false })
}

export function fetchPickupPoints() {
  return request('/api/pickup-points/', { auth: false })
}

export function login(username, password) {
  return request('/api/auth/token/', {
    method: 'POST',
    body: { username, password },
    auth: false,
  })
}

export function register(data) {
  return request('/api/auth/register/', { method: 'POST', body: data, auth: false })
}

export function fetchMe() {
  return request('/api/auth/me/')
}

export function updateMe(data) {
  return request('/api/auth/me/', { method: 'PATCH', body: data })
}

export function createOrder(order) {
  return request('/api/orders/', { method: 'POST', body: order })
}

export function fetchOrders() {
  return request('/api/orders/')
}

export function fetchOrder(id) {
  return request(`/api/orders/${id}/`)
}

export function cancelOrder(id) {
  return request(`/api/orders/${id}/cancel/`, { method: 'POST' })
}

// Избранное (модуль M3): PUT и DELETE можно повторять, результат тот же.
export function fetchFavorites() {
  return request('/api/favorites/')
}

export function addFavorite(productId) {
  return request(`/api/favorites/${productId}/`, { method: 'PUT' })
}

export function removeFavorite(productId) {
  return request(`/api/favorites/${productId}/`, { method: 'DELETE' })
}

// Уведомления (модуль M3)
export function fetchNotifications(page = 1) {
  return request(`/api/notifications/${queryString({ page: page > 1 ? page : '' })}`)
}

export function fetchUnreadCount() {
  return request('/api/notifications/unread-count/')
}

export function markNotificationRead(id) {
  return request(`/api/notifications/${id}/read/`, { method: 'POST' })
}

export function markAllNotificationsRead() {
  return request('/api/notifications/read-all/', { method: 'POST' })
}

// Рабочее место персонала (роль «Менеджеры»; остальным сервер ответит 403)
export function fetchStaffOrders(params = {}) {
  return request(`/api/manager/orders/${queryString(params)}`)
}

export function changeOrderStatus(id, status) {
  return request(`/api/manager/orders/${id}/status/`, { method: 'POST', body: { status } })
}

export function fetchStaffProducts(params = {}) {
  return request(`/api/manager/products/${queryString(params)}`)
}

export function fetchStaffProduct(id) {
  return request(`/api/manager/products/${id}/`)
}

// data — объект (JSON) или FormData (если есть фото)
export function createStaffProduct(data) {
  return request('/api/manager/products/', { method: 'POST', body: data })
}

export function updateStaffProduct(id, data) {
  return request(`/api/manager/products/${id}/`, { method: 'PATCH', body: data })
}

export function fetchSubstances() {
  return request('/api/manager/substances/')
}
