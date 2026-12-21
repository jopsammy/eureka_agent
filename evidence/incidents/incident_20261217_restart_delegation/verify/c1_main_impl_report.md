# C1 裁决 Cherry main 线实现叶报告（2026-12-17）

- 角色：事故后续 C1 裁决 Cherry main 线实现叶
- 裁决依据：人类 2026-12-17 裁决「改 Cherry C1（推荐）」——canonical `lifecycle=interrupted`（含 `terminal_resumable=true/false/null`）一律不得映射为 `status:'running'`（不冒充运行中/等待自动续跑）；`resumable=true` 呈现为「已中断·可续」非运行态；内核 W2 语义不变（不自动续跑），仅人工/后续显式 resume 才跑。
- 基线文档：`.trae/documents/20261217_模块0_重启后委派运行态异常精准修复.md`；调查：`test_reports/incident_20261217_restart_delegation/B_main_findings.md`、`A_renderer_findings.md`
- 边界遵守：未重启/终止任何进程；未写 current-note；未调 Homura；未改 `public/**` / `packages/shared/**` / 内核 / 桥 / renderer；未 git commit；仅写入授权文件（EurekaAgentService.ts、ChildSessionCoordinator.ts、主进程测试、本报告）。

## 一、改动清单与关键语义

### 1. `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts`

| 位置 | 改动 | 关键语义 |
|---|---|---|
| `interruptedSettlement`（L7712-7752，属 `settleTaskChildFromKernelState`） | canonical `terminal_resumable` 三态重映射 | `true` → `status:'interrupted'` + 运行时附加字段 `terminal_resumable:true, resumable:true`，decision「核态对账：核 /state interrupted(resumable=true) 已中断·可续（非运行态，需显式 resume；内核不自动续跑）」（不再 running、不说「等待自动续跑」）；`false` → `status:'interrupted'` + `terminal_resumable:false, resumable:false`，decision 永久不可续；`null` → 保持 `status:'unknown'` + `terminal_resumable:null, resumable:null`（非运行态，显式 null 在场）；legacy 无 `canonicalSignal` 保持 `taskKernelTerminalResult('interrupted', ...)` 非运行且不加臆造字段。`GovernanceChildStatusResult` 类型未改（对象字面量 + cast）。 |
| `governanceStatusResumableOf`（L6424 起） | 新增结果侧可续性读取 helper | 读取 `terminal_resumable` → `resumable`（与 renderer `readCanonicalResumable` 同序；显式 null 保 null；缺失=undefined legacy 边界）。 |
| `classifySubagentTurnTerminal`（L4826/L4829） | interrupted 显式 canonical 三态分类改写 | `true` → `{kind:'interrupted', resumable:true}`；`null` → `{kind:'interrupted', resumable:null}`（不再 `wait` 保持 coordinator running）；`false` 保持 `settle cancelled(human_terminated)`；legacy 无 canonical 三态保持 `null`（旧 `isTurnFailed → failed(error)`）。 |
| watchdog/reconcile 分支（L2764 起，`runWatchdog` 的 `interrupted-resumable`/`interrupted-unknown`） | 由「waitThroughUnknown 等待自动续跑」改为「非运行态 reject」 | `settleReject`（不调 `failCloseWithAbort`、不 abort 核、不保持 pending/不永远等待）；true 文案含「已中断·可续（非运行态，需显式 resume；内核不自动续跑）」；null 文案「可续性不可判定，非运行态」；warn 日志带 `interrupted(resumable=true|NULL) -> non-running reject (NOT fail-close abort, NOT auto-resume wait)`。`interrupted-permanent(false)` 原 reject 不变。 |
| `subscribeTurn` 事件路径（L3019 起，`terminalReason === 'interrupted'`） | canonical 三态由「true/null 继续 wait」改为「true/null 非运行态 reject」 | 不 accept/不 reject 的等待取消（不冒充运行中）；true/null 均 `settleReject` 非成功结算、不 abort 核；false 原 reject 不变；legacy 原 reject 不变。 |
| T-03 `startChildStreamBridge`（L5629-5658） | 新增 `result.status === 'interrupted'` 分支 | 一律不得当 succeeded/failed：`resumable===false` 或 legacy 缺失（单参同表 cancelled）→ `settleFromEvidence(cancelled)`；`resumable===true/null` → `childSessionCoordinator.settleInterrupted(...)`（非运行态，协调器投影 unknown）；其余 succeeded/failed 路径不变。 |

