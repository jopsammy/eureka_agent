import { defineConfig } from 'vitest/config'
import { realpathSync } from 'node:fs'
import { fileURLToPath } from 'node:url'

export default defineConfig({
  root: realpathSync(fileURLToPath(new URL('../', import.meta.url))),
  test: {
    name: 'hsg-ui-v3-dist',
    environment: 'jsdom',
    globals: true,
    include: ['tests/**/*.v3.test.mjs'],
    pool: 'forks'
  }
})
