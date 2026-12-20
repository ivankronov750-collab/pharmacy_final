function Pagination({ page, pages, onChange }) {
  if (pages <= 1) {
    return null
  }
  const numbers = Array.from({ length: pages }, (_, index) => index + 1)

  return (
    <nav className="pagination" aria-label="Страницы каталога">
      <button
        type="button"
        className="secondary"
        disabled={page <= 1}
        onClick={() => onChange(page - 1)}
      >
        ←
      </button>
      {numbers.map((number) => (
        <button
          key={number}
          type="button"
          className={number === page ? '' : 'secondary'}
          aria-current={number === page ? 'page' : undefined}
          onClick={() => onChange(number)}
        >
          {number}
        </button>
      ))}
      <button
        type="button"
        className="secondary"
        disabled={page >= pages}
        onClick={() => onChange(page + 1)}
      >
        →
      </button>
    </nav>
  )
}

export default Pagination
