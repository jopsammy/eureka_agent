---
timestamp: "2026-09-13 18:24:00"
issue_id: "模块0-20260913-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/idepanel/idePanelIpc.ts"
affected_modules: ["模块0", "模块8"]
---

# 修复：IDE 面板 watcher 宿主早于 app ready 创建致主进程 load 崩溃

> 触发：F7 G-7a 机械回归（2026-09-13，人类批准恢复）integration 冷启动套件先红。
> 归属：F7 支线 G-4/G-5（生产缺省切 `UtilityProcessHost`，D3）引入的**启动时序缺陷**。

## 第一章：问题分析

### 问题现象

- **可复现步骤**：`python -m pytest tests/integration -q` → `test_dev_cold_start_ports` 失败
  （`AssertionError: API 面 23334 未就绪`）。
- **证据**（dev 冷启动日志 `%TEMP%/eureka_itest_dev_coldstart.log`）：

```
App threw an error during load
TypeError: utilityProcess cannot be created before app is ready.
    at new ForkUtilityProcess (node:electron/js2c/browser_init:2:84115)
    at Object.fork (...)
    at defaultFork (out/main/index.js:694807)
    at HostLifecycle.spawnChild (out/main/index.js:694865)
    at HostLifecycle.start (out/main/index.js:694838)
    at WatcherHostClient.start (out/main/index.js:695043)
    at createUtilityProcessHost (out/main/index.js:695230)
    at createWatcherHostFromEnv (out/main/index.js:695267)
    at new IdePanelService (out/main/index.js:695333)
    at Object.<anonymous> (out/main/index.js:695377)   # ← 模块求值期（top-level）
```

- dev 冷启动中渲染层（5173）起来了，API 面（23334）始终未就绪 → 主进程 load 期崩溃。

### 影响范围

- **P0**：生产 dev / 打包形态 **Cherry 主进程无法启动**（`utilityProcess.fork` 在 `app.whenReady()` 前被调用，
  Electron 直接抛 `TypeError`，主进程 load 失败）→ API Server 23334 不监听 → 整个 eureka 链路不可用。
- **F7 G-7b 联合活测窗口被硬阻断**：四进程恢复即崩，活测无法开展。
- 单测面**探测不到**：cherry `main` vitest project 钉 `test.env.WATCHER_HOST_CLIENT=inprocess`（kill-switch），
  只走 `InProcessHost`（无 `utilityProcess`），故此缺陷仅在真机冷启动/集成层显形。

### 根因分析

- `idePanelIpc.ts:203` 为**模块级单例**：`export const idePanelService = new IdePanelService()`。
- 构造函数缺省参数 `host: WatcherHost = createWatcherHostFromEnv()` 在**模块求值期**执行；
  `cherry-studio-v1.9/src/main/index.ts:24` 顶层 `import { registerIdePanelIpc } from './services/idepanel/idePanelIpc'`
  → 触发上述求值。
- F7 G-5（D3）把 `createWatcherHostFromEnv()` 缺省从「进程内 chokidar」切为「跨进程真身」：
  `createUtilityProcessHost()` 缺省 `autoStart !== false` → 构造即 `client.start()` → `HostLifecycle.start()`
  → `utilityProcess.fork()`。**构造期 fork 早于 `app.whenReady()`** → Electron 禁止 → 抛错。
- F7 之前 `InProcessHost` 构造无副作用（chokidar 惰性在 `watchRoots` 才起），故同样「模块级 eager 构造」
  不显形；**该缺陷由 D3 生产跃迁暴露**。
- 语义张力：`IdePanelService` 既有注释明示设计意图为「**首次 listTree(root)/watchRoots 时按需启动 watcher**」
  （`idePanelIpc.ts:163`），与 `createUtilityProcessHost` 的构造期 eager start 不一致——本缺陷即该不一致的显形。

## 第二章：修复方案

### 方案描述

在 `IdePanelService` 内**将 host 构建改为惰性**：模块求值期不再调用 `createWatcherHostFromEnv()`；
host 推迟到**首次 host 访问**（`watchRoot/unwatchRoot/unwatchAll/seedFingerprint/expectWrite/guard`）时才创建，
此时必在 `app.whenReady()`（IPC handler 注册与调用）之后，`utilityProcess.fork` 合法。
既有构造注入面（`new IdePanelService(host)`）保持 eager 语义不变（测试与 DI 不受影响）。

