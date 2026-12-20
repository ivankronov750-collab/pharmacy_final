// Редьюсер корзины: чистая функция (state, action) -> новый state. Ничего не меняет на месте.
// Позиция корзины: { productId, quantity }.
export function cartReducer(state, action) {
  switch (action.type) {
    case 'add': {
      const existing = state.find((item) => item.productId === action.productId)
      if (existing) {
        return state.map((item) =>
          item.productId === action.productId
            ? { ...item, quantity: item.quantity + 1 }
            : item,
        )
      }
      return [...state, { productId: action.productId, quantity: 1 }]
    }
    case 'changeQuantity':
      return state
        .map((item) =>
          item.productId === action.productId
            ? { ...item, quantity: item.quantity + action.delta }
            : item,
        )
        .filter((item) => item.quantity > 0)
    case 'setQuantity': {
      // пустое поле даёт NaN; дробные и отрицательные числа приводим к целому от 1 до остатка (action.max)
      const wanted = Number.isNaN(action.quantity) ? 1 : Math.trunc(action.quantity)
      const quantity = Math.min(Math.max(wanted, 1), action.max)
      return state.map((item) =>
        item.productId === action.productId ? { ...item, quantity } : item,
      )
    }
    case 'remove':
      return state.filter((item) => item.productId !== action.productId)
    case 'clear':
      return []
    default:
      throw new Error(`Неизвестное действие корзины: ${action.type}`)
  }
}
