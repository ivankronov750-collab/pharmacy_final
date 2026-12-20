import { Component } from 'react'

// Граница ошибок: если при отрисовке страницы что-то упало, пользователь видит сообщение
// и кнопку «Попробовать снова», а не белый экран. Работает только для ошибок отрисовки;
// ошибки запросов страницы обрабатывают сами.
class ErrorBoundary extends Component {
  state = { error: null }

  static getDerivedStateFromError(error) {
    return { error }
  }

  componentDidCatch(error, info) {
    console.error('Ошибка отрисовки:', error, info.componentStack)
  }

  render() {
    if (this.state.error === null) {
      return this.props.children
    }
    return (
      <section className="details narrow" role="alert">
        <h2>Что-то пошло не так</h2>
        <p>Страница не смогла отобразиться. Попробуйте ещё раз или вернитесь в каталог.</p>
        <div className="cart-actions">
          <button type="button" onClick={() => this.setState({ error: null })}>
            Попробовать снова
          </button>
          <a href="/">В каталог</a>
        </div>
      </section>
    )
  }
}

export default ErrorBoundary
