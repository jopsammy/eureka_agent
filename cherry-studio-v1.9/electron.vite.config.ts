import react from '@vitejs/plugin-react-swc'
import { CodeInspectorPlugin } from 'code-inspector-plugin'
import { defineConfig } from 'electron-vite'
import { resolve } from 'path'
import { visualizer } from 'rollup-plugin-visualizer'

// assert not supported by biome
// import pkg from './package.json' assert { type: 'json' }
import pkg from './package.json'
import { buildProxyBootstrapPlugin } from './scripts/buildProxyBootstrapPlugin'
// E61 O-2（E51-c 同批附带补丁）：Vite 渲染层端口求值改经端口谱唯一真相源
// （portSpectrum.resolvePort('vite')：专用 env EUREKA_VITE_PORT 优先 > 5173 + offset，
// offset 求值含 self_iteration 模式）——消除「两处独立实现」漂移：此前本文件只认
// EUREKA_SPECTRUM_OFFSET，裸 env + EUREKA_SELF_ITERATION=1 启动时主进程侧口走
// 20000+ 偏移而 Vite 口停在 5173 主谱（O-2 病根）。该模块自述纯 Node 零副作用，
// 可被配置加载器直接执行（同文件已 import './package.json' 先例）。
// 变更文档：.trae/documents/20261002_模块0_会话复用残块锁修复E51c.md 第五章
import { resolvePort } from './src/main/apiServer/portSpectrum'
// F21 K5（2026-10-05）：多开实例构建面隔离——EUREKA_SPECTRUM_OFFSET → per-instance
// outDir/cacheDir/ELECTRON_ENTRY。根因与硬约束见
// .trae/documents/20261005_模块0_多开实例构建面隔离修复.md：
// offset 缺失/为 0（基线）⇒ 下方全部条件 spread 键缺席，配置对象与历史逐字节等价；
// offset≠0 ⇒ out-offset-<N>/{main,preload,renderer,proxy} + node_modules/.vite-offset-<N>，
// 消除「同仓第二 npm run dev 与在跑实例共享 out/ 与 deps 缓存」的互毁机制。
// ELECTRON_ENTRY 覆盖口实证：electron-vite 5.0.0 startElectron
//（dist/chunks/lib-q6ns0vZr.js:237 `entry = process.env.ELECTRON_ENTRY || '.'`，
// :102-120 设了即免检 package.json main）——使 electron 引导入口随 per-instance outDir 生效。
import { resolveInstanceBuildPlane } from './scripts/instanceBuildPlane'

const buildPlane = resolveInstanceBuildPlane(process.env, __dirname)
if (buildPlane.isolated && buildPlane.electronEntry && !process.env.ELECTRON_ENTRY) {
  process.env.ELECTRON_ENTRY = buildPlane.electronEntry
}

const visualizerPlugin = (type: 'renderer' | 'main') => {
  return process.env[`VISUALIZER_${type.toUpperCase()}`] ? [visualizer({ open: true })] : []
}

const isDev = process.env.NODE_ENV === 'development'
const isProd = process.env.NODE_ENV === 'production'

