---
session_id: renderer-hook-dispatcher
status: BLOCKED (jsdom) / RESOLVED via Vitest Browser Mode (2026-08-26, §7.4 五场景已映射补测，renderer-browser 2 files 11 passed)
created: 2026-08-26
blocked_reason: Node 24.18.0 ESM/CJS boundary incompatibility with React 19.2.3
decision: 2026-08-26 人类裁决——标记 renderer 当前环境不可用，保持现状；不降级 Node/React；已回滚全部实验改动；同日 Browser Mode 路线实证可行（renderer-browser project 落地）
---

# Renderer Hook Dispatcher Debugging（已闭合归档）

> **归档注记（2026-09-04 根目录 md 归档）**：本文件自工程根目录移入。jsdom 阻塞（Node 24 ESM/CJS 边界致 React 双实例，H10 实证）按人类裁决保持现状；同日 Vitest Browser Mode 路线落地（renderer-browser project）。原 Handover「Unclosed: §7.4 渲染层 5 场景补测」已由 20260826_模块0_渲染层五场景映射与补测.md 闭合，S4.5 T10 前端三重闸门全绿。外部引用（20260826_Vitest-Browser-Mode路线与渲染层测试方法论.md 前置文档链接）已同步更新指向本归档位置。归档保真，原文如下。

## Symptom

`src/renderer/src/pages/agents/__tests__/AgentChat.test.tsx` cannot render `AgentChat`; Vitest reports `Cannot read properties of null (reading 'useRef')`. The test is intended to validate the five renderer scenarios for the child-session lifecycle state machine.

## Scope

This debugging session is restricted to the renderer test infrastructure and the minimum renderer test harness required to validate the existing implementation. No business logic changes were made.

## Root Cause (Confirmed)

React 19.2.3 in Node 24.18.0 + Vite 7.3.6 + Vitest 3.2.4 renderer test environment: `import React` and `require('react')` return **different module instances**, even though they resolve to the same package path. This causes `react-dom` to set the hook dispatcher on instance B while test components read from instance A, resulting in `H: null` (dispatcher not set).

**Key Evidence**:
- `React version: 19.2.3`, `Require React version: 19.2.3`, but `Same object: false`
- `createRoot` succeeds (react-dom loads), but `render` fails (dispatcher mismatch)
- All configuration-level fixes (alias/dedupe/inline/optimizeDeps/pool/environment) have no effect

## Hypotheses (All Tested)

- ❌ H1: AgentChat dependency chain issue → Disproven: minimal Probe also fails
- ❌ H2: Testing Library issue → Disproven: direct `react-dom/client` also fails
- ❌ H3: renderer.setup.ts issue → Disproven: removal doesn't fix
- ❌ H4: `@vitest/web-worker` issue → Disproven: removal doesn't fix
- ❌ H5: SWC plugin issue → Disproven: `plugins: []` doesn't fix
- ❌ H6: Thread pool issue → Disproven: forks/threads/vmThreads same
- ❌ H7: React version mismatch → Disproven: 19.2.3 matches
- ❌ H8: Vitest version issue → Disproven: 3.2.4→3.2.7 no change
- ❌ H9: jsdom vs happy-dom → Disproven: same result
- ✅ **H10: Node 24 ESM/CJS boundary** → Confirmed: `import` and `require` return different instances

## Evidence Chain

1. Initial failure: `AgentChat.test.tsx` fails at `useRef` with `Cannot read properties of null`
2. Minimal test: `Probe` component with only `useRef` also fails
3. Direct `react-dom/client`: `createRoot` succeeds, `render` fails
4. Module identity test: `import React` vs `require('react')` return different objects
5. Node environment: Only Node 24.18.0 available, no Node 22 for comparison

## Attempted Fixes (All Failed)

| Fix | Result |
|-----|--------|
| `resolve.dedupe: ['react', 'react-dom']` | No change |
| `server.deps.inline` | No change |
| `optimizeDeps.include` | No change |
| `ssr.noExternal` | No change |
| `format: 'cjs'` | No change |
| `pool: 'vmThreads'` | No change |
| `environment: 'happy-dom'` | No change |
| Vitest 3.2.4 → 3.2.7 | No change |
| Explicit path aliases | Config error (require.resolve not available) |

## Current Status

**BLOCKED（已接受）**: The renderer test infrastructure cannot run under Node 24.18.0 with React 19.2.3. This is an environment-level incompatibility, not a project configuration error. 人类已裁决「标记为当前环境不可用，保持现状」，不降级 Node/React。

## 2026-08-26 突破：Vitest Browser Mode 路线实证可行（PASS）

