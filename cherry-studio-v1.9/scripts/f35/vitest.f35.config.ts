/**
 * f35 W4-P4 minimal unit-test config.
 *
 * The full renderer project loads electron-vite plugins and eagerly optimizes
 * the whole renderer dependency graph, which exceeds the F40 1536MB ceiling
 * for a pure TypeScript service test. This config keeps only the aliases and
 * a jsdom environment (settings slice reads navigator.language at init).
 */
import { resolve } from 'path'
import { defineConfig } from 'vitest/config'

export default defineConfig({
  resolve: {
    alias: {
      '@renderer': resolve('src/renderer/src'),
      '@shared': resolve('packages/shared'),
      '@types': resolve('src/renderer/src/types'),
      '@logger': resolve('src/renderer/src/services/LoggerService')
    }
  },
  test: {
    environment: 'jsdom',
    include: ['src/renderer/src/services/soundscape/__tests__/**/*.test.ts'],
    pool: 'forks',
    poolOptions: { forks: { singleFork: true } }
  }
})
