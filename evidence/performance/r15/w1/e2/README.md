# R15 W1-E2 — busy mirror 消费终止事件（证据包）

> 结论先行：**已闭合（本叶契约 A~G 范围内）**。mirror 现在消费原生 `session.terminal` 与
> compat terminal-bearing `session.idle`（`source_type=session.terminal` / additive `data.terminal`）：
> 终止到达即清 busy（**不依赖 TTL**），清后新 `session.status(busy)` 仍可重新加入（**无 tombstone**），
> 陈旧/重复终止由 per-sid 单调 seq + terminal id 有界去重挡住；`unknown` 仍不产生任何证据。
> 新套件 10/10 绿、既有 `w2BusyPush` 8/8 绿（**零断言放宽**）。两跑制红先证（RED-1/RED-2）见 §3。
> 未闭合 / 需中层裁决项见 §7（其中 1 项为测试装置参数：forks 池 RSS 超限 → 单文件改 `--pool=threads`）。

## 1. 假设 → 证据（file:line）→ 判定

| # | 假设（可证伪） | 证据（改动前） | 判定 |
|---|---|---|---|
| H1 | mirror 只认 `session.status`，终止事件一律 return ⇒ 终止后 stale busy | `EurekaAgentService.ts:4057-4059`（`if (event.type !== 'session.status') return`） | **成立（主病灶）** |
| H2 | `KernelBusyMirror` 只有 `busy:Set`，无 run/seq ⇒ 盲清有「旧 terminal 误清新 run」风险；但终止事件本身带 seq | `:3983-3991`（仅 `busy/ready/seededAt`）；seq 可得：compat 帧顶层+data `u0_http_bridge.py:3581-3612`、adapter `u0_kernel_adapter.py:2571-2604`、raw envelope `:2553-2568`；`session.status` 无 seq（`opencode/packages/schema/src/session-status-event.ts:34-38`） | **成立**（需守卫；status 侧 seq=null） |
| H3 | seed 在途窗口内事件入 pending delta；终止若被丢弃，陈旧快照会覆盖 ⇒ 必须作为 `busy=false` delta 参与叠加 | `:4067-4071`（seeding→pending）、`:4084-4088`（seed 叠加顺序） | **成立** |
| H4 | 既有 `w2BusyPush` 未钉「terminal 不产生证据」，无需改任何旧断言 | `EurekaAgentService.w2BusyPush.test.ts` 全文（8 例，无 terminal/idle-terminal 断言） | **成立（F 判据零改）** |

作者意图：旧过滤器的意图是「只采信核 status 事件」（T-13 增量源收敛），不是「拒绝终止」；
终止是同一真实核观测的另一事实（回合已终结），遗漏属增量源覆盖缺口。

## 2. 改动清单（文件 + 实际行段）+ 语义摘要

### `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts`（仅 mirror 区段）

| 行段 | 内容 |
|---|---|
| `3955-3972` | 区段注释：增量源扩为终止事件（原生 terminal / compat terminal-bearing idle）与守卫口径 |
| `3996-4006` | 新增状态：`kernelBusyMirrorLastTerminalSeq`（Map）、`KERNEL_BUSY_MIRROR_TERMINAL_ID_CAP=512`、`kernelBusyMirrorTerminalIds`（FIFO）/`…IdSet` |
| `4068-4232` | 终止事件消费：`MirrorEventSource`、`asNonNegativeInt`、`mirrorTerminalObjectOf`、`mirrorTerminalEventOf`、`markKernelBusyMirrorTerminalSeen`、`recordKernelBusyMirrorDelta`、重写 `applyKernelBusyMirrorEvent` |
| `4249-4269` | 观测面：`KernelBusyMirrorSnapshotForTest` + `__getKernelBusyMirrorSnapshotForTest()`（只读快照） |
| `4370-4377` | `stopStopBusyMirror()` 复位新增状态（seq 表 / 去重集合） |

**语义摘要**

- **接受的事件形状**：`type==='session.terminal'`；或 `type==='session.idle'` 且
  `source_type==='session.terminal'` 或 `data.terminal`（空对象不算）/帧级 `terminal` 对象存在。
  sid = `data.sessionID` 优先、顶层 `sessionID`、`aggregate_id` 回退。
