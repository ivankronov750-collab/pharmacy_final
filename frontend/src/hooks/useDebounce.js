import { useEffect, useState } from 'react'

// Возвращает value с задержкой: значение «устаканивается», когда оно не менялось delay мс.
export function useDebounce(value, delay = 300) {
  const [debounced, setDebounced] = useState(value)

  useEffect(() => {
    const id = setTimeout(() => setDebounced(value), delay)
    return () => clearTimeout(id)
  }, [value, delay])

  return debounced
}
