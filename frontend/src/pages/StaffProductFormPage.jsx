import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router'
import {
  createStaffProduct,
  fetchCategories,
  fetchStaffProduct,
  fetchSubstances,
  updateStaffProduct,
} from '../api.js'
import FieldError from '../components/FieldError.jsx'
import { useDocumentTitle } from '../hooks/useDocumentTitle.js'
import { useObjectUrl } from '../hooks/useObjectUrl.js'
import { RELEASE_FORMS } from '../utils/catalog.js'
import { splitErrors } from '../utils/errors.js'

const MAX_IMAGE_SIZE = 5 * 1024 * 1024

const emptyForm = {
  name: '',
  slug: '',
  category: '',
  substance: '',
  release_form: 'tablets',
  dosage: '',
  price: '',
  stock: '0',
  description: '',
  requires_prescription: false,
  is_active: true,
}

// Поля API и формы называются одинаково
const FIELD_MAP = Object.fromEntries(
  [...Object.keys(emptyForm), 'image'].map((name) => [name, name]),
)

function validate(form, file) {
  const errors = {}
  if (form.name.trim() === '') {
    errors.name = 'Укажите название'
  }
  if (form.category === '') {
    errors.category = 'Выберите категорию'
  }
  if (form.substance === '') {
    errors.substance = 'Выберите действующее вещество'
  }
  if (!(Number(form.price) > 0)) {
    errors.price = 'Цена должна быть больше нуля'
  }
  if (!Number.isInteger(Number(form.stock)) || Number(form.stock) < 0 || form.stock === '') {
    errors.stock = 'Остаток — целое число, не меньше нуля'
  }
  if (file && !file.type.startsWith('image/')) {
    errors.image = 'Нужен файл-изображение (JPEG, PNG, WebP)'
  } else if (file && file.size > MAX_IMAGE_SIZE) {
    errors.image = 'Файл больше 5 МБ'
  }
  return errors
}

