import { defineConfig } from 'vite'
import dts from 'vite-plugin-dts'

/**
 * H-13a · @eureka/hsg-ui 库模式构建。
 * - react/react-dom/styled-components externalize，避免宿主双实例。
 * - H-13c 的 bundled snapshot 作为静态 JSON 打进产物（P0 不依赖 8779）。
 */
const HOST_EXTERNAL = /^(react|react-dom|styled-components)(\/.*)?$/

export default defineConfig({
  plugins: [
    dts({
      include: ['react/src'],
      exclude: ['react/src/**/__tests__/**'],
      entryRoot: 'react/src'
    })
  ],
  build: {
    lib: {
      entry: { index: 'react/src/index.ts' },
      formats: ['es']
    },
    rollupOptions: {
      external: (id: string) => HOST_EXTERNAL.test(id)
    },
    sourcemap: false
  }
})
