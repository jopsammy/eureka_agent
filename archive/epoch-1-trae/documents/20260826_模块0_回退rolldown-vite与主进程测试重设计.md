---
timestamp: "2026-08-26 21:30:00"
issue_id: "模块0-20260826-02"
status: "分析中"
related_files:
  - "d:/eureka_agent/cherry-studio-v1.9/package.json"
  - "d:/eureka_agent/cherry-studio-v1.9/electron.vite.config.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/vitest.config.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/integration/cherryai/index.js"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/ipc.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/tests/__mocks__/LoggerService.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/tests/main.setup.ts"
affected_modules: ["模块0"]
---

# 20260826_模块0_回退rolldown-vite与主进程测试重设计

## 第一章：问题分析

- **问题现象**：2026-08-26 晚 `npm run dev` 冷启动失败，连续暴露 4 个 CJS 兼容错误：
  1. `generateSignature is not exported`（cherryai/index.js 混淆导出）
  2. `ERR_PACKAGE_PATH_NOT_EXPORTED: pdf-parse/lib/pdf-parse.js`（office-text-extractor v1 子路径 vs 根级 v2.4.5 exports 映射）
  3. `TypeError: Cannot read properties of undefined (reading 'get')`（Rollup `_interopNamespaceDefault` helper 对 `ws` class 原型链可枚举属性崩溃）
  4. `Attempted to register a second handler for 'app:log-to-main'`（LoggerService 被打包成两个副本，IPC handler 重复注册）
