import { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router'
import { fetchCategories, fetchProducts } from '../api.js'
import Filters from '../components/Filters.jsx'
import Pagination from '../components/Pagination.jsx'
import ProductList from '../components/ProductList.jsx'
import ProductSkeletons from '../components/ProductSkeletons.jsx'
import { useCatalog } from '../context/CatalogContext.js'
import { useDebounce } from '../hooks/useDebounce.js'
import { useDocumentTitle } from '../hooks/useDocumentTitle.js'
import { ORDERING, PAGE_SIZE } from '../utils/catalog.js'

function CatalogPage() {
  useDocumentTitle('Каталог')
  const { remember } = useCatalog()
  const [params, setParams] = useSearchParams()
  const [categories, setCategories] = useState([])
  const [result, setResult] = useState({ key: null, data: null, error: null })
  const [attempt, setAttempt] = useState(0)

  // Состояние каталога живёт в адресе: /?search=нуро&category=pain&sort=price-asc&page=2.
  // Его можно сохранить в закладки, а кнопки браузера «назад» и «вперёд» работают сами.
  const query = params.get('search') ?? ''
  const category = params.get('category') ?? ''
  const releaseForm = params.get('release_form') ?? ''
  const prescription = ['0', '1'].includes(params.get('prescription')) ? params.get('prescription') : ''
  const rawSort = params.get('sort') ?? 'default'
  const sort = Object.hasOwn(ORDERING, rawSort) ? rawSort : 'default'
  const onlyInStock = params.get('in_stock') === '1'
  const page = Math.max(1, Number.parseInt(params.get('page') ?? '1', 10) || 1)

  // В поле ввода и адрес текст попадает сразу, а запрос уходит, когда ввод «устоялся»
  const debouncedQuery = useDebounce(query, 300)
  const requestKey = [debouncedQuery, category, releaseForm, prescription, sort, onlyInStock, page, attempt].join('|')

  useEffect(() => {
    let ignore = false
    fetchCategories()
      .then((data) => {
        if (!ignore) {
          setCategories(data)
        }
      })
      .catch(() => {
        // без списка категорий каталог работает, просто фильтра по категории не будет
      })
    return () => {
      ignore = true
    }
  }, [])

  useEffect(() => {
    // ignore защищает от гонки: ответ на устаревший запрос (например, на «ну») не затрёт
    // ответ на более новый («нурофен»), даже если он пришёл позже.
    let ignore = false

    fetchProducts({
      search: debouncedQuery.trim(),
      category,
      release_form: releaseForm,
      prescription,
      in_stock: onlyInStock ? '1' : '',
      ordering: ORDERING[sort],
      page: page > 1 ? page : '',
    })
      .then((data) => {
        if (!ignore) {
          remember(data.results)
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
  }, [debouncedQuery, category, releaseForm, prescription, sort, onlyInStock, page, requestKey, remember])

  // Меняет параметры адреса. Любое изменение фильтра возвращает на первую страницу.
  function updateParams(changes, options) {
    const next = new URLSearchParams(params)
    for (const [name, value] of Object.entries({ page: '', ...changes })) {
      if (value === '' || value === false || value === null || value === undefined) {
        next.delete(name)
      } else {
        next.set(name, value === true ? '1' : String(value))
      }
    }
    setParams(next, options)
  }

  function handleFilterChange(name, value) {
    if (name === 'query') {
      // при вводе заменяем запись в истории, чтобы «назад» не проходило по каждой букве
      updateParams({ search: value }, { replace: true })
    } else if (name === 'category') {
      updateParams({ category: value })
    } else if (name === 'releaseForm') {
      updateParams({ release_form: value })
    } else if (name === 'prescription') {
      updateParams({ prescription: value })
    } else if (name === 'sort') {
      updateParams({ sort: value === 'default' ? '' : value })
    } else if (name === 'onlyInStock') {
      updateParams({ in_stock: value })
    }
  }

  function resetFilters() {
    setParams({})
  }

  const filters = { query, category, releaseForm, prescription, sort, onlyInStock }
  const isLoading = result.key !== requestKey || query !== debouncedQuery
  const data = isLoading ? null : result.data

  let content
  if (isLoading) {
    content = <ProductSkeletons />
  } else if (result.error?.status === 404) {
    content = (
      <p className="empty">
        Такой страницы нет.{' '}
        <button type="button" className="secondary" onClick={() => updateParams({})}>
          К первой странице
        </button>
      </p>
    )
  } else if (result.error) {
    content = (
      <div role="alert">
        <p className="error">Не удалось загрузить каталог. {result.error.message}</p>
        <button type="button" onClick={() => setAttempt((value) => value + 1)}>
          Повторить
        </button>
      </div>
    )
  } else {
    content = (
      <>
        <p className="found">Найдено: {data.count}</p>
        <ProductList products={data.results} onReset={resetFilters} />
        <Pagination
          page={page}
          pages={Math.ceil(data.count / PAGE_SIZE)}
          onChange={(number) => updateParams({ page: number > 1 ? number : '' })}
        />
      </>
    )
  }

  return (
    <>
      <Filters
        filters={filters}
        categories={categories}
        onChange={handleFilterChange}
        onReset={resetFilters}
      />
      {content}
    </>
  )
}

export default CatalogPage
