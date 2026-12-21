# F02-DEEP2 · F-02 全链 / D_abort / reload 长尾深度剖析（第二轮）

> **身份**：F02-DEEP2（F-02 深度剖析叶，第二轮深化）｜2026-11-09｜dev-45（offset 45：vite 5218 / cdp 9378 / api 23378；共享核 4096(pid 21340) / 共享桥 8770(pid 7544) **只读 attach**；人类 Cherry 23333 未启动/未触碰）。
> **性质**：**呈裁前证据与剖析**。**不写产品码 / `public/**` / `current-note.md` / 用户 `DECISION_SHEET`**；**未重启共享核/桥**（全程只读）；**未碰 23333**。
> **四锚已读**：f34 `spec.md` / `topology.md` / `tasks.md` / `checklist.md`（T3-5 / N13 / D_* 口径）+ `note.md`；`ledger/{F02_DEEP_DIVE, n13_fix_brief, w5l5c_live_brief, w5l5b_si_brief, f34_tail_brief, w3i_measurement_design, second_decision_f34_t3_5}.md`；f39 `ledger/*`；MDLT v2（AGENTS §4.13）；F40 `README`。读取时间 2026-11-09。
> **唯一测试入口**：`test_reports/_harness/test_entry_adapter.py`（F40）。墙：case ≤120s / whole ≤300s（`--approved-overrun --approval-ref F02-DEEP2-dev45`）/ step·stall 30s / 子进程无窗。
> **六值**：`PASS/FAIL/BLOCKED/UNDECIDABLE/STALL/TIMEOUT` 按 F40。
> **证据根**：`test_reports/f34/w3i/f02deep2/**`（`abort_decomposition.json` / `final_stats.json` / `prestop_cost.json` / 各轮 `timeline.json` / `*_f40/**` / `launch.json` / `preflight.json` / `cleanup.json` / `dev45_f02deep2_stdout.log`）。

---

## 〇、首屏结论（先给数字）

1. **`D_abort` 的主导项不是核中止，而是“点击→主进程真正进入停止链”之前的枚举工作**：65 样本（跨 2 个 dev 实例 / 3 个批次）分解为
   `D_abort = A_pre 72.6% + A_guard 1.5% + A_stop 26.2% + A_persist −0.3%`。
   均值预算：`A_pre 1147.7 + A_guard 24.5 + A_stop 413.9 − A_persist 4.2 = 1581.9 ms ≈ 1.6 s`。
2. **`A_pre` 的机制已钉死（代码 + 微基准双证）**：`terminateClusterNode` 在调用 `stopGovernanceChild` **之前**会做 `kernelTreeDescendants()` → `listKernelSessionsFromKernel()`，后者**分页扫描整张核会话表**（`GET /api/session?limit=200`，最多 60 页，30s deadline）。实测（空闲、4637 会话/25 页）**859.9 ms**；同目标的子树替代端点 `GET /session/:id/children` **31.3 ms**；busy 快照 `/api/session/status` **43.8 ms**。⇒ `A_pre` 的下界（≈ 736 ms 实测）与“整表分页 + busy 快照”吻合；其上界（≈ 2.0 s）为并发负载放大。
3. **`A_stop`（真正的中止线）只占约 1/4**：p50 358.5 ms（single 315 / parent 625 / deep 366 / chain 342 / reload 322）。即“目标 kernel 内部 cancel + bridge round-trip”是次要项，**核自身并不慢**（`A_bridge_kernel ≈ −1 ms`：bridge 的 interrupt 返回与 bridge→kernel abort 返回几乎同刻）。
4. **reload 长尾被重新归因（纠正 F02-DEEP 旧结论）**：`terminalFacts` **是持久化的**（localStorage+sessionStorage，模块加载同步 hydrate），且 reload 后**节点找到时状态已是 `cancelled`（9/11 样本 `state_at_anchor=terminal`）**。实测约 11.2 s 的分解是：**boot 0.31 s → 首次 `ensure_agents`（应用重载后 hydrated 到 agents 页/madoka ready）6.5–7.0 s → 开面板 0.74–0.82 s → 第二次锚点命中 → flip 0.6 s**。**不是投影响应慢**；长尾在“重载后重新可用/重锚”这一段（其中 `ensure_agents` 的 6.5–7 s 主要是应用重载后的数据 hydrate/就绪，不是终止链）。
5. **重尾覆盖（诚实）**：reload **13 次尝试（11 有翻转观测 + 2 停 running）**；tool-in-flight **由全部 52 个正态样本天然覆盖**（每个终止都打断一个在跑的 `ping -n 120/150/180` bash，`A_stop` 已含工具中断）。**provider 黑洞 / SSE 断连 / 机器负载 / deep>3 层未测**（需扰动共享面或受控上游，依纪律不做）→ `UNDECIDABLE`。
6. **可优化杠杆（敏感度排序）**：① 把 `kernelTreeDescendants` 的全表分页换成子树 `/children`（预期削 `A_pre` ~0.7–1.0 s）；② 取消/并行化“停止前的枚举”（先发 abort 再并行算 affected，属语义取舍）；③ 削减 cherry 级联确认轮询（`A_cascade` p50 1358 ms，核已递归取消，属确认冗余）；④ 预终止 UI（不降真实 `D_abort`，只改人类可感）。
7. **环境与清理**：preflight PASS；0 renderer crash；**cleanup PASS**：5218/9378/23378 全 FREE；共享 4096(21340)/8770(7544) owner 前后一致；人类 Cherry 23333 空（未触）；按自起 launcher 24816 `/T /F` 精确清理，未按名/端口模糊杀。