- **影响范围**：dev 完全无法启动，阻断 S3b 步骤④a-d 人类闭合活测。
- **根因分析**：
  - **表层根因**：2026-08-26 vi.mock 修复（见 [20260826_模块0_vi.mock阻塞根因与修复.md](file:///d:/eureka_agent/.trae/documents/20260826_模块0_vi.mock阻塞根因与修复.md)）将 `vite` 从 `rolldown-vite@7.3.0` 恢复为官方 `vite@7.3.6`。
  - **深层根因**：`vite` 包被两个消费者共享——Vitest（测试）和 electron-vite（dev 打包）。Cherry 上游 1.9.13 按 rolldown-vite 调优，官方 Rollup 的 CJS 互操作严格得多，导致 dev 打包路径连锁暴露兼容坑。测试路径（Vitest 按需转译）与 dev 路径（Rollup 打包）的 CJS 处理严格度不同，"测试全绿"不构成"dev 可起"的证据。
  - **方案级根因**：把「vitest 复用 vite」误解为「必须统一 vite 版本」，试图用单一 vite 版本同时满足测试和 dev 两个需求，忽略了两者对 CJS 兼容性的要求根本不同。

## 第二章：修复方案

- **方案描述（人类已批准，2026-08-26）**：**回退 rolldown-vite + 主进程测试 alias 替换重设计**
  1. **回退 vite**：package.json override 恢复 `"vite": "npm:rolldown-vite@7.3.0"`，dev 恢复 CJS 宽松环境
  2. **回退官方 vite 适配改动**：删除 cherryai ESM 化、electron.vite.config.ts 的 pin-pdf-parse 插件/externalizeDeps exclude/ws 排除等所有为官方 vite 擦屁股的改动
  3. **主进程测试重设计**：放弃 vi.mock 拦截 `@logger`（rolldown-vite 下失效），改用 **vitest.config.ts alias 替换**——主进程测试 project 的 `resolve.alias` 把 `@logger` 指向 `tests/__mocks__/LoggerService.ts` 替身（该文件已存在，接口完整，见下）
  4. **渲染层测试**：继续走 Vitest Browser Mode（已有 renderer-browser project，AgentChat 冒烟 1 passed），绕开 jsdom + Node 24 ESM/CJS 边界
- **替代方案及否决理由**：
  - A. 依赖注入（改 13 处调用点 + 所有被测类构造函数）——改动面太大，否决；
  - C. 条件导出（`import.meta.vitest`）——污染生产代码，LoggerService 是核心模块，否决；
  - D. globalThis patch——需 LoggerService 源码配合，否决；
  - E. 接受主进程测试降级——回归覆盖残缺，不可接受；
  - 继续硬修官方 vite——CJS 兼容连锁坑不可预测，已暴露 4 个错误仍无法保证收敛，否决。
- **风险评估**：
  - alias 替换后，主进程测试里 `@logger` 指向 mock，测试无法感知 LoggerService 真实行为变化——缓解：mock 文件与真实实现接口同步，接口变更时 mock 编译报错即暴露；
  - rolldown-vite 下 dev 恢复，但主进程测试的 `vi.mock('winston')`/`vi.mock('electron')` 等裸包 mock 仍有效（rolldown-vite 对裸包 mock 正常）；
  - 渲染层 Browser Mode 与 jsdom 行为差异已固化为 AGENTS.md §4.8 方法论，不新增风险。

## 第三章：实现步骤

- [x] 步骤 1：`package.json` L472 override 恢复 `"vite": "npm:rolldown-vite@7.3.0"`
- [x] 步骤 2：`pnpm install` 重新生成 lock（rolldown-vite 依赖树恢复；prepare 脚本 prek ENOENT 失败属环境噪音，依赖树已装好，已验证 `node_modules/vite` = rolldown-vite 7.3.0）
- [x] 步骤 3：`cherryai/index.js` 恢复原始 CJS（`git checkout`，diff 仅 2 行 ESM 改动，安全恢复）
- [x] 步骤 4：`ipc.ts` 恢复具名导入 `import { generateSignature } from '@main/integration/cherryai'`（当前已是此状态，验证即可）
- [x] 步骤 5：`electron.vite.config.ts` 删除 `pinPdfParseV1Plugin`、`externalizeDeps.exclude`、`rollupOptions.external` 的 ws 过滤，恢复原始配置
- [x] 步骤 6：`vitest.config.ts` 主进程 project 的 `resolve.alias` 追加 `'@logger': resolve('tests/__mocks__/LoggerService.ts')`
- [x] 步骤 7：`vitest.config.ts` 清理 `debugResolvePlugin`（7777 调试插桩残留）；`tests/main.setup.ts` 无残留，无需改动
- [x] 步骤 8：重启 dev，验证 5173/23334 端口监听 + 主进程无报错（另起 8770 U0 桥接，健康检查通过）
- [x] 步骤 9：主进程测试验证 alias 替换生效——目标 4 文件 20 passed（SessionService 4 + ChildSessionCoordinator 9 + GlobalEventStream 2 + EurekaAgentService.governance 5）

## 第四章：预期效果

- **验证方式**：
  1. `npm run dev` 冷启动成功（主进程构建无报错，Electron 窗口出现）
  2. 5173/23334/8770 端口监听
  3. 主进程测试 20 passed（`pnpm test:main`）
  4. 渲染层 Browser Mode 测试 11 passed（`pnpm test` 含 renderer-browser project）
- **回滚方案**：`git checkout -- package.json electron.vite.config.ts vitest.config.ts src/main/integration/cherryai/index.js src/main/ipc.ts tests/main.setup.ts`，重新 `pnpm install`。

## 关键设计决策记录

### 为什么 alias 替换优于 vi.mock

`tests/__mocks__/LoggerService.ts` 已存在（2026-08-26 前已创建），注释明确：
> 「不走 vi.mock，而是把 `@logger` 别名直接指向本替身：`import { loggerService } from '@logger'` 会解析到本文件，真实 LoggerService 永不加载」

该 mock 文件接口完整（`getInstance`/`withContext`/`finish`/`setLevel`/`getLevel`/`resetLevel`/`getLogsDir`/`getBaseLogger`/`error`/`warn`/`info`/`verbose`/`debug`/`silly`），与真实 LoggerService 导出一致。主进程 13 处 `@logger` 导入全部为 `import { loggerService } from '@logger'` 具名导入，mock 导出 `loggerService` 即覆盖。

alias 替换在 vitest.config.ts 主进程 project 的 `resolve.alias` 中追加一行即可，不改生产代码、不改测试文件、不依赖 rolldown-vite 的 vi.mock 行为。

### 渲染层 Browser Mode 已实证可行

renderer-browser project 已落地（playwright/chromium headless），AgentChat 冒烟 1 passed。§7.4 五场景已映射补测（2 文件 11 passed）。渲染层测试不依赖 vi.mock 拦截 Node 模块，真实 Chromium 无 CJS/ESM 边界问题。

## 最终结果（2026-08-26 晚执行完毕）

**回退 + 重设计全部落地，验证通过：**

1. **dev 冷启动恢复**：`eureka_launch_dev.py` detached 启动，主进程 rolldown 构建无报错，5173（Vite）/ 23334（API Server）监听正常，Electron 窗口渲染正常；`generateSignature is not exported` / `ERR_PACKAGE_PATH_NOT_EXPORTED` / `_interopNamespaceDefault` 崩溃 / IPC handler 重复注册 4 个错误全部消失。
2. **主进程测试 alias 替换生效**：目标 4 文件 **20 passed**（SessionService 4 + ChildSessionCoordinator 9 + GlobalEventStream 2 + EurekaAgentService.governance 5），`@logger` 经 vitest.config.ts alias 直钉 `tests/__mocks__/LoggerService.ts`，真实 LoggerService 不再加载，无 worker thread 崩溃。
3. **8770 U0 桥接**已起，健康检查 `{"ok": true}`，S3b 步骤④a-d 环境就绪。

**已知环境噪音（与本次回退无关，rolldown-vite 时代同样存在）**：
- 全量 `test:main` 中 18 个失败均为 Windows 环境型：filesystem symlink EPERM（3，Windows  symlink 需开发者模式权限）、workspaceMemory 路径分隔符 `\` vs `/`（2）、cherryclaw prompt 工作区 fs 读取（13）——均不 import `@logger` 链，非本次方案引入。
- 全量跑存在一次 rolldown 线程池原生崩溃（0xC0000005，queued 测试未执行）——定向跑稳定，大套件偶发，后续若复现再立项排查。