export default defineConfig({
  main: {
    plugins: [
      ...visualizerPlugin('main'),
      buildProxyBootstrapPlugin({
        dependencies: Object.keys(pkg.dependencies),
        isProd,
        rootDir: __dirname,
        // F21 K5：proxy 嵌套构建面随实例隔离（缺省仍 out/proxy，默认分支不变）
        ...(buildPlane.outDir ? { outDir: resolve(buildPlane.outDir, 'proxy') } : {})
      })
    ],
    resolve: {
      alias: {
        '@main': resolve('src/main'),
        '@types': resolve('src/renderer/src/types'),
        '@shared': resolve('packages/shared'),
        '@logger': resolve('src/main/services/LoggerService'),
        // T14.5 模块8：治理词表 + ide_panel 类型投影（纯 ESM 入口，零 React）
        '@ide-panel/governance': resolve('../modules/模块8_IDE协同面/dist/governance.js'),
        // F7 G-2 模块9：shared 纯逻辑 dist 投影（协议编解码/时钟常量/心跳对账格式——
        // 单真相源在模块9 clocks.ts，cherry 侧零魔法数复制；模块8 alias 先例同构）
        '@watcher-host': resolve('../modules/模块9_IDE监视宿主/dist/index.js'),
        // f9 T4 模块10（2026-09-18 人类授权 add-only 触点⑦）：黑盒探针编排器 dist 投影
        //（collector 纯逻辑 + shared 契约投影；模块8/9 alias 先例同构）
        '@eureka/blackbox': resolve('../modules/模块10_黑盒真相感知/dist/index.js'),
        '@mcp-trace/trace-core': resolve('packages/mcp-trace/trace-core'),
        '@mcp-trace/trace-node': resolve('packages/mcp-trace/trace-node')
      }
    },
    build: {
      // F21 K5：outDir 条件 spread——无 offset 时键缺席（electron-vite 预设 out/main，与历史一致）
      ...(buildPlane.outDir ? { outDir: resolve(buildPlane.outDir, 'main') } : {}),
      rollupOptions: {
        external: ['bufferutil', 'utf-8-validate', 'electron', ...Object.keys(pkg.dependencies)],
        output: {
          manualChunks: undefined, // 彻底禁用代码分割 - 返回 null 强制单文件打包
          inlineDynamicImports: true // 内联所有动态导入，这是关键配置
        },
        onwarn(warning, warn) {
          if (warning.code === 'COMMONJS_VARIABLE_IN_ESM') return
          warn(warning)
        }
      },
      sourcemap: false // 2026-09-20 F2：dev 主进程 49MB map 无消费者（日志栈帧均为 bundle 行号），每次启动纯写盘开销；调试需要时临时改回 isDev
    },
    esbuild: isProd ? { legalComments: 'none' } : {},
    optimizeDeps: {
      noDiscovery: isDev
    }
  },
  preload: {
    plugins: [
      react({
        tsDecorators: true
      })
    ],
    resolve: {
      alias: {
        '@shared': resolve('packages/shared'),
        '@mcp-trace/trace-core': resolve('packages/mcp-trace/trace-core')
      }
    },
    build: {
      // F21 K5：preload 随实例隔离（main 内 join(__dirname,'../preload') 相对引用自洽）
      ...(buildPlane.outDir ? { outDir: resolve(buildPlane.outDir, 'preload') } : {}),
      sourcemap: isDev
    }
  },
  renderer: {
    // F21 K5：renderer deps 缓存随实例隔离——rolldown-vite 原生 cacheDir 旋钮
    //（dist/node/chunks/node.js:35050 实证支持；缺省 = node_modules/.vite 共享写面，
    // 优化提交协议 safeRename(deps→deps_temp) 互换见 :31061-31091）；无 offset 时键缺席。
    ...(buildPlane.cacheDir ? { cacheDir: buildPlane.cacheDir } : {}),
    // 2026-09-20 f9 N7 修复：dev server 绑 IPv4 回环——默认 bind localhost 在 Node 17+ 优先解析
    // ::1，与黑盒 N7 冻结契约 endpoint 127.0.0.1:5173 地址族错位致 DEV 恒 FAILED。
    // 现实对齐契约（人类裁「改 Vite 绑定」），变更档：.trae/documents/20260920_模块0_修复N7探针地址族不匹配.md
    server: {
      host: '127.0.0.1',
      // E59（F14d/SB8·L1）：Vite 渲染层端口 env 化——专用 env EUREKA_VITE_PORT 优先，
      // 否则 5173 + 整体偏移。strictPort:false 保留既有顺延。
      // E61 O-2（E51-c 同批）：求值收敛到 portSpectrum.resolvePort('vite') 唯一真相源
      //（含 self_iteration 偏移），不再本文件内联复制一份谱逻辑。
      // 变更文档：.trae/documents/20261002_模块0_端口谱集中化与可偏移E59.md
      //          .trae/documents/20261002_模块0_会话复用残块锁修复E51c.md 第五章
      port: resolvePort('vite'),
      strictPort: false,
      // 2026-09-26 f13 T9-A.2：fs.allow 增列 ../modules ——纵深防御项（非主因修复）。
      // T9-A.1 已证 rolldown-vite 7.3.0 的 safeModulePaths 使经 alias 解析的仓外文件豁免
      // fs.strict 拦截（fsallow_cold.json），此处增列仅为后续版本行为回退兜底。
      // 注意：自定义 allow 会整体替换默认 workspace root 推导，故必须同时显式保留 __dirname。
      fs: {
        allow: [__dirname, resolve('../modules')]
      }
    },
    plugins: [
      (async () => (await import('@tailwindcss/vite')).default())(),
      react({
        tsDecorators: true
      }),
      // F11 A/B（2026-09-20）：CodeInspectorPlugin 关/开对 module-top 口径影响在噪声内（35.9s vs 31.9s，反向），否决，维持原状
      ...(isDev ? [CodeInspectorPlugin({ bundler: 'vite' })] : []), // 只在开发环境下启用 CodeInspectorPlugin
      ...visualizerPlugin('renderer')
    ],
    resolve: {
      alias: {
        // T14.5 模块8 薄挂点（须在 '@ide-panel' 精确键之前声明子路径键）：
        // 面板资产 = 模块8 dist；governance 子路径 = 纯常量/类型入口
        '@ide-panel/governance': resolve('../modules/模块8_IDE协同面/dist/governance.js'),
        '@ide-panel': resolve('../modules/模块8_IDE协同面/dist/index.js'),
        // f9 T8 实机窗口先红修复（2026-09-19）：渲染层 blackboxHost.ts 消费 '@eureka/blackbox'，
        // 此前别名仅存在 main 段（T4 触点⑦）致 dev 卡启动页；与 main 段同值、模块8 先例同构。
        // 变更文档：.trae/documents/20260919_模块10_渲染层blackbox别名缺口.md
        '@eureka/blackbox': resolve('../modules/模块10_黑盒真相感知/dist/index.js'),
        // 模块12 薄挂点（源码 alias：R0 迁移期直接消费 TS；R3 再切 dist 构建门）。
        '@eureka/cluster-tree': resolve('../modules/模块12_集群树可视化/src/index.ts'),
        // 模块17 #8：双态徽标轻量入口（不拉 cluster-tree 重 barrel，隔离 lucide/Canvas 依赖）。
        '@eureka/session-status': resolve('../modules/模块12_集群树可视化/src/sessionStatus.ts'),
        // f37 H-13b（2026-10-31）：Homura-s-gun 星座 UI 库 dist 投影（模块13，H-13a 产物）
        '@eureka/hsg-ui': resolve('../modules/模块13_Homura-s-gun锚点契约/ui/dist/index.js'),
        // T14.5 单例钉（防 React 双实例事故复发 + 上下文携带库同实例）：
        // 模块8 dist 内裸导入一律钉回 cherry node_modules 副本
        react: resolve('node_modules/react'),
        'react-dom': resolve('node_modules/react-dom'),
        'react-i18next': resolve('node_modules/react-i18next'),
        i18next: resolve('node_modules/i18next'),
        'styled-components': resolve('node_modules/styled-components'),
        antd: resolve('node_modules/antd'),
        'lucide-react': resolve('node_modules/lucide-react'),
        motion: resolve('node_modules/motion'),
        // monaco/xterm 已迁入模块8（cherry package.json 已移除）——钉到模块8 副本。
        // 深路径精确键须在 'monaco-editor' 前缀键之前：monaco@0.56 exports 模式映射
        // './*.js'→'./esm/vs/*.js' 会被目录级 alias 前缀拼接绕过（拼出不存在路径，
        // rolldown-vite extractExportsData 直接 readFileSync 炸 ENOENT），此处显式钉真实文件。
        'monaco-editor/editor/editor.api.js': resolve(
          '../modules/模块8_IDE协同面/node_modules/monaco-editor/esm/vs/editor/editor.api.js'
        ),
        // F21-E1（2026-10-05）：markdown-only 语言注册深路径 ×2（模块8 monacoLoader
        // registerMarkdownLanguage 动态 import 的两个 specifier）——缺失即同款 ENOENT
        // （调研 probe_run1 实证；钉法同上 editor.api.js 先例）。
        'monaco-editor/languages/definitions/markdown/register.js': resolve(
          '../modules/模块8_IDE协同面/node_modules/monaco-editor/esm/vs/languages/definitions/markdown/register.js'
        ),
        'monaco-editor/languages/definitions/markdown/markdown.js': resolve(
          '../modules/模块8_IDE协同面/node_modules/monaco-editor/esm/vs/languages/definitions/markdown/markdown.js'
        ),
        'monaco-editor': resolve('../modules/模块8_IDE协同面/node_modules/monaco-editor'),
        '@xterm/xterm': resolve('../modules/模块8_IDE协同面/node_modules/@xterm/xterm'),
        // f42 T0-R（2026-12-01）：TUI 终端窗口独立 HTML 入口需 fit addon，
        // 镜像上一行 @xterm/xterm 的模块8 node_modules 写法（cherry 根无该包）。
        '@xterm/addon-fit': resolve('../modules/模块8_IDE协同面/node_modules/@xterm/addon-fit'),
        // IDE PDF 浏览能力：pdfjs-dist 已迁入模块8（cherry package.json 不持有）。
        // 深路径精确键须在 'pdfjs-dist' 前缀键之前声明（同 monaco 深路径先例：目录级 alias
        // 前缀拼接会拼出不存在路径，rolldown-vite extractExportsData readFileSync 炸 ENOENT）。
        'pdfjs-dist/build/pdf.mjs': resolve(
          '../modules/模块8_IDE协同面/node_modules/pdfjs-dist/build/pdf.mjs'
        ),
        'pdfjs-dist/build/pdf.worker.mjs': resolve(
          '../modules/模块8_IDE协同面/node_modules/pdfjs-dist/build/pdf.worker.mjs'
        ),
        'pdfjs-dist': resolve('../modules/模块8_IDE协同面/node_modules/pdfjs-dist'),
        '@renderer': resolve('src/renderer/src'),
        '@shared': resolve('packages/shared'),
        '@types': resolve('src/renderer/src/types'),
        '@logger': resolve('src/renderer/src/services/LoggerService'),
        '@mcp-trace/trace-core': resolve('packages/mcp-trace/trace-core'),
        '@mcp-trace/trace-web': resolve('packages/mcp-trace/trace-web'),
        '@cherrystudio/ai-core/provider': resolve('packages/aiCore/src/core/providers'),
        '@cherrystudio/ai-core/built-in/plugins': resolve('packages/aiCore/src/core/plugins/built-in'),
        '@cherrystudio/ai-core': resolve('packages/aiCore/src'),
        '@cherrystudio/extension-table-plus': resolve('packages/extension-table-plus/src'),
        '@cherrystudio/ai-sdk-provider': resolve('packages/ai-sdk-provider/src')
      }
    },
    optimizeDeps: {
      exclude: ['pyodide'],
      // 2026-09-26 f13 T9-A.2（C1 主因修复）：optimizeDeps.include 预登记。
      // 实证依据 = 暖态 504 chunk 去重名单（evidence/T9A/warm_504_chunks.txt，302 项）×
      // 冷态 metadata 219 项 optimized 交叉：以下 11 项为运行时动态 import 持续发现的重型包
      // （mermaid/shiki/各语言扩展等），暖会话重优化期 100ms debounce 逐批发现 → 每 run 完成
      // 瞬间 newDepsDiscovered 复置 → cancel 不提交 → 全量 dep chunk 504（cancel-livelock）。
      // include 化 = 把动态发现前移为首遍优化即覆盖（holdUntilCrawlEnd 正常提交路径），
      // 消除 cancel-livelock 触发源。11 项键名已逐项核对 node_modules 存在性/导出名
      // 及冷态 metadata optimized 键名（monaco 深路径经 renderer alias 钉到模块8 副本）。
      include: [
        'mermaid',
        'shiki',
        '@shikijs/markdown-it/core',
        '@uiw/codemirror-extensions-langs',
        '@codemirror/lang-json',
        '@viz-js/lang-dot',
        '@viz-js/viz',
        'codemirror-lang-mermaid',
        'qrcode.react',
        'lucide-react/dynamic',
        'monaco-editor/editor/editor.api.js',
        // F21-E1（2026-10-05）：markdown-only 注册深路径预登记（对齐 f13 T9-A.2
        // include 化先例——运行时动态 import 持续发现会触发 cancel-livelock 类
        // 重优化抖动；alias 精确键见上方）。
        'monaco-editor/languages/definitions/markdown/register.js',
        'monaco-editor/languages/definitions/markdown/markdown.js',
        // IDE PDF 浏览能力：pdfjs 主入口预登记，防运行时动态发现触发 cancel-livelock
        // 重优化抖动（对齐 f13 T9-A.2 / F21-E1 include 化先例；alias 精确键见上方）。
        // worker 深路径不在此登记：worker 由模块8 以 `?worker&inline` 打包，cherry 侧
        // 不经裸包 specifier 消费 pdf.worker.mjs（若后续接线改为裸包引用再补登记）。
        'pdfjs-dist/build/pdf.mjs'
      ],
      esbuildOptions: {
        target: 'esnext' // for dev
      }
    },
    // 2026-09-20 F3 A/B：warmup 实测反致渲染段劣化 ~10s（与 Electron 启动争 CPU +
    // 窗口请求排在预热队列后），已回退。证据：.trae/documents/20260920_模块0_dev构建层提速.md
    worker: {
      format: 'es'
    },
    build: {
      // F21 K5：renderer 产物目录随实例隔离（无 offset 时键缺席 = out/renderer）
      ...(buildPlane.outDir ? { outDir: resolve(buildPlane.outDir, 'renderer') } : {}),
      target: 'esnext', // for build
      rollupOptions: {
        input: {
          index: resolve(__dirname, 'src/renderer/index.html'),
          miniWindow: resolve(__dirname, 'src/renderer/miniWindow.html'),
          selectionToolbar: resolve(__dirname, 'src/renderer/selectionToolbar.html'),
          selectionAction: resolve(__dirname, 'src/renderer/selectionAction.html'),
          traceWindow: resolve(__dirname, 'src/renderer/traceWindow.html'),
          // f42 T0-R（2026-12-01）：module16 TUI 的独立终端窗口入口（xterm 渲染面）。
          tuiTerminal: resolve(__dirname, 'src/renderer/tuiTerminal.html')
        },
        onwarn(warning, warn) {
          if (warning.code === 'COMMONJS_VARIABLE_IN_ESM') return
          warn(warning)
        }
      }
    },
    esbuild: isProd ? { legalComments: 'none' } : {}
  }
})
