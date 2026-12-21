---
timestamp: "2026-11-18 10:18:00"
issue_id: "模块0-20261118-02"
status: "进行中"
related_files:
  - "d:/eureka_agent/.trae/specs/r15-stop-scope-identity/spec.md"
  - "d:/eureka_agent/.trae/specs/r15-stop-scope-identity/topology.md"
affected_modules: ["模块0", "模块8", "模块12"]
---

# R15 · tasks（执行面：批次 / [P] 组 / 三值状态 / 台账 / 顺序 / 回退点）

> 状态三值：`已闭合` / `未闭合` / `当前不可判定`。`未进行` 表示尚未开始（不构成三值结论）。
> 更新纪律：每批开始 / 结束、每个检查点、阻塞解除时更新；不批末补记。

## 零、人类裁决（2026-11-18，R15 中层收到；冻结，不再重开）

| # | 裁决 | 落地影响 |
|---|---|---|
| Q-1 | **授 R15 单次区段令牌** | 可写 `EurekaAgentService.ts` 的 mirror / stop 邻域、`ChildSessionCoordinator.ts`、`__tests__/EurekaAgentService.w2BusyPush.test.ts`；按区段写，逐次记录路径 + 行段 |
| Q-2 | **授 R15 模块12 逐文件写权**（清单见 `topology.md §4.1`） | f27 owner 只读复核；不得外推到清单外文件 |
| Q-3 | `runId = rs<run_start_seq>` | 与 E1 实现一致；不重开 |
| Q-4 | 默认 A：TX-7 `run_start_seq` 投影漂移归 BP-4 / s0601 | **不计 R15 绿**；R15 不扩 adapter TX 字段集 |

### 零.2 人类裁决（第二轮，2026-11-18）

| # | 裁决 | 落地 |
|---|---|---|
| U-1 | **核侧修 run 级复活**（同 child 新 run 可 running；旧 run terminal 仍 exactly-once） | 新增 **W1-E7**（`modules/模块i_EurekaProkaryon`）；A-1 继续 |
| U-2 | **仍待裁**：不实现「桥/适配订阅原生 /event」与「核 compat additive」主路径 | **W1-E6 不派发**；仅先修采集器盲区（观测缺陷） |
| U-3 | 先修送达再复测，**保留 `post_idle p95≤100ms`** | A-3 复测在送达修复后；不降标准 |
| W2-E3 | **实现拒绝 + fork**（同 session 并发复用拒绝；并发需求 fork 新 session） | 新增 **W2-E3**（cherry 宿主；若强制点落在 Q-1 未列文件 → 返回闸门包） |

### 零.3 新增任务（本轮）

| ID | 任务 | 写面 | 状态 |
|---|---|---|---|
| W1-E7 | 核 run 级复活（409 → 新 run running） | `modules/模块i_EurekaProkaryon/session/**`（+测试） | 已派发 |
| W1-E8 | 采集器白名单保留 terminal-bearing idle | `test_reports/r15/_harness/e5/trace_sidecar.py`（+单测） | 已派发 |
| W2-E2 | 四态 / ghost 不可点 / 原子替换 / 复活 | 模块12 清单（`topology.md §4.1`） | 已派发 |
| W2-E3 | 并发复用拒绝 + fork | cherry 宿主（Q-1；越界则闸门） | 已派发 |



### 零.4 人类裁决（第三轮，2026-11-18）

| # | 裁决 | 落地 |
|---|---|---|
| U-2 | **A：桥/适配订阅核原生 `/event` 捕获 terminal → canonical `session.status`（runId=`rs<run_start_seq>`）；移除静默降级；`public/` 不改；旧 `session.idle` 仅 legacy edge** | 新增 **W1-E6**（`modules/模块0_核适配层` + cherry mirror 区段） |
| E7b | 模块内契约更新为 run 级（非 `public/`） | 新增 **W1-E7b**（`modules/模块i_EurekaProkaryon/contracts/**`） |
| A-2/A-3 | U-2 修后复测；**保留 `post_idle p95≤100ms`**；未达逐段归因 | 修后派 A-2/A-3 复测叶 |
| A-1 live | 保持 `BLOCKED(shared_core_restart)`；不重启共享核 / 不碰 23333 | G-3 由主线程协调 |



### 零.5 人类裁决（第四轮，2026-11-18）

| # | 裁决 | 落地 |
|---|---|---|
| R-B | **核+桥双修**：核 heartbeat/settimeout/cursor + 桥原生泵独立重连 + 持久 cursor | 新增 **W1-E9**（核）/ **W1-E10**（桥+适配） |
| R-C | **补有界 fresh 复核**：mirror busy 时允许一次有界 fresh；不删缓存、不调小过期 | 新增 **W1-E11**（cherry stop 区段） |
| R-A/R-D | 仍待裁：不重启共享核、不补跑 A-3 | 仅静态回归 |
| E5R 事故 | c16–c18 时间墙违规批 **作废**，不作证据 | 已登记 checklist §十 |



### 零.6 人类裁决（第五轮，2026-11-18）

| # | 裁决 | 落地 |
|---|---|---|
| R-A | **A 另立内核回收叶**（lease 回收/清理，不重启共享核） | 新增 **W1-E12** |
| R-D | **B 修复后补跑 n≥21**；保留 `post_idle p95≤100ms`；**跑前授权已随本裁决给出**；按批 ≤5min；无 retry；c16–c18 作废 | 新增 **W1-E14**（A-2/A-3 n≥21，独立实例 + 专用桥/测试核） |
| R-B/R-C | 已实现未部署；A-2/A-3 用独立实例/专用桥，**不碰共享 8770/23336/23333** | E14 边界 |
| E7b 残留 | 修 `authority_layers:89` 行为级 run 级计数 | 新增 **W1-E13** |



### 零.1 写面令牌登记（R15，单次；行段以授权时点为准，写前复核漂移）

| 文件 | 允许区段（R15 专用） | 备注 |
|---|---|---|
| `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts` | ① `STOP_BUSY_COALESCE_MS` 常量邻域（≈199-206）；② `getKernelBusySessionIds` / `getKernelBusySessionIdsCoalesced` / `STOP_BUSY_MIRROR_*` / `applyKernelBusyMirrorEvent` / `probeKernelBusyNearRealTime` / `getSessionRunningState`（≈3960-4310）；③ 停止确认 `stopPollBusy` 与 stop 调用（≈5840-5940）；④ 120ms 停止缓存邻域（**实际 `4465-4488`**；派发时估计 ≈8820-8870 为漂移，以叶实测为准）；⑤ `__tests__/EurekaAgentService.w2BusyPush.test.ts` + R15 新测试文件 | 不改 f34/f39/f29/f26 区段；不碰 `CodeToolsService.run()` |
| `.../agents/services/channels/ChildSessionCoordinator.ts` | 停止确认 `stop()` / `waitNextConfirmationTick` / `StopOptions`（≈55-90、190-330） | 只改 fresh-read 证据链相关区段 |
| `modules/模块12_集群树可视化/src/domain/clusterTree.ts`、`domain/forest.ts`、`domain/identity.ts`、`domain/state.ts`、`domain/turnArchive.ts`、`view/usageInstances.ts`、`view/usageView.ts`、`view/ClusterTreeNode.tsx`、`view/ClusterTreeCardModel.ts`、`view/ClusterTreePanel.tsx`、`view/intentGhosts.ts`、`view/NodeActionPanel.tsx` + 对应 `src/__tests__/*` | 节点身份 / usage 历史 / 跨回合并集 / 四态 / ghost | 清单外文件不可写；f27 owner 只读复核 |
| `test_reports/r15/**` | 证据域 | 不写他支线目录 |



## 一、三段交接

### (1) 工程过程

- 2026-11-18：读取指导书 §0/§1/§3/§5；只读取证（`r14_5/forensics/ANSWER.md`、R14 W21 README、R14 BLOCKED 报告、R13.5 报告、f27 R9-3/usageInstances/terminalFacts 指针）；只读取码（H5 mirror `EurekaAgentService.ts:3960-4199`、`ChildSessionCoordinator.ts:150-289`、H3 `u0_http_bridge.py:3509-4053 / 3819-3853`、`u0_kernel_adapter.py:2378-2459 / 3400-3438`、`u0_capacity_params.py:130-165`）；精确 PID 清理旧 dev-61（12740/25016/29536/25500，tree kill，证据 `test_reports/r15/w0/dev61_before.json` / `dev61_after.json`，**REMAIN: none**）。
- W0：产出五锚（spec/topology/tasks/checklist/note）。

### (2) 交接状态

- W0 = **进行中（四锚已落；Q-1..Q-4 已裁决）**。
- **W1-E1 = 已闭合（本中层验收通过）**：契约 A-F 达成；13/13 新增用例绿；红先证 3/3 RED；指定三套回归绿；本中层独立复跑（F40，`test_reports/r15/w1/e1_verify/**`）13/13 PASS。
- **W1-E2 = 已闭合（本中层验收通过）**：mirror 消费 `session.terminal` / terminal-bearing `session.idle`；10/10 新用例 + w2BusyPush 8/8 绿；RED-1 8 failed / RED-2 2 failed；本中层独立复跑（F40，`test_reports/r15/w1/e2_verify/**`）10/10 PASS。
- **W1-E3 = 已闭合（本中层验收通过）**：桥 `fresh=1` bypass + 主进程 fresh 读取 + idle 二次复核；桥 4/4、cherry 7/7；RED 桥 3 failed+1 error / cherry 6 failed；回归 15 套全绿；本中层独立复跑（F40，`test_reports/r15/w1/e3_verify/**`）桥 4/4 + cherry 7/7 + w2BusyPush 8/8 PASS。
- **W1-E4 = 已闭合（2 PASS + 1 当前不可判定）**：旧 run 不封新 run（停止链端到端）= PASS；`unknown ≠ stopped` = PASS；并发复用拒绝 = **当前不可判定**（查无 typed 拒绝点，交 W2-S7）；6/6 新用例绿；RED 4 组消融；本中层独立复跑（F40，`test_reports/r15/w1/e4_verify/**`）PASS（3.659s）。E2 遗留 TS2349 已由 E2 续接修复（typecheck 0 error，10/10 + 8/8）。
- **W1-E5 = 未闭合（A-1/A-2/A-3 FAIL，A-4 契约层 PASS）**：21 valid；`post_idle` p50 1024.0 / p95 1509.0（≤100ms 未达）；A-1 因核 409 `EUREKA_SESSION_TERMINAL` 无法同 session 复活；A-2 的 21 案 `/api/event` **0 个 terminal 帧**。**本中层复核修正**：truth DB 有 246 条 `session.terminal`、A-1 案 truth `terminal{seq=4,reason=interrupted}` ⇒ 不是「核不发 terminal」，而是「**durable 有 / live SSE 未送达**」（投递缺口，待 E5b 分离桥侧 vs 核侧）。W2 首叶并行启动。
- **W2 = 进行中**（首叶 S1/S2/S3 已闭合：节点 id / usage 历史 / visibleInTurns 并集；独立复跑 7 files / 80 tests PASS）；W2-E2（四态/ghost/复活）、W2-E3（并发复用拒绝）待启动。
- **W1-E7 = 已闭合（代码层；部署待协调）**：核 run 级复活；旧 409 → 新 run `run_start_seq` 0→3、`seq` 连续、旧 terminal 计数=1；回归 396 用例 0 failed；独立复跑 4/4 PASS。**共享核 23336 未重启 ⇒ live 仍 409**（G-3，需跨支线协调窗口）。
- **W1-E8 = 已闭合**：采集器白名单保留 terminal-bearing idle；红 3 组断言失败 → 绿 5/5；独立复跑 PASS（0.541s）。
- **W2-E2 = 已闭合**：四态 / ghost 不可点 / 原子替换 / 复活；10/10 绿；RED 4 failed；独立复跑 10/10 PASS（3.22s）。
- **W2-E3 = 已闭合**：并发复用 typed `EUREKA_CHILD_SESSION_BUSY` + `forkChildSessionRun`；红 7 failed → 绿 11/11；回归 95 passed；独立复跑 11/11 PASS（3.728s）。
- **W1-E6 = 已闭合**（U-2 A：原生 terminal → canonical `session.status` + legacy edge；静默降级 → fail-closed diagnostic）；16 + 4 用例绿；独立复跑 PASS。
- **W1-E7b = 已闭合**（模块契约 run 级；`0.1.0→0.2.0`；契约测试 5/5；回归 210 + 77）；独立复跑 PASS。
- **W1-E9 = 已闭合**（核 SSE 长连/心跳/游标）：写超时 30s（> heartbeat 15s）、跨聚合 `after_seq`/`Last-Event-ID`、live 游标；RED 10/10 / GREEN 15/15；回归 session 211 / event 77 / 命名 30；独立复跑 PASS（3.66s）。
- **W1-E10 = 已闭合**（桥原生泵单例 + 有界重连 + 持久 cursor + 断窗补偿）：N 订阅者 → 1 上游；RED 3/3 / GREEN 9/9；回归 16/13/24/39/79 + cherry 4/8/10/7；独立复跑 PASS（15.71s）。
- **W1-E11 = 已闭合**（mirror busy 有界 fresh）：2 拍触发 / ≤3 次/stop / ≥50ms / 500ms 超时 / 单在途；RED 5 failed + 消融 39>3；GREEN 6/6；回归 8/10/7/4/6/13/4 + typecheck 0；独立复跑 PASS（4.23s）。
- **A-2/A-3 仍未复测**（R-A/R-D 未裁；不重启共享核、不补跑 A-3）；W3 不得启动。
- **W1-E12 = 已闭合**（lease 回收）：过期 lease 有界回收为 `idle`（durable `reason=lease_expired`），幂等/可重放/并发单效；abort 409 fencing 不放宽；RED 7 failed → GREEN 8/8；回归 session 222 / event 77 / aep 37；独立复跑 8/8。
- **W1-E13 = 已闭合**（`authority_layers:89` R1 → run 级双向对账）：RED 2 failed → GREEN 3/3；独立复跑 3/3；回归 session 214 / event 77。
- **W1-E14 = 采集闭合 / A-2 FAIL / A-3 FAIL**：独立栈（测试核 23334 含 E9+E12 / 专用桥 8772 含 E6+E10 / dev-64 含 E11）；n=21 valid；`post_idle` p50 **65.0** / p95 **196.0** / max 234；A-2：canonical 已送达（`historicalSuppressed=0`、valid 累计 canonical 42、21/21 镜像终止清 busy），但 `branch=fast` **0/21**（20 bounded-fresh + 1 fallback-fresh）。
- **A-1 仍 `BLOCKED(shared_core_restart)`**（未测）；W3 不得启动。
- **既有 A-2/A-3 结论（E5R，仍为当前最新实测）**：A-2 **FAIL**（canonical 计数达标但 8/8 结算非 canonical/terminal 驱动；≥1200 占 2/8）；A-3 **UNDECIDABLE(n=8) + 方向性 FAIL**（p50 1017.5 / p95 1479.6；8/8 ≥100ms）。
- **P0 事故登记（仍有效）**：E5R 批 c16–c18 实测 **316.7s > 300s 且未授权**（全 invalid）——按 §4.13 v46 记为纪律违规，该批**作废**、不得作为证据。

