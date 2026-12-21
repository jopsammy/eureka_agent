---
timestamp: "2026-11-22 23:45:00"
issue_id: "模块0-20261122-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts"
  - "d:/eureka_agent/test_reports/r17_rerun_v4_20261122/_harness/f1_redfirst.py"
  - "d:/eureka_agent/test_reports/r17_rerun_v4_20261122/_harness/f1_redfirst.json"
  - "d:/eureka_agent/test_reports/r17_rerun_v4_20261122/_harness/f1_redfirst.RED-before-fix.json"
  - "d:/eureka_agent/test_reports/r17_rerun_v4_20261122/_harness/f1_redfirst.GREEN-after-fix.json"
affected_modules: ["模块0"]
---

# 模块0 · root-stop abort 路径 preBusy 采集时序修复（R17-RERUN-V4 · 叶 F1）

> 属性：main 侧最小修复（人类显式授权本文件写面）。**不宣称整体闭合**（runtime 端到端仍 `UNDECIDABLE`，待独立复核 + 活测）。
> 纪律：G0（叶）/ popper-sword + popper-sword-coding（先布探针后判定；红归因锚三件套；探测候选不写成结论）/ mdlt-machinery（hard；四值；run-scoped）。
> 写面：仅 `EurekaAgentService.ts`（必要单文件）+ 本变更档 + `test_reports/r17_rerun_v4_20261122/**`。未改协议/契约/schema、未改 `finalizeHumanGlobalStopInner` 逻辑、无新依赖。

---

## 第一章：问题分析

### 问题现象

B 类（kernel `terminal reason=interrupted` 但 root DOM 未成 `cancelled`）的**上游**：root-stop 的 stream catch 路径在 `interruptKernelSession` **之后**才惰性采集 busy，导致 `finalizeHumanGlobalStop` 判「全静默」→ `R-ALL-SILENT-NOOP` → `return null` → **root record 缺失**。

- 既有活体证据（复用，未新采样）：
  - `test_reports/r17_rerun_v4_20261122/runs/R17_ORACLE_PROBE10B/R17ROOTV4-S2-01-20261122T121700Z/run/stop_pilot.json`：kernel `reason=interrupted`（`terminal_seq=15`），`root_dom_at_end.state=succeeded`、`node_terminal=null`、`run_id=null`、`dom_flip.root=false`。
  - `test_reports/r17_rerun_v4_20261122/runs/ORACLE_SMOKE/SMOKE-185516-01_a1_20261122T105516Z/SMOKE-185516-01/run/stop_pilot.json`：kernel `reason=interrupted`，`root_dom_at_end.state=running`、`node_terminal=null`、`run_id=null`、`dom_flip.root=false`。
  - 投影链与根因候选 C1：`test_reports/r17_rerun_v4_20261122/ROOT_DOM_PROJECTION_CHAIN.md:88`（R6）、`:169`（C1）。

### 影响范围

- 模块0 main 进程 `EurekaAgentService` 的 root-stop（composer pause / 客户端取消）路径。
- 下游：root `RootTerminalRecord` 缺失 ⇒ renderer root 终态事实缺失 ⇒ B 类 root DOM 不 flip。

### 根因分析

- `EurekaAgentService.ts:1372`（修前）调用 `finalizeHumanGlobalStop({...})` **未传 `preBusyKernelIds`**。
- `finalizeHumanGlobalStopInner`（`EurekaAgentService.ts:7812-7820`，修前后未变）在 `preBusy === null` 时**惰性采集**；此时 `interruptKernelSession`（修前 `1361`）已完成，busy 已随核级联消失 ⇒ `activity` inactive ⇒ fresh busy 复核仍空 ⇒ 返回 null。
- 契约注释本身已声明「IPC abort 路径必须传入」（`EurekaAgentService.ts:7761-7765`）；IPC 路径 `sessionStreamIpc.ts:548-577` 已正确在 abort 前采集并传入。本修复即把该路径对齐到既有正确形态。

---

## 第二章：修复方案

### 方案描述（最小）

