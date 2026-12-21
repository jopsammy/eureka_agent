# F02-DEEP3 · F-02 终止链路第三轮深度剖析（全链矩阵 / D_abort / O1·O8·O9 / HTML 报告）

> **主阅读入口（2026-11-09 第四轮重构）**：`test_reports/f34/f02_report/F02_TERMINATION_REPORT.html`（整体图景）+ `ledger/F02_ROUND4_BRIEF.md`（文本同叙事版）。**本文 = 技术附录（第三轮历史批次）**：其中「O1 后 D_abort 845–925ms」为 ESTIMATE，已被 DEEP4 live 实测 350.6ms 作废；「terminalFacts 不跨 reload 持久化」结论已废弃。数字与主入口一致，但主入口优先。**技术附录链**：本文（DEEP3，前轮）↔ `F02_DEEP_DIVE_4.md`（本轮）。

> **身份**：F02-DEEP3（F-02 深度剖析组 lead，第三轮）｜2026-11-09｜dev-45（offset 45：vite 5218 / cdp 9378 / api 23378；共享核 4096(pid 21340) / 共享桥 8770(pid 7544) **只读 attach**；人类 Cherry 23333(pid 6656) **未触碰**）。
> **性质**：继承 DEEP1/DEEP2 并标注修正；实现低风险 O1/O8/O9；新增 O1 微基准；输出 HTML 报告。**不写** `public/**`、`current-note.md`、用户 `DECISION_SHEET`、23333；**未重启共享核/桥**。**不宣称 f34 完全闭合**。
> **四锚已读**：f34 `spec.md` / `topology.md` / `tasks.md` / `checklist.md` + `note.md`；`ledger/{F02_DEEP_DIVE,F02_DEEP_DIVE_2,n13_fix_brief,w5l5c_live_brief,w5l5b_si_brief,f34_tail_brief,w3i_measurement_design,second_decision_f34_t3_5}.md`；f39 / f27 终端链；U0/桥/核 abort 代码；F40 `README.md`。读取时间 2026-11-09。
> **唯一测试入口**：`test_reports/_harness/test_entry_adapter.py`（F40）。墙：case ≤120 s / whole ≤260 s（`--approved-overrun --approval-ref F02-DEEP3-O1*`）/ stall 30 s / 子进程无窗。
> **六值**：PASS / FAIL / BLOCKED / UNDECIDABLE / STALL / TIMEOUT。
> **证据根**：`test_reports/f34/w3i/f02deep3/**`；**HTML 报告**：`test_reports/f34/f02_report/F02_TERMINATION_REPORT.html`（8 张图内嵌 base64，可离线打开）。

---

## 〇、首屏结论（先给数字）

1. **`D_abort` 主导项不是核中止，而是「点击→进入停止链之前」的枚举**：73 样本口径下
   `D_abort = A_pre 72.3% + A_guard 1.6% + A_stop 26.4% + A_persist −0.3%`。
   合并正态档（n=52）：`D_abort p50 1583.3 ms = A_pre 1129.8 + A_guard 17.5 + A_stop 358.5 + A_persist(−4.0)`。
2. **机制钉死**：`kernelTreeDescendants()` → `listKernelSessionsFromKernel()` **分页扫描整张核会话表**（本机 4655 会话 / 25 页），只为在内存拼 parentID 树。成本正比于历史会话总数，与目标无关。
3. **O1 已实现并验证**：`/session/:id/children` 子树 BFS 替代全表分页。30 次微基准：
   1 后代子树 **770 → 56 ms（≈13.8×）**；8 后代子树 **834 → 176 ms（≈4.7×）**；两种目标**集合等价**（only_full / only_children 均为空）。
   另在 **65 个真实终止目标**上复测：BFS **p50 32.5 ms / p95 89.3 ms（0 失败）**。
4. **O1 对 D_abort 的效果（建模估计，非 live）**：`A_pre 1130 → 415–472 ms`（真实目标 Δ 下 ≈392 ms）；`D_abort 1583 → 869–925 ms`（真实目标 Δ 下 ≈845 ms，≈−42–47%）。**本批未跑 live post-O1 ⇒ ESTIMATE / UNDECIDABLE，不冒充绿**。
5. **total > proj**：52/52 正态样本成立。恒等式 `D_total_click = D_abort + D_record + D_proj`；`D_record −383 ms（恒负）` 只抵消一部分，净增 `1130 ms`。主导增量是 abort 段。
6. **reload 是恢复不是投影**（纠正 DEEP1）：13 次尝试、11 有翻转；`D_proj(reload) p50 11166 ms` 包含整个重载/重锚窗口。
   分解：boot 311 ms + 应用重锚/hydrate 9888 ms + flip 647 ms。**9/11 锚点时已是 terminal；2/11 仍 running（残留产品候选）**。
