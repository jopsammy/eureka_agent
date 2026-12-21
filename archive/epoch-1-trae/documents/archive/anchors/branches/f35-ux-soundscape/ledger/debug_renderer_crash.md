# f35 · DEBUG-F35：渲染层启动崩溃定位与修复

> **批次**：DEBUG-F35（W4-P4 后置缺陷修复）｜**日期**：2026-11-08｜**角色**：DEBUG-F35 叶
> **边界**：只做定位/修复/启动验证；**未跑 live 功能测试**；**未碰** `23333` / 共享核 `4096` / 共享桥 `8770` / `public/` / `current-note.md` / 用户 `DECISION_SHEET.md`；未宣称 F35 闭合、未代人类听感审批。
> **设备**：offset 45（vite 5218 / cdp 9378 / api 23378；共享核 4096 pid 9892、共享桥 8770 pid 12960、人类 Cherry 23333 pid 16492 全程只读 attach，前后 owner 不变）。机器证据 → `test_reports/f35/w4p4_debug/evidence.json`。

---

## 一、现象与复现

**现象**：W4-P4 落地后（03:48–04:04 改 `store/index.ts`、`store/settings.ts`、`store/migrate.ts`、`services/soundscape/**`、`GeneralSettings.tsx`），dev / SI 实例启动 ~30–90s 后 `Renderer process crashed exitCode=-2147483645 (0x80000003)`；主进程报 `Timeout waiting for Redux store to be ready`。

**复现（offset 45）**：04:25:42 拉起 → **04:26:15 崩溃（+32.8s）**，`Renderer process crashed ... exitCode: -2147483645`。渲染层从未输出 `bb-probe module-top`（说明 JS 启动极早失败），主进程也未收到 `ReduxStoreReady`。

**崩溃转储特征**（parse Crashpad minidump）：每次崩溃同刻产出**两份**转储 —— `CrRendererMain`（渲染）与 `CrBrowserMain`（主）各一；异常码均为 `0x80000003`（STATUS_BREAKPOINT）。渲染转储加载 skia/libsql/系统 OCR/MMDevApi 等，确认是主窗口渲染进程。

---

## 二、Bisect（每次只改一个变量，改前备份）

**备份**：`test_reports/f35/w4p4_debug/backup/*.orig`（index/settings/migrate/soundscape-index 的 SHA-256 已记录）。

| 步骤 | 变量 | 结果 |
|---|---|---|
| 原状 | 全量 F35 | 04:26:15 崩溃（+32.8s），无 `ReduxStoreReady` |
| **a** | 仅移除 `installSoundscape(store)` 调用（保留 import / middleware） | 04:27:32 **仍崩溃**（+30.1s）→ 安装副作用（AudioContext / MutationObserver / subscribe）**非**根因 |
| **b** | 移除 `soundscapeActionMiddleware()`（install 仍关） | 04:28:55 拉起，**存活 146.1s 无崩溃**，CDP 页面 `#/agents` 存活，`bb-probe module-top / t+1500ms / t+5000ms` 正常 → 指向 middleware |
| **b2** | 只重新启用 middleware（install 仍关） | 04:32:14 **崩溃复现**（+29.6s）→ **middleware 因果确认**（红先证） |
| **b3** | middleware 体改为纯 `return next(action)`（install 仍关） | 04:34:30 **仍崩溃**（+30.1s）→ 非 middleware 体（observe/bulkDepth），而是 **middleware 的形态** |

**Node 复现**（`configureStore({middleware: gdm => gdm().concat(factory())})`）：

- 四层工厂（`() => storeAPI => next => action`）→ store 创建、dispatch OK；
- 三层工厂（`() => (next) => (action)`，即当前 F35 写法）→ **`THREW: next is not a function`**。

---

## 三、根因

`soundscapeActionMiddleware` 是一个**工厂**，但只生产了 **两层**函数：

```ts
// 缺陷（W4-P4 原写法）
export const soundscapeActionMiddleware = () => (next) => (action) => { ... return next(action) }
// 调用：.concat(soundscapeActionMiddleware() as any)
```

Redux middleware 的形态必须是 **三层** `storeAPI => next => action`。`soundscapeActionMiddleware()` 返回的只有 `next => action`，于是 `applyMiddleware` 把 **middlewareAPI 对象**当成 `next` 传入；**首次 dispatch**（正在 `persistStore` 派发 `PERSIST`）即抛 `next is not a function`，`store/index.ts` 模块求值中断 → `persistStore` 回调（`IpcChannel.ReduxStoreReady`）永不触发 → 渲染层始终未就绪，随后渲染进程以 `0x80000003` 终止。

