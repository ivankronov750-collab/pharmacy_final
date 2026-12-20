import { useCallback, useMemo, useState } from 'react'
import { CatalogContext } from './CatalogContext.js'

function CatalogProvider({ children }) {
  const [cache, setCache] = useState({})

  // Запоминает препараты из ответа API (страница каталога, карточка товара).
  // Новая версия препарата заменяет старую: остаток обновляется при каждой загрузке.
  const remember = useCallback((products) => {
    setCache((prev) => {
      const next = { ...prev }
      for (const product of products) {
        next[product.id] = product
      }
      return next
    })
  }, [])

  const value = useMemo(() => ({ cache, remember }), [cache, remember])

  return <CatalogContext.Provider value={value}>{children}</CatalogContext.Provider>
}

export default CatalogProvider
