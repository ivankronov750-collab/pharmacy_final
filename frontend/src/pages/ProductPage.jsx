import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router'
import { fetchProduct } from '../api.js'
import { useCart } from '../context/CartContext.js'
import { useCatalog } from '../context/CatalogContext.js'
import { useDocumentTitle } from '../hooks/useDocumentTitle.js'
import { formatPrice } from '../utils/format.js'

function ProductPage() {
  const { productId } = useParams()
  const { remember } = useCatalog()
  const { getQuantity, addToCart } = useCart()
  const [result, setResult] = useState({ productId: null, product: null, error: null })

  useEffect(() => {
    let ignore = false

    fetchProduct(productId)
      .then((product) => {
        if (!ignore) {
          remember([product])
          setResult({ productId, product, error: null })
        }
      })
      .catch((error) => {
        if (!ignore) {
          setResult({ productId, product: null, error })
        }
      })

    return () => {
      ignore = true
    }
  }, [productId, remember])

  useDocumentTitle(result.product?.title ?? 'Препарат')

  if (result.productId !== productId) {
    return <p className="empty">Загрузка…</p>
  }

  if (result.error) {
    return (
      <section className="details narrow">
        <h2>{result.error.status === 404 ? 'Препарат не найден' : 'Ошибка загрузки'}</h2>
        {result.error.status !== 404 && <p className="error">{result.error.message}</p>}
        <Link to="/">← Каталог</Link>
      </section>
    )
  }

  const product = result.product
  const inCart = getQuantity(product.id)
  const available = product.stock - inCart

  return (
    <section className="details narrow">
      <Link to="/">← Каталог</Link>
      <img
        className="product-image"
        src={product.image ?? '/no-image.svg'}
        alt={product.title}
      />
      <span className="card-category">{product.category}</span>
      <h2>{product.title}</h2>
      {product.requires_prescription && <span className="badge">По рецепту</span>}
      <dl className="specs">
        <dt>Действующее вещество</dt>
        <dd>{product.substance}</dd>
        <dt>Форма выпуска</dt>
        <dd>{product.release_form_display}</dd>
        {product.dosage && (
          <>
            <dt>Дозировка</dt>
            <dd>{product.dosage}</dd>
          </>
        )}
      </dl>
      {product.description && <p>{product.description}</p>}
      <p className="card-price">{formatPrice(product.price)}</p>
      {product.stock > 0 ? (
        <p className="card-stock">Осталось: {available} шт.</p>
      ) : (
        <p className="card-stock out">Нет в наличии</p>
      )}
      <button type="button" disabled={available <= 0} onClick={() => addToCart(product.id)}>
        В корзину
      </button>
      {inCart > 0 && (
        <p className="card-incart">
          В корзине: {inCart}. <Link to="/cart">Открыть корзину</Link>
        </p>
      )}
    </section>
  )
}

export default ProductPage
