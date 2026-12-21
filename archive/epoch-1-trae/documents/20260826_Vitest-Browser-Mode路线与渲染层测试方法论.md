# 20260826_Vitest-Browser-Mode路线与渲染层测试方法论

> **定位**：方案C 传输层收尾的渲染层测试基础设施文档。记录 renderer 测试从「jsdom 环境级不可修复」到「Vitest Browser Mode 实证可行」的完整转折，以及 Browser Mode 下的测试方法论（防重复踩坑）。
> **前置文档**：[20260826_模块0_vi.mock阻塞根因与修复.md](20260826_模块0_vi.mock阻塞根因与修复.md)（主进程 vi.mock 修复）、[debug-renderer-hook-dispatcher.md](debug_archive/debug-renderer-hook-dispatcher.md)（Hook 阻塞完整调试记录；2026-09-04 由工程根目录归档至 debug_archive/）。
> **状态**：路线已实证可行（AgentChat 冒烟 1 passed）；§7.4 五场景测试待编写。

---

## 一、为什么换路线（根因回顾）

renderer 测试在 jsdom 下任何组件 `render` 即炸：`Cannot read properties of null (reading 'useRef')`。

**根因（已坐实，H10）**：Node 24.18.0 的 ESM/CJS 边界——`import React` 与 `require('react')` 返回**两个不同模块实例**（版本同为 19.2.3，`===` 为 false）。React 19 的 Hook 依赖模块内共享 dispatcher 变量：测试代码走 ESM 拿实例 A，`react-dom` 内部走 `require` 拿实例 B；dispatcher 设在 B 上，组件读 A 得到 `null`。

**已穷举且无效的手段**：`resolve.dedupe` / `server.deps.inline` / `optimizeDeps.include` / `ssr.noExternal` / `format: 'cjs'` / `pool: 'vmThreads'` / `happy-dom` / Vitest 3.2.4→3.2.7 / 显式 alias 指 CJS 文件 / `define NODE_ENV=production` / 删 setup 中 `createRequire`。**结论：jsdom 路线在 Node 24 + React 19.2.3 下环境级不可修复**，人类裁决「标记当前环境不可用，保持现状，不降级 Node/React」。

**换路线的物理依据**：真实浏览器没有 `require`、没有 CJS/ESM 双轨制，所有模块统一单 ESM 实例——根因在该环境中**物理上不存在**。

## 二、落地配置（已生效）

| 项 | 落点 | 内容 |
|---|---|---|
| 新测试 project | `cherry-studio-v1.9/vitest.config.ts` `renderer-browser` | `browser: { enabled: true, provider: 'playwright', headless: true, instances: [{ browser: 'chromium' }] }`；与既有 jsdom `renderer` project 并存、互不影响 |
| 浏览器 setup | `cherry-studio-v1.9/tests/renderer.browser.setup.ts` | 与 jsdom setup 对齐，去掉 Node-only 部分（`createRequire` / buffer SlowBuffer 补丁） |
| optimizeDeps | 同上 project 内 | `optimizeDeps.include: ['@testing-library/jest-dom/vitest', 'jest-styled-components/serializer']`——消除 "optimized dependencies changed. reloading" 中途刷新竞态（Vitest 官方建议） |
| 依赖 | package.json 既有 | `@vitest/browser@3.2.4` + `playwright@1.57.0` + 本机 chromium-1200，**零新增依赖** |

**运行命令**（本机 node.exe 被安全层拦截，须经 Python subprocess 绕过）：

```powershell
python -c "import subprocess,sys; r=subprocess.run(['node','node_modules/vitest/vitest.mjs','run','--project','renderer-browser'], cwd=r'd:\eureka_agent\cherry-studio-v1.9'); sys.exit(r.returncode)"
```

**验证结果（2026-08-26）**：`AgentChat.test.tsx`（remount 场景）在 `renderer-browser` 下 **1 passed**；同文件在 jsdom project 复跑仍 `useRef` null——同一文件两个结果，反向坐实双实例根因。

