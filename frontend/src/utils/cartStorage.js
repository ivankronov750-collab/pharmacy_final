// Корзина хранится в localStorage: после обновления страницы она не пропадает.
const CART_KEY = 'technomarket-cart'

export function loadCart() {
  try {
    const items = JSON.parse(localStorage.getItem(CART_KEY) ?? '[]')
    if (!Array.isArray(items)) {
      return []
    }
    // Оставляем только корректные позиции: данные из localStorage — не доверенные.
    return items.filter(
      (item) =>
        Number.isInteger(item?.productId) && Number.isInteger(item?.quantity) && item.quantity > 0,
    )
  } catch {
    return []
  }
}

export function saveCart(items) {
  try {
    localStorage.setItem(CART_KEY, JSON.stringify(items))
  } catch {
    // хранилище недоступно или переполнено — корзина просто не сохранится
  }
}
