import { RELEASE_FORMS } from '../utils/catalog.js'

function Filters({ filters, categories, onChange, onReset }) {
  return (
    <section className="filters" aria-label="Поиск и фильтры">
      <input
        type="search"
        aria-label="Поиск по названию, веществу, описанию"
        placeholder="Поиск по названию, веществу, описанию"
        value={filters.query}
        onChange={(e) => onChange('query', e.target.value)}
      />

      <select
        aria-label="Категория"
        value={filters.category}
        onChange={(e) => onChange('category', e.target.value)}
      >
        <option value="">Все категории</option>
        {categories.map((category) => (
          <option key={category.slug} value={category.slug}>
            {category.name}
          </option>
        ))}
      </select>

      <select
        aria-label="Форма выпуска"
        value={filters.releaseForm}
        onChange={(e) => onChange('releaseForm', e.target.value)}
      >
        <option value="">Любая форма</option>
        {RELEASE_FORMS.map((form) => (
          <option key={form.value} value={form.value}>
            {form.label}
          </option>
        ))}
      </select>

      <select
        aria-label="Рецепт"
        value={filters.prescription}
        onChange={(e) => onChange('prescription', e.target.value)}
      >
        <option value="">Рецептурные и без рецепта</option>
        <option value="1">Только по рецепту</option>
        <option value="0">Без рецепта</option>
      </select>

      <select
        aria-label="Сортировка"
        value={filters.sort}
        onChange={(e) => onChange('sort', e.target.value)}
      >
        <option value="default">По названию (А–Я)</option>
        <option value="price-asc">Сначала дешёвые</option>
        <option value="price-desc">Сначала дорогие</option>
        <option value="newest">Сначала новые</option>
      </select>

      <label>
        <input
          type="checkbox"
          checked={filters.onlyInStock}
          onChange={(e) => onChange('onlyInStock', e.target.checked)}
        />
        Только в наличии
      </label>

      <button type="button" className="secondary" onClick={onReset}>
        Сбросить
      </button>
    </section>
  )
}

export default Filters
