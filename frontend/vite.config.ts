import { execFile } from 'node:child_process'
import { defineConfig, loadEnv, type Plugin } from 'vite'
import vue from '@vitejs/plugin-vue'

// Dev only: regenerate src/api/api.ts (bun run api) whenever the backend's OpenAPI spec changes,
// e.g. after uvicorn --reload picked up a route change. Vite then hot-reloads the new client.
// ponytail: polls every 2s, a uvicorn-side hook would avoid the polling if it ever matters
function openapiWatch(backend: string): Plugin {
  let last: string | undefined
  const poll = async () => {
    try {
      const spec = await (await fetch(`${backend}/openapi.json`)).text()
      if (spec === last) return
      last = spec
      execFile('bun', ['run', '--silent', 'api'], { env: { ...process.env, OPENAPI: `${backend}/openapi.json` } },
        err => console.log(err ? `[api] generation failed: ${err.message}` : '[api] src/api/api.ts regenerated'))
    } catch {
      // backend not up (yet): keep the committed client
    }
  }
  return {
    name: 'openapi-watch',
    apply: 'serve',
    configureServer(server) {
      poll()
      const timer = setInterval(poll, 2000)
      server.httpServer?.on('close', () => clearInterval(timer))
    },
  }
}

export default defineConfig(({ mode }) => {
  const { VITE_API_URL } = loadEnv(mode, import.meta.dirname)
  return {
    plugins: [vue(), openapiWatch(VITE_API_URL || 'http://127.0.0.1:8000')],
    // served by FastAPI's catch-all static mount (service/main.py)
    build: { outDir: '../service/static', emptyOutDir: true },
  }
})
