import { Link } from 'react-router'
import ProductCard from '../components/ProductCard.jsx'
import ProductSkeletons from '../components/ProductSkeletons.jsx'
import { useFavorites } from '../context/FavoritesContext.js'
import { useDocumentTitle } from '../hooks/useDocumentTitle.js'

function FavoritesPage() {
  useDocumentTitle('Избранное')
  const { list, status } = useFavorites()

  if (status === 'loading') {
    return <ProductSkeletons count={4} />
  }

  return (
    <section>
      <h2>Избранное</h2>
      {list.length === 0 ? (
        <p className="empty">
          Здесь пока пусто. Нажмите ♡ на карточке препарата — и мы сообщим, когда он снова
          появится в наличии. <Link to="/">Перейти в каталог</Link>
        </p>
      ) : (
        <div className="product-list">
          {list.map((product) => (
            <ProductCard key={product.id} product={product} />
          ))}
        </div>
      )}
    </section>
  )
}

export default FavoritesPage