---

## 一、全链节点图（UI 意图 → 彻底停 → 记录 → 投影 → DOM）

> 提取依据：三路只读代码测绘（renderer / preload / main / U0 bridge / opencode kernel / projection）+ 主进程日志 + bridge wire 日志。链路由**同步点击**进入，随后几乎每一跳都是**跨进程异步 + 至少一次 await**；主要“等待源”集中在 **主进程停止前枚举** 与 **cherry 级联确认**。

### 1.1 节点表（技术栈 / 同步异步 / 队列 / await / 重试 / 超时）

| # | 节点 | 代码锚点 | 技术栈 | 同步/异步 | 队列/合并 | 关键 await | 重试 | 超时 |
|---|---|---|---|---|---|---|---|---|
| 1 | 终止入口点击（开确认层） | `modules/模块12.../ClusterTreeNode.tsx:179-201` | React DOM | 同步 | — | — | — | — |
| 2 | 确认按钮 `[data-terminate-confirm]`（**t_decide**） | `TerminationModal.tsx:201-210` | React DOM | 同步 | — | — | — | — |
| 3 | `NodeActionPanel.confirm` | `NodeActionPanel.tsx:160-212` | React/TS | async IIFE | — | `await terminateNode` | UI 幂等键 | 无 |
| 4 | `useClusterTreeActions.terminateNode` | `useClusterTreeActions.ts:415-456` | renderer TS | async | — | `await clusterTerminateNode` | — | 无 |
| 5 | preload `clusterTerminateNode` | `preload/index.ts:839-859` | Electron preload | async `invoke` | — | 返回 Promise（**无超时**） | — | 无 |
| 6 | 主进程 IPC handler | `channels/sessionStreamIpc.ts:572-621` | Electron main | async | — | `await terminateClusterNode` | fail-loud | 无 |
| 7a | 校验/归因/幂等 | `EurekaAgentService.ts:6345-6355` | main TS | 同步 | 幂等 cache（256 FIFO） | — | 同键回放 | — |
| 7b | 后代对枚举 | `EAS:5720 resolveRegisteredDescendantPairs` | main + sqlite | async | `Promise.all` | 每后代 mapping 查询 | 单条失败跳过 | 无 |
| 7c | 目标核 id 冻结 | `EAS:6364-6377` | main + sqlite | async | — | `getKernelSessionMapping`（非 ses_ 时） | catch→null | 无 |
| 7d | **busy 快照** | `EAS:4209 getKernelBusySessionIdsCoalesced` → `GET /api/session/status` | main→bridge HTTP | async | **TTL 120ms + 单飞** | bridge round-trip | 失败 fail-closed | `GOVERNANCE_HTTP_TIMEOUT 5s` |
| 7e | **核树后代（全表分页·主导）** | `EAS:7078 kernelTreeDescendants` → `EAS:8616 listKernelSessionsFromKernel` | main→kernel(:4096) HTTP | async | 分页 cursor | 25 页（4637 会话） | 失败→[] | `LIST_DEADLINE 30s` / `MAX_PAGES 60` |
| 7f | 子树活动快照（同步计算） | `EAS:6433 computeSubtreeActivity` | main TS | 同步 | — | — | — | — |
| 7g | `stopGovernanceChild`（**P2 日志点**） | `EAS:5449-5632` | main TS | async | 预检去重（8s cycle） | `shouldShortCircuitTaskStopDeduped` | 预检腿 abstain | 腿 500ms/1500ms |
| 7h | 目标中断 HTTP（main→bridge） | `EAS:4758-4775` `POST /api/session/:id/interrupt` | main fetch | async | — | bridge response | **仅传输失败重试 1 次**（backoff 250ms） | `INTERRUPT_TIMEOUT 5s` |
| 7i | bridge handler | `u0_http_bridge.py:3993-4014` | Python `ThreadingHTTPServer` + asyncio | **线程阻塞于 async** | 每请求线程 | `_run_async` future | — | bridge 侧无 |
| 7j | bridge→kernel abort | `u0_kernel_adapter.py:988-1017` `POST /session/:id/abort` | Python httpx | async | 共享 client | 核 response | connect 失败 1 次 reanchor | connect 10s / read 300s |
| 7k | 核中止（**t_kernel 写点**） | `opencode/src/session/{prompt,run-state,processor}.ts` | Effect/TS | 异步协作式中断 | — | `cancelBackgroundJobs`→`Runner.cancel`→cleanup | 中断不重试 | tool settle 250ms/session |
| 7l | cherry 级联停止（确认） | `EAS:6464 stopSessionCascade` / `runSessionCascade:7174-7407` | main TS | async | 子树去重/inflight | 每子 interrupt + confirm poll | 每子隔离 | 确认 50ms×40 |
| 7m | 记录生成/发射 | `EAS:6120 buildHumanTerminalRecord` / `6546-6600 emit` | main TS | async | 监听扇出 | — | — | — |
| 8 | **快速终态帧** | `EAS:5345-5442 emitChildTerminalFrame` | main→SSE bus→IPC | async | 去重集（进程内） | — | — | — |
| 9 | renderer 终态桥接 | `services/subagent/subagentTerminal.ts:95-119,225-334` | renderer TS | async | 同 tick 批量 dispatch | — | fail-closed 校验 | — |
| 10 | terminalFacts | `services/subagent/terminalFacts.ts` + `useClusterTerminalFacts.ts` | renderer TS + localStorage | 同步 hydrate / 事件 | 单调幂等 | — | — | — |
| 11 | 模块12 状态合并 | `modules/模块12.../domain/state.ts:259-290 runStateFromOwnActivityGuarded` | React/TS | 同步 | 2000ms 活动宽限 | — | — | — |
| 12 | **DOM 终态（t_ui）** | `ClusterTreeCanvas.tsx:238-255`（`data-state` / `data-cluster-terminated`） | React DOM | 同步 commit | React 批处理 | — | — | — |

