import { useEffect, useRef } from 'react'

// setInterval для компонентов: свежий callback без пересоздания таймера, очистка при размонтировании.
// delay === null выключает таймер.
export function useInterval(callback, delay) {
  const saved = useRef(callback)

  useEffect(() => {
    saved.current = callback
  })

  useEffect(() => {
    if (delay === null) {
      return
    }
    const id = setInterval(() => saved.current(), delay)
    return () => clearInterval(id)
  }, [delay])
}