在 abort catch 路径中，于 `interruptKernelSession` **之前**采集 busy 快照（`try/catch` 降级 `null`），并作为 `preBusyKernelIds` 传入 `finalizeHumanGlobalStop`：

- 采集顺序：`getKernelBusySessionIdsCoalesced()`（同文件内 `export async function` 定义于 `EurekaAgentService.ts:4906`，无需新增 import/依赖）→ 在 `interruptKernelSession` 之前。
- 降级：`try/catch` 失败 → `preBusy = null`（**不伪造**；与 `preBusyKernelIds?: Set<string> | null` 契约一致）。
- **不改** `finalizeHumanGlobalStopInner` 的 no-op 复核（保留 `getKernelBusySessionIdsCoalesced({ fresh: true })` 与 `R-ALL-SILENT-NOOP`）；**不改** completed 语义；**不伪造** record/terminal。

### 替代方案（未采用）

- 改 `finalizeHumanGlobalStopInner` 让惰性采集更早/加缓存：触及共享逻辑与 in-flight 去重语义，风险大于收益。
- renderer-only 兜底回捞 `terminalRecordStore.list`：只能兜底、不能修复「record 未产」，且属另一写面（D2 F2，非本叶授权）。

### 风险评估

- abort 路径多一次 busy 读（IO/时延）；`getKernelBusySessionIdsCoalesced` 有 120ms TTL 缓存 + 单飞，成本可控。
- `preBusy` 可能略旧 ⇒ affectedRuns 可能多计少量后代；cascade 结果会再收敛；**优于漏记 root**。
- 不改变「真正静默仍 no-op」：fresh 复核与 `R-ALL-SILENT-NOOP` 原样保留（GREEN 静态不变量已断言）。

---

## 第三章：实现步骤

- [x] 步骤1：`EurekaAgentService.ts` abort catch 路径（`1353` 起）插入 busy 采集（`1359-1368`，10 行；采集语句 `1365` 位于 `interruptKernelSession` `1371` 之前）。
- [x] 步骤2：`finalizeHumanGlobalStop({...})` 增加 `preBusyKernelIds: preBusy`（`1385`）。
- [x] 步骤3：静态 + 既有活体证据红先证（`_harness/f1_redfirst.py`，RED/GREEN 两跑）。
- [x] 步骤4：类型检查（`tsgo --noEmit -p tsconfig.node.json --composite false`，经 Python subprocess 调用）。
- [x] 步骤5：本变更档。

### 改动前后 sha256（文件级）

| 项 | SHA-256 |
|---|---|
| 修前 | `f6454b39478ba46de7406b07807e478f5e890343a08c97b4ead53f6865679e29` |
| 修后 | `4f45ce08492b45903782de622ad4ab634427a3a582c27f6eae52310f6fd62bc7` |

文件：`d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts`（修前 10086 行 → 修后 10097 行）。

### 改动行号范围

- 新增采集块：`EurekaAgentService.ts:1359-1368`（含注释 + `try/catch` 降级）。
- 新增传参：`EurekaAgentService.ts:1385`（`preBusyKernelIds: preBusy,`）。
- 受影响调用块：`EurekaAgentService.ts:1382-1390`（`finalizeHumanGlobalStop({...})`）。
- abort catch 整段：`EurekaAgentService.ts:1353-1397`。

### 其它 `finalizeHumanGlobalStop(` 生产调用点清单（不擅自扩大）

| 文件:行 | 传入 preBusy | 处置 |
|---|---|---|
| `main/services/agents/services/EurekaAgentService.ts:1372`（修前）→ `:1382`（修后） | 修前 **否** / 修后 **是** | 本叶修复（唯一缺陷点） |
| `main/services/agents/services/channels/sessionStreamIpc.ts:564` | **是**（`preBusy` 在 abort 前采集，`:548-556`） | 已正确，不动 |

> 测试文件 `__tests__/EurekaAgentService.r17Fix.test.ts` 的 4 处调用均显式传 `preBusyKernelIds`，不属生产影响面。

---

## 第四章：预期效果

### 验证方式

