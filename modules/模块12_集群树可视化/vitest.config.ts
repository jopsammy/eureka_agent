import { realpathSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { defineConfig } from 'vitest/config'

export default defineConfig({
  root: realpathSync(fileURLToPath(new URL('./', import.meta.url))),
  test: {
    name: 'module12-cluster-tree',
    environment: 'jsdom',
    globals: true,
    include: ['src/**/__tests__/**/*.{test,spec}.{ts,tsx}'],
    pool: 'forks'
  }
})