- **seq 守卫口径**：`seq` 取 `data.seq`/顶层 `seq` → `terminal_seq` → `terminal.seq` →
  `terminal.terminal_seq`（整数 ≥0，不猜字符串）。`seq <= lastAppliedTerminalSeq[sid]` ⇒ 不产生证据
  （日志 `stale:true`）；否则推进该表。**seq 不可得 ⇒ 按流序接受**，日志 `seq:null`。
- **去重口径**：`terminal_event_id` → `event_id` → `event.id` → `terminal.event_id`；命中已处理集合 ⇒
  不重复处理（日志 `duplicate:true`）；FIFO 512 封顶，防无界增长。
- **seeding 处理**：终止 delta 走与 `session.status` 相同路径——seeding 窗口入 pending（`busy=false`），
  seed 叠加后生效（新事件胜过陈旧快照）。
- **日志字段**：`F20-MIRROR-DIAG evt` 增补 `source`（`status|terminal|idle_terminal`）、
  `terminalReason`、`seq`（可 null）、（拒绝侧）`stale`/`duplicate`；既有 `sid/status/busy/seeding/t`
  语义不变。`f02R9b('mirror_event', …)` 同步增补 `source/seq`。
- **不变**：`probeKernelBusyNearRealTime` / `seedKernelBusyMirrorFrom` 语义未改；`STOP_BUSY_MIRROR_MAX_AGE_MS`
  未调；未构造 idle；无 session 级 tombstone；`stopPollBusy`/`getKernelBusySessionIdsCoalesced`/
  `ChildSessionCoordinator.ts` 未碰；`EUREKA_STOP_BUSY_PUSH=off` 仍零挂锚。

### 测试

- 新增 `__tests__/EurekaAgentService.r15MirrorTerminal.test.ts`（10 例：A1/A2/A3、B1、C1/C2/C3、D1、E1、F1）。
- **未修改** `EurekaAgentService.w2BusyPush.test.ts`（零放宽）。

### 装置

- 新增 `test_reports/r15/_harness/run_vitest_r15.py`：Popen + 代码级墙（默认 120s）+ 0.5s 资源采样
  （RSS/avail）+ stall 心跳（stdout + `TEST_WALL_PROGRESS_FILE`）+ 文件重定向（非 PIPE）+
  finally 仅按本进程 PID 树 `taskkill /PID <pid> /T /F` + `CREATE_NO_WINDOW`。

## 3. 红先证（两跑制 / 手法 7 消融）

| 跑次 | 消融（修复前语义） | 结果 | 判据非恒真证据 |
|---|---|---|---|
| RED-1 | 终止分支短路 `if (terminalEvent) return`（= 只认 `session.status`） | **8 failed / 2 passed** | A1/A2/A3/B1/C1/C2/C3/E1 全部 `AssertionError`（如 `expected [ 'ses_t1' ] to not include 'ses_t1'`） |
| RED-2 | 去重 + seq 守卫短路 `false && …`（=「终止必清」） | **2 failed / 8 passed** | C1（重复帧误清新 run）/ C2（低 seq 误清新 run）`AssertionError: expected false to be true` |
| GREEN | 完整实现 | **10 passed / 10** | 同一批断言在同一文件全绿 |

红归因锚三件套：

1. **缺陷栈**：RED 断言失败位置指向 mirror 增量路径（测试文件行号 + `AssertionError` 原文见
   `red/red1_*.log`、`red/red2_*.log`；产品侧对应 `EurekaAgentService.ts:4175-4232` 的终止分支/守卫）。
2. **日志行**：GREEN 留存 `F20-MIRROR-DIAG evt` 的 `source=terminal|idle_terminal`、`seq`、
   `terminalReason`、`duplicate`/`stale` 命中（`green/selfcheck_lines.log`；RED-1 下该来源命中为 0）。
3. **状态快照**：注入前后 mirror 快照（`A1`：`busyBefore=["ses_t1"] → busyAfter=[]`；RED-1 下
   `busyAfter` 仍含该 sid）。三件套共同排除「测试自身写坏」：RED-2 只让守卫两侧失败，其余 8 例仍绿。

消融仅在测试证据窗口内存在，**已全部还原**（`cleanup.json.ablation_residue_in_source=false`）。

## 4. 回归（F40 唯一入口）