7. **O8/O9 已实现**：O8 预终止非终态 overlay（显式非终态、不写 terminalFacts、真实终态优先、幂等、TTL 15s）；O9 面板 open 态跨 reload 恢复。均 tsc 0；O8 store 单测 6/6。live 验证待补（UNDECIDABLE）。
8. **物理下限未变**：A_stop ~0.36 s + D_proj ~0.58 s 下界；「点击→真实终态 <300 ms」物理不可达，只能靠 O8 预终止体感。

---

## 一、全链节点矩阵（技术栈 / 同步异步 / 队列 / await / 重试 / 超时 / 必要性）

> 链路：UI 点击/意图 → 渲染层 → IPC/桥 → U0 → kernel prompt/abort → permission/tool → 子代理树 → SSE → DB → record → projection → DOM → 彻底停。几乎每跳都是跨进程异步 + 至少一次 await；主要等待源在 **主进程停止前枚举** 与 **cherry 级联确认**。

| # | 节点 | 技术栈 | 同步/异步 | 队列/合并 | 关键 await | 重试 | 超时 | 必要性 / 可否提前·并行·删除·降级 |
|---|---|---|---|---|---|---|---|---|
| 1 | 终止入口点击（开确认层） | React DOM | 同步 | — | — | — | — | 交互起点；保留 |
| 2 | 确认按钮 `t_decide` | React DOM | 同步 | — | — | — | — | 人类意图落点；不可删 |
| 3 | `NodeActionPanel.confirm` | React/TS | async IIFE | — | `await terminateNode` | UI 幂等键 | 无 | **O8：await 前同步置 pre-terminating overlay** |
| 4 | `useClusterTreeActions.terminateNode` | renderer TS | async | — | `await IPC` | — | 无 | 可加客户端超时/取消；当前无 |
| 5 | preload `clusterTerminateNode` | Electron preload | async invoke | — | Promise | — | 无 | 薄透传 |
| 6 | main IPC handler | Electron main | async | — | `await terminateClusterNode` | fail-loud | 无 | 入口校验 |
| 7a | 校验/归因/幂等 | main TS | 同步 | 幂等 cache 256 FIFO | — | 同键回放 | — | 必要 |
| 7b | 后代对枚举 | main + sqlite | async | `Promise.all` | 每后代 mapping 查询 | 单条失败跳过 | 无 | registry 腿 |
| 7c | 目标核 id 冻结 | main + sqlite | async | — | `getKernelSessionMapping` | catch→null | 无 | 必要 |
| 7d | busy 快照 | main→bridge HTTP | async | TTL 120ms + 单飞 | bridge round-trip | 失败 fail-closed | 5 s | ~36–44 ms；O4 可复用 push mirror |
| 7e | **核树后代** | main→kernel HTTP | async | BFS 队列 | BEFORE 25 页/O(N)；AFTER `/children` O(subtree) | 失败回退全表 | 30 s → 每请求 HTTP 超时 | **★O1 主攻：770–834 → 56–176 ms** |
| 7f | 子树活动快照 | main TS | 同步 | — | — | — | — | 计算 affected；O2 可后置（需裁决） |
| 7g | `stopGovernanceChild` | main TS | async | 预检去重（8s cycle） | `shouldShortCircuitTaskStopDeduped` | 预检腿 abstain | 腿 500/1500 ms | 必要；守卫/预检是安全门 |
| 7h | 目标中断 HTTP | main fetch | async | — | bridge response | 仅传输失败重试 1 次（250 ms） | 5 s | 跨进程结构性下限 |
| 7i | bridge handler | Python ThreadingHTTPServer+asyncio | 线程阻塞于 async | 每请求线程 | `_run_async` future | — | bridge 侧无 | 容量/背压面；O6 |
| 7j | bridge→kernel abort | Python httpx | async | 共享 client | kernel response | connect 失败 1 次 reanchor | connect 10 s / read 300 s | 跨进程结构性下限 |
| 7k | **核中止（t_kernel）** | Effect/TS | 异步协作式中断 | — | `cancelBackgroundJobs → Runner.cancel → cleanup` | 不重试 | tool settle 250ms/session | ★核递归取消整棵会话树；A_stop ~0.36 s |
| 7l | cherry 级联确认 | main TS | async | 子树去重/inflight | 每子 interrupt + confirm poll | 每子隔离 | 确认 50ms×40 | O3：核已递归取消，确认冗余（需证据） |
| 7m | 记录生成/发射 | main TS | async | 监听扇出 | — | — | — | record 是唯一事实源 |
| 8 | 快速终态帧 | main→SSE bus→IPC | async | 去重集 | — | — | — | N13 已接入 terminalFacts |
| 9 | renderer 终态桥接 | renderer TS | async | 同 tick 批量 dispatch | — | fail-closed 校验 | — | N13 修复点 |
| 10 | terminalFacts | renderer TS + localStorage | 同步 hydrate / 事件 | 单调幂等 | — | — | — | 持久化；reload 后可恢复（纠正 DEEP1） |
| 11 | 模块12 状态合并 | React/TS | 同步 | 2000 ms 活动宽限 | — | — | — | 终态优先门（N13） |
| 12 | DOM 终态 `t_ui` | React DOM | 同步 commit | React 批处理 | — | — | — | 观测锚点 |
| O8 | pre-terminating overlay | 模块12 renderer store | 同步置位 + TTL | 按 nodeId 幂等 | 不 await | — | TTL 15 s | 非终态；不写 terminalFacts；真实终态优先 |
| O9 | 面板 open 持久化 | renderer sessionStorage | 同步读写 | — | — | — | — | reload 恢复省 ~0.75 s；纯私面 |

