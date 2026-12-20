import { useState } from 'react'

const THEME_KEY = 'pharmacy-theme'

// Расширение Р10: тёмная тема. Начальное значение (из localStorage или настроек системы)
// ставит маленький скрипт в index.html до первой отрисовки, чтобы страница не мигала.
function ThemeToggle() {
  const [theme, setTheme] = useState(() => document.documentElement.dataset.theme ?? 'light')

  function toggle() {
    const next = theme === 'dark' ? 'light' : 'dark'
    document.documentElement.dataset.theme = next
    try {
      localStorage.setItem(THEME_KEY, next)
    } catch {
      // хранилище недоступно (приватный режим) — тема просто не запомнится
    }
    setTheme(next)
  }

  return (
    <button
      type="button"
      className="theme-toggle"
      onClick={toggle}
      aria-label={theme === 'dark' ? 'Включить светлую тему' : 'Включить тёмную тему'}
      title={theme === 'dark' ? 'Светлая тема' : 'Тёмная тема'}
    >
      {theme === 'dark' ? '☀' : '☾'}
    </button>
  )
}

export default ThemeToggle
