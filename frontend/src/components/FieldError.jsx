// Сообщение об ошибке под полем формы (ничего не выводит, если ошибки нет)
function FieldError({ message }) {
  return message ? <p className="error">{message}</p> : null
}

export default FieldError
