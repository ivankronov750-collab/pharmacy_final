import { useEffect } from 'react'

// Заголовок вкладки: «Каталог — Аптека». Без аргумента — просто «Аптека».
export function useDocumentTitle(title) {
  useEffect(() => {
    document.title = title ? `${title} — Аптека` : 'Аптека'
  }, [title])
}
