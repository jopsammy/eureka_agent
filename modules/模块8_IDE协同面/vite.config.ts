import { defineConfig } from 'vite'
import dts from 'vite-plugin-dts'

/**
 * 模块8 库模式构建（S4.5 T14.5）。
 *
 * 硬性纪律：
 * - react/react-dom 及全部宿主上下文携带库（react-i18next/styled-components/antd 等）
 *   一律 external——dist 严禁内联 react（本仓有 React 双实例事故前科）；cherry 侧
 *   经 vite alias 钉到 cherry node_modules 单一实例；
 * - monaco-editor / @xterm/xterm / @xterm/addon-fit 同属 external（依赖已迁入模块8，运行时经
 *   dist 所在目录向上解析到模块8 node_modules——cherry 不再持有这两份依赖；
 *   addon-fit 系 F21 E3 引入，正则扩为 @xterm/(xterm|addon-fit)——spec §三 E3 C1 行
 *   登记式更正 2026-10-05：原「@xterm/* 已在 external 正则内」实测为假）；
 * - 双入口：index（全部面板组件 + store）/ governance（纯常量 + 类型投影，
 *   供 cherry 主进程/preload 消费，零 React 依赖）。
 */
const HOST_EXTERNAL = /^(react|react-dom|react-i18next|i18next|styled-components|antd|lucide-react|motion|monaco-editor|pdfjs-dist|@xterm\/(xterm|addon-fit))(\/.*)?$/

export default defineConfig({
  plugins: [
    dts({
      include: ['src'],
      // __tests__ 测试域 + 基建哨兵探针（src/probePureJsx.tsx / src/probeDual.tsx——
      // 仅供测试 import，非面板 API，且探针文件自注「勿合流」——排除以保持 dist
      // 计件纯净；基建修复批基线 24 件，F21 B1 新增 IdeTerminalTabs 产品组件后 25 件。
      // 见 20261006_模块8_组件测试基建修复.md）。
      exclude: ['src/**/__tests__/**', 'src/probePureJsx.tsx', 'src/probeDual.tsx']
    })
  ],
  worker: {
    format: 'es'
  },
  build: {
    lib: {
      entry: {
        index: 'src/index.ts',
        governance: 'src/governance.ts'
      },
      formats: ['es']
    },
    rollupOptions: {
      external: (id: string) => HOST_EXTERNAL.test(id)
    },
    sourcemap: false
  }
})
