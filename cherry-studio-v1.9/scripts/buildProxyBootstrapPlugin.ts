import { builtinModules } from 'node:module'

import { resolve } from 'path'
import { build as viteBuild, type Plugin } from 'vite'

interface BuildProxyBootstrapPluginOptions {
  dependencies: string[]
  isProd: boolean
  rootDir: string
  // F21 K5（2026-10-05）：多开实例构建面隔离——per-instance outDir 覆盖口；
  // 缺省 = resolve(rootDir, 'out/proxy')（与历史行为逐字节一致）
  outDir?: string
}

export const buildProxyBootstrapPlugin = ({
  dependencies,
  isProd,
  rootDir,
  outDir
}: BuildProxyBootstrapPluginOptions): Plugin => {
  return {
    name: 'cherry-build-proxy-bootstrap',
    apply: 'build',
    async closeBundle() {
      await viteBuild({
        configFile: false,
        publicDir: false,
        resolve: {
          mainFields: ['module', 'jsnext:main', 'jsnext'],
          conditions: ['node']
        },
        build: {
          outDir: outDir ?? resolve(rootDir, 'out/proxy'),
          target: 'node22',
          minify: false,
          reportCompressedSize: false,
          copyPublicDir: false,
          lib: {
            entry: resolve(rootDir, 'src/main/services/proxy/bootstrap.ts'),
            formats: ['cjs'],
            fileName: () => 'index.js'
          },
          rollupOptions: {
            external: [
              'electron',
              /^electron\/.+/,
              ...builtinModules.flatMap((moduleName) => [moduleName, `node:${moduleName}`]),
              ...dependencies
            ]
          }
        },
        esbuild: isProd ? { legalComments: 'none' } : {}
      })
    }
  }
}