---

## 二、O1：全表分页 → 子树 `/children` BFS

### 2.1 旧实现（BEFORE）

```
kernelTreeDescendants(target)
  → listKernelSessionsFromKernel()      // GET /api/session?limit=200 + cursor
  → 25 pages / 4,655 sessions (~770–834 ms)
  → build parentID map → BFS target subtree
```

### 2.2 新实现（AFTER，已落代码）

```
kernelTreeDescendants(target)
  → BFS: GET /session/{id}/children     // SQL WHERE parent_id = ?
  → O(subtree) requests (2 for leaf-ish; 9 for 8-descendant subtree)
  → on error / non-2xx / bad shape: fallback to full-table scan (fail-safe)
```

- 文件：`cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts`。
- 新增 `childrenOfKernelSession()`；`kernelTreeDescendants()` 改 children BFS；保留 `kernelTreeDescendantsViaFullList()` 作为异常回退；节点上限 5000；环保护 `seen`。
- 核端点为 `SessionPaths.children = /session/:id/children`（`Session.Info[]`，按 `parent_id` 精确查询）；无 `/children` 时回退，保证行为等价。

### 2.3 微基准（30 次 × 2 目标，F40 PASS）

| 目标 | BEFORE p50 | AFTER p50 | 加速 | Δ | 等价 |
|---|---|---|---|---|---|
| 1 后代子树（2 请求） | 770.4 ms（mean 762.9, std 36.8） | **55.7 ms**（mean 46.2, std 16.8） | **13.83×** | −714.6 ms | 1/1 集合相等 |
| 8 后代子树（9 请求） | 834.3 ms（mean 832.9, std 55.8） | **176.2 ms**（mean 177.5, std 52.4） | **4.73×** | −658.1 ms | 8/8 集合相等 |
| **65 个真实终止目标** | 770.4 ms（全表 p50） | **32.5 ms**（p95 89.3；请求 p50 1，节点 p50 0） | **≈23.7×** | **−737.9 ms** | 65/65 BFS 成功 |

- 会话表规模：4655 行 / 25 页（两次运行一致）；`busy_status_via_bridge ≈36.2 ms`。
- 红先证：判据能区分 BEFORE/AFTER（`before_p50 > after_p50`）；集合等价独立校验。

### 2.4 对 D_abort 的建模估计（ESTIMATE，非 live）

