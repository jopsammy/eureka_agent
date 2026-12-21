# R15 W2-E3 证据：同 session 并发复用拒绝（typed error）+ 并发需求 fork 新 session

> 结论：**已闭合（叶 A/B/C/D/E/F 范围内）**；未闭合项见 §7（fork 的核侧孤儿不可撤销 + 真实
> 并发注入未在 dev 实例活测）。
> 写面：`ChildSessionCoordinator.ts`（start/stop/状态机区段）+ `EurekaAgentService.ts`（子会话
> 启动/派发 + fork helper 区段）+ 新增测试 + 变更档；未触碰 `public/**`、`modules/**`、
> `.trae/specs/**`、current-note、current 之外的 cherry 区段。
> 唯一入口：`test_reports/_harness/test_entry_adapter.py`（F40）→ `test_reports/r15/_harness/run_vitest_r15.py`
> / `test_reports/r15/w2/e3/typecheck/run_tsgo_r15.py`。

## 1. 阅读（file:line + 判定）

| # | 假设 | 证据 | 判定 |
|---|---|---|---|
| H1 | 已有活跃订阅时 `start` 静默返回 `{ok:true}`，无忙判据 | `ChildSessionCoordinator.ts:180-188`（改前 `:182`） | **成立**（无 typed 拒绝点 = E4 取证一致） |
| H2 | 「离开视图」的 `stop()` 只断订阅不改状态 ⇒ 准入不能只看 `unsubscribers` | `ChildSessionCoordinator.ts:196-208`（无 options 分支）+ `getStatus` 直返 | **成立**（准入 = 状态 ∪ 订阅 ∪ 停止闭环在途） |
| H3 | 终态不可逆把「同 sid 顺序新 run」压在墓碑态 | `:140-141`（`isTerminal(current.state) → return current`） | **成立**（新 run 需先复位墓碑，run 级作用域） |
| H4 | 生产侧无 fork 能力（`createKernelSession` 是 class 私有、主会话专用；`registerChildSession` 只登记） | `EurekaAgentService.ts:1521-1578` / `SessionService.ts:1151-1205` | **成立** |
| H5 | 模块级桥 HTTP 复用点已存在（无需新通道） | `EurekaAgentService.ts:482-519` `eurekaBridgeRequest` | **成立**（fork 复用该通道） |

作者意图：`registerChildSession` 的 `agent_session_id` 去重是**出生-登记幂等**（SSE 重放/重复
subagent-start 不得两行两身份），与「并发第二次运行」不同语义 —— 本次**不改**它。
`startChildStreamBridge` 由 `bridgedChildren` 守护 ⇒ 它是幂等 attach，继续走 `attach`。

## 2. 改动清单

### `channels/ChildSessionCoordinator.ts`（+72 行级）

- `export const CHILD_SESSION_BUSY = 'EUREKA_CHILD_SESSION_BUSY'`；`export type StartResult` 联合：
  `{ok:true, childSessionId, runId}` | `{ok:false, error:'EUREKA_CHILD_SESSION_BUSY', childSessionId, state, runId}` | `{ok:false, error}`。
- `start()` = **strict 运行启动**：`activeRun()`（`opening/running/stopping` 或仍有订阅或
  `stopConfirmations` 在途）⇒ typed BUSY（**不改状态、不建第二运行**）；否则 `beginRun()`。
- `attach()` = **显式幂等入口**（重连/重复注册）：已订阅 ⇒ `{ok:true, runId}`（不声明新 run）。
- `beginRun()`：上一条 run 的终态墓碑先 `states.delete`（单 run 终态不可逆不约束同 sid 下一条
  run）；`generation+1` 即新 `runId`。
- `generations` 不再随终态清理（runId 对同 sid 单调递增，不回卷；与 `states` 终态条目同生命周期）。
- `connect()` ok 分支补 `childSessionId` / `runId`。`stop()` / 停止确认闭环 / 状态机守卫**零改动**。