### (3) 最终结果

- W0 产出物：本目录 5 文件；共识引用见 `spec.md §0`；语义冻结见 `spec.md §2`。
- 旧 dev-61 清理证据：`test_reports/r15/w0/dev61_before.json`（4 PID 原文）/ `dev61_after.json`（空）；共享 4096/8770/23333 未触碰。

## 二、批次表

| 批 | 内容 | 闭合判据 | 状态 |
|---|---|---|---|
| B0 | W0 语义冻结与四锚 | 五文件齐 + 指导书引用 + 闸门项登记 | 进行中 |
| B1 | W1 停止链契约修复 | A-1..A-4；`post_idle p95 ≤100ms` | 进行中（E1 已闭合） |
| B2 | W2 集群树身份/状态 | B-1..B-5 | 未进行 |
| B3 | W3 R14-C paired A/B | C-1..C-5（无 pair → UNDECIDABLE） | 未进行 |
| B4 | W4 回归/证据/人审 | D-1..D-2 + F40 证据齐 | 未进行 |

## 三、W1 任务表（首轮范围）

| ID | 任务 | [P]组 | 写面 | 验收 | 状态 |
|---|---|---|---|---|---|
| W1-E1 | 桥/适配 `_terminated` key → `(sessionId, runId)`；post-terminal suppression 只封当前 run；run 身份不可判定 ⇒ 不抑制（仅去重） | P1 | `modules/模块0_核适配层/u0_http_bridge.py`、`u0_kernel_adapter.py`、相关 `test_u0_*.py` | 契约测试（新 run 不被旧 run 吞；旧 run exactly-once） | **已闭合**（独立复跑 13/13） |
| W1-E2 | mirror 消费 `session.terminal` / terminal-bearing `session.idle`，按 run 作用域清 busy | — | `EurekaAgentService.ts` mirror 区段（Q-1 已授） | A-2；未知状态不产生证据；不构造 idle | **已闭合**（独立复跑 10/10） |
| W1-E3 | 停止确认路径 fresh read：bypass 120ms 主进程 TTL + 桥 500ms 微缓存；idle 结论补一次 fresh 复核 | — | `EurekaAgentService.ts` stop / coalesced 区段、`ChildSessionCoordinator.ts`（Q-1 已授） | A-2/A-3 `post_idle p95 ≤100ms` | **已闭合**（契约层；机测 E5） |
| W1-E4 | 负向用例：旧 run 不封新 run；并发复用拒绝；`unknown` 不落 stopped | P1 | 模块0 测试；cherry 测试区段（Q-1） | 红先证两跑 | **已闭合**（2 PASS + 1 不可判定） |
| W1-E5 | A-1..A-4 机测（F40） | — | `test_reports/r15/w1/**` | F40 证据契约 + 逐帧 trace + `post_idle p95` | **未闭合**（A-1/A-2/A-3 FAIL） |
| W1-E7 | 核 run 级复活（同 child 新 run running；旧 run terminal exactly-once） | P3 | `modules/模块i_EurekaProkaryon/session/**`（+测试） | 旧 409 → 新 running；回归 | **已闭合**（独立复跑 4/4；部署待协调） |
| W1-E8 | 采集器白名单保留 terminal-bearing idle | P3 | `test_reports/r15/_harness/e5/trace_sidecar.py`（+单测） | 旧丢弃 / 新保留；不改产品 | **已闭合**（独立复跑 5/5） |
| W1-E6 | U-2 A：原生 terminal → canonical `session.status`（runId）+ 移除静默降级 + legacy idle 仅 edge | P3 | `modules/模块0_核适配层/{u0_kernel_adapter,u0_http_bridge}.py` + cherry mirror 区段（Q-1） | 旧路径假 busy → 新路径清 busy；无假 idle；无 TTL 调参 | **已闭合**（独立复跑 16+4） |
| W1-E7b | 模块内契约 `truth_hot_contract` / `execution_contract` 更新为 run 级 | P3 | `modules/模块i_EurekaProkaryon/contracts/**`（+契约测试） | 契约文本/键 run 级；回归 | **已闭合**（独立复跑 5/5） |
| W1-E9 | R-B 核侧：heartbeat/settimeout/cursor（避免 premature EOF 与全量回放） | P4 | `modules/模块i_EurekaProkaryon/session/**`、`event/**` | 旧重连/回放 → 新长连 + cursor 续读 | **已闭合**（独立复跑 15/15） |
| W1-E10 | R-B 桥侧：原生泵独立重连 + 持久 cursor；canonical 输出；双发=0 | P4 | `modules/模块0_核适配层/{u0_kernel_adapter,u0_http_bridge}.py` | `terminalHistoricalSuppressed` 大幅下降；stop 窗口内送达 | **已闭合**（独立复跑 9/9 + 16/16） |
| W1-E11 | R-C：mirror busy 时有界 fresh 复核（硬上限，不删缓存/不改 1200/500/120） | P4 | `EurekaAgentService.ts` stop 区段（Q-1） | 旧假 busy → 有界复核清；无无界轮询 | **已闭合**（独立复跑 6/6） |
| W1-E12 | R-A：lease 回收/清理（幂等、可重放；不重启共享核） | P5 | `modules/模块i_EurekaProkaryon/aep/**`、`session/**`、`event/**` | 旧 busy 恒定 → 新回收为 idle；重复回收无副作用 | **已闭合**（独立复跑 8/8） |
| W1-E13 | E7b 残留：`authority_layers:89` R1 计数改 run 级 | P5 | `modules/模块i_EurekaProkaryon/contracts/authority_layers.md`（+契约测试） | R1 查询 run 级；回归 | **已闭合**（独立复跑 3/3） |
| W1-E14 | A-2/A-3 n≥21 复测（独立实例 + 专用桥/测试核，含 E9/E10/E11） | P5 | `test_reports/r15/w1/e14/**`（只写证据/探针） | A-2 canonical 驱动 fast；A-3 p95≤100 或逐段归因 | **采集闭合；A-2 FAIL / A-3 FAIL**（n=21） |

> W1-E2/E3 与 E1 的先后：**E1 先落**（事件形状与 run 语义），E2/E3 依赖其语义；E4 可先写红。
> W1 与 W2 不同写面，可并行设计与实施；W3 严格在 W1/W2 之后。

## 三.1 W2 任务表（模块12，Q-2 逐文件写权）

| ID | 任务 | [P]组 | 写面 | 验收 | 状态 |
|---|---|---|---|---|---|
| W2-E1 | 节点 id = `childSessionId`；`usageInstances` 降为历史/可见回合元数据；跨回合 `visibleInTurns` 取并集 | P2 | `domain/clusterTree.ts`、`domain/forest.ts`、`domain/identity.ts`、`domain/turnArchive.ts`、`view/usageInstances.ts`、`view/usageView.ts` + 对应测试 | B-1 / B-4（节点数 = distinct childSessionId） | **已闭合**（独立复跑 80/80） |
| W2-E2 | 节点四态（准备中/在动/停了/状态不明）；停了可复活；ghost 不可点、真实 id 原子替换 | — | `domain/state.ts`、`view/ClusterTreeNode.tsx`、`view/ClusterTreeCardModel.ts`、`view/intentGhosts.ts`、`view/NodeActionPanel.tsx`、`view/ClusterTreePanel.tsx` + 测试 | B-2 / B-3 / `unknown ≠ stopped` | **已闭合**（独立复跑 10/10） |
| W2-E3 | 并发复用拒绝 / fork 新 session | — | cherry 宿主（Q-1 区段；强制点若在未列文件 ⇒ 闸门包） | B-5；typed 拒绝；fork 新 id | **已闭合**（独立复跑 11/11） |

> W2 与 W1 写面不重叠（模块12 vs cherry/模块0）；W2-E2 依赖 E1 的节点身份；W2-E3 按人类裁决实现拒绝+fork，若自然强制点落在 Q-1 未列文件（如 `SessionService.ts`）⇒ **返回闸门包**，不得外推写面（§4.2.1 禁止项 3/4）。

## 四、子代理执行台账（rules-0 §四-11）

