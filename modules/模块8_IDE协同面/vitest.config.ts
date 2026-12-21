import { realpathSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { defineConfig } from 'vitest/config'

/**
 * 模块8 独立测试链（迁移的 idepanel jsdom 用例在此跑通）。
 *
 * root 显式钉死（2026-10-06 F21 收口整备批基建修复）：
 * Windows 盘符大小写文件系统层不敏感，但 Node 模块缓存 key 大小写敏感。
 * 若以小写盘符 cwd（如 d:\eureka_agent\...）启动，vitest root 继承小写，
 * runner 以小写 URL 加载 react 形成第二实例，与 react-dom 原生 require 的
 * realpath 大写份分裂 → ReactCurrentDispatcher 分叉 → null.useState 全炸
 * （F21 R1-A 登记的「基建阻断」，详见 20261006_模块8_组件测试基建修复.md）。
 * realpathSync 返回文件系统真实大小写（import.meta.url 自身也继承启动 cwd
 * 的大小写，故必须再过一层 realpath 归一），与启动 cwd 大小写解耦。
 */
export default defineConfig({
  root: realpathSync(fileURLToPath(new URL('./', import.meta.url))),
  test: {
    name: 'module8-ide-panel',
    environment: 'jsdom',
    globals: true,
    include: ['src/**/__tests__/**/*.{test,spec}.{ts,tsx}'],
    pool: 'forks'
  }
})