| 套件 | 结果 | 断言变更 |
|---|---|---|
| `EurekaAgentService.r15MirrorTerminal.test.ts` | **10 / 10 PASS** | 新增 |
| `EurekaAgentService.w2BusyPush.test.ts` | **8 / 8 PASS** | **零变更 / 零放宽** |

复现命令（两例 per 适配器 run）：

```powershell
python test_reports\_harness\test_entry_adapter.py `
  --script test_reports\r15\_harness\run_vitest_r15.py `
  --script-arg "--log-dir" --script-arg "test_reports\r15\w1\e2\green\final_logs" `
  --script-arg "--timeout-s" --script-arg "120" --script-arg "--" `
  --script-arg "run" --script-arg "--project" --script-arg "main" --script-arg "--pool=threads" `
  --script-arg "src/main/services/agents/services/__tests__/EurekaAgentService.r15MirrorTerminal.test.ts" `
  --script-arg "--reporter=verbose" `
  --script test_reports\r15\_harness\run_vitest_r15.py `
  --script-arg "--log-dir" --script-arg "test_reports\r15\w1\e2\regress\final_logs" `
  --script-arg "--timeout-s" --script-arg "120" --script-arg "--" `
  --script-arg "run" --script-arg "--project" --script-arg "main" --script-arg "--pool=threads" `
  --script-arg "src/main/services/agents/services/__tests__/EurekaAgentService.w2BusyPush.test.ts" `
  --script-arg "--reporter=verbose" `
  --case-id r15_green_final --case-id regress_w2busy_final `
  --whole-timeout-s 120 --evidence-dir test_reports\r15\w1\e2\f40\final3
```

RED 复现：在 mirror 区段临时加 `if (terminalEvent) return`（RED-1）/ 把去重与 seq 守卫改 `false && …`
（RED-2），跑同一命令后**立即还原**。RED 证据：`f40/red1/`、`f40/red2/`（各九件齐）。

## 5. 器械自检数字（GREEN，`green/selfcheck_lines.log`）

```json
{"case":"A1","terminalSourceHits":1,"busyBefore":["ses_t1"],"busyAfter":[],"busyFetches":1,"seededAgeMs":<1200}
{"case":"C1","duplicateHits":1,"terminalSourceHits":2}
{"case":"C2","staleHits":1,"lastTerminalSeq":41}
{"case":"C3","terminalSourceHits":1,"nullSeqLogSeq":null}
{"case":"E1","seedingDeltaApplied":true,"ready":true,"seeding":false,"busy":[]}
```

- 终止分支命中 >0（`source=terminal|idle_terminal`）才允许判绿；RED-1 下命中恒 0 ⇒ 不得判产品绿。
- `busyFetches==1` 证明全程 fast path、无 TTL 过期回退（回退会 +1）。
- `waitFor` / 资源采样均为代码级有界（2s 观测上限 / 0.5s 采样）。

## 6. time_wall / 资源

| 项 | 实测 |
|---|---|
| 单案 wall（GREEN / regress） | 3.13s / 3.139s（≤120s case 墙） |
| 整轮 wall（adapter） | 6.286s（≤120s whole 墙） |
| 子进程树 RSS 峰值 | 615.2MB / 720.3MB（<1024MB） |
| 系统 avail 最低 | 9177.1MB / 9063.3MB（>6144MB） |
| stall / TIMEOUT / BLOCKED | 0 / 0 / 0（**最终证据 run**） |
| orphans | `[]`（四 case） |
| 越墙 | 无 |

装置说明（must read）：**forks 池单文件 run 的进程树 RSS 峰值 1049MB > 1024MB**，首次适配器 run
被 `BLOCKED(resource_rss_high)`（证据 `f40/red1_forks_blocked_resource/`，**未产生任何测试判定**）。
为在本叶「RSS >1GB 停手」护栏内运行，最终证据统一使用 `--pool=threads`（**单文件范围**；vitest 主进程
+ 测试单进程，峰值 ≤720MB）。该参数只作用于本次测试装置，**未改 `vitest.config.ts`、未改产品代码、
未改任何断言**；全量 `main` 项目仍按仓库固定的 `forks` 配置运行（本叶不跑全量）。
理由与已知风险：`vitest.config.ts:68-70` 记录 threads 池在多文件（~22/67）压力下曾有 rolldown 原生崩溃；
E2 只跑 1 个文件 × 反复 4 次（RED×2/GREEN/regress）均稳定。

