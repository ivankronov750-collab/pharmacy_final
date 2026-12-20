import ProductCard from './ProductCard.jsx'

function ProductList({ products, onReset }) {
  if (products.length === 0) {
    return (
      <p className="empty">
        Ничего не найдено. Измените условия поиска.{' '}
        <button type="button" className="secondary" onClick={onReset}>
          Сбросить фильтры
        </button>
      </p>
    )
  }

  return (
    <section className="product-list">
      {products.map((product) => (
        <ProductCard key={product.id} product={product} />
      ))}
    </section>
  )
}

export default ProductList