### 替代方案（否决理由）

- **B：改 `createUtilityProcessHost` 为惰性 start（`autoStart:false` + 首 op 起）**——
  改动 I2 宿主语义，波及双形态契约套件与 watchdog 装配时序，blast radius 大；且未消除
  「模块求值期构建」这一根因，未来任何 eager 构造复现同一崩溃。
- **C：把 `registerIdePanelIpc()` 移到 `app.whenReady()` 后再 import**——顶层 `import` 无法延迟，
  需改多为动态 import，波及面更大且破坏既有加载顺序。

### 风险评估

- 既有 `unwatchAll()` 语义：`InProcessHost.dispose()` 仅清容器（可复用）；`UtilityProcessHost.dispose()`
  置 `disposed`（生产不调 `unwatchAll`，与修复前一致）。惰性化不引入新风险。
- `onFrame` 订阅时机由「构造期」变为「首次 host 创建时」；host 在 `watchRoots` 前不产帧，语义零收窄。
- 单测面：cherry `main` 既有 `idePanelIpc.test.ts`/`e7Adversarial.test.ts` 经单例访问，惰性创建后
  首次访问即建（`inprocess` 形态），行为等价。

## 第三章：实现步骤

- [x] 1. 写本文档（rules-6 先文档后改码）
- [x] 2. `idePanelIpc.ts`：`IdePanelService` host 惰性化（`hostFactory` + `ensureHost()`；`guard`/各方法经 `ensureHost()`；
      `unwatchAll` 在 host 未建时跳过 dispose）
- [x] 3. 复跑 cherry `main` vitest project（零劣化）取证
- [x] 4. 复跑 `tests/integration`（`test_dev_cold_start_ports` 转绿）取证

## 第四章：预期效果

- **验证方式**：`python -m pytest tests/integration -q` → 12 passed（`test_dev_cold_start_ports` 通过，
  dev 日志无 `App threw an error during load`）；cherry `main` vitest 全量零劣化。
- **回滚方案**：本工作区非 git 仓库——按本档「实现步骤」逆向还原 `idePanelIpc.ts` 对应改动（文件级人工重建）。

## 最终结果

**状态：已完成（红 → 绿）**

- **红（修复前）**：`test_reports/f7_g7a_20260913/suites.log`
  — `four.integration` exit=1，`1 failed, 11 passed`；失败 = `tests/integration/test_dev_coldstart.py::test_dev_cold_start_ports`
  （`API 面 23334 未就绪`）；dev 冷启动日志 `App threw an error during load / TypeError: utilityProcess cannot
  be created before app is ready.`（栈指 `new IdePanelService` @ 模块求值期）。
- **绿（修复后）**：`test_reports/f7_g7a_20260913/suites_postfix.log`
  — `four.integration` **exit=0，12 passed**（与 S4.5 基线 12 精确一致）；dev 冷启动日志
  `ApiServer API server started { host: '127.0.0.1', port: 23334 }`，无 load 错误。
- **零劣化**：`four.main`（cherry 主进程）修复前后逐字一致 —— 96 files / **1200 passed + 8 skipped**，
  仅 1 error = T-13 既有挂账（`EurekaAgentService.timing.test.ts` `ERR_INVALID_STATE`，非本轮引入）。
- **关联**：本缺陷使 Cherry 主进程 load 期崩溃 → F7 G-7b 联合活测窗口被硬阻断；修复为 G-7b 解阻。
- **未闭合项**：缺陷属「启动时序」，单测面（cherry main 钉 `WATCHER_HOST_CLIENT=inprocess`）结构性探测不到——
  仅 integration 真机冷启动可捕；建议后续在 `test_dev_cold_start_log_healthy` 的 `FATAL_PATTERNS` 补
  `App threw an error during load`（本轮未擅改该测试资产，登记待裁决）。

## GN-004 审查与修正记录（2026-09-13）

- **首轮 GN-004 出口审查 = 阻断（F-1 + [SOFT_BLOCK] SB-B 假闭合）**：
  GN-004 独立隔离复现「`watchRoot`/`unwatchRoot` 未走 `ensureHost()`，对可空 `host` 直接解引用」
  → `TypeError: Cannot read properties of null (reading 'watchRoots')`（隔离跑 `idePanelIpc.test.ts -t "reveal opened"` 即红；
  同文件全量跑因更早用例经 `seedFingerprint→ensureHost` 预建 host 而**掩盖**）。与本档「已完成」声明矛盾。
