---
timestamp: "2026-10-09 23:58:00"
issue_id: "模块8-20261009-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/services/subagent/subagentTerminal.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/services/subagent/__tests__/subagentTerminal.test.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/services/subagent/__tests__/subagentTerminal.serialization.test.ts"
affected_modules: ["模块8"]
---

# F20 W3-phase2 ⑤ render 定刀实施 —— subagentTerminal 受理串行化修复

> **支线**：F20（停止语义与子代理工具面）· 波次 W3-phase2（⑤ render 定刀实施）。
> **权威依据**：W3-phase1 报告 [b6_waveW0W3_report.md](file:///d:/eureka_agent/test_reports/f20_live/wave/b6_waveW0W3_report.md) §2.3/§2.4/§3.1 + 协同锚点 [20261007_模块0_F20F19_终止语义与集群事件架构协同.md](file:///d:/eureka_agent/.trae/documents/20261007_模块0_F20F19_终止语义与集群事件架构协同.md) §13.1-4 / §13.2-3 / §14.1 / §14.2。
> **显式调用**：`.opencode/skills/popper-sword-coding/SKILL.md`（红先证两跑 + 消融 + 器械自检；观测层先于判定层）。
> **改前 SHA256**：`AB7EB8FBA038CA80CD0DB185145013F8BF96FAD08BC63434B3379BBCA98E3E5A`（改前快照 = `test_reports/f20_live/b6/w3/subagentTerminal.ts.prefix-snapshot`）。
> **纪律**：只改 `subagentTerminal.ts`（F20 自有 C2 资产）；不触 F17/F18/F14/F19/F21 资产；不碰 `public/`、主进程、桥；收尾即清（PID 精确）。

## 第一章：问题分析

### 问题现象（W3-phase1 分解实测，n=6 干净轮）

⑤ 真实产品翻转（C2 终态帧 → DOM 收敛）端到端 ≈ **0.548s**（p50；范围 0.427~0.719s）。t0~t6 分段（n=6）：

| 分段 | 定义 | p50 | 占 ⑤ 比 |
|------|------|-----|---------|
| C2 帧 spread | t0 两帧发射差 | ≤0.001s | ~0% |
| C2 → 块1 dispatch | t3(块1) − t0 | 0.006s | ~1% |
| **块间（块1→块2 dispatch）** | 循环内 `await persistFields(块1)` | **0.386s** | **~70%** |
| **组收敛间隙（块2→badge 清）** | `await persistFields(块2)` + settle/clear | **0.166s** | ~30% |

### 影响范围

停止语义可见时延（组头 `running→0`、`stopping` 撤场、块终态文案）——校准后 `t_conv` p50 1.96s / p95 2.31s，其中 ~0.55s 可压；未压 → G1（`t_conv ≤2s`）p95 超线。

### 根因分析（W3-phase1 §2.4 file:line 级确证）

`subagentTerminal.ts:161-185` 受理循环内**逐块 `dispatch(); await persistFields()` 串行**：
1. 块1 `dispatch(updateOneBlock)` → `await persistFields(块1)`（`db.message_blocks.update()` Dexie 写）阻塞循环 ⇒ 块2 的 dispatch 被推迟 ~0.386s；
2. `settleFromEvidence`（:187-201）+ `clearSubagentStopIntent`（:203-204）**排队于全部 persist 之后** ⇒ 组级收敛再被 `await persistFields(块2)` 尾随 ~0.166s；
3. 两锚 = **被受理串行隔开的多 commit**（非上游帧到达：C2 两帧 spread ≤1ms + 块间无新帧）。

## 第二章：修复方案

### 方案描述

改 `handleSubagentTerminal` 受理段（`subagentTerminal.ts:161-204`）为三相位（默认新路径）：

1. **① 批量 dispatch 先行**：循环内对所有非保护 `matched` 块**同步** `deps.dispatch(updateOneBlock({...}))`（同一同步 tick）⇒ 块级终态翻转合并进同一 React commit；
2. **② `settleFromEvidence` + `clearSubagentStopIntent` 提前**：紧随批量 dispatch（同 tick，位于 persist await 之前）⇒ 组级收敛（badge 撤场）不再排队于 persist 之后；
3. **③ persist 不成夹心**：逐块 `persistFields(...)` **发起后收集为 `Promise.all`**，在 settle/clear **之后**收尾（仍 await，保证返回语义与测试确定性；不再隔开 dispatch/组收敛）。失败仍 `catch → warn`（内存态保留，非致命）。

回退开关（消融/回退用，默认关）：`isTerminalFrameSerial()` 为真 ⇒ **旧逐块串行**（与原实现字节语义一致）。开关读点 = **每帧调用**（非模块级），故 page 内可即时 A/B（无需 reload）。判定来源：`globalThis.__f20_term_serial === true` ∨ `globalThis.__f20_term_batch === false` ∨ `globalThis.EUREKA_TERMINAL_FRAME_SERIAL === 'on'` ∨ `process.env.EUREKA_TERMINAL_FRAME_SERIAL === 'on'`（try/catch 包裹，renderer 无 node process 时忽略）。

### 替代方案（否决理由）

- **整段 fire-and-forget（完全不 await persist）**：返回 Promise 无法反映持久化完成，测试确定性下降；且改动更大。取「末尾 `Promise.all`」——既去串行又保留收尾语义。
- **改 persist 内部（Dexie 层）**：属 `delegationAbort.ts`（F20 C1 共域），非本刀口；且 W3-phase1 §2.5 在线消融 IDB 拦截无效。不改。
- **改 onChunk 位序/流管线**：W3-phase1 §2.4 已证伪为非瓶颈（帧→块1 dispatch 仅 +0.006s）。

### 风险评估

- **持久化时序**：persist 由「dispatch 间阻塞」变「并行后台」——失败路径本已 `try/catch` 非致命（内存态保留），仅缩短崩溃持久化窗口。风险低。
- **MB-2 锚语义**：不变（仍是「`running==0` ∧ `stopping` 撤场 ∧ 块全终态」）；本刀使块级/组级更**原子**（同 tick），改善 F18 §9.4-2「可观测原子一致」。
- **F18 底线**：批量 dispatch 仍走 `updateOneBlock`（同一 store action），**未绕过订阅、未强制重渲**。风险零。
- **幂等/分权**：保护集 `{DONE, FAILED}` 跳过逻辑与 `changes` 构造原样保留。风险零。
- **触他线**：否——`subagentTerminal.ts` = F20 自有 C2 资产（协同 §14.1 口径）。

## 第三章：实现步骤

- [x] 1. 改前快照 + SHA256 留档（`test_reports/f20_live/b6/w3/`）
- [x] 2. 新增红先证测试 `subagentTerminal.serialization.test.ts`（含反事实红锚 + 消融）
- [x] 3. RED 跑（新测试 vs 改前代码）→ 验证能红
- [x] 4. 实施 `subagentTerminal.ts` 三相位改造 + `isTerminalFrameSerial()` 回退开关
- [x] 5. GREEN 跑（新测试 + 既有 subagentTerminal KA/KB 18 案）
- [x] 6. 受面回归（renderer affected + browser 全量）+ tsgo web
- [x] 7. 1 次 live A/B 验证（batch vs 强制 serial，≤5min/次，cdp_lock）
- [x] 8. 回填本档结果 + 产物 SHA256

## 第四章：预期效果

### 验证方式

- **红先证两跑**：RED（反事实「串行间隙 >0」在修复态应消失）+ GREEN（块间无串行等待、终态/幂等/分权仍成立）+ **消融**（`__f20_term_serial=on` ⇒ 串行重现，证「串行」为因）。
- **回归**：`subagentTerminal.test.ts` 18 案 + 新 serialization 套件全绿；renderer-browser 全量不劣化；tsgo web 本批写面 0 错误。
- **live（可选）**：按 §3.3 产品侧 A/B，观测块间/组收敛间隙旧 ~0.39/0.17s → 新 ~0.01s。

### 回滚方案

- 单文件改动、无 schema/契约变更——`git revert` 对应 hunk 或恢复 `test_reports/f20_live/b6/w3/subagentTerminal.ts.prefix-snapshot` 即回滚；新测试文件随之删除。
- 运行时回退：`globalThis.__f20_term_serial = true`（或 `EUREKA_TERMINAL_FRAME_SERIAL=on`）即回旧串行，无需回滚代码。

---

## 结果回填（2026-10-10 00:10）

### 实际修改（文件清单）

| 文件 | 改动 |
|---|---|
| `cherry-studio-v1.9/src/renderer/src/services/subagent/subagentTerminal.ts` | 受理段三相位改造：`buildTerminalChanges()` 纯函数抽取（两路径共用）；`isTerminalFrameSerial()` 回退开关（每帧求值）；批量路径 = 同步批量 `updateOneBlock` 先行 + `settleFromEvidence`/`clearSubagentStopIntent` 同 tick 提前 + persist 收集 `Promise.all` 末尾收尾；串行路径 = 旧逐块 `await persistFields`（字节语义等价）。改前 SHA256 `AB7E…3E5A` → 改后 `399E…4018` |
| `cherry-studio-v1.9/src/renderer/src/services/subagent/__tests__/subagentTerminal.serialization.test.ts` | **新增**红先证套件（4 案：W3-BATCH 判别 / W3-ABLATE 消融 / W3-INVARIANTS 不变量 / W3-FAIL-CLOSED）；结构性判据（held persist 未决时 dispatch 次数 + settle/clear 是否已执行），无时间窗口常量 |
| `cherry-studio-v1.9/vitest.config.ts` | renderer-browser 白名单登记新测试文件（+1 行，additive） |

未触碰：`delegationAbort.ts` / `subagentState.ts` / `subagentStopIntent.ts` / `AgentSessionMessages.tsx` / F17/F18/F14/F19/F21 资产 / 主进程 / `public/` / 桥。

### 红先证两跑 + 消融（证据 = `test_reports/f20_live/b6/w3/`）

| 项 | 结果 |
|---|---|
| **RED**（新测试 vs **改前**代码，`red_serialization.log`） | **W3-BATCH FAIL**：`expected "spy" to be called 2 times, but got 1 times`（串行：persist 未决时仅块1 dispatch）——真实行为性 AssertionError；另 3 案（消融/不变量/fail-closed）在改前本就绿（同态护栏） |
| **GREEN**（新测试 + 既有 18 案 vs **改后**代码，`green_serialization.log`） | **22/22 全绿**（4 新 + 18 既有），含反事实红锚内联（批量态断言「仅块1 dispatch」⇒ 期望 AssertionError 真实抛出） |
| **消融**（`__f20_term_serial=true` ⇒ 串行路径，`green_serialization.log` W3-ABLATE） | 串行重现：persist 未决时 `dispatch=1` + `intent` 仍在 + registry 未 settle ⇒ **证「串行」为因**（非其他） |

**红归因锚三件套**：① 缺陷栈 = `expected "spy" to be called 2 times, but got 1 times`（指向 `handleSubagentTerminal` 受理段）；② 日志行 = 改前行 `dispatch.mock.calls` 仅块1（persist 未决即卡在 `await persistFields(块1)`）；③ 状态快照 = persist held 时 `dispatch=1`/`intent active=true`/`registry≠failed`（串行）↔ 批量态 `dispatch=2`/`intent=false`/`registry=failed`。三件套共同排除测试自身缺陷（判据结构性、无窗口常量）。

### 回归数字（不劣化判定）

| 套件 | 数字 | 判定 |
|---|---|---|
| `subagentTerminal.serialization` + `subagentTerminal`（KA/KB/PIN 18 案） | **22/22** | ✅ |
| 受面（12 文件：subagentTerminal ×2 + BlockFieldLevelIdempotency + SubagentBlockPersistIdempotency + F20B6C1StopIntent + DelegationAbortBadge + DelegationDrilldownE2E + AgentSessionMessages ×6） | **11 文件通过 / 1 失败（DelegationDrilldownE2E，2 案）**，83 pass / 2 fail | ✅ 失败为**既有基线**（见下） |
| renderer-browser 全量 | **50 文件 / 347 案 / 318 通过 / 29 失败**（`green_renderer_full.log`） | ✅ **零新增红**（A/B 证明，见下） |
| tsgo web | **EXIT 0**（`tsgo_web.txt`） | ✅ 本批写面 0 错误 |

**零新增红 A/B 证明**：改前快照运行全量（`full_prefix.log`）= 8 失败文件 / 30 失败案；改后（`green_renderer_full.log`）= 7 失败文件 / 29 失败案。差集 =「仅改前失败」= `subagentTerminal.serialization.test.ts`（本批判别文件转绿）；**「仅改后新增失败」= 空**。其余 7 失败文件（`MermaidPreview.f21k1`/`AgentChat`/`DelegationDrilldownE2E`/`E7AdversarialBrowser`/`IdePanel`/`IdePanelBatch3`/`DelegationGroup.f18a5`）为**在飞批/既有基线**（`a.onHumanTerminalEvent is not a function` = 他批 mock 面；TDZ MermaidPreview；E2E 由改前快照同签名复现）。

### Live A/B（1 轮/臂，`cdp_lock`，各 ≈60~68s ≤5min）

`w6_p1p2_b63L.py`（复用 W3-phase1 探针，reload + in-page watcher）；dev 经 vite 模块核验**已服务新码**（`isTerminalFrameSerial` 在场）。场景 = 2 background task 子（各 1 块 ⇒ 每帧 `matched=1`）：

| 臂 | block_interval_s | product_flip_from_c2_s | calibrated_t_conv_s | selfcheck |
|---|---|---|---|---|
| **batch**（新默认；`live_batch_w6L_20261010_000504.json`） | **0.225** | **0.657** | 2.282 | all_ok=True |
| **serial**（`__f20_term_serial=true`；`live_serial_w6L_20261010_000702.json`） | **0.708** | **0.958** | 2.656 | all_ok=True |

**判定**：live A/B 方向一致、量级显著（block_interval 0.708→0.225 ≈ **3.1×**；product flip 0.958→0.657 ≈ **1.46×**）⇒ **本刀承重**（移除则劣化）。**诚实边界**：n=1/臂（run-to-run 主线程忙窗方差存在：batch longtask_max 263ms / serial 415ms）；batch 残差（0.225s）> 单元预测（~0.01s）——因 live 场景为**跨子独立 handler + 冷动态 import + React commit + 跨 handler IDB 写序列化**叠加，非单一 loop await；本刀仅移除 loop 内 `await persistFields` 隔心与 settle/clear 排队（`matched≥2` 同子多块时收益最大，live 2 子场景为下界效应）。

### 产物 SHA256（`test_reports/f20_live/b6/w3/`）

| 产物 | SHA256 |
|---|---|
| `subagentTerminal.ts`（改后） | `399E460C399D23EA5A5BCD96DE82CE586342D430DEE30064ED9286AE0EC14018` |
| `subagentTerminal.ts.prefix-snapshot`（改前） | `AB7EB8FBA038CA80CD0DB185145013F8BF96FAD08BC63434B3379BBCA98E3E5A` |
| `subagentTerminal.serialization.test.ts` | `B69AF8C3AF72504DE96028970EC4035120287B244232216BDAA329419552F9A0` |
| `vitest.config.ts` | `C4D34035E1D9CDDB53FFA8DC945D0B0A53D5134A0E505B8728EF750A24ED3C40` |
| 证据 | `red_serialization.log` / `green_serialization.log` / `green_affected.log` / `green_renderer_full.log` / `full_prefix.log` / `tsgo_web.txt` / `live_batch_w6L_20261010_000504.json` / `live_serial_w6L_20261010_000702.json` / `live_*_console.log` |

### 遗留项（显式登记，不沉默）

1. **live 残差（~0.22s batch）未全消**：跨子独立 handler 的 IDB 写序列化 + 冷 import + React commit 仍在；本刀只覆盖 loop 内 await。若需进一步压（b) 帧→消息数据管线），须新分解（W3-phase1 §2.4 已列）。
2. **`matched≥2` 同子多块收益未 live 直接测**：live 场景 2 子各 1 块（`matched=1`）；同子多块的端到端收益仅由单元结构性判据 + 消融承载。3 子线性场景（W3-phase1 §6-3）可补测。
3. **live n=1/臂**：主线程忙窗方差未控；若需统计显著，多轮复跑（受 §4.16 单次时限约束）。
4. **`vitest.config.ts` 白名单登记**：新测试仅入 renderer-browser；未改 renderer(jsdom) project。
5. **`e2e_prefix.log` / `e2e_alone.log`**：DelegationDrilldownE2E 既有基线红（改前快照同签名复现），非本批因果。

### 三段交接

- **(1) 工程过程**：变更档 → 改前快照 → 红先证测试先行（RED vs 改前 = 行为性 AssertionError）→ 实施三相位改造 + 回退开关 → GREEN 22/22 → 受面/全量（零新增红 A/B 证明）→ tsgo web 0 → live A/B（batch vs serial，本刀承重）→ 回填。
- **(2) 交接状态**：**已闭合**（本批范围内）——代码 + 通道 A + 1 轮 live A/B 齐备；无「当前不可判定」项（在线 IDB 消融的旧空档已由单元消融 + live A/B 补齐）。
- **(3) 最终结果**：上列文件清单 + 红先证两跑 + 消融 + 零新增红 A/B + tsgo EXIT 0 + live 承重证据 + SHA256。
