# Аптека — фронтенд (React)

> Общее описание проекта, запуск обеих частей и таблица API — в корневом [README.md](../README.md).

React 19 + Vite 8 + React Router 8. Данные берёт у Django-бэкенда (`../backend`) по REST API.

## Запуск

Сначала запустите бэкенд (порт 8000), иначе каталог будет пустым, а Vite покажет `http proxy error`.

```bash
npm install
npm run dev        # http://localhost:5173
npm run lint       # oxlint
npm run build      # сборка в dist/
```

Нужен Node.js 22.22 или новее (требование React Router 8).

## Настройки окружения

`VITE_API_URL` — адрес API. По умолчанию пусто: запросы идут на `/api/...` того же адреса, а в разработке их проксирует Vite (`vite.config.js`: `/api` → `http://127.0.0.1:8000`). Чтобы обращаться к другому серверу, скопируйте `.env.example` в `.env.local` и укажите адрес. Любые `VITE_`-переменные попадают в браузер, секретов в них быть не должно. Для другого адреса Django должен разрешить его в `CORS_ALLOWED_ORIGINS` (`backend/config/settings.py`).

## Структура

```
src/
├── api.js          все запросы к API: JWT, автообновление access, multipart для фото, ошибки DRF по полям
├── context/        Auth, Catalog (кэш препаратов), Cart, Favorites, Notifications — провайдеры и хуки доступа
├── hooks/          useDebounce, useDocumentTitle, useInterval, useObjectUrl
├── components/     Layout, Header, RequireAuth, RequireManager, StaffLayout, ErrorBoundary, Toast,
│                   Filters, Pagination, ProductCard, ProductSkeletons, FavoriteButton, ThemeToggle, формы
├── pages/          Catalog, Product, Cart, Checkout, Login, Register, MyOrders, Order, Profile,
│                   Favorites, Notifications, StaffOrders, StaffProducts, StaffProductForm, Forbidden, NotFound
├── utils/          catalog.js (константы, соответствие параметрам API), errors.js, format.js, cartReducer.js, cartStorage.js, tokenStorage.js
├── App.jsx         таблица маршрутов (страницы, не нужные всем, подключаются лениво)
├── App.css         стили, тема на переменных, адаптив от 360 px
└── main.jsx        BrowserRouter и провайдеры
docs/               заметки к лабораторным работам
```