| 指标 | BEFORE p50 | AFTER 估计区间 | 说明 |
|---|---|---|---|
| A_pre | 1129.8 ms | **415.1–471.7 ms** | 减去实测 Δ（658.1–714.6 ms） |
| D_abort | 1583.3 ms | **868.6–925.2 ms** | ≈−42–45% |
| A_pre（真实目标 Δ 737.9） | 1129.8 ms | **391.9 ms** | 65 个真实目标 BFS p50 32.5 ms |
| D_abort（真实目标 Δ 737.9） | 1583.3 ms | **845.4 ms** | ESTIMATE |

> **诚实边界**：本批未起 dev-45 跑 live 终止样本，故 O1 后的真实 `A_pre`/`D_abort` 未实测，标为 `UNDECIDABLE`；上表只由微基准 Δ 建模。下一批须以 F40 + MDLT 复测。

---

## 三、D_abort 四段分解（继承 DEEP2 65 样本，pre-O1 基线）

| 子段 | 公式 | 语义 | p50 | 占 D_abort |
|---|---|---|---|---|
| `A_pre` | `P2 − t_decide` | 确认 → 进入 `stopGovernanceChild` 前（IPC + 后代 DB + busy 快照 + 全表分页 + 活动计算） | **1129.8 ms** | **72.3%** |
| `A_guard` | `C1-3 − P2` | guard / 预检去重 / 协调器 transition | 17.5 ms | 1.6% |
| `A_stop` | `kernel_abort_resp − C1-3` | coordinator → interrupt fetch → bridge → 核 abort → response | **358.5 ms** | **26.4%** |
| `A_persist` | `t_kernel − kernel_abort_resp` | 核 response → `message.completed` 落库（≈负几 ms） | −4.0 ms | −0.3% |

- 恒等式：`A_pre + A_guard + A_stop + A_persist = D_abort`（65/65，残差 0）。
- Bootstrap 95% CI：A_pre p50 [1014.6, 1298.6] ms；D_abort p50 [1434.3, 1717.3] ms；D_proj p50 [789.5, 1022.9] ms。
- 相关（65）：`A_pre~D_abort 0.951`；`A_stop~D_abort 0.691`；`A_guard~D_abort 0.404`。

### 3.1 合并正态档（n=52，排除 reload）

| 段 | p50 | p95 | p99 | std |
|---|---|---|---|---|
| D_abort | 1583.3 | 2385.5 | 2490.1 | 410.4 |
| A_pre | 1129.8 | 1725.6 | 1971.2 | 325.4 |
| A_stop | 358.5 | 646.9 | 803.0 | 146.8 |
| D_record | −383.0 | −307.6 | −298.5 | 150.9 |
| D_proj | 905.4 | 1305.3 | 1447.7 | 230.2 |
| D_total_kernel | 425.1 | 740.9 | 1030.6 | 177.7 |
| D_total_click | 2080.1 | 2986.1 | 3090.8 | 468.5 |

---

## 四、场景样本与统计

| 场景 | n | D_abort p50 | A_pre p50 | A_stop p50 | D_proj p50 | D_total_click p50 |
|---|---|---|---|---|---|---|
| single | 15 | 1176 | 852 | 315 | 691 | 1553 |
| parent | 14 | 2051 | 1403 | 625 | 1127 | 2532 |
| deep | 11 | 1425 | 1043 | 366 | 1038 | 2135 |
| chain | 12 | 1657 | 1296 | 342 | 921 | 2301 |
| reload | 13 | 1347 | 1002 | 322 | **11166** | 14270 |

- **tool-in-flight**：由全部 52 个正态样本天然覆盖（每个终止都打断在跑的 `ping` bash；`A_stop` 已含工具中断）。
- **provider 黑洞 / SSE 断连 / 机器负载 / deep>3 层**：未测 ⇒ `UNDECIDABLE`（依纪律不扰动共享面）。
- **幂等**：chain `frame_stable 8/8`；**级联彻底停**：`D_stop_spread p50 −5 ms`，deep std 1.3 ms ⇒ 深嵌不增加核停止传播延迟。

---

## 五、为什么 total > proj

恒等式：`D_total_click = D_abort + D_record + D_proj`。

- 合并正态档：`2080.1 = 1583.3 + (−383.0) + 905.4`。
- 因此 `D_total_click − D_proj = D_abort + D_record = 1130.25 ms`。
- **52/52 样本成立**；恒等式最大误差 **0.0 ms**。
- 相关：`D_abort~D_total_click 0.922`（强），`D_proj~D_total_click 0.77`，`D_abort~D_proj 0.53`。⇒ 全链快慢主要由 abort 段驱动。

