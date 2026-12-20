import { useLocation, useNavigate } from 'react-router'
import { useAuth } from '../context/AuthContext.js'
import { useFavorites } from '../context/FavoritesContext.js'

function FavoriteButton({ product }) {
  const { user } = useAuth()
  const { isFavorite, toggleFavorite } = useFavorites()
  const navigate = useNavigate()
  const location = useLocation()
  const active = isFavorite(product.id)

  function handleClick() {
    if (user === null) {
      // гостю избранное недоступно: ведём на вход и возвращаем обратно
      navigate('/login', { state: { from: location.pathname + location.search } })
      return
    }
    toggleFavorite(product)
  }

  return (
    <button
      type="button"
      className={active ? 'favorite active' : 'favorite'}
      aria-pressed={active}
      aria-label={active ? 'Убрать из избранного' : 'Добавить в избранное'}
      title={active ? 'Убрать из избранного' : 'Добавить в избранное'}
      onClick={handleClick}
    >
      {active ? '♥' : '♡'}
    </button>
  )
}

export default FavoriteButton
