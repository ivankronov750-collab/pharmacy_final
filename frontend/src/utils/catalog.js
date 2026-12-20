// Поиск, фильтры, сортировка и страницы теперь считает сервер (Django).
// Здесь — только соответствие значений интерфейса параметрам запроса к API.
export const PAGE_SIZE = 8

// Значение списка «Сортировка» -> параметр ordering
export const ORDERING = {
  default: '',
  'price-asc': 'price',
  'price-desc': '-price',
  title: 'name',
  newest: '-created_at',
}

// Формы выпуска. Должны совпадать с Drug.ReleaseForm в Django (catalog/models.py).
export const RELEASE_FORMS = [
  { value: 'tablets', label: 'Таблетки' },
  { value: 'capsules', label: 'Капсулы' },
  { value: 'syrup', label: 'Сироп' },
  { value: 'drops', label: 'Капли' },
  { value: 'ointment', label: 'Мазь' },
  { value: 'spray', label: 'Спрей' },
  { value: 'powder', label: 'Порошок' },
  { value: 'solution', label: 'Раствор' },
]

// Статусы заказа и подписи кнопок перехода. Допустимые переходы присылает сервер
// (allowed_transitions), здесь только названия.
export const ORDER_STATUSES = [
  { value: 'new', label: 'Новый' },
  { value: 'confirmed', label: 'Подтверждён' },
  { value: 'shipped', label: 'Передан в доставку' },
  { value: 'ready', label: 'Готов к выдаче' },
  { value: 'done', label: 'Выполнен' },
  { value: 'cancelled', label: 'Отменён' },
]

export const STATUS_ACTIONS = {
  confirmed: 'Подтвердить',
  shipped: 'Передать в доставку',
  ready: 'Готов к выдаче',
  done: 'Выполнен',
  cancelled: 'Отменить',
}
