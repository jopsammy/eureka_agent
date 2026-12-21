import { defineConfig } from 'vitest/config'

/** 模块10 独立测试链（f9 P2）。node 环境——shared/ 三上下文通用，测试不引入 jsdom
 * （根 AGENTS.md §4.8：jsdom renderer project 已定论环境级不可用，禁止再投入修复）。 */
export default defineConfig({
  test: {
    name: 'module10-blackbox',
    environment: 'node',
    globals: true,
    include: ['src/**/__tests__/**/*.{test,spec}.ts'],
    pool: 'forks'
  }
})
