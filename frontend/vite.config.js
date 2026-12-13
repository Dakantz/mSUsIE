import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

const api = 'http://127.0.0.1:8000'

export default defineConfig({
  plugins: [vue()],
  // served by FastAPI's catch-all static mount (service/main.py)
  build: { outDir: '../service/static', emptyOutDir: true },
  // `npm run dev`: hot reload on :5173, API + images proxied to uvicorn on :8000
  server: {
    proxy: { '/query-image': api, '/paths': api, '/clipart': api }, // '/clipart' also covers /cliparts
  },
})
