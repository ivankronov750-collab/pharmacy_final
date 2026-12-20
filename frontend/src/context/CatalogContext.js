import { createContext, useContext } from 'react'

// Каталог теперь приходит с сервера по страницам, поэтому «всех товаров» в браузере нет.
// Контекст хранит кэш препаратов, которые мы уже видели: по нему корзина узнаёт названия,
// цены и остатки своих позиций.
export const CatalogContext = createContext(null)

export function useCatalog() {
  const context = useContext(CatalogContext)
  if (context === null) {
    throw new Error('useCatalog можно вызывать только внутри CatalogProvider')
  }
  return context
}