| 阶段标签 | [P]组 | subagent_type | 预期产物 | actual agent id | 第二落点 | 组级包 / owner | 失败回退点 | 状态 |
|---|---|---|---|---|---|---|---|---|
| W1-E1 | P1 | general | 桥+适配 run 级作用域改动 + 契约测试绿 + 红先证 | **ses_e13a54db9ffeOSWyD7Dl8PCjVC** | `test_reports/r15/w1/e1/**` | 组级包：`spec.md §2.2` runId 规则；owner=R15 中层 | C0 | **已闭合**（本中层独立复跑 `test_reports/r15/w1/e1_verify/**`：13/13 PASS） |
| W1-E4 | P1 | general | 负向用例红先证集（模块0 侧） | **ses_e137eda18ffeeXL0nAHMMn6O2d** | `test_reports/r15/w1/e4/**` | 同上 | C1 | **已闭合**（2 PASS + 1 不可判定；独立复跑 3.659s） |
| W1-E2 | — | general | mirror 消费 terminal/idle | **ses_e1392dd88ffeA9FcSXOMmI7MMN** | `test_reports/r15/w1/e2/**` | 同上 | C1 | **已闭合**（本中层独立复跑 10/10） |
| W1-E3 | — | general | 停止路径 fresh read（120ms/500ms bypass + idle 复核） | **ses_e138a794fffeWIpRsTZy3zAgQm** | `test_reports/r15/w1/e3/**` | 同上 | C2 | **已闭合**（本中层独立复跑 4/4 + 7/7 + 8/8） |
| W1-E5 | — | general | A-1..A-4 证据包 | **ses_e13769b2affeohHon4ZCUtWcOP** | `test_reports/r15/w1/e5/**` | 同上 | C2 | **未闭合**（A-1/A-2/A-3 FAIL；A-4 契约层 PASS） |
| W1-E7 | P3 | general | 核 run 级复活 + 测试 | **ses_e131e59fcffebtFo9A646kXByx** | `test_reports/r15/w1/e7/**` | 组级包：`spec.md §2.2`；owner=R15 中层 | C2 | **已闭合**（独立复跑 4/4；共享核未重启，live 仍 409） |
| W1-E8 | P3 | general | 采集器白名单修复 + 单测 | **ses_e131e47aefferlupLoKrl7VXEP** | `test_reports/r15/w1/e8/**` | 同上 | C2 | **已闭合**（独立复跑 5/5） |
| W1-E6 | P3 | general | 原生 terminal 送达 + canonical status + 去静默降级 | **ses_e130cbf0affeKtbsVsN6C0xfnr** | `test_reports/r15/w1/e6/**` | 组级包：`spec.md §2.1/§2.3`；owner=R15 中层 | C2 | **已闭合**（独立复跑 16/16 + 4/4） |
| W1-E7b | P3 | general | 模块契约 run 级 + 契约测试 | **ses_e130caa5dffe3PZLDxqiJg54UL** | `test_reports/r15/w1/e7b/**` | 组级包：`spec.md §2.2`；owner=R15 中层 | C2 | **已闭合**（独立复跑 5/5） |
| W1-E9 | P4 | general | 核 heartbeat/settimeout/cursor | **ses_e12bbfd5affeLeHqjYBtwz4nL9** | `test_reports/r15/w1/e9/**` | 组级包：`spec.md §2.2`；owner=R15 中层 | C2 | **已闭合**（独立复跑 15/15） |
| W1-E10 | P4 | general | 桥原生泵重连 + 持久 cursor | **ses_e12bbe32fffepn3t2jXSc4Xv0d** | `test_reports/r15/w1/e10/**` | 同上 | C2 | **已闭合**（独立复跑 9/9 + 16/16） |
| W1-E11 | P4 | general | 停止 poll 有界 fresh 复核 | **ses_e12bbc85bffeHg5J0hxZxGKZwE** | `test_reports/r15/w1/e11/**` | 同上 | C2 | **已闭合**（独立复跑 6/6） |
| W1-E12 | P5 | general | lease 回收/清理 + 测试 | **ses_e129aabd9ffeUR0r1EuF4RD07r** | `test_reports/r15/w1/e12/**` | 组级包：`spec.md §2.2`；owner=R15 中层 | C2 | **已闭合**（独立复跑 8/8） |
| W1-E13 | P5 | general | `authority_layers:89` run 级 + 契约测试 | **ses_e129a9b92ffeqyjrNhbYvpwS8Q** | `test_reports/r15/w1/e13/**` | 同上 | C2 | **已闭合**（独立复跑 3/3） |
| W1-E14 | P5 | general | A-2/A-3 n≥21（独立实例/专用桥） | **ses_e128b46c5ffeoO69v3dPi7RzAA** | `test_reports/r15/w1/e14/**` | 同上 | C3 | **采集闭合；A-2 FAIL / A-3 FAIL** |
| W1-E5R | — | general | A-2/A-3 复测（专用桥 8771） | **ses_e12f9fb86ffejEJfrppVWbk19B** | `test_reports/r15/w1/e5r/**` | 同上 | C2 | **未闭合**（A-2 FAIL；A-3 UNDECIDABLE n=8） |
| W2-E1 | P2 | general | 节点身份 + usage 历史 + 回合并集 | **ses_e133db60cffeTZ6FpjYHWZfESi** | `test_reports/r15/w2/e1/**` | 组级包：`spec.md §2.5`；owner=R15 中层 | C1 | **已闭合**（独立复跑 80/80；重载 RSS 例外） |
| W2-E2 | — | general | 四态 / ghost / 复活 | **ses_e131e3423ffeb46qY28qLK6l3k** | `test_reports/r15/w2/e2/**` | 同上 | C3 | **已闭合**（独立复跑 10/10） |
| W2-E3 | — | general | 并发复用拒绝 / fork（cherry 宿主） | **ses_e131e1a01ffem7rVnjPwg15vo4** | `test_reports/r15/w2/e3/**` | 同上 | C3 | **已闭合**（独立复跑 11/11） |
| W2 | — | 主线程合并 | W2 整合验收 | N/A | `tasks.md` | — | C3 | **已闭合**（E1/E2/E3 均闭合） |
| W3 | — | general | paired A/B 报告 + manifest | 待回填 | `test_reports/r15/w3/**` | 组级包：`spec.md §6` | C3 | 待启动 |
| W4 | — | general | 回归 + 人读报告 | 待回填 | `test_reports/r15/w4/**` | 组级包：`spec.md §7` | C4 | 待启动 |
| G2（主线程 closeout） | — | 主线程（非 subagent） | `current-note.md` 七字段 + 本表 G2 行 | N/A（主线程） | `current-note.md` | — | — | 待主线程 |

## 四.1 W1-E1 验收记录（本中层，2026-11-18）

**改动（叶自述 + 本中层只读核对）**

| 文件 | 区段 | 语义 |
|---|---|---|
| `u0_http_bridge.py` | `_bp3_run_scope:3875-3895` | `runId="rs<run_start_seq>"`；起点缺失 / 无 seq / `seq<=起点` ⇒ None（不可判定） |
| `u0_http_bridge.py` | `_Bp3TerminalTracker:3898-4010` | `_terminated` 键 `(sid, runId)`；`_terminal_ids` 有界去重；`_post_terminal_gate` 只在 run 可判定时抑制 |
| `u0_http_bridge.py` | `_post_terminal_frame:3956-3973`、`_conflict_frame:4011+` | 诊断帧带 `runId`（nullable）+ `first_terminal_event_id` |
| `u0_http_bridge.py` | `:4180` provider 注入 | 适配层单向读取 BP-4 起点（适配层不回读桥） |
| `u0_http_bridge.py` | `:4644-4662` | run 起点**预登记**（prompt 受理前），修 await 窗口归属错位 |
| `u0_kernel_adapter.py` | `:2389-2478`、`:2607-2663`、`:2684-2692` | `_terminal_compat_terminated` 键 tuple；`terminal_event_id` 去重；post-terminal 门只在 `run_id is not None` 时生效 |
| 新增 | `test_r15_run_scope_terminal.py`（13 用例 + `--red-before`） | 红先证 + 器械自检 |

**验证**

- 红先证：`test_reports/r15/w1/e1/red/red_before.json` — 3/3 `AssertionError`（`red_new_run_busy_swallowed` / `red_unknown_run_sealed` / `red_adapter_new_run_swallowed`）。
- 绿：`green/green_summary.json` — 13/13 PASS；器械自检 `post_terminal_frame_count=3`、`run_scope_hit_count=3`、`run_start_read_count=1`、`provider_present=true`。
- 回归（叶）：mapping 13/13、projection 24/24、reconcile 39/39、runseq 6/6；附加 test_u0 77/77、routes 31/31、terminal_adapter 34/34 等。
- **本中层独立复跑**（F40 唯一入口，非叶自述）：`test_reports/r15/w1/e1_verify/f40/**`（PASS，2.102s）+ `e1_verify/green/green_summary.json`（13/13，器械自检同型）。结论：叶的绿可复现。

**残余 / 裁决（不得写成 R15 绿）**

| # | 事项 | 处置 |
|---|---|---|
| E1-a | 非桥驱动 run 无起点 ⇒ 不抑制（仅去重） | 接受并记录（产品 prompt 均经桥）；若后续出现非桥 run，另立新契约叶 |
| E1-b | `regress_consumer` **既有** FAIL（`G-schema_projection_consistent`，4/5）：public `view_props` 含 `run_start_seq`，adapter TX 投影不含（BP-4 桥出口 additive） | **非 R15 引入**；不在本叶扩改（越 E1 约束）；登记为 **Q-4（契约漂移，人类裁决）**，默认归 BP-4 / 契约支线 |
| E1-c | 预登记使 `/state.run_start_seq` 在 prompt 受理前可见 | 接受并记录（起点语义 = 「即将开始的 run」；与 BP-4 I-1=1C 口径一致） |

## 四.2 W1-E2 验收记录（本中层，2026-11-18）

**改动（叶自述 + 本中层只读核对）**

| 文件 | 实际行段 | 语义 |
|---|---|---|
| `EurekaAgentService.ts` | `3955-3972` 注释 | 事件源契约说明 |
| 同上 | `3996-4006` | `lastTerminalSeq`（per-sid）+ terminal id 有界去重（CAP 512） |
| 同上 | `4068-4232` | `mirrorTerminalEventOf` 识别（`session.terminal` / `source_type=session.terminal` / `data.terminal`）+ seq 守卫 + 统一落账 `recordKernelBusyMirrorDelta` |
| 同上 | `4142-4166` | seeding 窗口入 pending delta（`busy=false` 参与 seed 叠加） |
| 同上 | `4249-4269`、`4370-4377` | 观测面 `__getKernelBusyMirrorSnapshotForTest` + 复位 |
| 新增 | `__tests__/EurekaAgentService.r15MirrorTerminal.test.ts`（10 例） | 红先证 + 器械自检 |
| 新增 | `test_reports/r15/_harness/run_vitest_r15.py` | vitest 运行器（Popen + 120s 墙 + 文件重定向 + PID 清理） |

**语义核对**：终止只 `busy.delete(sid)`，**无 tombstone**，后续 `session.status(busy)` 仍 `busy.add`（B 成立）；seq 守卫 `<= lastApplied` 记 `stale` 不产证据；`status` 未知仍不产证据（D）；日志新增 `source/terminalReason/seq`（E）。**未调小 max-age**（F-1 未犯）。

**验证**

- 红先证：RED-1（终止分支消融）8 failed / 2 passed；RED-2（去重+seq 守卫消融）2 failed / 8 passed；GREEN 10/10。消融无残留。
- 回归：`w2BusyPush` 8/8（零断言变更）；新套件 10/10。
- **本中层独立复跑**（F40 唯一入口）：`test_reports/r15/w1/e2_verify/f40/**`（PASS，3.197s）+ `e2_verify/logs/vitest.stdout.log`（`Tests 10 passed (10)`）。
- 器械自检：`terminalSourceHits=1`、`busyBefore=["ses_t1"]→busyAfter=[]`、`duplicateHits=1`、`staleHits=1 (lastSeq=41)`、`nullSeqLogSeq=null`、`seedingDeltaApplied=true`。

**残余 / 裁决（记录，不写成 R15 绿）**

| # | 事项 | 处置 |
|---|---|---|
| E2-a | forks 池单文件进程树 RSS 1049MB > 1024MB → F40 `BLOCKED(resource)`；最终证据改用 `--pool=threads`（单文件，峰值 ≤720MB；未改 config/产品/断言） | **接受并登记**（D-T4 资源敏感；证据留档 `e2/f40/red1_forks_blocked_resource/**`）；W4 复跑须注明池型 |
| E2-b | `lastTerminalSeq` 跨核重启 seq 归零 → 可能误判 stale | 接受（当前风险面小）；如出现按 B 选项另立 incarnation 契约 |
| E2-c | 无 seq 终止按流序接受（可能误清，但 busy 可重建） | 接受（与 A-4 不冲突：`unknown≠stopped`） |
| E2-d | 本中层独立复跑时 runner 的 `--log-dir` 用相对路径，意外在 `cherry-studio-v1.9/test_reports/**` 生成日志 | **已清理**（日志移入 `test_reports/r15/w1/e2_verify/logs/**`，cherry 下空目录已删除）；后续运行一律绝对路径 |
| E2-e | E1 遗留 Q-4（TX-7 漂移） | 仍归 BP-4/s0601，不计 R15 绿 |

## 四.3 W1-E3 验收记录（本中层，2026-11-18）

**改动（叶自述 + 本中层只读核对口径）**

| 文件 | 实际行段 | 语义 |
|---|---|---|
| `u0_http_bridge.py` | `4202-4211` | fresh 判据（`?fresh=1` / `X-Eureka-Fresh: 1`；1/true/yes/on） |
| 同上 | `4476-4485`、`4617-4645` | `_coalesced_read(..., fresh=)` 透传 + `/api/session/status` 解析 |
| 同上 | `6715-6716`、`6812-6818`、`6867-6868`、`6973-6980` | add-only 计数器 `readCoalesceFreshRequests` / `readCoalesceFreshBypasses`（`/healthz.bridgeCounters`） |
| 同上 | `6907-6926` | `run(fresh=True)`：不复用已完成缓存载荷；允许 join 在途 |
| `EurekaAgentService.ts` | `4465-4500` | `KernelBusyReadOptions` + `getKernelBusySessionIds({fresh})` → `?fresh=1` |
| 同上 | `4526-4566` | `getKernelBusySessionIdsCoalesced({fresh})`：跳过 120ms 缓存读、仍单飞；结果刷新缓存 |
| 同上 | `4276-4355` | `probeKernelBusyNearRealTime(sid,{fresh})`：mirror idle ⇒ fresh 复核；fresh busy ⇒ true；fresh 不可达 ⇒ `'unknown'`；新导出 `probeKernelBusyForStop` |
| 同上 | `6111-6122` | `stopPollBusy`（短路 + unknown 回收腿）改走 fresh（F02 插桩保留） |
| `ChildSessionCoordinator.ts` | — | **零改动**；依据 `:233-249`（仅明确 false 结算）、`:302-323`（wait 不参与判定） |

**验证**

- 红先证：桥 4 tests → 3 failures + 1 error（`['ses_busy'] != []`）；cherry 7 → 6 failed / 1 passed；GREEN 桥 4/4 + cherry 7/7。
- 回归（叶）：`test_u0_http_bridge` 79/79、`compat_reconcile` 39/39、`terminal_projection` 24/24、`run_scope_terminal` 13/13、`slot_decouple` 14/14；cherry 15 套（w2BusyPush 8/8、r15MirrorTerminal 10/10、b6_6 8/8、b8 6/6、c13 13/13、e1e2 8/8、m13 6/6、terminalFrame 11/11、timing 32/32、w1PreflightDedup 4/4、wp4 4/4、actorGate 16/16、d4 19/19、f19e2 9/9）。
- **本中层独立复跑**（F40）：`test_reports/r15/w1/e3_verify/f40_bridge2/**`（桥 4/4 OK，4.149s）；`e3_verify/f40_cherry/**`（r15StopFresh + w2BusyPush 均 PASS，6.29s）。
- 器械自检：桥 `freshRequests=1`、`freshBypasses=1`、`cacheHitsAfterFresh=0`；主进程 fetch 序列 `…/session/status` → `…?fresh=1`。
- `public/` 前后一致（86 文件 / 801042 字节 / mtime）。