### 1.2 一句话流程

```
[同步点击确认 t_decide]
  → renderer IPC invoke（无超时）
  → main: 幂等 → 后代 DB 枚举 → busy 快照(status 44ms) → 【整核会话表分页 ~860ms 空闲】→ 子树活动
  → stopGovernanceChild: 预检(≤2s,去重) → POST /interrupt（5s 超时；仅传输失败重试1次）
  → bridge: 线程阻塞 → POST /session/:id/abort（read 300s）
  → kernel: 递归取消整棵会话树(子节点顺序 Scope.close, 每会话 250ms tool settle) → 持久化 message.completed (t_kernel)
  → 回到 main: cherry 级联逐子确认(50ms×40, 并行) → 构建 TerminalRecord + 快速终态帧
  → SSE/IPC → renderer 桥接 → terminalFacts(localStorage) → 模块12 状态门 → DOM 终态 (t_ui)
```

**要点**：`D_abort`（t_decide→t_kernel）在 kernel 写 `message.completed` 时就结束；**“彻底停”的 kernel 事实与目标同刻**（F02-DEEP 实测 `D_stop_spread` p50 −5 ms，因内核 `cancel` 递归取消整棵子树）；但 **cherry 级联确认 + 记录 + 投影** 在其后还要约 1.4–2 s。

---

## 二、D_abort 专项拆解（子步骤 / 插桩 / 主导项 / 1.6s 从哪来）

### 2.1 方法（外部插桩，不改产品码）

不修改产品代码，用**三类外部时间锚**回放历史与新增样本：

| 锚 | 来源 | 取法 |
|---|---|---|
| `t_decide` | renderer `performance.timeOrigin+now()` | 确认按钮 DOM 点击 |
| `P2`（stopGovernanceChild invoked）/ `C1-3` / 帧 / 级联完成 | 主进程日志（`[dev]` 行内 `HH:MM:SS.mmm` + payload `childSessionId/kernelSessionId/atMs`） | 按 kernelSessionId 对齐 |
| `interrupt` / `bridge→kernel abort` wire | `bridge.log[.1]`（`POST /api/session/:id/interrupt`、`HTTP Request: POST .../abort`） | 按 session id + 时间窗对齐 |
| `t_kernel` | 核 sqlite `message.data.time.completed` | 由探针直接读 |

日志 payload 的 `atMs` 与 renderer/DB 同为 **epoch ms**（+08:00），`clock_skew<1.5ms`。脚本：`f02deep2/analyze_abort.py`（读 48+17 样本，合并 3 个主进程日志）。**红先/器械自检**沿用 F02-DEEP 的 12/12 与四面自检；新增样本均过 kernel/guard/ui/clock 四面。

> **诚实边界**：`A_pre` 的**逐样本**“分页 vs busy 状态”拆分不可靠——renderer 频繁轮询 `/api/session/status`，纯日志无法隔离停止前那一次调用（D-T1/D-T2 风险）。故 `A_pre` 归因 = **代码路径 + 空闲微基准 + 实测下界**，不宣称逐样本精确拆分。

### 2.2 子步骤定义

| 子段 | 公式 | 语义 |
|---|---|---|
| `A_pre` | `P2 − t_decide` | 确认点击 → 主进程进入 `stopGovernanceChild` 前（IPC + 后代 DB + busy 快照 + **整核会话表分页** + 活动计算） |
| `A_guard` | `C1-3 − P2` | guard/预检去重/协调器 transition |
| `A_stop` | `kernel_abort_resp − C1-3` | coordinator → `interrupt` fetch → bridge → 核 abort → response（含 bridge + 核 cancel） |
| `A_persist` | `t_kernel − kernel_abort_resp` | 核 response → `message.completed` 落库（**≈ −4 ms**：落库先于 HTTP 返回） |
| （诊断）`A_interrupt_resp` | `interrupt_resp − C1-3` | 同 `A_stop`（≈ +1ms） |
| （诊断）`A_bridge_kernel` | `kernel_abort_resp − interrupt_resp` | ≈ −1 ms（bridge 与核 abort 返回同刻） |
| （后段）`A_confirm` | `frame − t_kernel` | 目标确认→快速终态帧（属记录/投影域） |
| （后段）`A_cascade` | `cascade_completed − frame` | cherry 级联确认（属记录/投影域） |

恒等式：`A_pre + A_guard + A_stop + A_persist = D_abort`（telescoping，65/65 完整，残差 0）。

### 2.3 分段统计（ms，65 样本，`final_stats.json`）

**正态档（排除 reload，n=52）**

