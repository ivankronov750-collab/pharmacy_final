import { useCallback, useEffect, useRef, useState } from 'react'
import { addFavorite, fetchFavorites, removeFavorite } from '../api.js'
import { useAuth } from './AuthContext.js'
import { useCatalog } from './CatalogContext.js'
import { FavoritesContext } from './FavoritesContext.js'

function FavoritesProvider({ children }) {
  const { user } = useAuth()
  const { remember } = useCatalog()
  const userId = user?.id ?? null
  // Список принадлежит конкретному пользователю: после смены пользователя чужой список не виден.
  const [loaded, setLoaded] = useState({ userId: null, list: [] })
  const [notice, setNotice] = useState(null)
  const pending = useRef(new Set())
  const clearNotice = useCallback(() => setNotice(null), [])

  useEffect(() => {
    if (userId === null) {
      return
    }
    let ignore = false

    fetchFavorites()
      .then((list) => {
        if (!ignore) {
          remember(list)
          setLoaded({ userId, list })
        }
      })
      .catch((error) => {
        if (!ignore) {
          setLoaded({ userId, list: [] })
          setNotice(`Не удалось загрузить избранное: ${error.message}`)
        }
      })

    return () => {
      ignore = true
    }
  }, [userId, remember])

  const ready = userId !== null && loaded.userId === userId
  const list = ready ? loaded.list : []
  const status = userId === null ? 'idle' : ready ? 'ready' : 'loading'
  const ids = new Set(list.map((product) => product.id))

  function isFavorite(productId) {
    return ids.has(productId)
  }

  // Оптимистичное обновление: интерфейс меняется сразу, запрос идёт следом,
  // при ошибке состояние откатывается и показывается сообщение.
  async function toggleFavorite(product) {
    if (userId === null || pending.current.has(product.id)) {
      return
    }
    pending.current.add(product.id)
    const wasFavorite = ids.has(product.id)

    const without = (items) => items.filter((item) => item.id !== product.id)
    const apply = (makeFavorite) =>
      setLoaded((prev) => ({
        ...prev,
        list: makeFavorite ? [product, ...without(prev.list)] : without(prev.list),
      }))

    apply(!wasFavorite)
    try {
      if (wasFavorite) {
        await removeFavorite(product.id)
      } else {
        await addFavorite(product.id)
      }
    } catch (error) {
      apply(wasFavorite)
      setNotice(
        error.status === 404
          ? 'Этот препарат больше недоступен.'
          : `Не удалось изменить избранное: ${error.message}`,
      )
    } finally {
      pending.current.delete(product.id)
    }
  }

  const value = {
    list,
    status,
    isFavorite,
    toggleFavorite,
    notice,
    clearNotice,
  }

  return <FavoritesContext.Provider value={value}>{children}</FavoritesContext.Provider>
}

export default FavoritesProvider