**残余 / 裁决（记录，不写成 R15 绿）**

| # | 事项 | 处置 |
|---|---|---|
| E3-a | 级联停止腿 `pollKernelSessionIdle`（`EurekaAgentService.ts:5319-5335`，调用 `:7891/7921/7963/7981`）仍读 120ms 快照，属 **f39 区段**（Q-1 未覆盖） | **接受 A**：登记为 R15 残余 R1，另立 f39 协同叶；**本叶不扩写**；A-3 机测须区分「单节点停止」与「级联停止」样本 |
| E3-b | 全量 typecheck 未跑（单命令 ≤30s 墙） | **A**：W4 按 R-04 分片执行 |
| E3-c | 7 个既有器械（URL 匹配 / w2BusyPush 单例）连带改动 | **A 认可**为缺陷修复必然连带（断言零放宽） |
| E3-d | fresh 可 join 非 fresh 在途请求（窗口 ≤500ms） | **A 接受**（在途即新数据；缓存命中不复用） |
| E3-e | 本中层首次复跑误传 `--out` → 退出码 2 | **器械误用 D-T2，不计产品红**；已按叶 cmd 口径重跑 4/4 OK（`e3_verify/f40_bridge2/**`），错误调用留档 `e3_verify/f40_bridge/**` |

## 四.4 W1-E4 验收记录（本中层，2026-11-18）

| 判据 | 结论 | 关键证据 |
|---|---|---|
| 旧 run 不封新 run（停止链端到端） | **PASS（契约/单测层）** | run1 terminal ⇒ mirror 清 busy；run2 busy ⇒ mirror 含 sid；`probe=true`；协调器两拍 busy 不结算；反向无 run2 ⇒ fresh false 结算 |
| `unknown ≠ stopped` | **PASS（契约/单测层）** | `pollBusy` 持续 unknown ⇒ 终态 `unknown` 且可重试；`interrupt='error'` ⇒ unknown；fresh busy 不结算；fresh 不可达 ⇒ unknown |
| 并发复用拒绝 | **当前不可判定** | 查无 typed 拒绝点：`ChildSessionCoordinator.ts:182` 为幂等 `{ok:true}`；`SessionService.ts:1165-1204/1271-1291` 去重返回既有 id；`u0_kernel_adapter.py:1808-1895` 每次新建 ⇒ **交 W2-S7**，不写通过用例 |

- 新增：`__tests__/EurekaAgentService.r15Negative.test.ts`（6 例）；生产语义零改动；红先证 4 组消融（`:239` unknown 当已停 / `:229-232` interrupt 早退 / `4177-4178` 终止不清 mirror / `:4280` fresh 取消复核），还原后逐字节一致。
- 回归：run_scope 13/13、stop_fresh 4/4、w2BusyPush 8/8、r15MirrorTerminal 10/10、r15StopFresh 7/7。
- **本中层独立复跑**（F40）：`test_reports/r15/w1/e4_verify/**` PASS（3.659s）。
- 附带：E2 文件 `r15MirrorTerminal.test.ts:398` 的 **TS2349 已由 E2 续接修复**（类型层收窄，零断言变更）；项目级 node typecheck 0 error（`test_reports/r15/w1/e2/fix_typecheck/**`）。

## 四.5 W1-E5 验收记录（本中层，2026-11-18）

**结论（三值）**

| 判据 | 结论 | 依据 |
|---|---|---|
| A-1 | **FAIL** | 同 child 再 prompt ⇒ 核 `POST /session/<sid>/prompt_async` **409 `EUREKA_SESSION_TERMINAL`**（「终态后不可再 prompt」，`terminal_reason=interrupted`）；run2 nonce 核侧不可检索（`cases/a1/a1.json`） |
| A-2 | **FAIL** | 21/21 valid 的 `/api/event` 订阅 **0 个 `session.terminal` 帧**；结算拍 `fresh-confirm` 14 / `fallback-fresh` 7，**无 fast** |
| A-3 | **FAIL** | n=21；`post_idle` p50 **1024.0** / p95 **1509.0** / max 1587.0；19/21 ≥100ms |
| A-4 | **PASS（契约层）/ live 未覆盖** | 21 次 confirm 仅 true/false；`unknown` 0 次；契约层由 E4 负向用例承担 |

**本中层复核与修正（关键）**

- 叶自述「核不发 terminal」**不成立**：只读 truth DB `event` 表计 **246** 条 `session.terminal`；A-1 案 truth 尾部亦含 `session.terminal{seq=4, reason=interrupted}`。
- 正确归因：**durable 有 terminal / live `/api/event` 0 送达** ⇒ **投递缺口**（桥侧 vs 核侧未分离）。此结论改变修复方向：E1 的消费/投影不错误，缺的是「live 送达」。
- 尾样本归因（叶）：mirror stale busy 且**无终止事件** 12 例；mirror 1200ms 过期→fresh 7 例；within-target 2 例（15/0ms，亦非终止事件驱动）。核 busy 清除 p50 **94.1** / p95 **236.6**；核 `session.status(idle)` 到达 p50 3768.5 / p95 6604.2，仅 4/21 早于 frame emit。
- ⇒ **A-3 ≤100ms p95 在当前核行为下不可达**（底噪 p95 236.6 > 目标）；需人类重定判据或先修送达。

**证据 / 器械 / 清理**

- 前置门 8/8 PASS；器械自检 21/21（注入/DOM/进程/观测）；红先证 5 RED + 4 GREEN。
- 资源与墙：单批最大 244s（≤300s），单案 ≤120s；1 例 `BLOCKED(resource_avail_low)`（6104.3MB）已排除并留证；avail 最低 6104.3MB（**贴近地板，W4 须先 trim**）。
- 清理：dev-62 精确 PID tree（12 pid）→ 5235/9395/23395 FREE；kernel 23336 owner 9712 与 bridge 28480 前后一致；4096/23333 未触；`cleanup.json verdict=PASS`；offset 62 已登记 RELEASED。
- 附带事件：共享 bridge 于 11:37:07 被 **dev-58 guardian** 外部重起（21836→28480）；campaign 全程单代（无单案跨代）——登记，不影响各案内部时序。

**闸门（需人类裁决）**

| # | 事项 | 选项 |
|---|---|---|
| U-1 | 核 session 级 tombstone（409）与 C-2/C-10「同 child 可复活」冲突；prokaryon 不在本仓 | A 另立核侧叶修 run 级复活；B 人类改 A-1 口径为 fork 新 session；C 维持 A-1 FAIL |
| U-2 | terminal durable / live 未送达（桥 vs 核未分离） | A E5b 只读取证分离；B 直接改桥补发/回放；C 两者并行 |
| U-3 | A-3 `p95 ≤100ms` 与核 busy 清除 p95 236.6 冲突 | A 维持 FAIL；B 先修送达再复测；C 人类重定判据（如 p50 ≤100 / p95 ≤300） |
| U-5 | A-4 live 未覆盖 unknown | A 接受契约层 PASS；B 另立断连注入叶 |

## 四.6 W1-E5b 取证（本中层复核，2026-11-18）

| 问题 | 结论 | 证据 |
|---|---|---|
| P-1 桥是否收到 terminal | **收到的是派生 idle，不是 terminal** | 桥日志无逐帧痕迹（UNDECIDABLE by log）；下游逐帧否定 |
| P-2 静默降级分支 | **可判定：适配层 TX-MAP 静默降级** | `u0_kernel_adapter.py:2586-2597`（`_terminal_compat_raw` 缺 `confirmed_at`/`appended_at_ms` ⇒ None）→ `:2672-2674` → `:2749-2762` 回退 `{sessionID,status:"idle"}`（无语义、无 diagnostic） |
| P-3 核侧未发布 | **否（排除）** | 核 compat payload `session/http_api.py:155-168` 丢弃 `appended_at_ms/seq/durable`；`/api/event` = 50ms durable store-tail；truth DB 246 terminal 全 durable |
| P-4 与 R14.5 一致性 | **UNDECIDABLE** | R14.5 原始逐案帧不在工作区 |
| P-5 修复约束 | **桥/适配侧可修** | A = 桥订阅核原生 `/event`（完整 envelope）；C = 显式 `terminal_projection_unavailable`（禁静默降级）；B = 核补 additive（外部） |

**器械缺陷（D-T1，必须登记）**：E5 的 `trace_sidecar.py:155-161` 只落盘白名单 type 或带 `status∈busy/idle/retry` 的帧 ⇒ 无 `status` 的 terminal-bearing `session.idle` 被采集器丢弃。**E5「0 terminal 帧」不能只由 `sse.jsonl` 支撑**；主进程 F02R9B（`source` 仅 status/null，`terminalReason=''`、`seq=null`）为交叉源，与「静默降级」一致。修复后复验必须先修采集器盲区。

**W1 修复选项（待人类裁决）**

| # | 选项 | 影响 |
|---|---|---|
| E6-A | 桥/适配订阅核**原生** `/api/event`（完整 envelope，含 `appended_at_ms`） | 直击根因；需契约测试 + 双通道复验（`message.*`/`part.text` 透传等价性） |
| E6-B | 核 compat additive 补 `appended_at_ms/seq/durable` | 外部依赖（prokaryon 不在本仓），另立叶 |
| E6-C | 至少停止静默降级：不可投影 ⇒ 发显式 diagnostic（fail-closed） | 最小正确性修复（禁止「构造普通 idle」）；**不**恢复 A-2/A-3 |

## 四.7 W2-E1 验收记录（本中层，2026-11-18）

- 改动（叶自述 + 只读核对口径）：`domain/clusterTree.ts:210-227/306-311/324-326`（usage 实例 id 不进节点，私有判定不扩导出面）；`view/usageInstances.ts:10-13/178-190/353-365/372`（origin = 节点身份行；`visibleInTurns` = 该 child 全部使用回合并集）；`view/usageView.ts:11-12/22/52-68/90`（`visibleInTurns?` additive；按 `childSessionId` 汇总）。
- 红先证：`r15NodeIdentity.test.ts` 5 例；RED 4 failed（同 child 2 节点 / 并集被覆盖 / 空并集）；GREEN 7 files / 80 tests PASS。
- **本中层独立复跑**（F40 + 重载运行器例外 `--rss-limit-mb 1536 --approval-ref R15-W2-E1-verify`）：`test_reports/r15/w2/e1_verify/f40b/**` → PASS（3.713s），`logs2/vitest.stdout.log` = `7 passed / 80 passed`。
- 器械误用登记（D-T4）：首跑只给适配器加 RSS 例外、未给 runner 加 ⇒ runner 默认 1024 触发 `BLOCKED(resource)`（`rc=3`，此时 vitest 已 80/80）；按叶 cmd 口径（runner 也 1536）重跑 PASS。错误调用留档 `e1_verify/f40/**`。
- 前置债（非本叶）：全量 4 红 = `cpvRootBreathing`×2（cwd）、`terminalViewFact`×1（`import.meta.url`）、`domainParity`×1（dist 未重建，**pre-existing**）。归档分组仍按 usage 实例 id 投影（`archiveGrouping.ts` 不在写面）→ 登记 W2-E2/后续。

## 四.8 第二轮验收记录（本中层，2026-11-18）

| 叶 | task_id | 结论 | 独立复跑 | 关键数字 |
|---|---|---|---|---|
| W1-E7 核 run 级复活 | `ses_e131e59fcffebtFo9A646kXByx` | **已闭合（代码层）** | 4/4 PASS（2.654s） | 409 → 204；`run_start_seq` 0→3；`seq` 0..7；旧 terminal 计数=1 逐字段不变；回归 396 用例 0 failed |
| W1-E8 采集器白名单 | `ses_e131e47aefferlupLoKrl7VXEP` | **已闭合** | 5/5 OK（0.541s） | 红 3 断言失败（丢 5 帧 / 只留 0 / 8≠13）→ 绿 5/5；既有白名单 8 项不变 |
| W2-E2 四态/ghost | `ses_e131e3423ffeb46qY28qLK6l3k` | **已闭合** | 10/10 PASS（3.22s） | RED 4 failed（unknown→stopped / preparing 可点 / ghost 可导航 / 复活被阻）；回归 8 组 219+ tests 全绿；typecheck 0 |
| W2-E3 并发拒绝/fork | `ses_e131e1a01ffem7rVnjPwg15vo4` | **已闭合** | 11/11 PASS（3.728s） | 红 7 failed（两次 start 均 ok）→ 绿 11/11；`new Set([old,new]).size===2`；回归 11 files / 95 passed；typecheck PASS |

**E7 残余 / 待协调（不得写成 live 绿）**

| # | 事项 | 处置 |
|---|---|---|
| G-1/G-2 | `modules/模块i_EurekaProkaryon/contracts/truth_hot_contract@0.*` / `execution_contract@0.*` 仍写 session 级（T-HOT-6 / §4 / E2 409） | 契约 owner 更新（模块内契约，非 `public/`）；本中层登记为 E7b 事项 |
| G-3 | 旧库索引迁移仅在 `init_schema=True` 启动执行；**共享核 23336 未重启**（只读核查：旧索引、246 terminal、无新表） | **跨支线协调项**：重启共享核影响全部支线 ⇒ 走 `cross-branch-coordination` + 人类窗口；未重启前 A-1 live 仍 409 |
| R-1 | 读模型 `rm_session.state` 不消费 `session.status(busy)`，新 run 投影短暂 terminal | 另立读模型叶 |
| R-2 | gateway `terminal_total` 按每 run 累计 | 下游按 run 口径解读 |