| 段 | n | min | p50 | p90 | p95 | p99 | max | mean | std |
|---|---|---|---|---|---|---|---|---|---|
| **D_abort** | 52 | 953.6 | **1583.2** | 2235.3 | 2385.5 | 2490.1 | 2564.9 | **1630.2** | 410.4 |
| **A_pre** | 52 | 636.6 | **1129.8** | 1597.6 | 1725.6 | 1971.2 | 2014.1 | **1178.3** | 325.4 |
| A_guard | 52 | 5.0 | 17.5 | 55.5 | 69.9 | 103.5 | 131.0 | 25.6 | 24.2 |
| **A_stop** | 52 | 294.0 | **358.5** | 633.6 | 646.9 | 803.0 | 954.0 | **430.7** | 146.8 |
| A_persist | 52 | −7.0 | −4.0 | −3.0 | −3.0 | −2.0 | −2.0 | −4.4 | 1.3 |
| A_confirm | 52 | 4.0 | 60.0 | 83.8 | 130.2 | 242.0 | 345.0 | 61.0 | 49.6 |
| A_cascade | 52 | 675.0 | 1358.0 | 1874.8 | 1962.6 | 2513.8 | 2524.0 | 1413.3 | 364.4 |

**份额（65 样本）**：`A_pre 72.6% / A_guard 1.5% / A_stop 26.2% / A_persist −0.3%`；逐样本均值份额 `72.4 / 1.5 / 26.4 / −0.3%`。

**1.6 s 的加法预算（48 样本批次，均值为可加量）**：
`A_pre 1219.2 + A_guard 26.4 + A_stop 431.9 + A_persist(−4.5) = 1673.0 ≈ D_abort 1672.9`。
即 **“1.6 s” = ~1.2 s 停止前枚举 + ~0.36–0.43 s 目标中止线 + ~0 守卫/落库**。

**相关（65）**：`A_pre~D_abort 0.951`（强）；`A_stop~D_abort 0.691`；`A_guard~D_abort 0.404`；`A_confirm~A_stop −0.001`；`A_stop~t_record −0.221`。⇒ 全链快慢由 **`A_pre`** 驱动，而非核中止。

### 2.4 主导项机制（代码 + 微基准）

- 代码路径：`terminateClusterNode` 在 `stopGovernanceChild`（P2）**之前**执行 `kernelTreeDescendants(targetKernelSessionId)`（`EAS:6426`），其实现 `listKernelSessionsFromKernel()`（`EAS:8616-8669`）**分页遍历整张核会话表**：`GET /api/session?limit=200`（`KERNEL_MIRROR_PAGE_LIMIT=200`，`MAX_PAGES=60`，`LIST_DEADLINE=30s`），只为在内存里拼 `parentID` 树，再 BFS 出**目标子树**。
- 空闲微基准（`prestop_cost.json`，读-only）：`busy_status_via_bridge 43.8 ms`；`full_session_pagination 859.9 ms（25 页 / 4637 行）`；`children_bfs_subtree 31.3 ms`。
- 与实测对齐：`A_pre` 实测下界 636.6–736 ms（≈ 分页 + busy + IPC/DB），p50 1129.8 ms（并发负载下分页更慢），上界 2014 ms。
- 因此，**“人类传达终止意图 → 目标 kernel 停” 的巨大差异**，主因不是核（核 `abort→idle` 通常数 ms 级、`A_bridge_kernel≈−1ms`），而是**停止前为了算 affected / 活动快照而做的一次 O(总会话数) 全表扫描**。只要核会话表随长程运行增长，这一段就随之增长（**正比于历史会话总数**，与本次终止的目标无关）。

> 旁证：内核 `cancel` 会**递归取消整棵会话树**（`run-state.ts cancelBackgroundJobs` → 子 `Scope.close`），所以一次目标 abort 实际已把后代 kernel 停掉（这解释了 F02-DEEP 的 `D_stop_spread≈0`）。cherry 随后的 `stopSessionCascade` 更多是**确认 + 精确 affected 集合**，不是“真正去停”。

### 2.5 敏感杠杆（D_abort 内部）

| 杠杆 | 位置 | 预期 | 备注 |
|---|---|---|---|
| **L1 子树化树查询** | `kernelTreeDescendants` 改用 `GET /session/:id/children` BFS（实测 31ms） | 削 `A_pre` ~0.7–1.0 s | 需覆盖 kernel-only 后代；`/children` 已覆盖 |
| **L2 停止前枚举并行/后置** | 先发 abort（或与枚举并行），再算 affected | 削“可感” `A_pre`，D_abort 变小 | **语义取舍**：停止后森林可能改写，affected 快照须降级为 best-effort |
| **L3 会话树索引** | 主进程维护 `parentID→children` 镜像（已有 busy mirror 机制） | O(1) 取子树 | 需镜像一致性/自愈 |
| **L4 busy 快照** | 复用 push mirror（`STOP_BUSY_MIRROR_MAX_AGE_MS`） | 省 ~44 ms | 小 |
| **L5 核内部** | 250ms tool settle → 更短；子取消并行 | 削 `A_stop` 一部分 | 核侧改动，需裁决 |
| **L6 bridge** | interrupt 端点固定开销 | 削 `A_stop` | 跨进程结构性下限 |

---

## 三、充分统计（扩大样本 / p50-p95-p99 / std / 分组 std / 相关 / 重尾）

### 3.1 覆盖

| 维度 | 值 |
|---|---|
| 总样本 | **65**（48 历史 + 17 新；`final_stats.json`） |
| 场景 | single **15** / parent **14** / deep **11** / chain **12** / reload **13** |
| 来源组 | f34tail(dev-47) 27 / f02deep(dev-45) 21 / f02deep2(dev-45) 17 |
| D_abort 完整分解 | **65 / 65**（四面自检 + 时钟 <1.5ms） |

### 3.2 分组 A_pre 份额（一般性证据）

