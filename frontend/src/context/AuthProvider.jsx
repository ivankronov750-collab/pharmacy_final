import { useEffect, useState } from 'react'
import * as api from '../api.js'
import { clearTokens, getAccessToken, saveTokens } from '../utils/tokenStorage.js'
import { AuthContext } from './AuthContext.js'

function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  // При загрузке токен может лежать в localStorage, но мы ещё не знаем, действителен ли он.
  const [status, setStatus] = useState(() => (getAccessToken() ? 'checking' : 'ready'))

  useEffect(() => {
    api.setUnauthorizedHandler(() => setUser(null))
  }, [])

  useEffect(() => {
    if (!getAccessToken()) {
      return
    }
    let ignore = false

    api
      .fetchMe()
      .then((me) => {
        if (!ignore) {
          setUser(me)
          setStatus('ready')
        }
      })
      .catch(() => {
        if (!ignore) {
          clearTokens()
          setStatus('ready')
        }
      })

    return () => {
      ignore = true
    }
  }, [])

  async function login(username, password) {
    const tokens = await api.login(username, password)
    saveTokens(tokens)
    setUser(await api.fetchMe())
  }

  async function register(data) {
    await api.register(data)
    await login(data.username, data.password)
  }

  async function updateProfile(data) {
    setUser(await api.updateMe(data))
  }

  function logout() {
    clearTokens()
    setUser(null)
  }

  const value = { user, status, login, register, updateProfile, logout }

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export default AuthProvider
