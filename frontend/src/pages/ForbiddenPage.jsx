import { Link } from 'react-router'
import { useDocumentTitle } from '../hooks/useDocumentTitle.js'

function ForbiddenPage() {
  useDocumentTitle('Нет доступа')
  return (
    <section className="details narrow">
      <h2>Нет доступа</h2>
      <p>Этот раздел доступен только сотрудникам аптеки.</p>
      <Link to="/">← Каталог</Link>
    </section>
  )
}

export default ForbiddenPage