> 旧 f34tail 的 `D_total = t_ui − t_kernel` 因 `D_record<0` 会小于 `D_proj`；F-02 的 `total>proj` 只在「人类点击→UI」全链口径下成立，两者定义不同、不冲突。

---

## 六、reload 长尾（纠正 DEEP1）

- 度量窗口：`D_proj(reload) = t_ui(重载后翻转) − t_record(重载前记录戳)`，包含整个重载/重锚窗口。
- 实测（n=11）：boot p50 311 ms；re-anchor/应用 hydrate p50 9888 ms；anchor→flip p50 646.8 ms；`D_proj(reload) p50 11166.4 ms`。
- **9/11 锚点时已是 terminal**；**2/11 仍 running**（残留产品候选：fact 桶键 `...:<rootSessionId>` vs `:none`，或 runId 门）。
- **DEEP1 结论「terminalFacts 不跨 reload 持久化」已废弃**：facts 写 localStorage+sessionStorage 并在模块加载同步 hydrate。长尾是 **重载恢复/重锚** 面（f27/模块12/f39），不是终止语义缺陷。

---

## 七、O8 / O9 实现状态

### 7.1 O8 预终止非终态 overlay（已实现）

- 文件：`modules/模块12_集群树可视化/src/view/preTerminationOverlay.ts`（store）、`NodeActionPanel.tsx`（mark/clear + TTL）、`ClusterTreeNode.tsx`（`data-pre-terminating` / `data-terminate-request-id` / 「终止中…」徽标）。
- 状态机：`idle → pre_terminating →(真实终态)→ settled_terminal`；失败 → `terminate_failed` 回 running；TTL → `terminate_unconfirmed`；runId 变化 → `idle`。
- 不变量：**不写 `data-state=cancelled/failed`、不写 terminalFacts、不算已终止**；真实终态永远优先；按 `nodeId`/requestId 幂等；TTL 15 s。
- 验证：模块12 `tsc --noEmit` RC0；store 单测 **6/6**（幂等 / 新请求替换 / clear / TTL / 订阅 / 反事实「overlay≠终态」）。
- live：`UNDECIDABLE`（本批未跑）。

### 7.2 O9 reload 面板 open 持久化（已实现 landable part）

- 文件：`cherry-studio-v1.9/src/renderer/src/pages/agents/components/ClusterTreeTrigger.tsx`。
- `open` 初值从 `sessionStorage['eureka.cluster.panel.open']` 恢复；toggle/close 持久化；异常/SSR fail-safe 回默认 false。
- 效果：reload 后若面板此前打开则直接恢复，省去 `ensure_panel_open` ≈0.74–0.82 s。
- 未做：2/11 reload running 的 fact 桶键/runId 门修复（需单独取证，风险中）。

---

## 八、优化矩阵

| # | 节点 | 状态 | 收益 | 风险 | 验证 |
|---|---|---|---|---|---|
| O1 | 7e 全表分页 | **已实现** | A_pre −0.66–0.71 s；D_abort 估计 −42–45% | 低（异常回退全表） | 30×2 微基准 + 集合等价 + tsc 0 |
| O2 | 停止前枚举后置/并行 | 只分析（需裁决） | D_abort 接近 A_stop | 中高（affected 变 best-effort） | 需 s0601 + affected 回归 |
| O3 | cherry 级联确认削减 | 只分析 | A_cascade ~1.36 s → 更快记录/UI | 中（affected 精度） | MDLT D_record/D_proj |
| O4 | busy 复用 push mirror | 只分析 | ~36–44 ms | 低 | 单测 + live |
| O5 | 核 tool settle 缩短 | 只分析（核侧） | 削 A_stop 一部分 | 中（工具结果丢失） | 核测试 + 真核探针 |
| O6 | bridge interrupt 固定开销 | 物理下限 | 数十 ms | 跨进程结构 | 容量基准 |
| O7 | 投影 React commit | 已知（N13 已压） | 小幅（近 578 ms 下限） | — | renderer 计时 |
| O8 | 预终止非终态 UI | **已实现** | 人类可感 <100 ms；不改真实 D_abort | 低 | store 6/6 + tsc 0；live 待测 |
| O9 | reload 面板 open 持久化 | **已实现（landable）** | reload −~0.75 s | 低 | tsc 0；live 待测 |
| — | reload fact 桶/runId 回退 | 定位（2/11） | 消除 running 回退 | 中 | reload ≥10 + 桶键审计 |

