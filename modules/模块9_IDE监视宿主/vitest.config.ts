import { defineConfig } from 'vitest/config'

/** 模块9 独立测试链（F7 G-0）。node 环境——shared/ 三上下文通用，测试不引入 jsdom。 */
export default defineConfig({
  test: {
    name: 'module9-watcher-host',
    environment: 'node',
    globals: true,
    include: ['src/**/__tests__/**/*.{test,spec}.ts'],
    pool: 'forks'
  }
})
