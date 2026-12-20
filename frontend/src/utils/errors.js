// Разбирает ошибку api.js на ошибки полей формы и «общее» сообщение.
// fieldMap: имя поля в API -> имя поля в форме, например { full_name: 'name' }.
export function splitErrors(error, fieldMap) {
  const fields = {}
  const other = []
  for (const [name, message] of Object.entries(error.fields ?? {})) {
    if (!message) {
      continue
    }
    if (fieldMap[name]) {
      fields[fieldMap[name]] = message
    } else if (name === 'detail' || name === 'non_field_errors') {
      other.push(message)
    } else {
      other.push(`${name}: ${message}`)
    }
  }
  let message = other.length > 0 ? other.join(' ') : null
  if (message === null && Object.keys(fields).length === 0) {
    message = error.message
  }
  return { fields, message }
}