---

## 九、物理下限

| 段 | 下界/区间 | 可调性 | 结论 |
|---|---|---|---|
| D_click | 26–197 ms（自动） | 人类段不属系统 | 无可观收益 |
| A_stop | p50 358.5 ms | 渲染层不可调 | 跨进程结构性下限 |
| D_record | −383 ms（恒负） | 不构成瓶颈 | 记录落戳早于核 DB |
| D_proj | 下界 ≈578 ms，p50 905 ms | N13 已压近下限 | <300 ms 不可达（除非改语义） |
| D_total_kernel | p50 425 ms | 投影近下限 | 旧 N13 线基本 ≤1 s |
| D_total_click | p50 2080 ms；O1 后估计 ~1.4 s | 由 A_pre/A_stop/D_proj 共同决定 | <300 ms 物理不可达 |

**一句话**：核取消本身不慢（A_stop ~0.36 s）；慢在「停止前点名」（A_pre ~1.13 s）与跨进程投影（D_proj ~0.9 s）。O1 能砍掉点名，O8 能把「正在拉闸」先给人看，但不能让真实终态瞬间出现。

---

## 十、仍不可判项 / 下一步

1. **live post-O1 D_abort**：`UNDECIDABLE`（本批未跑）。下一步：起 dev-45（F40 preflight），single/parent/deep/chain 各 ≥10，重测 A_pre/D_abort。
2. **O8/O9 live**：需 MDLT 断言 `data-pre-terminating=true`（<300 ms）→ 终态清除；IPC 失败→回 running；reload 后 overlay 不持久化；面板 open 恢复。
3. **2/11 reload running**：fact 桶键/runId 门单独取证。
4. **provider 黑洞 / SSE 断连 / 机器负载 / deep>3 层**：需受控扰动，未测。
5. **O2/O3**：语义取舍，需人类裁决与 affected 精度证据。
6. **A_stop 内部**（abort RPC 发出 vs 取消生效）：未单独插桩，精确下限未钉死。

---

## 十一、证据索引

| 证据 | 路径 | 内容 |
|---|---|---|
| D_abort 分解 | `test_reports/f34/w3i/f02deep2/abort_decomposition.json` | 65 样本四段 + 相关 + reload 子相位 |
| 最终统计 | `test_reports/f34/w3i/f02deep2/final_stats.json` | p50/p95/p99/std（继承） |
| O1 微基准（1 后代） | `test_reports/f34/w3i/f02deep3/o1_benchmark.json` | 30 次 before/after + 等价 |
| O1 微基准（8 后代） | `test_reports/f34/w3i/f02deep3/o1_benchmark_subtree8.json` | 30 次 before/after + 等价 |
| 汇总分析 | `test_reports/f34/w3i/f02deep3/deep3_analysis.json` | 合并统计 / CI / 建模估计 |
| F40 证据 | `test_reports/f34/w3i/f02deep3/o1_f40*/**` | 九件齐全 |
| 图表 | `test_reports/f34/f02_report/charts/*.png` | 8 张 |
| HTML 报告 | `test_reports/f34/f02_report/F02_TERMINATION_REPORT.html` | 离线可开（图内嵌 base64） |
| 探针 | `test_reports/f34/w3i/f02deep3/probe_o1_children.py` | 代码级墙 + 只读 |
| 变更档 | `.trae/documents/20261109_模块0_F02终止链路优化O1O8O9.md` | rules-6 |

---

## 十二、结论修订表（DEEP1 → DEEP2 → DEEP3）