function StaffProductFormPage() {
  const { productId } = useParams()
  const isEdit = productId !== undefined
  useDocumentTitle(isEdit ? 'Правка препарата' : 'Новый препарат')
  const navigate = useNavigate()

  const [form, setForm] = useState(emptyForm)
  const [file, setFile] = useState(null)
  const [currentImage, setCurrentImage] = useState(null)
  const [categories, setCategories] = useState([])
  const [substances, setSubstances] = useState([])
  const [load, setLoad] = useState({ status: 'loading', error: null })
  const [attempt, setAttempt] = useState(0)

  const [serverErrors, setServerErrors] = useState({})
  const [submitError, setSubmitError] = useState(null)
  const [submitted, setSubmitted] = useState(false)
  const [saved, setSaved] = useState(false)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const preview = useObjectUrl(file)

  useEffect(() => {
    let ignore = false
    Promise.all([
      fetchCategories(),
      fetchSubstances(),
      isEdit ? fetchStaffProduct(productId) : Promise.resolve(null),
    ])
      .then(([categoriesData, substancesData, product]) => {
        if (ignore) {
          return
        }
        setCategories(categoriesData)
        setSubstances(substancesData)
        if (product) {
          setForm({
            name: product.name,
            slug: product.slug,
            category: String(product.category),
            substance: String(product.substance),
            release_form: product.release_form,
            dosage: product.dosage,
            price: String(product.price),
            stock: String(product.stock),
            description: product.description,
            requires_prescription: product.requires_prescription,
            is_active: product.is_active,
          })
          setCurrentImage(product.image)
        }
        setLoad({ status: 'ready', error: null })
      })
      .catch((error) => {
        if (!ignore) {
          setLoad({ status: 'error', error })
        }
      })
    return () => {
      ignore = true
    }
  }, [isEdit, productId, attempt])

  const clientErrors = validate(form, file)

  function handleChange(e) {
    const { name, value, type, checked } = e.target
    setForm((prev) => ({ ...prev, [name]: type === 'checkbox' ? checked : value }))
    setServerErrors((prev) => ({ ...prev, [name]: '' }))
    setSaved(false)
  }

  function handleFile(e) {
    setFile(e.target.files[0] ?? null)
    setServerErrors((prev) => ({ ...prev, image: '' }))
    setSaved(false)
  }

  async function handleSubmit(e) {
    e.preventDefault()
    if (isSubmitting) {
      return
    }
    setSubmitted(true)
    if (Object.keys(clientErrors).length > 0) {
      return
    }

    // FormData позволяет отправить и текстовые поля, и файл одним запросом (multipart)
    const data = new FormData()
    for (const [name, value] of Object.entries(form)) {
      if (name === 'slug' && value.trim() === '') {
        continue // пустой адрес сервер сформирует из названия
      }
      data.append(name, typeof value === 'boolean' ? String(value) : value.trim?.() ?? value)
    }
    if (file) {
      data.append('image', file)
    }

    setIsSubmitting(true)
    setSubmitError(null)
    setServerErrors({})
    setSaved(false)
    try {
      if (isEdit) {
        const product = await updateStaffProduct(productId, data)
        setCurrentImage(product.image)
        setFile(null)
        setSaved(true)
      } else {
        await createStaffProduct(data)
        navigate('/staff/products', { replace: true })
        return
      }
    } catch (error) {
      const { fields, message } = splitErrors(error, FIELD_MAP)
      setServerErrors(fields)
      setSubmitError(message)
    }
    setIsSubmitting(false)
  }

  if (load.status === 'loading') {
    return <p className="empty">Загрузка…</p>
  }
  if (load.status === 'error') {
    return (
      <section className="details narrow" role="alert">
        <h2>{load.error.status === 404 ? 'Препарат не найден' : 'Ошибка загрузки'}</h2>
        {load.error.status !== 404 && (
          <>
            <p className="error">{load.error.message}</p>
            <button type="button" onClick={() => setAttempt((value) => value + 1)}>
              Повторить
            </button>
          </>
        )}
        <p>
          <Link to="/staff/products">← К списку препаратов</Link>
        </p>
      </section>
    )
  }

  function fieldError(name) {
    return <FieldError message={(submitted && clientErrors[name]) || serverErrors[name]} />
  }

  return (
    <form className="checkout narrow" onSubmit={handleSubmit} noValidate>
      <h2>{isEdit ? `Препарат: ${form.name}` : 'Новый препарат'}</h2>

      <label>
        Название *
        <input name="name" value={form.name} onChange={handleChange} />
      </label>
      {fieldError('name')}

      <label>
        Адрес (slug)
        <input
          name="slug"
          placeholder="Пусто — будет создан из названия"
          value={form.slug}
          onChange={handleChange}
        />
      </label>
      {fieldError('slug')}

      <label>
        Категория *
        <select name="category" value={form.category} onChange={handleChange}>
          <option value="">— не выбрана —</option>
          {categories.map((item) => (
            <option key={item.id} value={item.id}>
              {item.name}
            </option>
          ))}
        </select>
      </label>
      {fieldError('category')}

      <label>
        Действующее вещество *
        <select name="substance" value={form.substance} onChange={handleChange}>
          <option value="">— не выбрано —</option>
          {substances.map((item) => (
            <option key={item.id} value={item.id}>
              {item.name}
            </option>
          ))}
        </select>
      </label>
      {fieldError('substance')}

      <label>
        Форма выпуска
        <select name="release_form" value={form.release_form} onChange={handleChange}>
          {RELEASE_FORMS.map((item) => (
            <option key={item.value} value={item.value}>
              {item.label}
            </option>
          ))}
        </select>
      </label>
      {fieldError('release_form')}

      <label>
        Дозировка
        <input name="dosage" placeholder="200 мг" value={form.dosage} onChange={handleChange} />
      </label>
      {fieldError('dosage')}

      <label>
        Цена, ₽ *
        <input name="price" type="number" min="0.01" step="0.01" value={form.price} onChange={handleChange} />
      </label>
      {fieldError('price')}

      <label>
        Остаток на складе *
        <input name="stock" type="number" min="0" step="1" value={form.stock} onChange={handleChange} />
      </label>
      {fieldError('stock')}

      <label>
        Описание
        <textarea name="description" rows={4} value={form.description} onChange={handleChange} />
      </label>
      {fieldError('description')}

      <label className="inline">
        <input
          type="checkbox"
          name="requires_prescription"
          checked={form.requires_prescription}
          onChange={handleChange}
        />
        Отпускается по рецепту
      </label>
      <label className="inline">
        <input type="checkbox" name="is_active" checked={form.is_active} onChange={handleChange} />
        Показывать в каталоге
      </label>

      <label>
        Фото (до 5 МБ)
        <input
          key={currentImage ?? ''}
          name="image"
          type="file"
          accept="image/*"
          onChange={handleFile}
        />
      </label>
      {fieldError('image')}
      {(preview || currentImage) && (
        <figure className="preview">
          <img src={preview ?? currentImage} alt="Предпросмотр фото" />
          <figcaption>{preview ? 'Новое фото (ещё не сохранено)' : 'Текущее фото'}</figcaption>
        </figure>
      )}

      {submitError && (
        <p className="error" role="alert">
          Не удалось сохранить: {submitError}
        </p>
      )}
      {saved && <p className="success">Изменения сохранены.</p>}
      <div className="cart-actions">
        <button type="submit" disabled={isSubmitting}>
          {isSubmitting ? 'Сохраняем…' : 'Сохранить'}
        </button>
        <Link to="/staff/products" className="button-link secondary">
          К списку
        </Link>
      </div>
    </form>
  )
}

export default StaffProductFormPage
