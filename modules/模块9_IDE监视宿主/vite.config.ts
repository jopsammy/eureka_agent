import { defineConfig } from 'vite'
import dts from 'vite-plugin-dts'

/**
 * 模块9 库模式构建（F7 G-0，模块8 同构）。
 *
 * 硬性纪律：
 * - zod 不打 external——dist 自包含内联（zod 无单实例敏感性；host bundle 形态
 *   （G-1b，utilityProcess fork 单文件）要求依赖随包走，asar 内不可做 bare import 解析）；
 * - 双入口（G-1b 落地）：index = shared/ 纯逻辑库出口；host/watcherHost =
 *   utilityProcess fork 的可执行入口（产物 dist/host/watcherHost.js + .cjs，
 *   .cjs 为 fork 兼容性兜底——G-2 接线时按实测择一）；
 * - @parcel/watcher 等原生模块永不允许打进任一 bundle（增强B B2.1 #215：
 *   bundler 误打包 .node 引用翻车）——host 侧引擎依赖一律 external 并运行时解析；
 * - shared/ 零 Electron 依赖、零 Node 特有 API——三上下文（主进程/子进程/测试）通用。
 */
export default defineConfig({
  plugins: [dts({ include: ['src'], exclude: ['src/**/__tests__/**'] })],
  build: {
    lib: {
      entry: {
        index: 'src/index.ts',
        'host/watcherHost': 'src/host/watcherHost.ts'
      },
      formats: ['es', 'cjs']
    },
    rollupOptions: {
      // 原生/运行时解析依赖外置（@parcel/watcher 必须保持在此清单——防 #215
      // 内联 .node 翻车）；node: 内建模块外置（G-3a 起 host/ 侧引擎与 pipeline
      // 使用 node:fs/os/path/module——host bundle 是 utilityProcess Node 上下文，
      // 不得被 vite 默认 browser 兼容层替换成浏览器空壳）。
      external: [/^@parcel\/watcher($|\/)/, /^node:/]
    },
    sourcemap: false
  }
})
