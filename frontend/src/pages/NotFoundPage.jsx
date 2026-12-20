import { Link } from 'react-router'
import { useDocumentTitle } from '../hooks/useDocumentTitle.js'

function NotFoundPage() {
  useDocumentTitle('Страница не найдена')
  return (
    <section className="details narrow">
      <h2>Страница не найдена</h2>
      <Link to="/">← Каталог</Link>
    </section>
  )
}

export default NotFoundPage
