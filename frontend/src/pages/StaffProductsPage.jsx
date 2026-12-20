import { useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router'
import { fetchStaffProducts, updateStaffProduct } from '../api.js'
import Pagination from '../components/Pagination.jsx'
import { useDebounce } from '../hooks/useDebounce.js'
import { useDocumentTitle } from '../hooks/useDocumentTitle.js'
import { formatPrice } from '../utils/format.js'

const PAGE_SIZE = 10

// Быстрое изменение остатка прямо в списке. Если остаток был 0, сервер разошлёт уведомления
// тем, у кого препарат в избранном (модуль M3).
function StockEditor({ product, onSaved }) {
  const [value, setValue] = useState(String(product.stock))
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(null)
  const parsed = Number(value)
  const valid = value !== '' && Number.isInteger(parsed) && parsed >= 0

  async function save() {
    if (busy || !valid) {
      return
    }
    setBusy(true)
    setError(null)
    try {
      onSaved(await updateStaffProduct(product.id, { stock: parsed }))
    } catch (error) {
      setError(error.fields?.stock || error.message)
    }
    setBusy(false)
  }

  return (
    <div className="stock-editor">
      <input
        type="number"
        min="0"
        aria-label={`Остаток: ${product.name}`}
        className="cart-qty"
        value={value}
        onChange={(e) => setValue(e.target.value)}
      />
      <button type="button" disabled={busy || !valid || parsed === product.stock} onClick={save}>
        {busy ? '…' : 'Сохранить'}
      </button>
      {error && (
        <span className="error" role="alert">
          {error}
        </span>
      )}
    </div>
  )
}

function StaffProductsPage() {
  useDocumentTitle('Препараты — персонал')
  const [params, setParams] = useSearchParams()
  const query = params.get('search') ?? ''
  const outOfStock = params.get('out_of_stock') === '1'
  const hidden = params.get('hidden') === '1'
  const page = Math.max(1, Number.parseInt(params.get('page') ?? '1', 10) || 1)
  const debouncedQuery = useDebounce(query, 300)
  const requestKey = [debouncedQuery, outOfStock, hidden, page].join('|')

  const [result, setResult] = useState({ key: null, data: null, error: null })
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    let ignore = false
    fetchStaffProducts({
      search: debouncedQuery.trim(),
      out_of_stock: outOfStock ? '1' : '',
      hidden: hidden ? '1' : '',
      page: page > 1 ? page : '',
    })
      .then((data) => {
        if (!ignore) {
          setResult({ key: requestKey, data, error: null })
        }
      })
      .catch((error) => {
        if (!ignore) {
          setResult({ key: requestKey, data: null, error })
        }
      })
    return () => {
      ignore = true
    }
  }, [debouncedQuery, outOfStock, hidden, page, requestKey, attempt])

  function updateParams(changes, options) {
    const next = new URLSearchParams(params)
    for (const [name, value] of Object.entries({ page: '', ...changes })) {
      if (value === '' || value === false || value === null) {
        next.delete(name)
      } else {
        next.set(name, value === true ? '1' : String(value))
      }
    }
    setParams(next, options)
  }

  function replaceProduct(updated) {
    setResult((prev) => ({
      ...prev,
      data: {
        ...prev.data,
        results: prev.data.results.map((item) => (item.id === updated.id ? updated : item)),
      },
    }))
  }

  const isLoading = result.key !== requestKey || query !== debouncedQuery
  let content
  if (isLoading) {
    content = <p className="empty">Загрузка…</p>
  } else if (result.error) {
    content = (
      <div role="alert">
        <p className="error">Не удалось загрузить препараты: {result.error.message}</p>
        <button type="button" onClick={() => setAttempt((value) => value + 1)}>
          Повторить
        </button>
      </div>
    )
  } else if (result.data.results.length === 0) {
    content = <p className="empty">Ничего не найдено.</p>
  } else {
    content = (
      <>
        <div className="table-wrap">
          <table className="order-items staff-table">
            <thead>
              <tr>
                <th>Фото</th>
                <th>Препарат</th>
                <th>Цена</th>
                <th>Остаток</th>
                <th>Статус</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {result.data.results.map((product) => (
                <tr key={product.id}>
                  <td>
                    <img className="thumb" src={product.image ?? '/no-image.svg'} alt="" />
                  </td>
                  <td>
                    <strong>{product.name}</strong> {product.dosage}
                    <br />
                    <span className="muted">
                      {product.category_name}, {product.release_form_display}
                      {product.requires_prescription && ' · по рецепту'}
                    </span>
                  </td>
                  <td>{formatPrice(product.price)}</td>
                  <td>
                    <StockEditor key={`${product.id}-${product.stock}`} product={product} onSaved={replaceProduct} />
                  </td>
                  <td>{product.is_active ? 'В каталоге' : 'Скрыт'}</td>
                  <td>
                    <Link to={`/staff/products/${product.id}/edit`}>Изменить</Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <Pagination
          page={page}
          pages={Math.ceil(result.data.count / PAGE_SIZE)}
          onChange={(number) => updateParams({ page: number > 1 ? number : '' })}
        />
      </>
    )
  }

  return (
    <section>
      <h2>Препараты</h2>
      <div className="filters">
        <input
          type="search"
          aria-label="Поиск препарата"
          placeholder="Поиск по названию, веществу, описанию"
          value={query}
          onChange={(e) => updateParams({ search: e.target.value }, { replace: true })}
        />
        <label>
          <input
            type="checkbox"
            checked={outOfStock}
            onChange={(e) => updateParams({ out_of_stock: e.target.checked })}
          />
          Нет в наличии
        </label>
        <label>
          <input
            type="checkbox"
            checked={hidden}
            onChange={(e) => updateParams({ hidden: e.target.checked })}
          />
          Скрытые
        </label>
        <Link to="/staff/products/new" className="button-link">
          Новый препарат
        </Link>
      </div>
      {!isLoading && !result.error && <p className="found">Найдено: {result.data.count}</p>}
      {content}
    </section>
  )
}

export default StaffProductsPage