### `EurekaAgentService.ts`

- `startChildStreamBridge`：`childSessionCoordinator.start` → **`attach`**（幂等语义逐字保留）。
- `SessionRelay.registerForkedChild(parentCherryId, childCherryId, childKernelSessionId, agentId)`：
  独立节点登记（forest + kernelToCherry + child relay + 流桥），**不**发 intent/委派块（fork 无
  核侧 subagent-start）。
- 导出 `forkChildSessionRun(input)`（模块级，经 `eurekaBridgeRequest` → `POST /api/session`）：
  新核会话 → `registerChildSession` → `start(newId)` → `registerForkedChild`；任一失败 = typed
  `code` + orphan id 显式回报 + error 日志。

### 已产生孤儿/半状态的显式口径（验收 D）

| code | 何时 | 显式回报 |
|---|---|---|
| `EUREKA_FORK_INVALID_INPUT` | 父/source 空 | 零副作用 |
| `EUREKA_FORK_SESSION_CREATE_FAILED` | `POST /api/session` 失败或无 id | 零副作用（未登记） |
| `EUREKA_FORK_REGISTER_FAILED` | 登记抛错 / 返回 null | `orphanKernelSessionId`（核侧会话无法删除，**显式**回报） |
| `EUREKA_FORK_RUN_START_FAILED` | 建订阅失败 / 节点登记失败 | `orphanKernelSessionId` + `orphanChildSessionId` |

## 3. 红先证（两跑制，同一测试文件）

```powershell
python D:\eureka_agent\test_reports\r15\w2\e3\red\red_toggle.py revert    # fixed -> pre-fix（RED）
# 经 F40 adapter 跑 r15ConcurrentReuse.test.ts ⇒ 7 failed / 4 passed（预期红）
python D:\eureka_agent\test_reports\r15\w2\e3\red\red_toggle.py restore   # 字节级恢复（sha256 校验）
# 同文件复跑 ⇒ 11 passed（GREEN）
```

- **RED**：`f40/red/r15_e3_red_before/` — `11 total / 7 failed / 4 passed`；核心红
  `R15-E3-A1: expected [ true, true ] to deeply equal [ true, false ]`（改前两次 `{ok:true}`）。
- **GREEN**：`f40/green/r15_e3_green/` — `1 file / 11 tests / 11 passed`（4.2s）。
- 红归因锚三件套 + 非恒真声明：`red/red_before.json`。
- 改前夹具来源：`red/prefix/ChildSessionCoordinator.ts`（由修复实现反向变换生成，
  `forward(backward(x)) == x` 逐字节校验通过；备份 = `red/fixed_backup/`，sha256
  `7caa9bc8…a0b`）；`toggle_state.json` 记录两侧 sha256。

## 4. 回归（F40 唯一入口）

| 案 | 文件 | 数字 |
|---|---|---|
| `r15_e3_regress_coord` | `ChildSessionCoordinator.test.ts` + `...waitForChange.test.ts` | **2 files / 14 tests / 14 passed** |
| `r15_e3_regress_svc` | `w2BusyPush` + `r15MirrorTerminal` + `r15StopFresh` + `r15Negative` | **4 files / 31 tests / 31 passed** |
| `r15_e3_regress_extra` | `e1e2` + `c13ShortCircuit` + `terminalFrame` + `m13AbortTerminal` + `subagentState.main` | **5 files / 50 tests / 50 passed** |
| `r15_e3_typecheck` | `tsgo --noEmit -p tsconfig.node.json --composite false` | **PASS**（rc=0, 4.68s, RSS 1403MB） |
| **合计** | | **11 files / 95 tests / 0 failed** |

既有断言迁移（Guardrail ⑥ 论证）：`ChildSessionCoordinator.test.ts` 两处「重复 start」入口改为
`attach`，**断言逐字保留**（`subscribeCalls===1` / `listeners.size===1` / 双观察者收到 token）；
另新增「`start` 重复 ⇒ typed BUSY」用例。属语义分离，非放宽。