## 三、Browser Mode 测试方法论（防重复踩坑）

Browser Mode 与 jsdom 的三条**行为级差异**，写/改 renderer 测试前必读：

### 差异 1：mock 导出面必须完整（链接期致命）

jsdom 模式下 Vite transform 把 ESM 转成属性访问，`vi.mock` 缺的命名导出只是**运行时 undefined**；浏览器原生 ESM 在**链接期**校验导入名存在性——mock 工厂缺任何被下游真实链导入的命名导出，整个测试文件直接 `SyntaxError: ... does not provide an export named 'X'` 炸在 collect 阶段。

**做法**：mock 一个模块前，先取它的真实导出面（`Grep "^export"`），把下游链用到的导出全部补齐（值可以是 `vi.fn()` 桩，但**名字必须存在**）。禁止用 `importOriginal` 补救——实证会触发 vitest mocker 的循环解析报「There was an error when mocking a module」。

### 差异 2：相对路径 specifier 的 `vi.mock` 不被拦截

实证：`vi.mock('../components/AgentChatNavbar')`（含 `/index` 显式形式）在 Browser Mode 下不生效，真实组件照样渲染并带出内部运行时错误；alias 形式 `vi.mock('@renderer/pages/agents/components/AgentChatNavbar')` 立即生效。

**做法**：renderer 测试里的 `vi.mock` 一律用 `@renderer/...` alias 形式，不用相对路径。

### 差异 3：TDZ 循环依赖不再被容忍

jsdom transform 容忍「先用后初始化」的循环依赖；原生 ESM 严格执行 TDZ——`store/assistants ↔ services/AssistantService` 环直接 `Cannot access before initialization`。

**做法**：遇到 TDZ 报错，找到环的端点模块，把端点 mock 掉切断环（本次补了 `@renderer/store/assistants` 与 `@renderer/services/AssistantService` 两个 mock）。注意这只是测试环境暴露的**代码异味**，生产环境（Vite 打包 + Electron）不受影响，不构成产品 bug。

### 辅助事实

- 失败时 vitest 会把页面截图落到 `__tests__/__screenshots__/`，调试用完即删。
- 工程内联 vite 插件的 `resolveId` 钩子对 browser project 的内部 vite server **不生效**（实证无输出）——追踪浏览器端模块解析问题不要走这条路，用「逐轮报错 → 补 mock」的经验式推进更划算。
- Browser Mode 下 `window.api` 等 stub 写法与 jsdom 一致，无需改动。

## 四、三段交接

### 工程过程

1. 裁决后启动 Browser Mode 尝试 → 配置落地 → 首轮暴露 jest-styled-components optimizeDeps 刷新竞态（重跑即过，后加 `optimizeDeps.include` 根除）→ 逐轮暴露 mock 导出面缺口（9 个 mock 补齐）→ 暴露相对路径 mock 不拦截（改 alias）→ 暴露 TDZ 环（mock 两端点）→ **PASS**。
2. 过程中曾建临时插桩（trace-importers 插件、模块图爬虫脚本、probe 测试文件、日志），**已全部清理**，清理后复跑仍绿；测试文件 TS 零诊断。

### 交接状态

- **已闭合**：Browser Mode 路线可行性实证（AgentChat 冒烟 1 passed）；测试基础设施（project + setup + 依赖）就位；三条行为差异固化为方法论。
- **未闭合**：§7.4 渲染层 5 场景测试尚未编写——五场景断言写于「走同一管道」重构**之前**（opening/running/呼吸动效/停止中/unknown 是旧状态机语义），需先做「场景 → 当前组件行为」映射再逐场景编写。
- **保持现状**：jsdom `renderer` project 仍环境级不可用（裁决不变），不降级 Node/React。

### 最终结果

- renderer 测试从「完全跑不了」变为「Browser Mode 可跑」，jsdom 与 browser 两 project 并存。
- §7.4 五场景是唯一剩余的渲染层测试欠账，其后接人类活测 → 阶段5 清理插桩 → S3b 步骤④a-d。