| 组 | n | A_pre% | A_stop% | D_abort p50 |
|---|---|---|---|---|
| f34tail | 27 | **73.4** | 25.4 | 1729.4 |
| f02deep | 21 | **72.0** | 26.4 | 1504.7 |
| f02deep2 | 17 | **71.4** | 27.4 | 1354.6 |

跨 **2 个 dev 实例 / 3 批次**，`A_pre` 份额稳定在 **71–73%** ⇒ **一般性结构结论**，非单批次特殊。

### 3.3 各场景 `A_pre` / `A_stop` p50（ms）

| 场景 | n | D_abort p50 | A_pre p50 | A_stop p50 | A_pre 份额 |
|---|---|---|---|---|---|
| single | 15 | 1195.4 | 852.4 | 315.0 | 73.5% |
| parent | 14 | 2030.2 | 1403.3 | 625.0 | 68.4% |
| deep | 11 | 1477.0 | 1042.7 | 366.0 | 71.7% |
| chain | 12 | 1753.0 | 1296.3 | 341.5 | 75.1% |
| reload | 13 | 1333.0 | 1002.1 | 322.0 | 73.6% |

**读法**：`parent` 的 `A_stop` 更大（625ms），因目标核 abort 递归取消 2 个忙子（核内工作量更大）；但 `A_pre` 仍是最大项。`A_pre` 的逐次抖动大（std ~300ms），与“全表分页在并发负载下耗时波动”一致。

### 3.4 全链其它段（正态 n=52，非 D_abort）

| 段 | p50 | p95 | p99 | mean | std |
|---|---|---|---|---|---|
| `D_record` | −383.0 | −307.6 | −298.5 | −451.5 | 150.9 |
| `D_proj` | 905.4 | 1305.3 | 1447.7 | 922.0 | 230.2 |
| `D_total_kernel` | 425.1 | 740.9 | 1030.6 | 470.6 | 177.7 |
| `D_total_click` | 2080.1 | 2986.1 | 3090.8 | 2100.8 | 468.5 |

`D_record` 恒负（记录 confirmedAt 早于核 `message.completed`）；`D_proj` 下界仍 ≈578ms（跨进程结构性）；`D_total_click` 被 `D_abort` 主导，**52/52 ≥1 s、0/52 <300ms**。

### 3.5 重尾分类（诚实）

| 重尾类 | 样本 | 状态 | 说明 |
|---|---|---|---|
| **reload（重载恢复）** | **13** | 已测 | 11 有翻转、2 停 running；见 §四 |
| **repeat/chain（重复 abort 幂等）** | **12 chain + 4 repeat** | 已测 | frameId 稳定、幂等成立（历史） |
| **tool-in-flight（工具执行中终止）** | **52 正态样本全部** | 已测（天然覆盖） | 每个终止都打断在跑的 `ping` bash；`A_stop` 已含工具中断 |
| provider 黑洞 | 0 | **UNDECIDABLE** | 需受控上游黑洞，本批未做 |
| SSE 稀疏/断连 | 0 | **UNDECIDABLE** | 需扰动共享桥/SSE，**依纪律不触共享面** |
| 机器负载 | 0 | **UNDECIDABLE** | 需制造受压环境，受 §4.16 资源纪律约束未做 |
| deep>3 层 | 0 | **UNDECIDABLE** | 仅测到 3 层 |

### 3.6 一般性 vs 特殊性

**一般性（可外推）**：① `A_pre` 主导（71–73%，跨实例）；② `D_record<0` 恒成立；③ 核递归取消使“彻底停”与目标同刻（`D_stop_spread≈0`）；④ `D_proj` 结构下限 ≈578ms；⑤ `D_total_click≥1s`。
**特殊性（不可外推）**：① reload 的 ~11–13s（重载恢复窗口，见 §四）；② 个别 `A_stop` 尾（single max 388 / parent max 658 / chain max 954）；③ 2/13 reload “running 未翻转”（疑似 fact 桶/runId 门导致 running 回退，产品候选）；④ `A_pre` 的绝对量随核会话总数增长（长程运行会更大）。

---

## 四、reload 12.9 s 的场景 / 局面 / 长尾归因（纠正旧结论）

### 4.1 度量窗口先讲清

`D_proj(reload) = t_ui(重载后 DOM 翻转) − t_record(重载前的终止记录戳)`。因此它**包含整个重载/重锚窗口**，不等于“投影链时延”。

### 4.2 实测（n=13；`final_stats.json` + `analyze_abort.py`）

| 指标 | n | min | p50 | p95 | p99 | max | mean | std |
|---|---|---|---|---|---|---|---|---|
| reload `D_proj` | 11 | 8830.5 | **11166.4** | 12928.0 | 13181.4 | 13244.8 | 11236.2 | 1113.2 |
| `reload_boot_ms`（reload→readyState complete） | 11 | 14 | **311** | 2616 | 4429 | 4882 | 661 | 1403.8 |
| `reload_reanchor_ms`（ready→节点锚点命中） | 11 | 5385 | **9888** | 10354 | 10431 | 10450 | 9414.2 | 1461.1 |
| `after_anchor_to_flip_ms`（锚点→DOM 终态翻转） | 9 | 120.5 | **646.8** | 694.4 | 702.4 | 704.4 | 529.4 | 193.6 |
| `state_at_anchor` | 11 | — | — | — | — | — | **terminal 9 / running 2** | — |

### 4.3 逐调用拆分（instrumented r04–r11，首轮 `attempt=1`）