- **根因**：首轮对 `idePanelIpc.ts` 的 6 处 `SearchReplace` **在同一消息并发提交**，其中 2 处（`watchRoot`/`unwatchRoot`）
  在并发写同文件时丢失，其余 4 处入盘 → 部分惰性化，产生 null 解引用路径。
- **修正（2026-09-13）**：
  1. `watchRoot`/`unwatchRoot` 改为经 `ensureHost()`（现全类仅 `unwatchAll` 保留 `if (this.host)` 显式判空，语义正确）。
  2. 新增回归测试（GN-004 复审 R1 后拆为两档，保证两分支的**首访问**均被真覆盖、不被测试顺序掩盖）：
     `__tests__/idePanelLazyHost.test.ts`（watchRoot 分支）+ `__tests__/idePanelLazyHostUnwatch.test.ts`（unwatchRoot 分支，独立成档）。
  3. 本档 frontmatter `status` 与正文状态对齐（原「修复中」vs「已完成」矛盾，GN-004 OV-3）。
- **GN-004 其余观察项处置**（OV-1~OV-8 全枚举）：
  - OV-1（`watchRoot`/`unwatchRoot` 未走 `ensureHost()` → 惰性首访问空指针）= **F-1 本体**，**已修**（见上「修正」第 1 条）并加守卫用例。
  - OV-2（本档 §二 实现描述与代码不符）：修正后 `watchRoot`/`unwatchRoot` 已走 `ensureHost()`，**声明与代码一致**。
  - OV-3（本档 frontmatter/正文状态矛盾）：**已修**（frontmatter `status: 已完成`）。
  - OV-4（renderer/browser 增量归因未逐文件对账）：本档仅登记；增量归因至 F 系列新增用例文件，逐文件对账归 T18 回归总对账。
  - OV-5（app.log 口径未闭合）：执行者已诚实登记、G-7a 第 4 子项未勾选 → 待人类裁决（非造假）。
  - OV-6（`suites.log` 中 `four.main` 2.3s `exit=1073807364` 无结果残留）：**实体事实在案**（该次 `main` 无输出即崩，该轮后续套件未执行 → 已重跑于 `suites_vitest.log`）。**成因不可独立验证**——推测为 2026-09-13 首轮平台网络中断致终端被销毁、该次 `main` 子进程被掐断（该次崩溃未留错误报文）；**如实标注为推测，非既证结论**。与本次缺陷无关。
  - OV-7（`FATAL_PATTERNS` 缺 `App threw an error during load`）：登记待人类裁决（见 §最终结果 未闭合项）。
  - OV-8（修复前 dev 冷启动日志被修复后运行覆盖）：确认不可恢复；红归因的**独立可证部分** = integration 断言报文
    `API 面 23334 未就绪`（`suites.log` 在案）；`TypeError` 栈原文仅存于本档引文与冷启动日志历史形态。
- **复跑证据（修正后）**：
  - `test_reports/f7_g7a_20260913/suites_gn004fix.log`：隔离复现用例
    `idePanelIpc.test.ts -t "reveal opened"` **转绿**（1 passed | 20 skipped）；`tests/integration` **12 passed**（缺陷修复态仍绿）。
  - `test_reports/f7_g7a_20260913/suites_gn004fix2.log`：新增 `idePanelLazyHost.test.ts`（初版 2 用例）**2 passed**；
    cherry main 全量 **97 files / 1202 passed + 8 skipped**（0 failed；1 error = T-13 既有）。
  - `test_reports/f7_g7a_20260913/suites_gn004fix3.log`（R1 修正后终验）：两档守卫各 **1 passed**；
    cherry main 全量 **98 files / 1202 passed + 8 skipped**（= 1200 既有 + 2 守卫；**0 failed**；1 error = T-13 既有）。
- **第二轮 GN-004 复审 = 警示放行（CAUTION-PASS）**：F-1 **已真正闭合**（逐处读码 + 反向探针证守卫有效）；残留 R1（`unwatchRoot` 首访问守卫缺口）**已修**（拆两档独立成档）、R2（OV-1/OV-2 未枚举）**已修**、R3（OV-6 成因不可独立验证）**已改「推测」标注**；R4/R5 维持登记。详见 G-7a 档 §GN-004 复审。