| 来源 | 旧结论 | 修正 / 最新结论 |
|---|---|---|
| DEEP1 | reload 长尾 = terminalFacts 不跨 reload 持久化 → 投影恢复慢 | **已修正**：facts 持久化并同步 hydrate；9/11 锚点时已 terminal。长尾 = boot 0.31 s + 应用重锚/hydrate ~9.9 s + flip 0.65 s。 |
| DEEP1 | 终止传播演出可能需要 | **已修正**：D_stop_spread p50 −5 ms（deep std 1.3 ms）；核递归取消使后代与目标同刻停；无需传播演出。 |
| DEEP1 | reload D_proj ≈12.9 s 当作投影时延 | **已修正**：包含整个重载/重锚窗口，不是投影链时延；不得当稳态外推。 |
| DEEP2 | A_pre 主导（~72%）= 停止前整核会话表分页 | **保留并强化**：65 样本跨 2 实例/3 批次稳定 71–73%；O1 微基准 30×2 复现并给出集合等价。 |
| DEEP2 | 核自身慢 | **已否定**：A_bridge_kernel ≈ −1 ms；A_stop p50 ~0.36 s。 |
| DEEP2 | 可优化杠杆排序 | **保留**：O1 已实现；O2/O3 仍需裁决/证据。 |
| DEEP3（本批） | — | O1 已实现并微基准验证；O8/O9 已实现；live post-O1 仍 UNDECIDABLE；f34 不宣称完全闭合。 |

---

## 十三、三段交接（rules-5）

### (1) 工程过程
读齐四锚 + DEEP1/DEEP2 + n13/w5l5c + f39/f27 终端链 + U0/桥/核 abort + F40 → 写变更档 → 实现 O1（children BFS + 回退）→ 实现 O8（overlay store + NodeActionPanel/ClusterTreeNode）→ 实现 O9（panel open 持久化）→ 模块12/cherry 双端 typecheck RC0 → O8 单测 6/6 → 编写 O1 微基准（30×2，F40 PASS，集合等价）→ 汇总分析（65 样本 + CI + 建模）→ 8 张图 → HTML 报告 → 本简报。

### (2) 交接状态（三值）

| 项 | 三值 |
|---|---|
| 全链节点矩阵（技术栈/sync-async/queue/await/retry/timeout/必要性） | **已闭合** |
| D_abort 四段分解（65 样本，pre-O1） | **已闭合（A_pre 主导 ~72%）** |
| O1 实现（children BFS + 回退） | **已闭合（代码 + tsc 0）** |
| O1 微基准（30×2，集合等价） | **已取得（F40 PASS）** |
| O1 live post-O1 D_abort | **UNDECIDABLE（本批未跑）** |
| O8 实现 + store 单测 | **已闭合（tsc 0；6/6）** |
| O8 live | **UNDECIDABLE（未跑）** |
| O9 landable part | **已闭合（tsc 0）** |
| O9 live / 2/11 running 修复 | **UNDECIDABLE / 未做** |
| reload ≥10 重尾 | **继承 DEEP2（13 尝试；9 terminal + 2 running）** |
| tool-in-flight 重尾 | **继承（52 正态样本覆盖）** |
| provider/SSE/负载/深>3 层 | **UNDECIDABLE（未测）** |
| HTML 报告 / 图表 | **已闭合（8 图内嵌）** |
| A/B/C/D 式裁决 | **未选（本组不选，呈裁）** |
| f34 完全闭合 | **未宣称** |

### (3) 最终结果 / 接续入口

- **产物**：本文件；`test_reports/f34/w3i/f02deep3/{probe_o1_children.py, analyze_deep3.py, make_charts.py, make_report.py, o1_benchmark*.json, deep3_analysis.json, o1_f40*/**}`；`test_reports/f34/f02_report/{F02_TERMINATION_REPORT.html, charts/*.png}`；变更档。
- **接续**：① live post-O1 复测（F40 + MDLT，各场景 ≥10）；② O8/O9 live 断言；③ 2/11 reload running 取证；④ O2/O3 需人类裁决；⑤ provider/SSE/负载/深>3 层另批受控扰动。
- **不得**把 O1 后 D_abort 的建模估计当实测绿；**不得**把 reload 的 11.2 s 当投影链时延；**不得**据本卷宣称 f34 完全闭合。

---

*F02-DEEP3｜2026-11-09｜dev-45 offset45（共享核4096/桥8770 只读；23333 未触）｜65 样本 D_abort = A_pre 72.3% + A_guard 1.6% + A_stop 26.4% + A_persist −0.3%（pre-O1）｜O1 微基准 30×2：770→56ms / 834→176ms，集合等价｜O1 后 D_abort 建模 869–925ms（ESTIMATE）｜total>proj 52/52｜reload 恢复长尾 9 terminal + 2 running｜O8/O9 已实现，live UNDECIDABLE｜8 图 HTML 报告｜不宣称 f34 完全闭合*