| 子调用 | 典型耗时 | 说明 |
|---|---|---|
| `ensure_agents`（首次） | **6.5–7.0 s**（r06 2.2s，与 boot 4.9s 重叠） | 重载后应用 hydrate 到 agents 页/`madoka` ready |
| `ensure_madoka_eureka` | 0.30–0.34 s | 确认 eureka/idle |
| `ensure_panel_open` | 0.74–0.82 s | 重开集群面板（**面板 open 态 reload 后复位为 false**） |
| `reselect_root` | 0.14 s | 重选根 |
| `anchorcheck`（首轮） | 0.10 s（hits=0） | 节点尚未出现 → sleep 1s |
| 第 2 轮（全部） | agents 0.15–0.23s / madoka 0.08–0.11s / panel 0.16–0.20s | hits=1 |

### 4.4 长尾归因（结论）

1. **主因 = 重载后“重新可用/重锚”窗口**：renderer boot 本身只 0.31s；**首次 `ensure_agents` 6.5–7.0s**（应用重载后的数据 hydrate/就绪）+ 开面板 0.75s + 重锚 1–2 轮。**这段与终止链无关**。
2. **投影不慢**：`state_at_anchor` 在 9/11 已是 `cancelled/term=true`；锚点找到后到翻转仅 0.6s。⇒ **“terminalFacts 不跨 reload 持久化”不是事实**——`terminalFacts` 写 localStorage+sessionStorage 并在模块加载同步 hydrate；节点被找到时已是终态。
3. **是否产品缺陷**：
   - “重载后 ~10s 才能看到集群树” = **产品可用性/恢复面**（f27/模块12/f39 的 reload 恢复路径），**不是终止语义缺陷**；用户重载后确实要等应用 hydrate + 重开面板。
   - **真产品候选**：**2/11** 样本 `state_at_anchor=running` 且 30s 内无翻转（`reload2_r06/r07`）——疑似 **fact 桶键（`...:<rootSessionId>` vs `:none`）或 runId 门**导致子节点回退 running。这是**残留产品风险**，样本不足以定性系统缺陷，建议单独取证。
4. **对 F02-DEEP 旧结论的更正**：旧简报把 reload 归因于“`terminalFacts` 不跨 reload 持久化 → 投影恢复慢”，**与当前代码不符**（facts 持久化+hydrate）。正确归因是“重载恢复/重锚窗口主导 + 少量 fact 桶/runId 回退”。

---

## 五、可优化点（逐节点：已知 / 可试 / 需架构改 / 物理下限 + 优先级·收益·风险·验证）

| # | 节点 | 类别 | 优化 | 收益 | 风险 | 验证 |
|---|---|---|---|---|---|---|
| O1 | **7e 全表分页** | **可试（主攻）** | `kernelTreeDescendants` 改用 `/session/:id/children` 子树 BFS（或维护树索引） | 削 `A_pre` 0.7–1.0 s；D_abort 约 −45% | kernel-only 后代须 `/children` 覆盖；离线树一致性 | 单测（children BFS 等价）+ MDLT 65 样本重测 `A_pre` |
| O2 | **7a–7f 停止前枚举** | **需架构改 / 语义取舍** | 先发目标 abort（或与枚举并行），affected 快照改 best-effort | 削“可感”A_pre；D_abort 接近 A_stop | 停止后森林改写→affected 精度下降（f39 契约） | s0601 + affected 回归 + MDLT |
| O3 | **7l cherry 级联确认** | 可试 | 核已递归取消；降低逐子 confirm 轮询/改 status push | 削 `A_cascade`（p50 1358ms）→ 更快出记录/UI | affected/kernel-only 精度 | MDLT `D_record/D_proj` + 级联一致性 |
| O4 | 7d busy 快照 | 可试 | 复用 push mirror | ~44ms | mirror 陈旧→fail-closed 代价 | 单测 + live |
| O5 | 7k 核 cancel | 需架构改（核侧） | 250ms tool settle 缩短 / 子取消并行 | 削 `A_stop` 部分 | 工具结果丢失/正确性 | 核测试 + 真核探针 |
| O6 | 7h/7j bridge | **物理下限** | 降 interrupt 固定开销 | 削 `A_stop` 数十 ms | 跨进程结构 | 容量基准 |
| O7 | 10/11/12 投影 | 已知（N13 已压） | 再降 React commit/帧投递 | 小幅（已近 578ms 下限） | — | renderer 计时探针 |
| O8 | **2 预终止 UI** | 可试（渲染层） | 见 §六 | 人类可感 <100ms（不降真实 D_abort） | 伪终态风险 | 单测 + MDLT（§六.9） |
| O9 | reload 恢复 | 可试（f27/模块12） | 面板 open 态持久化/重锚预热/fact 桶键修正 | reload 恢复 −数秒 | 状态机耦合 | MDLT reload ≥10 |

**优先级建议**：O1（最高，低风险高收益）→ O8（体感）→ O3 → O2（需裁决）→ O9（reload 面）→ O4/O5/O6。**物理下限**：`A_stop` 跨进程约 0.3 s、`D_proj` 约 0.58 s；即使 O1/O3 全做，**“点击→UI”也难 <1 s**，`<300ms` 只能靠预终止 UI。

---

## 六、预终止 UI 态（若无法避免：状态机与落地）

> 结论：`D_abort` 的 `A_pre` 可优化但 `A_stop` + `D_proj` 的跨进程下限使“点击→真实终态 <300ms”物理不可达。若**不引入预终止 UI**，人类点击后仍有约 0.3–1.5 s 的“无反馈”窗口。**预终止态是唯一能把人类可感提前到 <100ms 的手段**，但它必须是**显式非终态**、不伪装终态、不进 `terminalFacts`。