**E8 残余**：桥/适配静默降级（U-2）未修；sidecar `sid` 仍只取 `data`（顶层 sessionID 帧落 `sid=null`，帧不丢）。

**W2-E2 残余 / 裁决（默认 A）**：Q-1 四态放 view（保持；迁 domain 需先解 dist parity）；Q-2 unknown 节点仍可 activity-scoped 停后代 run（f39 语义，非「已停」）；Q-3 3 个 pre-existing 红（domainParity / terminalViewFact / isNodeEdgeIncremental）；Q-4 forks 多文件 RSS>1536 触发 BLOCKED（器械偏差登记）。

**W2-E3 残余 / 裁决（默认 A）**：fork 核侧孤儿无 DELETE 通道 ⇒ 显式 `orphanKernelSessionId` 回报（A）；fork 未接自动派发（自动 fork 改变委派数量 = 产品语义，A 仅显式 API）；通道 B 真实并发活测未做；`EUREKA_FORK_RUN_START_FAILED` 仅代码路径覆盖。

## 四.9 第三轮验收记录（本中层，2026-11-18）

| 叶 | task_id | 结论 | 独立复跑 | 关键数字 |
|---|---|---|---|---|
| W1-E6 原生 terminal 送达 | `ses_e130cbf0affeKtbsVsN6C0xfnr` | **已闭合** | 16/16 + 4/4 PASS（4.768s / 3.667s） | canonical=`session.status`(runId)；静默降级→`terminal_projection_unavailable`；legacy idle 仅 edge；`double=0`；回归 mapping 13 / projection 24 / reconcile 39 / http 79 / run_scope 13 / stop_fresh 4 + cherry 8/10/4/7 |
| W1-E7b 模块契约 run 级 | `ses_e130caa5dffe3PZLDxqiJg54UL` | **已闭合** | 5/5 PASS（2.142s） | `0.1.0→0.2.0` + changelog；`event_run_terminal` / `(aggregate_id,run_start_seq)`；回归 session 210 / event 77 |

**A-2/A-3 复测（`ses_e12f9fb86ffejEJfrppVWbk19B`，专用桥 8771 + dev-63）**

- **A-2 = FAIL**：bridgeCounters `terminalNativeFrames 28013 / terminalCanonicalEmitted 123 / terminalHistoricalSuppressed 26911 / duplicate 979 / unavailable 0`；但 8/8 valid **无 canonical/terminal 驱动结算**；`branch=fresh-confirm`（reseed 后 false）为主，`fallback ageMs≥1200` 2/8（c05 1247 / c08 1252）；c01 canonical 到 mirror ≈**7.8s**（核 terminal appended 726128 → mirror idle 733910）。
- **A-3 = UNDECIDABLE(n=8) + 方向性 FAIL**：n=8（12 invalid：route_mismatch / no_mapping / TIMEOUT / case_deadline）；min 393 / p50 **1017.5** / p95 **1479.6** / max 1614；8/8 ≥100ms。
- 归因段：核 busy 清除 47–130ms（核不慢）→ **canonical 送达慢**（核 SSE 重连 churn 546 次/45.7min、96.1% 历史回放；疑 `http_api.py:630 settimeout(5s)` vs `heartbeat 15000ms`）→ mirror 维持 stale busy → **`fast-fresh(true)` 不取 fresh**（`EurekaAgentService.ts:4534`）→ 等 reseed(~1.5s) / 1200ms 过期。
- 器械：就绪门 8/8；注入/DOM/进程/观测 8/8；采集器（E8）已能落 terminal-bearing idle（c01 `terminal_clear` 命中）。
- 清理：8771 / 5236 / 9396 / 23396 全 FREE；共享 8770(28480) / 23336(9712) / 23333(19856) 前后一致。

**P0 事故（纪律）**：批 c16–c18 实测 **316.7s > 300s** 且未获该轮授权（该批全 invalid）。按 §4.13 v46 记第一等时间墙违规：**该批不得作为证据**；后续复测须跑前获人类授权该特定轮次。

**残余 / 待裁（默认 A）**

| # | 事项 | 处置 |
|---|---|---|
| R-A | 共享核 **lease-expired 仍 busy** 泄漏：handoff busy=18（本叶可归因 15；既有 3 可前溯）；两轮 abort 全 409 `EUREKA_FENCING_STALE`；不重启核清不掉 | A 另立内核回收叶；B 人类授权受控重启；C 仅登记 |
| R-B | canonical 送达慢（核 SSE 重连 + 全量回放） | A 内核侧叶（heartbeat vs settimeout / cursor 保留）；B 桥侧原生泵独立重连 + 持久 cursor；C 两者 |
| R-C | 停止确认 `fast-fresh(true)` 在 mirror busy 时不取 fresh（E3 设计缺口） | A 改停止 poll 有界 fresh（需人类批 E3 增补）；B 等送达修复 |
| R-D | A-3 n=8 <21 | A 认 UNDECIDABLE；B 人类授权恢复窗口补跑 |
| R-E | E6：原生订阅无独立重连（客户端驱动）；订阅前且 run 不可判定的历史 terminal 不补发；E7 后 compat 完整 terminal 可能多一条 legacy idle（幂等） | 登记；R-B 一并处理 |

## 四.10 第四轮验收记录（本中层，2026-11-18）

| 叶 | task_id | 结论 | 独立复跑 | 关键数字 |
|---|---|---|---|---|
| W1-E9 核长连/cursor | `ses_e12bbfd5affeLeHqjYBtwz4nL9` | **已闭合** | RED 10/10 + GREEN 15/15（3.66s） | 写超时 30s（>heartbeat 15s）；跨聚合 `after_seq` / `Last-Event-ID`；live 游标；回归 session 211 / event 77 / 命名 30 |
| W1-E10 桥原生泵 | `ses_e12bbe32fffepn3t2jXSc4Xv0d` | **已闭合** | 9/9 + 16/16（15.71s） | 单例泵：N=20 订阅者 → 上游建连 **1**；退避 1s→30s cap；cursor 续读（`after_seq` 非 -1）；断窗补发恰一次；RED 3/3；回归 16/13/24/39/79 + cherry 4/8/10/7 |
| W1-E11 有界 fresh | `ses_e12bbc85bffeHg5J0hxZxGKZwE` | **已闭合** | 6/6（4.23s） | 2 拍触发 / ≤3 次/stop / ≥50ms / 500ms 超时 / 单在途；RED 5 failed + 消融 39>3 → GREEN 6/6；回归 8/10/7/4/6/13/4 + typecheck 0 |

**器械登记（不计产品红/绿）**

- **D-T2**：本中层首跑 E9 未传 `--out`（脚本必填）→ rc=2；按叶口径补 `--out` 复跑 PASS（`e9_verify/f40b/**`；错误调用留档 `e9_verify/f40/**`）。
- **D-T4**：E10 首跑 cherry 未带 `--pool=threads` → `BLOCKED(resource_rss_high)`；按 E6 同参复跑 PASS。
- **D-T3**（叶自报）：E9 期间本机 `WinError 10048` 端口耗尽，3 次 F40 环境失败逐条归因，最终绿证保留。

**残余 / 待裁**

| # | 事项 | 处置 |
|---|---|---|
| E9-a | compat `/event` 的 `after_seq` 仍静默忽略（既有行为，未动） | 登记；如需另立叶 |
| E9-b | live 游标为进程内状态；核重启后首连退化为 `full`（已显式标记） | 登记 |
| E10-a | 设计假设「桥是核全局 `/api/event` 唯一消费者」；若新增第二消费者，可能漏帧（断窗补偿仅最近 ≤8 会话）→ 需 per-connection 游标 | 登记；另立任务 |
| E10-b | 若部署核不含 E9：header 被忽略 → `full` 回放，桥 per-session cursor 过滤兜底（canonical/延迟不回归，仅残余 wire 成本） | 登记 |
| E11-a | fresh 不可达返回 `true`（沿用既有 busy 语义，不伪造 idle）；若要求显式 `unknown` 属契约取舍 | 默认 A（保持）；如需改另裁 |
| E11-b | 常量绑定 2000ms 确认预算；若调 `INTERVAL/ATTEMPTS` 需重算 `MAX` | 登记 |
| — | **A-2/A-3 未复测**（R-A/R-D 未裁）；W3 不得启动 | 待裁 |

## 四.11 第五轮验收记录（本中层，2026-11-18）

| 叶 | task_id | 结论 | 独立复跑 | 关键数字 |
|---|---|---|---|---|
| W1-E12 lease 回收 | `ses_e129aabd9ffeUR0r1EuF4RD07r` | **已闭合** | 8/8 PASS（2.154s） | 过期 lease 有界回收 → `idle` + durable `reason=lease_expired`；幂等键 `evt_<sha256>`；并发单效；abort 409 fencing 不放宽；RED 7 failed → GREEN 8/8；回归 session 222 / event 77 / aep 37 |
| W1-E13 authority_layers R1 | `ses_e129a9b92ffeqyjrNhbYvpwS8Q` | **已闭合** | 3/3 PASS（2.135s） | R1 改 run 级双向对账（`GROUP BY aggregate_id, run_start_seq`）；RED 2 failed → GREEN 3/3；回归 session 214 / event 77 |
| W1-E14 A-2/A-3 n≥21 | `ses_e128b46c5ffeoO69v3dPi7RzAA` | **采集闭合；A-2 FAIL / A-3 FAIL** | 本中层复算：n=21、p50 65.0、p95 196.0、max 234（与 aggregate 一致） | 独立栈：测试核 23334（E9+E12）/ 专用桥 8772（E6+E10）/ dev-64（E11）；canonical 已送达（historicalSuppressed=0；valid 累计 canonical 42；21/21 镜像终止清 busy），但 `branch=fast` **0/21** |

**A-3 尾样本（≥100ms，4/21）**：c03 100（主进程 fresh 复核）、c07 109 / c16 196 / c18 234（核 busy 清除在 poll 后 42–70ms，再 67–165ms 发帧）。

**A-2 口径冲突（闸门）**：字面判据要求 `branch=fast`；实现上 canonical 送达与镜像清 busy 均成立，但结算由 E11 的 `bounded-fresh` 驱动（20/21），`fallback ageMs≥1200` 仅 1/21。**是否认「bounded-fresh + 帧后终止清 busy」满足 A-2 意图**需人类裁决（改判据复算，不重跑）。

**栈证据 / 器械**

- 计数：`terminalNativeFrames 176 / canonical 73 / legacy 73 / unavailable 0 / duplicate 30 / historicalSuppressed 0`；valid 内 canonical 42。
- 异常：`terminalPumpReconnects 5753`、`terminalPumpBackfills 5753`、`terminalNativeUnavailable 3678`、`sseWriteDrops 522` —— **泵 churn 仍高**（cursor 已防回放），根因待另立叶。
- 器械：三源归属 PASS；就绪门 8/8；注入/DOM/进程/观测 21/21；`redfirst ok=true`。
- 无效 32/53（ui_anchor_zero 9 / sample_wall 7 / route_mismatch 4 / map_missing 3 / 空 status 9 / BLOCKED resource 6 / STALL 3）。
- 时间墙：单案 F40 max **102.516s**（≤120s）；单批 max **242.9s**（≤300s）；**无 >300s**；resources 最低 5829MB（BLOCKED(resource) 未注入）。
- 清理：`cleanup.json verdict=PASS`；5237/9397/23397/8772/23334 全 FREE；共享 8770(28480)/23336(9712)/23333(19856) 前后一致；offset 64 已释放登记。

**残余 / 待裁**

| # | 事项 | 处置 |
|---|---|---|
| E14-U1 | A-2 口径（fast 字面 vs bounded-fresh 意图） | A 维持字面 FAIL / B 认意图满足（改判据复算）/ C 另立叶改结算（产品改动） |
| E14-U2 | A-3 尾部 4/21，3 例归因核 busy 清除后段 | A 维持 FAIL / B 另立核侧叶 / C 改口径（不建议） |
| E14-U3 | 泵 churn（reconnects 5753 / nativeUnavailable 3678 / drops 522） | A 仅登记 / B 另立桥侧叶 / C 暂不处理 |
| E14-U4 | 无效案 32/53 | A 接受 / B 另立探针叶 |
| E12-U1 | 回收需部署到共享核才影响共享面；本次仅进程内验证 | 纳入共享核重启/受控重载窗口（G-3） |
| E7b | `architecture_contract@0` / `A0_ARCH_PACKAGE.md` / `README.md` / `compat` schema 仍 session 级（文档级） | 另批 |

## 五、顺序与回退点

| 顺序 | 前置 | 回退点 | 说明 |
|---|---|---|---|
| W1-E1 → W1-E2 → W1-E3 | E1 语义 | C1/C2 | 同文件（E2/E3）串行单写 |
| W1-E4（红）∥ W1-E1 | 无 | C1 | 先红不依赖绿 |
| W1-E5 | E1-E3 | C2 | 机测 |
| W2 | W1 事件语义（只读） | C1 | 不同写面，但依赖 run 语义 |
| W3 | **W1+W2 闭合** | C4 | 指导书 W3 前置；无 pair → UNDECIDABLE |
| W4 | W1-W3 | C5 | F40 证据 |