## 5. 器械自检（观测动作确实发生）

- 并发案：断言前机判两次调用均执行（`[true,true]` 即两次 ok 的证据）；`subscribeCalls===1`
  证明「无第二运行」的观测落点被真实触达。
- fork 案：`new Set([old, new]).size === 2`；`POST /api/session` 恰 1 次（`sessionCreateCalls=1`，
  且 payload 无 `id` 字段 = 确为新会话）；`sessionRelay.hasNode/parentOf` 机判节点独立。
- 失败案（D1/D2/D3）：`registerChildSession` 调用次数为 0/1 机判（D2 断言 **未**调用）。
- 每案 F40 `orphans.json` = `[]`；无按名杀进程、未触 dev/核/桥。

## 6. time_wall / 资源

| 案 | wall (s) | 限 | peak child RSS | avail min |
|---|---|---|---|---|
| green（新测试） | 4.225 | 120 | 728.7MB | 10955.7MB |
| red | 4.783 | 120 | 728.7MB | 10581.7MB |
| regress_coord | 4.272 | 120（whole 300，已批) | 625.8MB | 11491.0MB |
| regress_svc | 5.862 | 120（whole 300，已批) | 798.7MB | 9883.8MB |
| regress_extra | 10.522 | 120（whole 180，已批) | 841.5MB | 10907.8MB |
| typecheck | 5.256 | 120 | 1403.1MB（<1536 例外） | 10237.5MB |

无 `wall_violation` / STALL / TIMEOUT；RSS 例外为 1536MB（runner 与 adapter 同传），typecheck
峰值 1403MB 未越墙。

## 7. 未闭合 / 裁决

1. **fork 的核侧孤儿不可撤销**：`registerChildSession` 失败时核会话已存在，无 DELETE 通道 ⇒
   只能 `orphanKernelSessionId` 显式回报 + error 落痕。若要「零孤儿」，需核/桥提供 session
   删除（新增契约，超出本叶写面）。
   - 选项：A 接受显式孤儿回报（现状）；B 走 s0601 新增桥 `DELETE /api/session/:id`；C 改为
     「先查父、再建会话」的双段预检（降低但无法消除窗口）。
2. **fork 尚未接进任何核侧派发自动路径**：本叶交付「能力 + 强制执行点」；是否在 relay/task
   路径上「撞忙即自动 fork」是产品语义决策（自动 fork 会改变委派数量），需上层裁定。
   - 选项：A 仅提供显式 API（现状，调用方裁决）；B 在 `handleSubagentStart` 撞忙时自动 fork；
     C 只对治理族自动 fork。
3. **真实并发活测（通道 B）未做**：本叶证据为进程内确定性注入（Promise.all + 桩桥）。dev
   实例上的真实「双并发 prompt 撞同一 child」需 MDLT，未在本叶时间窗内执行（无强制点可机判
   的 UI 面入口）。若要闭合该缺口，需上层派通道 B。
4. `EUREKA_FORK_RUN_START_FAILED` 分支（新 id 建订阅失败）在真机上极难触发，当前仅由代码
   路径覆盖（未被单测注入）。

## 8. 证据索引

- 变更档：`.trae/documents/20261118_模块0_并发复用拒绝与fork.md`
- 新增测试：`cherry-studio-v1.9/src/main/services/agents/services/__tests__/EurekaAgentService.r15ConcurrentReuse.test.ts`
- `red/red_before.json`、`red/red_toggle.py`、`red/prefix/`、`red/fixed_backup/`、`red/toggle_state.json`
- `green/green_summary.json`
- `regress/regress_numbers.json`
- `f40/{green,red,regress,regress_extra,typecheck}/<case>/`（result / time_wall / preflight / cmd /
  stdout / stderr / progress / resources / orphans）
- `typecheck/run_tsgo_r15.py`、`typecheck/logs/`
- `cleanup.json`