### 6.1 状态机（renderer-only overlay）

```
idle ──(人类确认 t_decide)──▶ pre_terminating（立即；乐观 overlay）
pre_terminating ──(快速终态帧/terminal-record 到达)──▶ settled_terminal（真实终态，overlay 清除）
pre_terminating ──(IPC reject / 传输失败)──▶ terminate_failed（overlay 清除→回到 running + 错误提示，可重试）
pre_terminating ──(TTL 到期，如 15s，未确认)──▶ terminate_unconfirmed（保留“请求已发出/未确认”提示，可重试；**不得显示已终止**）
pre_terminating ──(新 run 证据 runId 变化)──▶ idle（清除 overlay，尊重 f39 run incarnation）
settled_terminal / terminate_failed / terminate_unconfirmed ──(新 run)──▶ idle
```

### 6.2 显示语义

- 节点徽标：`pre_terminating` = “终止中…”（spinner/脉冲），**不是** `cancelled`/`failed` 的颜色；`terminate_unconfirmed` = “终止未确认”（琥珀色，可重试）；`terminate_failed` = 短暂错误提示后回 running。
- **禁止**：预终止态写成 `data-state=cancelled`、写 `terminalFacts`、被统计为“已终止”。DOM 建议新增 `data-pre-terminating="true"` + `data-terminate-request-id`，不复用 `data-cluster-terminated`。

### 6.3 触发 / 退出 / 与终态关系 / 幂等

- 触发：确认点击（t_decide）**同步**置 overlay（<16ms），先于 IPC await。
- 退出：真实终态帧/记录到达 → 真实终态优先并清 overlay；失败 → 清 overlay + 错误；超时 → `terminate_unconfirmed`。
- 与终态关系：**真实终态永远优先**；overlay 与 terminalFacts 不互写；`runStateFromOwnActivityGuarded` 的终态门不变。
- 幂等：以 `idempotencyKey`/`frameId` 为键；重复点击不叠加；overlay 单调清除；同键重试复用。

### 6.4 失败降级

- IPC reject → 立即 `terminate_failed`，回 running，允许重试（不静默）。
- main 不可达 → TTL（10–15s）后 `terminate_unconfirmed`，**不伪造终态**。
- reload 期间：overlay **不持久化**（ephemeral）；重载后由持久化的真实终态接管；若仍 pending 则显示 running（可接受，真实终止仍在 main 继续）。

### 6.5 人类感知

确认后 <100ms 有“终止中”反馈；真实停止完成后切换为终态；`terminate_unconfirmed` 明确区分“已请求但未确认”，避免误以为已停。**不改变真实 D_abort 记录**（诊断仍按 §二如实统计）。

### 6.6 与 f27 / f39 契约

- f27 `TerminalRecord`/`terminalFacts` **不改**；overlay 是 renderer 私面，不进契约。
- f39 run incarnation：overlay 以 `(sessionId, runId)` 绑定；runId 变化即清 overlay。
- 若要把 overlay 升格为**跨进程可见**（如主进程也展示“terminating”），则需 f27/f39 契约 MINOR（s0601）——**本设计默认不做**，保持渲染层私面。

### 6.7 测试 / MDLT

- 通道 A（单测）：状态机全转移、幂等、无 `terminalProjection` 时不进入 settled、TTL、runId 变化清 overlay、overlay 绝不写 terminalFacts（红先证：断言“预终止≠终态”）。
- 通道 B（MDLT）：① 点击确认后 <300ms 断言 `data-pre-terminating=true` 出现且 `data-state≠cancelled`；② 真实终态到达后 overlay 清除、`data-state=cancelled`；③ 制造 IPC 失败→`terminate_failed` 回 running；④ reload：overlay 不持久化、真实终态由 facts 接管；⑤ 重复点击幂等。

---

## 七、环境 / 资源 / 清理（offset 45）

- **preflight（F40）PASS**：实例归属/端口三源/owner 一致；核 4096(21340)/桥 8770(7544)/lease 一致；`madoka=eureka/idle`、`#/agents`、provider/apiKey、输入口、资源（free 16414MB）全过；**不依赖 23333**。
- **0 renderer crash**（`dev45_f02deep2_stdout.log`）；活测 17 新样本 + F40 5 轮（preflight1、reload_batch1/2/3、single_parent_batch）。
- **cleanup PASS**：按自起 launcher **24816** `/T /F` 精确终止（related 4748/7260/12596/13152）；实例口 5218/9378/23378 **全 FREE**；共享 4096(21340)/8770(7544) **owner 前后一致**；人类 Cherry **23333 空**（未启/未触）；avail 18590MB。
- **未重启共享核/桥；未触 23333**。OFFSET_REGISTRY offset45 领用+释放各一行。

---

## 八、三段交接（rules-5）

### (1) 工程过程
读齐 F-02/f34/f39/MDLT/F40 → 三路只读代码测绘（终止链/核中止/投影+reload）→ 回放 48 历史样本 + 外部插桩分解 `D_abort`（主进程日志 + bridge wire + 核 DB）→ 起 dev-45（F40 preflight PASS）→ reload 重尾 11 + single/parent 跨实例 6（共 17 新）→ `abort_decomposition.json` / `final_stats.json` / `prestop_cost.json` → 精确清理 + 释放 offset → 本简报。

### (2) 交接状态（三值）