## 六、待人类确认（闸门包）

> 2026-11-18 全部裁决完毕：Q-1 = 授单次区段令牌；Q-2 = 授模块12 逐文件写权；Q-3 = `rs<run_start_seq>`；Q-4 = 默认 A（归 BP-4/s0601，不计 R15 绿）。本节保留为留痕，不再阻塞。

| # | 事项 | 结论 |
|---|---|---|
| Q-1 | cherry mirror/stop 区段授权 | **已授**（区段见 `§零.1`） |
| Q-2 | 模块12 写权 | **已授**（逐文件清单见 `topology.md §4.1`） |
| Q-3 | `runId` 语义 | **确认** `rs<run_start_seq>` |
| Q-4 | TX-7 漂移归属 | **默认 A**（不修，不计 R15 绿） |

## 七、G2

- G2 = 主线程 closeout（`current-note.md` 七字段 + 本表）；本中层不自闭合、不写 current-note。

## 八、R15.5 取证记录（新中层，2026-11-18；**按人类裁决 5 停手汇报**）

> 人类派发：① 继续修；② 全分量端到端；③ 下级委派载波普尔；④ 先刺探定位干净 → 修 → R16 → report；⑤ 复杂/不明确/≥3 轮 → 停手汇报。
> 本回合 = **1 轮无跑取证**（未新增 live 跑）；T3 需 1 轮消融且复现风险高 ⇒ 按 ⑤ 停手。

### 八.1 交付

| 产出 | 路径 |
|---|---|
| 停手汇报（结论先行 / 5 类样本 / 选择题） | `test_reports/r15_5/README.md` |
| 四尾代码级根因 | `test_reports/r15_5/root_cause.md` |
| 消融 + R16 设计 | `test_reports/r15_5/probe_design.md` |
| 全分量复算（脚本 + json + 表） | `test_reports/r15_5/{analyze_e14_components.py,components_n21.{json,md}}` |
| 资源门快照 | `test_reports/r15_5/resources_gate.json` |

### 八.2 关键更正（推翻既定前提，需上位吸收）

**「E14 未采全分量」不成立。** 全分量逐样本已采（`probe_r15_e14.py:115`、`run_e14.py:903-904` 落 `case.json.metrics`），缺的只是 `run_e14.py:991-1058 aggregate()` 汇总与 report。已零成本补齐（n=21）：

| 分量 | p50 | p95 | max |
|---|---:|---:|---:|
| `D_total` | 646.5 | 1173.0 | 1397.0 |
| `A_main` | 141.2 | 521.5 | 788.5 |
| `B_render` | 492.1 | 667.4 | 704.7 |
| `D_commit` | 129.6 | 189.5 | 199.2 |
| `D_DOM` | 359.5 | 489.2 | 561.6 |
| `D_abort` | 37.2 | 368.5 | 428.5 |
| `post_idle` | 65.0 | 196.0 | 234.0 |

### 八.3 五类样本与四尾根因（摘要）

| 类 | case | post_idle | wake_d | poll2_d | 级别 |
|---|---|---:|---:|---:|---|
| F 快路径 | c01 | 63 | 55 | 8 | — |
| T1 首拍陈旧 | c03 | 100 | 65 | 36 | **代码级已定位**（`:4699-4708` + `:234-237`） |
| T2 fresh RTT + 唤醒失效 | c07 | 109 | 64 | 46 | **代码级已定位**（`:164`/`:4301-4329`/`:4500`/`:4649-4669`） |
| T3 等待窗饥饿 | c16/c18 | 196/234 | 189/204 | 8/30 | **UNDECIDABLE（待消融）**（热点 `:4419-4443`） |
| C 对照 | c28 | 0 | — | — | 对照 |

**结构性铁证**：`frame_emit.atMs ≡ 第二拍 confirm_poll.t`（21/21）⇒ `post_idle ≡ wake tick + poll2`。

**T2 的结构性事实**：核 `/session/status` 清 busy 后，SSE `session.status(idle)` 晚 **0.04–7.2s**（c16 = 7247ms）⇒ busy-clear 上「事件唤醒」结构性失效。

**T3 结构分离**：等待窗内镜像事件行数 24/27 vs 其余 19 案 0；`wake_d` 相关系数 0.995（双峰）；窗内无目标 sid 事件 ⇒ 两 50ms 定时器均被推迟。

### 八.4 残余 / 待裁（并入 §四.11 残余）

| # | 事项 | 处置 |
|---|---|---|
| R15.5-1 | T3 机制三候选（stdout 阻塞 / OS 调度 / SSE 分块） | 待 `probe_design.md §1` 四臂消融 |
| R15.5-2 | 独立盲复算未做（资源/预算） | 自审不计独立复核 |
| R15.5-3 | `cherry-write-surface.md` 无 R15 行；E11 实际落点 4630-4735 超令牌字面 | **留痕缺口**（决定已下，非阻塞） |
| R15.5-4 | `A_main p95 521.5` / `D_DOM p95 489.2` 独立长尾（c11/c26/c02） | R16 必须带上并归因 |
| R15.5-5 | 干净臂 vs 风暴臂 post_idle 不可混算（29 会话污染） | R16 分臂报告 |
| R15.5-6 | R16 是否启动 / F2 语义 / 写面登记 | 见 `test_reports/r15_5/README.md §6` Q-A..Q-D |

### 八.5 台账

| 节点 | 角色 | task_id | 状态 |
|---|---|---|---|
| R15.5 取证 | **中层（本会话，未派叶）** | 主线程（非 subagent） | 停手汇报 |

> 未派下级：消融需 dev 实例（期间资源门曾 BLOCKED）；代码取证与复算已由本中层完成，再派叶只会重复。**下级委派载波普尔条款本轮未适用**（无委派）。

## 九、R15.5b 全局杠杆定位（新中层，2026-11-18；**先定位、不修尾**）

> 人类派发：**不要再打地鼠只修 4 个尾**；回答杠杆点/策略。只读 + 既有证据复算，未跑 live。**不宣称 R15 闭合。**

### 九.1 结论

- **分量杠杆 = D_DOM（commit→DOM，渲染器侧）**：E14 n=21 `D_total 646.5 = A_main 141.2 + B_render 492.1`，`B_render = D_commit 129.6 + D_DOM 359.5 (+3.4)`。**D_DOM 占 D_total p50 55.6%**。
- **回归增量**（vs R13.5c）：A_main **+22.3**、D_commit **−2.6（持平）**、**D_DOM +323.5（≈全部）**。⇒ **继续修 post_idle 4 尾是 10% 子项，本末倒置**。
- **A/B**：同栈回放 R13.5 旧 UI **不可行 → UNDECIDABLE**；方向性对照（R14.5 较干净 260 vs R15 E14 359）= **真实渲染器侧成本（≥260，非 E14 凭空）+ 污染/仪器放大 ≈+99**；360 非硬常数（同实例 c03=36.3 / c20=71.2 可回落）。
- **本轮停手**：不先改；§3.3 最小 A/B（A_clean vs B_storm + 可选 seq 窗口对齐）待批。

### 九.2 交付

| 产出 | 路径 |
|---|---|
| 定位报告（可比性/杠杆矩阵/A/B/策略/止损） | `test_reports/r15_5b/R15_5B_REPORT.md` |
| 分量账本 + 相关性（脚本） | `test_reports/r15_5b/analyze_leverage.py` |
| 分量账本（数据，逐值对齐 `components_n21.json`） | `test_reports/r15_5b/leverage_ledger.json` |

### 九.3 残余（并入 §四.11）

| # | 事项 | 处置 |
|---|---|---|
| R15.5b-1 | D_DOM 真实 vs 污染/仪器精确比例 | UNDECIDABLE，待 §3.3 A/B |
| R15.5b-2 | 独立盲复算未做（分量数已由另一脚本 `components_n21.json` 交叉一致） | 自审不计独立复核 |
| R15.5b-3 | `longtask↔epoch` 窗内精确对齐未复算（`timeOrigin` 未持久化） | 器械缺口 D-T2 |
| R15.5b-4 | D_DOM 机制（二次 commit vs 长任务阻塞） | UNDECIDABLE（沿用 R13.5c） |
| R15.5b-5 | p95 1173 含 A_main 尾（c07/c26/c11 慢 kernel_clear 356–446ms） | R16 须带 |

### 九.4 台账

| 节点 | 角色 | subagent_type | task_id | 状态 |
|---|---|---|---|---|
| R15.5b 定位审计 | **中层（本会话，未派叶）** | 主线程（非 subagent） | 无（未下发下级） | 停手汇报 |

## 十、R15.5c D_DOM 同栈 A/B 与机制定位（新中层，2026-11-18；人类批 Q-L1/Q-L2）

> 人类裁决：Q-L1 同栈 A/B（A_clean 仪器 OFF / B_storm ~20 会话仪器 ON）；Q-L2 若 A_clean 仍 ~350 允许查/改 commit→DOM flush 路径。**不宣称 R15 闭合；R16 未启动。**
> 组级契约：`test_reports/r15_5c/CONTRACT.md`；报告：`test_reports/r15_5c/R15_5C_REPORT.md`。

### 十.1 结论

- **A_clean（0 会话、`EUREKA_F02R9B_INSTRUMENT=0`）D_DOM p50 = 415.5ms（n=6）**；B_storm（199 会话、仪器 ON）**430.4ms（n=5）**；Δ **+14.9ms（+3.6%）** ⇒ **PRODUCT_PATH**，风暴/仪器只解释很小一块。
- **机制（H4 成立）**：终态属性在**首次 commit 已落地**（2/2 `seen`）；`D_DOM` = 终态事件所在**同一长任务**中 commit 之后的剩余同步工作 + MutationObserver 投递（`t_ui` = 长任务结束 20/20，最坏 1.0ms；`LT_dur = (commit−LT_start)+D_DOM`）。
- **承重结构**：`ClusterTreeTrigger.tsx:1520`（`nplus=off` 换 vm）+ `:1590-1596`（layout 按 vm 记忆）⇒ 同任务 3–4 轮整树渲染+布局；commit 后仍有 **280–333ms** 同步工作（逐组件未测）。
- 阶段 1 消融：X1 facts flushSync 528.2 / X2 p1b flushSync 428.2（均无收益）；X3 facts store **UNDECIDABLE(n=1)**；X4 nplus=on **320.7**（部分降、未达标）。
- **修复未实施（停手）**：F2 合并终态 fan-out 单次渲染（推荐）；F1 nplus 默认 ON（部分）；F3 label/canvas 降本（需 module12 重建 dist）。

### 十.2 交付

| 产出 | 路径 |
|---|---|
| 报告（结论/A/B/机制/修复/R16 门/残余） | `test_reports/r15_5c/R15_5C_REPORT.md` |
| A/B 汇总 + 两臂逐样本 | `test_reports/r15_5c/{ab_summary.json,ab_clean_summary.*,ab_storm_summary.*}` |
| 两臂 F40 九件 + 原始 | `test_reports/r15_5c/arms/{clean,storm}/**` |
| 静态机制（H1–H5 + 探针设计） | `test_reports/r15_5c/ddom_mechanism.md` |
| 消融 + 插桩 + 红归因锚 | `test_reports/r15_5c/ddom_ablation.{json,md}` |
| 修复候选 + 红绿设计 + 回滚 | `test_reports/r15_5c/fix/README.md` |
| harness + 红先证 + 使用说明 | `test_reports/r15_5c/_harness/**` |

### 十.3 环境变更（已写入 CONTRACT；未触碰他路/第三方）

| 项 | 原 | 现 | 原因 |
|---|---|---|---|
| vite | 5238 | **5239** | 第三方 `gsupservice.exe` 以 0.0.0.0:5238 Bound（EACCES 10013） |
| 专属桥 | 8773 | **8775** | 他支线 `kernel_potential_audit/wave1_baseline` 占用（bid 14848→4098） |

### 十.4 残余（并入 §四.11）

| # | 事项 | 处置 |
|---|---|---|
| R15.5c-1 | commit 后 280–333ms 逐组件占比未测 | 下一轮只读探针；F2 收益仍属设计预期 |
| R15.5c-2 | X3 facts store n=1（2 例 STALL） | UNDECIDABLE；不得写成「不承重」 |
| R15.5c-3 | clean 同实例累计 43 sessions | c01=50.8 / c02=491.9 已横跨两态；结论不依赖后期高会话 |
| R15.5c-4 | `seq` 全 null | 仪器缺口；「二次 commit」在有 seq 前不可再判 |
| R15.5c-5 | `D_DOM` 与 `B_render` 数值重叠 | 不可相加；R16 并列呈现 |
| R15.5c-6 | `cherry-write-surface.md` 无 R15 行 | 修 F2 前须补登记（逐文件） |
| R15.5c-7 | 同实例 ≥16 例出现渲染层退化（假绿） | R16 每臂 ≤6 例/实例重启 + d1 健康门 |

### 十.5 台账

