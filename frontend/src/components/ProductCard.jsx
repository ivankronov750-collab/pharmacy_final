import { Link } from 'react-router'
import { useCart } from '../context/CartContext.js'
import { formatPrice } from '../utils/format.js'
import FavoriteButton from './FavoriteButton.jsx'

function ProductCard({ product }) {
  const { getQuantity, addToCart } = useCart()
  const inCart = getQuantity(product.id)
  const available = product.stock - inCart

  return (
    <article className="card">
      <div className="card-media">
        <img className="card-image" src={product.image ?? '/no-image.svg'} alt="" />
        <FavoriteButton product={product} />
      </div>
      <span className="card-category">{product.category}</span>
      <h2>
        <Link to={`/products/${product.id}`} className="title-link">
          {product.title}
        </Link>
      </h2>
      <p className="card-meta">
        {product.release_form_display}
        {product.dosage && `, ${product.dosage}`}
      </p>
      {product.requires_prescription && <span className="badge">По рецепту</span>}
      <p className="card-price">{formatPrice(product.price)}</p>

      {product.stock > 0 ? (
        <p className="card-stock">Осталось: {available} шт.</p>
      ) : (
        <p className="card-stock out">Нет в наличии</p>
      )}

      <button type="button" disabled={available <= 0} onClick={() => addToCart(product.id)}>
        В корзину
      </button>
      {inCart > 0 && <p className="card-incart">В корзине: {inCart}</p>}
    </article>
  )
}

export default ProductCard