**为什么静态检查与单测没抓到**：

- concat 处的 `as any` 把类型错误吞掉了（对照 `storeSyncService.createMiddleware()` 返回的是真正的 `Middleware`，形态四层一致）；
- 单测从未调用该 middleware（`__tests__` 只 import 了 `observeSoundscapeAction`）；
- W4-P4 的 integration/UI typecheck 当时 BLOCKED(resource)，未取得类型结论。

---

## 四、最终修复（保留 F35 全部功能）

**改 1 —— `services/soundscape/actionBus.ts`（核心修复）**：补上 `storeAPI` 这一层，并显式标注为 `Middleware`：

```ts
import type { Middleware } from '@reduxjs/toolkit'

export const soundscapeActionMiddleware = (): Middleware => () => (next) => (action) => {
  const typed = action as ObservedAction
  const isBulk = typeof typed?.type === 'string' && BULK_WRITE_TYPES.has(typed.type)
  if (isBulk) bulkDepth += 1
  try {
    return next(action)
  } finally {
    if (isBulk) bulkDepth -= 1
    if (typed && typeof typed.type === 'string') observeSoundscapeAction(typed)
  }
}
```

**改 2 —— `store/index.ts`（去 `as any`，防回归）**：

```diff
-      .concat(soundscapeActionMiddleware() as any)
+      .concat(soundscapeActionMiddleware())
```

**未改**：`store/settings.ts`、`store/migrate.ts`、`services/soundscape/index.ts`（与 DEBUG 前逐字一致，SHA 相同）；20 音 / settings 契约 / D4 / D5 设计原样保留。

---

## 五、修复后两次启动证据

| 启动 | 拉起 | 存活 | 渲染崩溃 | Redux 超时 | `__f35_gate` | soundlog |
|---|---|---|---|---|---|---|
| **boot 1** | 04:37:07 | 77.5s | 0 | 0 | `enabled=true / master=100 / classGain=100 / eventGain=100 / contextState=running` | 20 条 |
| **boot 2** | 04:39:27 | 92.3s | 0 | 0 | 同上，100% 全开 | 20 条 |

两次均为 `start_dev` 全新冷启（vite + electron 全量重编译）。渲染层 `bb-probe module-top / t+1500ms / t+5000ms` 正常（`nav=true, chainRect` 有值），CDP 页面 `Eureka Agent @ #/agents` 存活。设置切片：`version=1, enabled=true, masterVolume=100, focusPolicy=always, events=20 全 enabled/gain100, classes 全 100, chatbox 100`。

**回归**（F40 唯一入口）：

- 单测：`f40_run_after_fix` → **PASS 7 files / 33 tests**（3.117s）。
- 核心静态类型：`f40_tsgo_after_fix`（`scripts/f35/tsconfig.soundscape.json`，覆盖 actionBus）→ **PASS**（1.085s）。

---

## 六、残余 / 边界

1. **原生崩溃 teardown 未符号化**：JS 级根因已由 bisect + Node 复现钉死；`0x80000003` 是「渲染层 bootstrap 失败后进程被以断点/致命信号终止」的观测表现，其 Chromium 内部具体路径（无 PDB）未逐帧符号化。**不代表残留产品缺陷**——修复后两次冷启均无崩溃。
2. **集成/UI 全量 typecheck 仍 BLOCKED(resource)**（W4-P4 既有；非本修复引入）。本次只跑 core soundscape tsgo，PASS。
3. **未跑**：live 功能测试、F40 通道 B、人类听感/逐音审批、GN-004（均超出本次 debug 边界）。
4. **本修复不改任何契约/公共面**：`public/`、共享核/桥/人类 Cherry、`current-note.md`、`DECISION_SHEET.md` 均未触碰。

---

## 七、三段交接

- **(1) 工程过程**：读四锚 + brief + 源码 + crash 证据 → offset 45 复现（+32.8s）→ bisect a/b/b2/b3 → Node 复现 middleware 形态错误 → 修 actionBus 形态 + 去 `as any` → 两次冷启验证（77.5s / 92.3s，gate 100%）→ F40 单测 33/33 + core tsgo PASS → 清理自身实例/端口（共享面 owner 不变）。
- **(2) 交接状态**：**已闭合（本 debug 任务）**。F35 启动崩溃消除；F35 仍安装、默认 100% 全开。F35 支线整体仍未闭合（live/人类听感/W9/GN-004 未做）。
- **(3) 最终结果**：根因 = middleware 少一层 curry；修复 = 补 `storeAPI` 层并去 `as any`；证据 = 本文件 + `evidence.json` + 两次 boot 日志 + F40 两个证据目录。
