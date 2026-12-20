// Токены лежат в localStorage. Ключи оставлены с префиксом technomarket-, как в методичке.
const ACCESS_KEY = 'technomarket-access'
const REFRESH_KEY = 'technomarket-refresh'

export function getAccessToken() {
  return localStorage.getItem(ACCESS_KEY)
}

export function getRefreshToken() {
  return localStorage.getItem(REFRESH_KEY)
}

// Ответ входа содержит access и refresh, ответ обновления — только access.
export function saveTokens({ access, refresh }) {
  localStorage.setItem(ACCESS_KEY, access)
  if (refresh) {
    localStorage.setItem(REFRESH_KEY, refresh)
  }
}

export function clearTokens() {
  localStorage.removeItem(ACCESS_KEY)
  localStorage.removeItem(REFRESH_KEY)
}