- **红先证（两跑制，静态 + 既有活体证据）**：`test_reports/r17_rerun_v4_20261122/_harness/f1_redfirst.py`
  - RED（修前）：`fix_criterion=false`（`busy_read_positions=[]`、`prebusy_before_interrupt=false`、`finalize_has_prebusy=false`）；反事实断言 `assert fix_criterion is True` **抛 AssertionError**（`counterfactual_assert_raised=true`）⇒ 判据可红且红在目标缺陷。
  - GREEN（修后）：`fix_criterion=true`（`busy_read_positions=[729]`、`interrupt_pos=919` ⇒ 采集先于 interrupt；`finalize_has_prebusy=true`、`finalize_passes_capture=true`）；同断言通过。
  - 不变量（修后）：`fresh_recheck_present=true`、`all_silent_noop_present=true`、`return_null_present=true`、`no_fabricated_record_in_abort_path=true`。
  - 生产调用点：RED `production_callsites_all_pass=false` → GREEN `true`。
  - 产物：`_harness/f1_redfirst.json`（含 `pair.pair_ok=true` + RED/GREEN 两 arm）；`f1_redfirst.RED-before-fix.json`；`f1_redfirst.GREEN-after-fix.json`。
- **类型检查**：`tsgo --noEmit -p tsconfig.node.json --composite false` → `rc=0`，`--listFiles` 含本文件（5208 文件），无 `error TS`（经 Python subprocess 调用，`secs≈1.7` 冷/热缓存；listFiles 跑确认纳入）。
- **未执行**：runtime 端到端 RED→GREEN（需 live dev 栈 + CDP），本叶记 `UNDECIDABLE(no_live_stack_in_leaf)`；未跑 MDLT live case。

### 红归因锚三件套

- `defect_stack`：静态判据 `fix_criterion` 修前 false；反事实 `assert fix_criterion is True` 抛 `AssertionError`（`f1_redfirst.RED-before-fix.json`）。
- `log_line`：修前惰性采集导致 no-op 的代码路径 `EurekaAgentService.ts:7812-7820` → `:7849-7871`（`R-ALL-SILENT-NOOP`）；D2 链证据 `ROOT_DOM_PROJECTION_CHAIN.md:88`。
- `state_snapshot`：
  - 修前 `busy_read_positions=[]`、`interrupt_pos_in_block=443`、`finalize_has_prebusy=false`。
  - 修后 `busy_read_positions=[729]`、`interrupt_pos_in_block=919`、`finalize_has_prebusy=true`。
- `attribution_argument`：触发路径 = abort catch 在 interrupt 之后才（惰性）采集 busy；修后采集前置并显式传入，静态顺序与 pass-through 同时成立，排除「no-op 复核逻辑本身」与「测试自身」的解释。

### 回滚方案

还原上述两处（删除 `1359-1368` 采集块与 `1385` 传参），文件 sha256 回 `f6454b39…79e29`。不涉及数据/契约迁移。

---

## 结果（必填）

- 代码修复完成（main 单文件，2 处；见行号范围）。
- 红先证 RED/GREEN 两 arm 已记录，`pair_ok=true`（仅表示两 arm 已记录，非 runtime PASS）。
- typecheck:node PASS（rc 0，含本文件）。
- **未宣称整体闭合**：B 类端到端是否消除需授权后 live 活测（≤5min/案、经 `test_entry_adapter.py` + hard gate）+ 独立复核；`completed` 语义/`rootStopIntent` 掩膜等相邻项不在本叶范围。

## 未闭合项 / 风险

- U1：runtime 端到端 RED→GREEN 未跑（无 live 栈）⇒ `UNDECIDABLE`。
- U2：`preBusy` 略旧导致的 affectedRuns 多计仅为风险估计，未量化（cascade 会再收敛）。
- U3：in-flight 去重（`EurekaAgentService.ts:7785-7793`）与 IPC 路径并发时，本修复让本路径也能提供有效 `preBusy`，但「谁先赢」仍需 live 观察是否偶发 null 抢跑（候选，未证实）。
- U4：自建 harness 的结论需独立盲复核（自审不算）。
