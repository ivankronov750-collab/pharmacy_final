import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    // Запросы к /api уходят с сервера Vite в Django, браузер видит один источник — CORS не нужен.
    // 127.0.0.1, а не localhost: так прокси не пытается подключиться по IPv6.
    proxy: {
      '/api': { target: 'http://127.0.0.1:8000', changeOrigin: true },
    },
  },
})