## 7. 未闭合项 / 需中层裁决

1. **测试装置 pool 偏差（需备案/裁决）**：最终证据用 `--pool=threads`，与仓库固定 `forks` 不一致。
   - A 接受（本叶口径：RSS 护栏优先，单文件范围 4 连稳；文档已登记）；
   - B 由中层批 `--rss-limit-mb 1536 --approval-ref <ref>`（F40 重载运行器例外）复跑一次 forks 作为交叉证据；
   - C 由中层另立「cherry main 单文件 vitest 的 RSS 基线」支线（超出本叶）。
2. **seq 跨重连语义**：`lastTerminalSeq` 只在 `stopStopBusyMirror` 复位，连接断开不清（seq 为会话级单调）。
   若核重启后 seq 归零，会把新 terminal 判 stale 直到 mirror 复位/重启。
   - A 接受（核重启 = 会话生命周期通常重置，mirror 由 seed/进程重启复位）；
   - B 在 `onKernelStreamConnectionChange(false)` 清 seq 表（更保守，但会放过断窗后重放的旧 terminal）；
   - C 引入会话 incarnation 键（新契约，另叶）。
3. **无 seq 终止的跨 run 归属**：按契约 C 接受流序（可能清掉同 sid 新 run 的 busy），B 判据保证后续
   `busy` 可重建；日志 `seq:null` 供 E5 归因。
   - A 接受（契约原文）；B 以 `terminal_event_id` + `confirmed_at` 做启发式（需核契约支持）。
4. **`__getKernelBusyMirrorSnapshotForTest` 导出面**：新增测试观测面（mirror 区段内，`__` 前缀）。
   - A 接受（与既有 `__getKernelBusyMirrorWaiterCountForTest` 同族）；B 收窄为 `globalThis` 注入（更复杂）。

## 8. 证据索引

- `red/red1_terminal_branch_ablated.log`、`red/red1_summary.json`
- `red/red2_guard_ablated.log`、`red/red2_summary.json`
- `green/green_final.log`、`green/green_summary.json`、`green/selfcheck_lines.log`
- `regress/regress_w2busy_final.log`、`regress/regress_summary.json`
- `f40/red1/<case>/`、`f40/red2/<case>/`、`f40/final3/<case>/`（九件：result / time_wall / preflight /
  cmd / stdout / stderr / progress / resources / orphans）
- `f40/red1_forks_blocked_resource/`（forks RSS 超限被适配器 BLOCKED 的装置证据，非产品判定）
- `_infra/`（runner 基础设施探针，非证据：`smoke` = w2BusyPush 直跑、`probe_nocap|capture768|threads` = RSS 选型）
- `cleanup.json`
- `fix_typecheck/`（E4 反馈续接：`summary.json`、`tsgo_project_green.*`、`tsgo_control_red.*`、
  `tsgo_project_green.time_wall.json`、`cmd.json`、`green_tests.log`、`regress_tests.log`、`f40/<case>/` 九件、`logs/`）

## 9. 续接：测试代码 TS2349（E4 项目级 typecheck 反馈，已修）

- **缺陷**：E1 用例 `releaseSeed?.(…)`（`EurekaAgentService.r15MirrorTerminal.test.ts:398`，修复前）⇒
  **TS2349 `Type 'never' has no call signatures`**：`releaseSeed` 在 `new Promise` executor 内赋值，
  TS 流分析不追踪闭包赋值 ⇒ 位置被窄化为 `null`，可选调用落在 `never`。
- **改动（仅类型层面）**：`test.ts:397-401`
  `const release = releaseSeed as ((response: Response) => void) | null` + `release?.(…)`；
  运行期语义不变（`null` 仍为 no-op）；**未改生产代码、未改断言**。
- **typecheck**：`tsgo --noEmit -p tsconfig.node.json --composite false` ⇒ rc=0 / 0 行 / 1.63s（≤30s）。
- **器械红证**：临时恢复旧形态 ⇒ rc=2 + `…(401,5): error TS2349 … Type 'never' has no call signatures`
  （证明检查器非空转）；还原后复跑 rc=0。
- **测试复跑（F40）**：`r15MirrorTerminal` 10/10；`w2BusyPush` 8/8。**新增残余：无**。