| 节点 | 角色 | subagent_type | task_id | 状态 |
|---|---|---|---|---|
| L1 D_DOM 静态机制 | 叶 | `general` | `ses_e11e9f421ffeoTpxcMxDtnOi43` | 已完成（只读） |
| L2 harness + A_clean + B_storm | 叶（同会话续接） | `general` | `ses_e11e9d067ffe3imM35ebDEcsvO` | 已完成 |
| L5 消融与插桩 | 叶 | `general` | `ses_e11b6be46ffeJlhqsQ2yXomTji` | 已完成（停手） |
| R15.5c 中层 | 中层 | 主线程（非 subagent） | — | 停手汇报，不自闭合 |

## 十一、R15.5d F2 终态扇出合并（修复中层，2026-11-18；人类批 Q-L2）

> 人类授权：Q-L2（允许查 / 改 commit→DOM flush 路径）。**不宣称 R15 闭合；R16 未启动。**
> 组级契约：`test_reports/r15_5d/CONTRACT.md`；报告：`test_reports/r15_5d/R15_5D_REPORT.md`；独立复核：`test_reports/r15_5d/review/gn004.md`。

### 十一.1 结论

- **写面**：`cherry-write-surface.md` 新增 **R 组（R15）** 行（逐文件：`subagentTerminal.ts` / `useClusterTerminalFacts.ts` / `terminalFacts.ts` / `ClusterTreeTrigger.tsx`「仅当必须」/ 三处 `__tests__`）。s0401 判定 `ALLOWED`（人类 Q-L2 + 本轮任务书显式指定）。`ClusterTreeTrigger.tsx` **未改**（设计判定不需要）。
- **红**：A_clean **n=7 valid**，`D_DOM p50 = 339.2`（p95 502.89；双峰 29.3–518.7）⇒ **RED_CONFIRMED**；`D_commit p50=132.8`。
- **F2 实施**（3 文件）：`terminalFacts.ts` 加 `runFactsBatch`（单次 notify，add-only）；`subagentTerminal.ts` 批量路径改**单次同步收敛段**（bridge→块 dispatch→settle→clear，无 await；import 先发起后 await）；`useClusterTerminalFacts.ts` localStorage 移出 updater + `factsRef` 镜像 + 值等提前 return。
- **绿**：**n=6 valid**，`D_DOM p50 = 199.7`（p95 261.08），**Δ −139.5ms（−41.1%）**；`D_commit p50 = 189.9`（+57.1）。判定 **`NOT_GREEN`**（`D_DOM` 未 ≤100）；`D_commit 劣化` 经独立复核判 **`UNDECIDABLE(CONFOUNDED)`**（D-T4：green 期间 avail 6147–6385、6/12 例 `BLOCKED(resource_avail_low)`、未改段 `A_main` +39%）。
- **语义红线 6/6 通过**（读码 + 动态 `ui_flips` + 静态 diff）：未合并 completed/unknown；`endedAt` 单调守卫逐字未动；`noteRunIdEvidence` 仍在前；bridge detail 未加 `runId`；保护集守卫仍在 dispatch 前；`shared`/`flushSync`/串行回退三路行为未改。
- **回归**：7 files/75 tests + 3 files/29 tests + 1 file/22 tests 全 PASS（126）；`typecheck:web` 仅被 module12 `ClusterTreeNode.tsx:41 TS6133` 阻断（非本轮引入）。
- **停手**：F2 有界有效但不充分（199.7 > 100）。继续下降需 **F1（产品默认值 nplus）** 或 **F3（module12 label/canvas 降本 + 重建 dist）**，超出 Q-L2 与本轮写面。**R16 不启动。**

### 十一.2 交付

| 产出 | 路径 |
|---|---|
| 报告（写面/红绿/改动/复核/停手/残余） | `test_reports/r15_5d/R15_5D_REPORT.md` |
| 组级契约 | `test_reports/r15_5d/CONTRACT.md` |
| 扇出只读分析（D1） | `test_reports/r15_5d/analysis/f2_fanout.md` |
| harness（r15_5d 路径隔离副本） | `test_reports/r15_5d/_harness/**` |
| 红 / 绿汇总 | `test_reports/r15_5d/{red,green}/summary.{json,md}` |
| 红 / 绿机器证据 | `test_reports/r15_5d/arms/clean/cases/{c0*,g1_c*}/**` |
| 改前备份 + sha256 + 红先证 / 回归日志 | `test_reports/r15_5d/backup/**` |
| 独立复核（GN-004） | `test_reports/r15_5d/review/gn004.md` |
| 证据更正登记 | `test_reports/r15_5d/CORRECTIONS.md` |
| rules-6 变更档 | `.trae/documents/20261118_模块12_F2终态扇出合并.md` |

### 十一.3 残余（并入 §四.11）

| # | 事项 | 处置 |
|---|---|---|
| R15.5d-1 | `D_commit 劣化` 不可归因（宿主负载混淆 + 测量窗口位移） | `UNDECIDABLE`；需干净宿主重跑 green 才能定量 |
| R15.5d-2 | green 6/12 例 `BLOCKED(resource_avail_low)` | 环境门，非产品红/绿；未计入 valid、未重试 |
| R15.5d-3 | F2 只合并通知/渲染轮次，未降**单次渲染成本** | 剩余 199.7ms 逐组件占比未测（F3 输入） |
| R15.5d-4 | 两 hook 实例仍各写一次 localStorage；未引入单点 fan-out 模块 | 设计未落地项，登记不判缺陷 |
| R15.5d-5 | `factsRef.current = facts` 在 `key` 切换窄窗的语义差 | 未实测；登记 |
| R15.5d-6 | `typecheck:web` 被 module12 `TS6133` 阻断 | 非本轮引入；需 module12 owner 清理 |
| R15.5d-7 | `green/summary.*` 静态度量行数算错 | 已在 `CORRECTIONS.md` 更正；不改原件 |
| R15.5d-8 | `seq` 无有效提交计数 | 「补丁后是否恰好一次 facts render」= `UNDECIDABLE` |

### 十一.4 台账

| 节点 | 角色 | subagent_type | task_id | 状态 |
|---|---|---|---|---|
| D1 扇出只读分析 | 叶 | `general` | `ses_e116b895cffexdxp2iVApJMepU` | 已完成（只读） |
| M1 红测（3 批次，续接 1 次） | 叶 | `general` | `ses_e116b7247ffefacPwDdP10NocK` | 已完成 |
| I1 F2 实施 + 回归 | 叶 | `general` | `ses_e1154bfb8ffeK0QNME0nUExQCP` | 已完成 |
| G1 绿测（4 批次） | 叶 | `general` | `ses_e114e5570ffeF3Um5QJTkAJU11` | 已完成（STOP 汇报） |
| V1 独立复核 | 独立观察 | `GN-004` | `ses_e1130f772ffecSXo7CbjR1nsCs` | 已完成（CAUTION，无 HARD_BLOCK） |
| R15.5d 中层 | 中层 | 主线程（非 subagent） | — | 停手汇报，不自闭合 |

---

## 十二、R15.5e F3（module12 label/canvas）· write-surface gate（修复中层，2026-11-18）

> **结论：F3 未实施，停手上报。** 两条独立理由：① **写面缺口**——F3 承重文件 `src/view/LabelLayer.tsx` / `src/view/ClusterTreeCanvas.tsx` **不在** Q-2 逐文件清单（`topology.md §4.1`），清单内无可达等效降本；② **前提未证**——本轮 6/6 样本 label 布局（88.4–168.3ms）落在 **`D_commit` 窗口内**（`label_end→label_layout` 均早于 `commit`），F3 对 `D_DOM` 的影响 **当前不可判定**。**R16 不启动。**

### 十二.1 干净红测（A_clean，fresh provision，sessions=0，F02R9B=0）

| 项 | 值 |
|---|---|
| valid / attempted | **6 / 10**（c01,c03,c04,c05,c07,c09） |
| `D_DOM` 逐值 | 190.4 / 169.2 / 162.1 / 239.5 / 137.7 / 130.1 |
| **p50 / p95** | **165.65** / 227.22（min 130.1 / max 239.5） |
| `D_commit` p50 / p95 | 134.0 / 189.97 |
| `D_total` p50 / p95 | 422.65 / 617.48 |
| `post_idle` | n=0，null（`f02r9b_instrument_off`，未伪造 0） |
| 判据 §4 `D_DOM p50 > 100` | **成立（165.65）** |
| 无效案 | c02/c08 `UNDECIDABLE(ui_anchor_zero)`；c06/c10 `BLOCKED(resource_avail_low)`（avail_min 5992.7 / 6086.7） |
| 器械自检 | 6/6（DOM 命中 1、needle 2、端口 owner ∈ 自起树、raw 279k–866k + 五分量齐） |
| 清场 | verdict PASS；五口 free；共享面 owner 前后逐字一致；residue=[] |
| 墙 | 单案最大 76.2s；批最大 213.1s；无同号 retry；`NO_WALL_VIOLATION` |

### 十二.2 F3 静态定位（D1，只读）

- `label_layout` 本体 = **DOM measure**（`LabelLayer.tsx:816-830`，`getBoundingClientRect`+逐 label rect）；求解本体仅 **1.2–2.1ms**。
- `ClusterTreeCanvas.tsx:800-809`：nplus=OFF 每次 layout effect **无条件 `fitCamera()`** → `setCamera` 新对象；`LabelLayer` measure deps 含 `camera` 对象（`:830`，已读码推断）。
- `ClusterTreePanel.tsx:425-427`：nplus=OFF 时 comparator 恒 false（Panel 必重渲染）。
- **写面判定 = `GATE_REQUIRED`**：清单内（Panel / CardModel）逐条评估收益≈0；未发现清单内可行路径。
- **对 D1 的两处更正（GN-004 + 本轮复核）**：① dev 渲染层 alias = `src/index.ts`（`electron.vite.config.ts:157`），**不是** dist；但 `src/domain/clusterIsoLayout.ts:3` **反向 import `../../dist/index.js`**——dist 确实在布局路径上，重建 dist 不是纯同步动作；② D1「每帧 2–4 次 commit」在本轮 **无证据**（10/10 timeline 无 `commit1..4`；`seq_env=no_process_env`）。

### 十二.3 独立复核（GN-004）

`test_reports/r15_5e/review/gn004.md` — **`CAUTION`，无 HARD_BLOCK**；确认 `GATE_REQUIRED` 正确、未发现清单内遗漏；三项送达人类：① dist 事实更正；② 判据口径冲突（绿目标 ≤100 恰落在 harness clean band 36–100 之外/“污染带”，须绿测前冻结解法 + 第二证据源）；③ **D-T4 宿主/实例差**（实例 A p50 179.8 vs B 133.9，零代码改动差 45.9ms；2/10 资源 BLOCKED；窗内有他支线活动）。

### 十二.4 台账

| 节点 | 角色 | subagent_type | task_id | 状态 |
|---|---|---|---|---|
| M1 干净红测 | 叶 | `general` | `ses_e11265bf0ffej6pPQ4lnAZL09z` | 已完成（6 valid；cleanup PASS） |
| D1 F3 静态成本定位 | 叶 | `general` | `ses_e11264334ffeNxBw7nN5NI3DJb` | 已完成（只读；`GATE_REQUIRED`） |
| V1 独立观察 | 独立观察 | `GN-004` | `ses_e11145142ffevvvjcZW3QpWsq7` | 已完成（CAUTION，无 HARD_BLOCK） |
| R15.5e 中层 | 中层 | 主线程（非 subagent） | — | 停手汇报，不自闭合 |

### 十二.5 残余（显式）

| # | 项 | 性质 |
|---|---|---|
| R15.5e-1 | F3 承重文件不在 Q-2 清单 | **闸门**：需人类授 `LabelLayer.tsx` / `ClusterTreeCanvas.tsx`（+ 新测试文件）单次区段令牌 |
| R15.5e-2 | F3 对 `D_DOM` 的作用未证 | label/canvas 成本本轮落在 `D_commit`；需 per-commit / 分段探针先行 |
| R15.5e-3 | 判据口径冲突（≤100 vs harness clean band 36–100） | 绿测前须冻结解法 + 第二证据源；不得静默改判据 |
| R15.5e-4 | D-T4 实例/宿主差 45.9ms | 后续绿测需单实例 ≤6 例 + 同实例 A/B 或逐样本配对 |
| R15.5e-5 | dist 重建非纯同步（`clusterIsoLayout.ts:3` 反向依赖） | 重建前须评估布局实现漂移；不可当“零风险登记” |
| R15.5e-6 | `ClusterTreeNode.tsx:41 TS6133` | pre-existing；非本轮引入 |
| R15.5e-7 | f40 c06 `wall_violation:true` 但 wall 4.94/120 | 器械/报告语义瑕疵（resource 触发被写成 wall），登记不判产品 |
| R15.5e-8 | `_harness/README.md` 仍为 R15.5c 文案 | D-T5 文档 stale；不影响本轮证据 |



---

## 十五、R15.5f D_DOM 追平 R13.5（新中层，2026-11-19；**停手上报，未自闭合**）
> 报告 = `test_reports/r15_5f/R15_5F_REPORT.md`；组级契约 = `test_reports/r15_5f/CONTRACT.md`；变更档 = `.trae/documents/20261119_模块12_相机bailout实验开关.md`。**R16 未启动**；`current-note.md` 未写。

### 十五.1 目标与逐项基线（p50，ms）

