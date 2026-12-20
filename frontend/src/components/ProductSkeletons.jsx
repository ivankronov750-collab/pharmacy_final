import { PAGE_SIZE } from '../utils/catalog.js'

// Заглушки карточек на время загрузки: сетка не «прыгает», когда приходят данные.
function ProductSkeletons({ count = PAGE_SIZE }) {
  return (
    <section className="product-list" aria-busy="true">
      <p className="visually-hidden" role="status">
        Загрузка каталога…
      </p>
      {Array.from({ length: count }, (_, index) => (
        <article key={index} className="card skeleton" aria-hidden="true">
          <div className="skeleton-block image" />
          <div className="skeleton-block line short" />
          <div className="skeleton-block line" />
          <div className="skeleton-block line short" />
        </article>
      ))}
    </section>
  )
}

export default ProductSkeletons