| 项 | 三值 |
|---|---|
| 全链节点图（技术栈/sync-async/queue/await/retry/timeout） | **已闭合** |
| D_abort 四段分解（65 样本，跨实例） | **已闭合（A_pre 主导 ~72%）** |
| A_pre 机制（全表分页）+ 微基准 | **已闭合** |
| 统计（p50/p95/p99/std/相关/分组） | **已取得（65 样本）** |
| reload ≥10 重尾 | **已取得（13 尝试；9 翻转 + 2 running + 2 无 D_proj）** |
| tool-in-flight 重尾 | **已覆盖（52 正态样本）** |
| provider/SSE/负载/深>3 层 | **UNDECIDABLE（未测，依纪律）** |
| 预终止 UI 设计 | **已给出方案（§六，未实现）** |
| 清理 / 共享面 | **已闭合（PASS）** |
| A/B/C/D 式裁决 | **未选（本叶不选，呈裁）** |

### (3) 最终结果 / 接续入口
- **产物**：本文件；`test_reports/f34/w3i/f02deep2/`：`analyze_abort.py`、`abort_decomposition.json`、`final_stats.py`、`final_stats.json`、`probe_prestop_cost.py`、`prestop_cost.json`、`probe_f02_deep2.py`、`f02deep_common.py`、`launch_dev45b.py`、`preflight_f02b.py`、`cleanup_f02b.py`、各轮 `timeline.json`、`*_f40/**`、`launch.json`/`preflight.json`/`cleanup.json`、`dev45_f02deep2_stdout.log`。
- **接续**：① 若采纳 O1 → 改 `kernelTreeDescendants` 并重测 `A_pre`；② 若纳入预终止 UI → 按 §六 落到 renderer 模块12 + 单测/MDLT；③ reload 残余 2/11 running → 单独取证 fact 桶键/runId 门；④ provider/SSE/负载/深>3 层 → 需受控扰动方案另批。
- **不得**把 `A_pre` 的绝对量当作稳定常数（随核会话总数增长）；**不得**把 reload 的 ~11–13s 当作投影链时延或终止语义缺陷；**不得**据本卷选 A/B/C/D 或宣称 T3-5 闭合。

---

## 九、再次呈裁的“最小选择题”（仅在仍分叉时）

> 一句话：**先修枚举，还是先上预终止 UI，还是两者都做？**（可附加条件）

**Q（多选，但建议单选主攻）**：
- **(A) 先修 O1（子树 `/children`）**：把 `A_pre` 从 ~1.1 s 压到数十 ms，`D_abort` 约 −45%；**不改契约、风险低**；但“点击→UI”仍 ~1.5–2 s（A_stop+投影下限），人类仍会短等。
- **(B) 先上预终止 UI（§六）**：人类点击后 <100ms 有“终止中”反馈；**不改真实 D_abort、不改 f27/f39 契约（渲染层私面）**；需防伪终态。
- **(C) A+B**：先降真实耗时，再补体感（推荐组合，但需两处改动 + 回归）。
- **(D) 接受现状**：仅登记，如实按分段上报（A+D 旧口径），不动代码。

**条件**：① 是否接受为 O2 引入“停止前枚举后置/best-effort affected”的**语义取舍**（f39 affected 精度可能下降）？ 是 / 否 / 先出设计。 ② 预终止 UI 是否允许**跨进程可见**（若是，则需 f27/f39 契约 MINOR + s0601）？ 是 / 否（默认渲染层私面）。

> 本卷**不填** A/B/C/D，也不替你签收；只把“选项 → 数据后果”摊平。

---

## 十、证据索引（可复算）

| 证据 | 路径 | 内容 |
|---|---|---|
| D_abort 分解 | `test_reports/f34/w3i/f02deep2/abort_decomposition.json` | 65 样本四段 + 相关 + reload 子相位 |
| 最终统计 | `test_reports/f34/w3i/f02deep2/final_stats.json` | pooled/by_scenario/by_run p50-p95-p99/std |
| 停止前成本微基准 | `test_reports/f34/w3i/f02deep2/prestop_cost.json` | 分页 860ms vs children 31ms vs status 44ms |
| reload 样本 | `test_reports/f34/w3i/f02deep2/reload2_r*/timeline.json` | boot/reanchor/flip/state_at_anchor |
| F40 证据 | `test_reports/f34/w3i/f02deep2/{preflight,reload_batch1,reload_batch2,reload_batch3,single_parent_batch}_f40/**` | 九件（result/time_wall/preflight/cmd/stdout...） |
| 主进程日志 | `test_reports/f34/w3i/f02deep2/dev45_f02deep2_stdout.log` | P2/C1-3/帧/级联 atMs |
| 清理 | `test_reports/f34/w3i/f02deep2/cleanup.json` | ports free / shared unchanged / 23333 empty |
| 历史基线 | `test_reports/f34/w3i/f02deep/**` | 48 样本 + 旧 analysis.json |

---

*F02-DEEP2｜2026-11-09｜dev-45 offset45（共享核4096/桥8770 只读；未触23333）｜65 样本（single15/parent14/deep11/chain12/reload13）｜D_abort = A_pre 72.6% + A_guard 1.5% + A_stop 26.2% + A_persist −0.3%（1.6s ≈ 1.2s 停止前枚举）｜A_pre 机制 = 停止前整核会话表分页（860ms）vs 子树 /children（31ms）｜reload ~11.2s = boot0.3s + 重锚/应用就绪 ~9.9s + flip0.6s（非投影慢，facts 已持久化）｜tool-in-flight 由 52 样本覆盖；provider/SSE/负载/深>3 层 UNDECIDABLE｜清理 PASS、共享 owner 不变、23333 未触｜不选 A/B/C/D*