`getGovernanceChildStatus` 主流程透传核对：
- `settleTaskChildFromKernelState` → `settleTaskChildFromKernelTruth`（`if (kernelStateSettled) return kernelStateSettled`，L~7829）→ `queryGovernanceChildStatusChain`（`if (taskSettled) return taskSettled`）→ `getGovernanceChildStatus` 原对象返回 → `sessionStreamIpc.ts:642` 直接 `return getGovernanceChildStatus(...)`；无字段裁剪/白名单重建。
- `writeGateChildNegative` 仅对 `ok:false` 无证据失败缓存；`terminal_resumable`/`resumable` 所在的 `ok:true` 结果不入负缓存；单飞共享同一对象。附加字段原样透传（新测试以 `getGovernanceChildStatus` 返回值直接断言）。

### 2. `cherry-studio-v1.9/src/main/services/agents/services/channels/ChildSessionCoordinator.ts`

| 位置 | 改动 | 关键语义 |
|---|---|---|
| `ChildTerminalClassification`（L45-50） | 新增 `{ kind:'interrupted'; resumable:boolean|null; why:string }`（`wait` 仅保留为旧兼容位） | 与 EurekaAgentService 分类契约对齐。 |
| `settleInterrupted`（L398-404）+ `finishSettlement`（L406 起） | 新增非运行态沉降方法；`settleFromEvidence` 复用 `finishSettlement` | `interrupted(resumable=true/null)` 从 running 合法迁移到 `unknown`（`TRANSITIONS` 既有 `running → unknown` 边，`assertChildLifecycleLegal` 校验通过）；不冒充 succeeded/failed/cancelled；清理订阅并 emit `stream-ended`；`beginRun` 对未知终态墓碑复位，新 run 可重新起步。 |
| `handleEvent`（L493-496） | `classified.kind === 'interrupted'` → `transition('unknown')` 后走既有 stream-ended + cleanup | 不再 `wait` 保持 running/订阅；`false → cancelled`、legacy → failed(error) 不变。 |

### 3. 测试

- 新增 `__tests__/EurekaAgentService.c1InterruptedRuling.test.ts`（9 个用例），覆盖：
  - task truth：`interrupted(true/false/null)` 映射与双附加字段透传、decision 文案、legacy 兼容；并用 renderer `readCanonicalResumable` + `mapMadokaStatus` 验证 `true → blocked`（未改 renderer，动态 import 只读校验）。
  - 协调器 live 终态：`interrupted(true/null)` 不再保持 running（unknown 投影、不 succeeded/failed/cancelled、可 start 新 run）；`false → cancelled`。
  - T-03：`status='interrupted'`（true → unknown、false → cancelled）不落 succeeded/failed/running。
- 更新 `__tests__/EurekaAgentService.canonicalAxes.test.ts` 被裁决推翻的期望（标题均注明「人类 2026-12-17 裁决改 Cherry C1」）：L394/L441（协调器 live 终态）、L486/L559（watchdog true/null 改非运行态 reject）、L813（task truth true 改 interrupted + 字段）、L906（subscribeTurn 事件 true 改非运行态 reject）；并更新文件头契约注释。

## 二、红先证（RED）与绿（GREEN）证据

运行命令（task 指定）：
`D:\miniconda3\python.exe D:\eureka_agent\run_pnpm.py exec vitest run --project main <files>`

### RED（实现前，仅新测试文件）
`src/main/services/agents/services/__tests__/EurekaAgentService.c1InterruptedRuling.test.ts`
- 原始数字：`Test Files 1 failed (1)` / `Tests 7 failed | 2 passed (9)` / `Duration 4.91s (transform 408ms, setup 47ms, collect 42ms, tests 4.10s, environment 0ms, prepare 188ms)` / `EXIT_CODE = 1`
- 7 个失败点：task truth true/false/null 字段与状态（旧 true 返回 `running`、旧 false/null 无附加字段）、协调器 true/null 保持 `running`、T-03 true/false 保持 `running`；2 个通过 = legacy 兼容（旧已 interrupted）与 false 协调器（旧已 cancelled）。
- 原始日志：`C:\Users\jopsa\AppData\Local\Temp\opencode\c1_red.log`（临时证据，非仓库）。

