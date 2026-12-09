import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import { readFileSync } from 'node:fs'

let apiPort = process.env.FINPILOT_API_PORT
if (!apiPort) {
  try {
    apiPort = readFileSync(new URL('../.env', import.meta.url), 'utf8')
      .match(/^FINPILOT_API_PORT\s*=\s*["']?(\d+)["']?\s*$/m)?.[1]
  } catch (error) {
    if ((error as NodeJS.ErrnoException).code !== 'ENOENT') throw error
  }
}

const proxy = {
  '/api/v1': {
    target: `http://127.0.0.1:${apiPort || '8000'}`,
    // Preserve the browser's host so Django can validate the CSRF Origin.
    changeOrigin: false,
  },
}

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: { proxy },
  preview: { proxy },
})
