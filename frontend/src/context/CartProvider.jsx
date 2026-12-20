import { useEffect, useReducer, useState } from 'react'
import { fetchProduct } from '../api.js'
import { cartReducer } from '../utils/cartReducer.js'
import { loadCart, saveCart } from '../utils/cartStorage.js'
import { CartContext } from './CartContext.js'
import { useCatalog } from './CatalogContext.js'

function CartProvider({ children }) {
  const { cache, remember } = useCatalog()
  const [items, dispatch] = useReducer(cartReducer, undefined, loadCart)
  const [loadError, setLoadError] = useState(null)
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    saveCart(items)
  }, [items])

  // Позиции корзины, о которых мы ещё ничего не знаем (например, после обновления страницы).
  const missingKey = items
    .filter((item) => !cache[item.productId])
    .map((item) => item.productId)
    .join(',')

  useEffect(() => {
    if (missingKey === '') {
      return
    }
    let ignore = false

    Promise.all(
      missingKey.split(',').map((id) =>
        fetchProduct(id).catch((error) => {
          // препарата больше нет в каталоге (удалён или скрыт) — позицию уберём из корзины
          if (error.status === 404) {
            return { id: Number(id), missing: true }
          }
          throw error
        }),
      ),
    )
      .then((results) => {
        if (ignore) {
          return
        }
        remember(results.filter((result) => !result.missing))
        for (const result of results.filter((result) => result.missing)) {
          dispatch({ type: 'remove', productId: result.id })
        }
        setLoadError(null)
      })
      .catch((error) => {
        if (!ignore) {
          setLoadError(error.message)
        }
      })

    return () => {
      ignore = true
    }
  }, [missingKey, attempt, remember])

  // Остаток мог уменьшиться, пока препарат лежал в корзине.
  useEffect(() => {
    for (const item of items) {
      const product = cache[item.productId]
      if (!product) {
        continue
      }
      if (product.stock === 0) {
        dispatch({ type: 'remove', productId: item.productId })
      } else if (item.quantity > product.stock) {
        dispatch({
          type: 'setQuantity',
          productId: item.productId,
          quantity: product.stock,
          max: product.stock,
        })
      }
    }
  }, [items, cache])

  const lines = items
    .filter((item) => cache[item.productId])
    .map((item) => ({ ...item, product: cache[item.productId] }))
  const count = lines.reduce((sum, line) => sum + line.quantity, 0)
  const total = lines.reduce((sum, line) => sum + line.product.price * line.quantity, 0)
  const hasPrescription = lines.some((line) => line.product.requires_prescription)
  const status = loadError !== null ? 'error' : missingKey !== '' ? 'loading' : 'success'

  function getQuantity(productId) {
    return items.find((item) => item.productId === productId)?.quantity ?? 0
  }

  function addToCart(productId) {
    const product = cache[productId]
    if (product && getQuantity(productId) >= product.stock) {
      return
    }
    dispatch({ type: 'add', productId })
  }

  function changeQuantity(productId, delta) {
    const product = cache[productId]
    if (delta > 0 && product && getQuantity(productId) >= product.stock) {
      return
    }
    dispatch({ type: 'changeQuantity', productId, delta })
  }

  function setQuantity(productId, quantity) {
    const product = cache[productId]
    dispatch({ type: 'setQuantity', productId, quantity, max: product ? product.stock : 1 })
  }

  const value = {
    lines,
    count,
    total,
    hasPrescription,
    status,
    error: loadError,
    retry: () => {
      setLoadError(null)
      setAttempt((value) => value + 1)
    },
    getQuantity,
    addToCart,
    changeQuantity,
    setQuantity,
    removeFromCart: (productId) => dispatch({ type: 'remove', productId }),
    clearCart: () => dispatch({ type: 'clear' }),
  }

  return <CartContext.Provider value={value}>{children}</CartContext.Provider>
}

export default CartProvider
