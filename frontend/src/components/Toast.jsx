import { useEffect } from 'react'

// Короткое сообщение внизу экрана; закрывается само через 5 секунд или по кнопке.
function Toast({ message, onClose }) {
  useEffect(() => {
    if (!message) {
      return
    }
    const id = setTimeout(onClose, 5000)
    return () => clearTimeout(id)
  }, [message, onClose])

  if (!message) {
    return null
  }
  return (
    <div className="toast" role="alert">
      <span>{message}</span>
      <button type="button" className="link" onClick={onClose} aria-label="Закрыть сообщение">
        ×
      </button>
    </div>
  )
}

export default Toast