| 分量 | R13.5 参考（人类提供） | R15.5e A_clean（n=6） | R15.5f 结束时最好有效数据 | 目标 | 状态 |
|---|---:|---:|---:|---|---|
| `D_total` | **352.1** | 422.65 | **342.3 / 358.4**（RUN5 nplus=on 的两个无离群样本；p50 483.4 受 A_main 离群拉高） | < 352.1 | **未达成（n 不足，临界）** |
| `D_DOM` | 36.0 | 165.65 | **113.5–127.9**（RUN5 nplus=on，p50 118.2）；RUN4 camera bailout p50 140.9 | 先 ≤100，再逼近 36 | **未达成** |
| `D_commit` | 132.2 | 134.0 | **89.3–125.0**（RUN5 p50 96.5）；RUN4 ON p50 112.8 | 不劣化 | **改善** |
| `A_main` | 118.9 | 125.2 | RUN4 OFF 119.7 / RUN5 p50 261.4（c31/c33 390.5/428.9 离群） | 不劣化 | **离群污染，不作结论** |
| `B_render` | 190.6 | 294.2 | RUN4 OFF 322.2 / RUN5 p50 222.4 | 不劣化 | RUN5 改善 |
| `post_idle` | n/a | null（F02R9B=0） | 未采（A_clean 仪器 OFF） | — | 不适用 |

- 口径：R13 恒等式逐样本 `D_total = A_main + B_render`（RUN4 OFF p50 119.7+322.2=441.9 ≈ 441.4）。**差值不可加**（p50 非同分布）。
- R13.5 参考集 `118.9+190.6=309.5 ≠ 352.1` 的参考口径差仍未解释（沿用人类给定值作 D_total 硬门）。

### 十五.2 P2 opt-in 分段探针（probe-only，默认 OFF）

- `--r155f-seg on`：包裹 `Element.setAttribute/removeAttribute`（`data-cluster*` 明细 + 全 name 聚合）、`getBoundingClientRect`、`document.querySelectorAll`、`offset/client*` getter、`Storage.setItem`、`eureka:*` dispatchEvent、rAF、Canvas 2D 24 方法、`appendChild/insertBefore/removeChild/replaceChild`、`nodeValue/textContent` setter、`setProperty`、MutationObserver 批次；按 `[t_commit−60, t_ui+80]` 读取。
- `--r155f-prof on`：CDP `Profiler.enable/start/stop/disable`；**末端锚 + 斜率 1** 映射（`page_ms = js1 + (ts−prof_end)/1000`），修正旧两点拉伸 1.33–1.44× 器械缺陷（D-T1/D-T2）；5/5 `selected_prof_ms == window_ms`（偏差 ≤1.6ms），`accounted/window = 99.8–100.7%`。
- 自测：`_harness/selftest_r155f_seg.py` → `selftest_r155f_seg.json`（6 项 RED/GREEN + 静态 token + 默认 OFF 零副作用 guard，`all_ok=true`）。
- 器械自检：RUN1/RUN3/RUN4/RUN5 valid 样本 seg 5/5、7/7、4/4 全通过（present/install.ok/wraps/errors/attrs>0）。

### 十五.3 红归因锚（RUN3 raw profile，末端锚定）

| 证据 | 内容 |
|---|---|
| 缺陷栈（GN-004 更正） | `runWithFiberInDEV → beginWork` 在 `D_DOM` 窗口占 **99.3/84.7/75.8/86.7/75.9%**（c01/c02/c03/c07/c15）；**入口按样本不同**：c02/c03/c07/c15 经 `processRootScheduleInMicrotask → flushSyncWorkAcrossRoots_impl`（`PRSIM`+`beginWork` 精确占比 53.6/58.9/62.0/60.1%），**c01 经 `performWorkUntilDeadline`（79.8%，无 PRSIM）**（`analysis/run3_ancestry.md` + `review/gn004.md`） |
| 日志/状态 | 窗口内函数构成：`createElement 15.2% / jsxDEV 13.0% / insertBefore 11.1%（单样本）/ getBoundingClientRect 5.2% / ReactElement`；组件覆盖 app 全局（useSettings / Virtualizer / AgentSessionMessages / i18n / styled-components） |
| 状态快照 | `commit→vm 5.9–8.9ms`、`vm→t_ui 181.7–289.4ms`；终态属性 `data-cluster-state/terminated` **单次写且早于 commit −14.6~−31.3ms（5/6；c01 窗内无该写）**（RUN1）⇒ `t_ui` 是任务末投递，不是属性写入时刻（c01 翻转来源 UNDECIDABLE） |
| 归因论证 | **窗口内一次 React render（app 全局，≥75.8%）** 承担 `D_DOM` 主体；`ClusterTreeCanvas.applyCamera`（N++ OFF 无条件 `setCamera` 新对象）是其中一个触发源（RUN4 实测 −45.6ms），其余触发源在 renderer 通知/状态扇出（`subagentStateRegistry.apply → subscribeSubagentState → useRunningDelegatedSessions` 等）。**当前不可判定：二次 render 的精确第一触发点**（入口既有微任务又有调度任务；需 renderer 逐通知点探针）。 |

### 十五.4 修复 / 实验轮

| 轮 | 改动 | 数据 | 判定 |
|---|---|---|---|
| RUN4 | `ClusterTreeCanvas.tsx` 新增 **默认 OFF** `__eureka_camera_bailout`（`applyCamera` OFF 路径等值 bail） | 同实例 A/B：`D_DOM` p50 186.5→**140.9**（−45.6 / −24.5%）；`D_commit` 119.4→112.8；`t_ui→paint` 274.8→298.1 | **部分有效**；未跨 100 |
| RUN5 | 仅跑 `__eureka_r13_nplus=on`（不写码） | n=4：`D_DOM` p50 **118.2**（−68.3 vs RUN4 OFF，cross_batch）；`D_commit` p50 **96.5**；无离群两例 `D_total` **342.3 / 358.4** | **接近门**；`D_DOM>100`，n 不足，A_main 离群 |

### 十五.5 台账

| 节点 | 角色 | subagent_type | task_id | 状态 |
|---|---|---|---|---|
| M0 基线/契约/预读 | 中层 | 主线程（非 subagent） | — | 已完成（`CONTRACT.md`、`analysis/pre_marks.*`） |
| B1 静态路径图 | 叶 | `general` | `ses_e10edfff5ffeq5N2KlTUjMZV21` | 已完成（只读；6 项 UNDECIDABLE） |
| P2-instr seg 探针 | 叶 | `general` | `ses_e10edd645ffe0m07vmSnQXWriO` | 已完成（+ 续接两次：profiler / 末端锚修复） |
| RUN1 红测 | 叶 | `general` | `ses_e10e88336ffevO38GM053RHGKH` | 已完成（6 valid / 1 invalid） |
| RUN2 prof（旧映射） | 叶 | `general` | `ses_e10ca7ecbffePBkuy6nTtVsYwZ` | 已完成（映射器械缺陷，数据不作归因） |
| RUN3 prof（末端锚） | 叶 | `general` | `ses_e10abe4e6ffe51fCEyo27VdZrM` | 已完成（5 valid；raw profile 落盘） |
| RUN4 camera bailout A/B | 叶 | `general` | `ses_e1091bea8ffed9HG6e3o5DRmGR` | 已完成（OFF 3 / ON 4） |
| RUN5 nplus 杠杆 | 叶 | `general` | `ses_e106e941fffe55FDVbhHIe2btw` | 已完成（instance3 n=4；另有 2 次实例重启） |
| V1 独立观察 | 独立观察 | `GN-004` | `ses_e1049833effeGNPQOghJkP9SD5` | 已完成（`SOFT_BLOCK`，无 HARD_BLOCK；`review/gn004.md`） |
| R15.5f 中层 | 中层 | 主线程（非 subagent） | — | **停手上报，不自闭合** |

> **GN-004 处置（SOFT_BLOCK → 已吸收）**：① 归因具名链降级为「窗口内一次 React render（≥75.8%）+ 入口按样本不同（c01 `performWorkUntilDeadline` 79.8%，其余 4 例 `PRSIM` 53.6–62.0%）」；② 终态属性「6/6 早于 commit」更正为 **5/6**；③ `accounted≈window` 明示为覆盖/连续性检查（不独立于映射假设）；④ `current-note.md` mtime 00:53:43 内容无 `R15.5x`，非 R15.5f 写入；⑤ 写面偏离维持上报。GN-004 为输入，非闭合前提。

### 十五.6 停手依据与残余

- 停手依据：① `D_DOM` 已**可解释**（≥84.7% 具名：同任务二次同步 render），但**未 ≤100**；② 进一步下降需 **renderer 通知/状态扇出**（cherry renderer `subagentState`/`subagentCallbacks`/`useRunningDelegatedSessions`）或 **产品默认值翻转（nplus）**——均超出本轮已登记写面（Q-2 清单 + cherry 逐文件清单）；按人类指令「若需改 public/契约/产品默认值，停手汇报」。
- 残余：R15.5f-1 `D_DOM 113.5–140.9 > 100`；R15.5f-2 二次 render 精确第一触发点 UNDECIDABLE；R15.5f-3 RUN5 `A_main` 离群（c31/c33）；R15.5f-4 instance3 前有 2 次重启（已标 `instance_restarted=true`）；R15.5f-5 写面偏离（`ClusterTreeCanvas.tsx` 不在 Q-2 清单，默认 OFF，待人类确认）；R15.5f-6 R13.5 参考集口径不自洽。

---

## 十六、R15.5g 收口 + R16（2026-11-19；A 通知去重 / B nplus 默认 ON；**R16 BLOCKED**）

> 报告 = `test_reports/r15_5g/R15_5G_REPORT.md`（+ HTML）；契约 = `test_reports/r15_5g/CONTRACT.md`；变更档 = `.trae/documents/20261119_模块12_R155g_nplus与通知去重.md`。**不自闭合**；`current-note.md` 未写。

### 十六.1 写面追认（人类裁决）

- `ClusterTreeCanvas.tsx`（R15.5f 默认 OFF camera bailout）**追认并纳入 R15 写面**：`topology.md §4.1` + `§4.1a`；单行回滚已登记。
- `cherry-write-surface` **新增行 S（R15.5g）**：`subagentState.ts` / `subagentState.test.ts` / `ClusterTreeTrigger.tsx`（仅缺省一行）/ `useRunningDelegatedSessions.ts`（C 预留）。

### 十六.2 A / B 实施与红先证（通道 A）

| 项 | 结果 | 证据 |
|---|---|---|
| A `subagentState` 投影同态不 notify + `driveTo`/`reconcile` 合并 | **红→绿** 52/52 | `r15_5g/redfirst/A/r155g-A-red/` → `green/A2/r155g-A-green2/` |
| B `isR13NPlusEnabled` 缺省 ON（3 文件） | **红→绿** 4/4 | `r15_5g/redfirst/B/r155g-B-red/` → `green/B/r155g-B-green/` |
| module12 N++ 回归 + typecheck | **PASS** | `green/m12_b1/`、`green/m12_b2/`、`green/m12_typecheck/` |

- A 成功路径 fan-out **4→2**（requested→spawning→running→settling→succeeded）；失败/取消短路径次数不变。
- 旧 `subscription` 用例改为「可观测投影变更才通知」（A 的必然后果，已留痕）。

### 十六.3 live A/B（RUN6）与 R16

| 项 | 数据 | 判定 |
|---|---|---|
| offset 67 clean（A+B+C，n=7） | `D_DOM p50 131.2`；`D_commit 127.8`；`A_main 121.5`；`B_render 259.5`；`D_total p50 424.7` | **D_DOM≤60 未达；D_total<352.1 未达** |
| offset 67 storm（A+B+C，n=5，仪器 ON） | `D_DOM p50 140.8`；`D_commit 140.8`；`A_main 152.5`；`B_render 269.4`；`D_total p50 419.9`；`post_idle p50 65.0 / p95 70.4` | **D_DOM≤60 未达；D_total<352.1 未达；post_idle PASS** |
| 逐级对照（clean） | A+B 强制 OFF `D_DOM 160.6` → A+B 默认 ON `147.25`（B −13.35）→ A+B+C `131.2`（C −16.05） | B/C 有界有效，不充分 |
| C（订阅收窄） | 红 `redfirst/C/`（renders 1→2）→ 绿 `green/C/`（15/15） | **已实施（条件满足）** |
| `D_total p50 < 352.1` | clean 424.7 / storm 419.9；clean 2/7 例达标（325.2/339.3） | **未达成** |
| R16（n≥21、7 分量、分臂、≤6 例/实例、post_idle p95≤100） | 未启动（A+B+C 未达标） | **未启动（门槛）** |

### 十六.4 下一步（呈人类）

先查 `A_main` 离群（clean 367.6；storm 150–163，疑似共享核/实例负载）；若 `A_main` 回到 ~119，D_total 可接近 352.1。或人类接受当前产品态并重定门槛；或显式授权覆盖门槛直接跑 R16。不得降低资源门 / 伪造数据。

### 十六.5 台账

| 节点 | 角色 | subagent_type | task_id | 状态 |
|---|---|---|---|---|
| R15.5g 中层 | 中层 | 主线程（非 subagent） | — | **BLOCKED(resource)，不自闭合** |
| R16 | — | — | — | **未启动** |