### GREEN（实现后，新测试 + canonicalAxes）
`EurekaAgentService.c1InterruptedRuling.test.ts` + `EurekaAgentService.canonicalAxes.test.ts`
- 原始数字：`Test Files 2 passed (2)` / `Tests 33 passed (33)` / `Duration 3.70s (transform 501ms, setup 96ms, collect 158ms, tests 4.02s, environment 0ms, prepare 366ms)` / `EXIT_CODE = 0`
- 原始日志：`C:\Users\jopsa\AppData\Local\Temp\opencode\c1_green_final.log`（临时证据，非仓库）。

### 回归（均通过）
| 批次 | 文件 | 结果 |
|---|---|---|
| 回归 1 | `EurekaAgentService.taskTruthKernelState` / `delegationRunResume` / `staleTerminalReuse` / `staleTerminalCanonicalBaseline` | `Test Files 4 passed (4)` / `Tests 27 passed (27)` / RC 0 |
| 回归 2 | `EurekaAgentService.stateIdempotency.redteam` / `channels/__tests__/ChildSessionCoordinator.test` / `ChildSessionCoordinator.attachBusy` / `ChildSessionCoordinator.idempotency.redteam` / `channels/__tests__/subagentState.main` | `Test Files 5 passed (5)` / `Tests 78 passed (78)` / RC 0 |
| 回归 3 | `ChildSessionCoordinator.waitForChange` / `EurekaAgentService.d10SettledReconcile` / `f19r4` / `terminalFrame` / `m17StalledNoDeath` / `phase0WatchdogReclaim` | `Test Files 6 passed (6)` / `Tests 41 passed (41)` / RC 0 |

类型检查（tsgo node）：整体 `EXIT_CODE = 2`（仓库既有无关错误：`apiServer/routes/agents/handlers/sessions.ts`、`BridgeProcessManager.*.test.ts`、`blackbox/__tests__/export.test.ts`、`idePanelIpc.ts`、`EurekaAgentService.promptModelBinding.test.ts`、`ChildSessionCoordinator.attachBusy.test.ts`、`ChildSessionCoordinator.idempotency.redteam.test.ts` 的既有问题）；**本次改动文件命中错误数 = 0**（`TOUCHED_ERRORS 0`，筛选 `EurekaAgentService.ts` / `ChildSessionCoordinator.ts` / 新测试 / `canonicalAxes.test.ts`）。日志：`C:\Users\jopsa\AppData\Local\Temp\opencode\c1_tsgo.log`。

## 三、残余问题 / 边界说明

1. **renderer 未改（按边界）**：已通过新测试只读校验 `readCanonicalResumable({terminal_resumable:true})===true` → `mapMadokaStatus('interrupted', true) → {to:'blocked'}`（非运行可续）。`terminal_resumable:null` 时 renderer `readCanonicalResumable` 返回 `null` → `mapMadokaStatus('interrupted', null)` 返回 `null`（no transition，保持既有 leaf R 设计的「不臆测」语义）；若 renderer 叶需把 null 呈现为特定非运行文案，归 renderer 叶职责。
2. **协调器七态无 interrupted/blocked**：本次把 `interrupted(resumable=true/null)` 投影为协调器 `unknown`（非运行、非终局声明；不冒充 succeeded/failed/cancelled；新 run 经 `beginRun` 墓碑复位可起步）。若要主进程统一状态机新增独立 `interrupted` 状态需改 `channels/subagentState.ts`（不在本叶可写面），残留待主线程/后续裁决。
3. **文案层残留**：`waitThroughUnknown`/`emitUnknownEscalation` 中 `interruptedState` 分支（「等待自动续跑」）不再被 watchdog interrupted 路径调用，但保留在函数内（连同 `lease_expired` fencing 路径的「等待自动续跑」文案，canonicalAxes lease 测试保持绿）；若需全仓清除「自动续跑等待」措辞，超出本次 W2 interrupted 裁决范围，建议主线程统一处理。
4. **内核 W2 语义未改**：按裁决保持不自动续跑；仅人工/显式 resume 触发。
5. **真实运行生效**：本次未重启/未重建 `out/`（按边界），Cherry src 需后续构建/重启生效。
