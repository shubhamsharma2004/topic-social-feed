import { fileURLToPath } from 'node:url'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vitest/config'

export default defineConfig({
  plugins: [react()],
  resolve: { alias: { '@': fileURLToPath(new URL('./src', import.meta.url)) } },
  server: { proxy: { '/api': process.env.API_PROXY ?? 'http://127.0.0.1:8000' } },
  test: {
    environment: 'jsdom',
    include: ['tests/frontend/**/*.test.tsx'],
    setupFiles: './tests/frontend/setup.ts',
  },
})
