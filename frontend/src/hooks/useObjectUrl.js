import { useEffect, useState } from 'react'

// Адрес для предпросмотра выбранного файла. Освобождается при смене файла и размонтировании.
export function useObjectUrl(file) {
  const [url, setUrl] = useState(null)

  useEffect(() => {
    if (!file) {
      return
    }
    const objectUrl = URL.createObjectURL(file)
    setUrl(objectUrl)
    return () => {
      URL.revokeObjectURL(objectUrl)
      setUrl(null)
    }
  }, [file])

  return file ? url : null
}