**结论**：`AgentChat.test.tsx` 在新增 `renderer-browser` project（Chromium + playwright provider，headless）下 **1 passed**。真实浏览器无 `require`/CJS 概念，React 天然单实例，Hook dispatcher 问题从根上消除——H10 根因论断被反向实证（同一测试文件、同一组件，jsdom 下仍 `useRef` 炸，浏览器下绿）。

**落地改动**（`vitest.config.ts` 新增 `renderer-browser` project，不动既有 jsdom project）：
- `browser: { enabled: true, provider: 'playwright', headless: true, instances: [{ browser: 'chromium' }] }`（`@vitest/browser@3.2.4` + `playwright@1.57.0` + chromium-1200 均已就位）
- 新 setup `tests/renderer.browser.setup.ts`（去掉 Node-only 的 `createRequire`/`buffer` 补丁，其余与 jsdom setup 对齐）
- `optimizeDeps.include` 预打包 setup 依赖，消除 "optimized dependencies changed. reloading" 中途刷新竞态

**Browser Mode 与 jsdom 的三条关键行为差异（补测 §7.4 五场景前必读）**：
1. **mock 导出面必须完整**：浏览器原生 ESM 静态链接，mock 工厂缺少任何被下游真实链导入的命名导出即在链接期 `SyntaxError`（jsdom 模式经 transform 仅运行时 undefined）。已对 `@renderer/utils`/`useStore`/`useSettings`/`useShortcuts`/`store`/`messageBlock`/`newMessage`/`messageThunk`/`react-i18next`/`QuickPanel` 补齐导出面。
2. **相对路径 specifier 的 `vi.mock` 不被拦截**（实证：`../components/AgentChatNavbar` 及 `/index` 形式均未拦截，真实 `AgentContent` 仍渲染并触发 `useAgentClient` 炸）；改用 alias 形式（`@renderer/pages/agents/components/...`）后立即生效。
3. **TDZ 循环依赖不再被容忍**：`store/assistants ↔ services/AssistantService` 环在原生 ESM 下 `Cannot access before initialization`（jsdom transform 容忍）；补 mock 两个端点切断。

**佐证**：jsdom project 同文件复跑仍 `Cannot read properties of null (reading 'useRef')`（环境不可用结论不变，保持现状）。

## Options (Require User Decision)

| 方案 | 操作 | 状态 |
|------|------|------|
| 降级 Node 到 22 LTS | 环境变更 | 未采纳 |
| 降级 React 到 19.1.2 | 影响生产代码 | 未采纳 |
| **保持现状（已采纳）** | 标记 renderer 不可用 | ✅ 2026-08-26 人类裁决 |

## 待评估的替代路径（未尝试，仅原理评估）

1. **Vitest Browser Mode**（优先）：~~项目已含 `@vitest/browser@3.2.4`……~~ **已实证可行（2026-08-26，PASS）**，见上节。
2. **Playwright Component Testing**（`@playwright/experimental-ct-react`）：项目已含 `@playwright/test@1.55.1`，但组件测试需额外装 `@playwright/experimental-ct-react`，且引入第二套测试 API，与现有 Vitest 体系并存，改动成本更高。**因路线 1 已通，不再需要**。

## Rollback Record (2026-08-26)

按人类裁决回滚全部实验改动，恢复调试前基线：
- `package.json`：移除 `happy-dom`，`react`/`react-dom` 恢复 `^19.2.0`
- `tests/renderer.setup.ts`：恢复 `createRequire` + buffer SlowBuffer polyfill
- `vitest.config.ts`：恢复 `environment: 'jsdom'` + 原始 alias
- `pnpm-lock.yaml`：重新同步（移除 happy-dom）

## Handover

- **Done**: 完整证据采集、根因定位、全部配置项穷举、按裁决回滚实验改动；**Vitest Browser Mode 路线实证可行（AgentChat 冒烟 1 passed）**
- **Current**: `renderer-browser` project 已就位（playwright/chromium headless），jsdom renderer project 保持现状（环境不可用结论不变）
- **Unclosed**: §7.4 渲染层 5 场景测试尚未补测（构思文档写于「走同一管道」重构前，场景断言需先映射到当前 UI 行为）
- **Next**: 用 `renderer-browser` project 补测 §7.4 五场景（先把五场景映射到当前组件行为，再逐场景写测试）

## References

- React Invalid Hook Call: https://legacy.reactjs.org/warnings/invalid-hook-call-warning.html
- React 19 ESM/CJS issues: https://github.com/facebook/react/issues/13991
- Node 24 ESM/CJS boundary: Node.js 24 introduced stricter ESM/CJS separation
