import { defineConfig } from 'vite'
import dts from 'vite-plugin-dts'

/**
 * 模块10 库模式构建（f9 P2，模块8/9 同构先例）。
 *
 * 硬性纪律：
 * - 单入口 index = shared/ 纯逻辑库出口；collector/（探针编排，宿主能力依赖注入）
 *   与 ui/（生命链/演出/面板/导出）属后续批次填充，入口届时追加；
 * - react/react-dom 永不允许打进 bundle（模块8 先例：externalize 防双实例）——
 *   本批 shared/ 零 React，该 external 为 ui/ 批次预置防线；
 * - node: 内建模块与 electron 一律 external——shared/ 本就不许用（depDag 断言钉死），
 *   collector/ 的宿主能力经依赖注入传入，不直触 Electron/Node；
 * - 消费形态：cherry 经 vite alias 消费 dist；改 src/ 后必须 rebuild（模块8 no-op 教训，
 *   tasks.md §四 纪律 12）。
 */
export default defineConfig({
  plugins: [dts({ include: ['src'], exclude: ['src/**/__tests__/**'] })],
  build: {
    lib: {
      entry: {
        index: 'src/index.ts'
      },
      formats: ['es', 'cjs']
    },
    rollupOptions: {
      // f9 T5 留痕：/^react($|\/)/ 覆盖 jsx-runtime 子路径（react-jsx 转换产物
      // import 'react/jsx-runtime' 不匹配裸 'react' 条目，不补则 rollup 解析失败）
      external: [/^react($|\/)/, 'react-dom', 'electron', /^node:/]
    },
    sourcemap: false
  }
})
