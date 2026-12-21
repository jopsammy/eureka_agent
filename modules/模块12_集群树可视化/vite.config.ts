import { defineConfig } from 'vite'
import dts from 'vite-plugin-dts'

/**
 * 模块12 库模式构建。
 * - react/react-dom/styled-components 全部 externalize，避免 React 双实例。
 * - 对外只暴露 `@eureka/cluster-tree`；host port 为渲染层内部接口，不升级 public 契约。
 */
const HOST_EXTERNAL = /^(react|react-dom|styled-components)(\/.*)?$/

export default defineConfig({
  plugins: [
    dts({
      include: ['src'],
      exclude: ['src/**/__tests__/**']
    })
  ],
  build: {
    lib: {
      entry: { index: 'src/index.ts' },
      formats: ['es']
    },
    rollupOptions: {
      external: (id: string) => HOST_EXTERNAL.test(id)
    },
    sourcemap: false
  }
})
