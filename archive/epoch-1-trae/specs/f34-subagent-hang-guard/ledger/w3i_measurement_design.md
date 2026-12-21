# W3-I · T3-5 / N6 / N13 测量设计与 2G/N7 验证准备

> **身份**：W3-I（测量/验证设计叶）｜2026-11-08｜**静态设计，未跑 live、未起 dev、未注入、未改产品码 / current-note / public / 用户 DECISION_SHEET**。
> **输入**（必读，已读）：`s5-finalization/ledger/decision_reconciliation/{DECISION_ALIGNMENT,S5_REPLAN_v2,volume_01_alignment}.md`；`s5-finalization/ledger/branch_gap_audit.md`；f34 四锚（`spec.md` 全文 / `topology.md` 全文 / `tasks.md` 主体 / `checklist.md` 关键判据段）+ `ledger/{s_b2_package,s_b6_t1t8_brief}.md`；f27/f39 终止/投影材料（f34 `ledger/v3/{f27_iface,eng_terminate}.md`、f39 `w0/{W0-C3_projection_design,root_terminal_record.draft.schema,subagent_state.draft.schema}.json/md`、f39 `ledger/w1_closure_ledger.md`）；`test_reports/f24gb/channelA/static/final/vgb2_dossier_20261107.md §二`；`test_reports/f34/w1/T3-5_ROOT_CAUSE.md` + `t3_5_terminal_events_strict.json`。
> **四锚已读记录**：`spec.md`（全文 305 行）、`topology.md`（全文 218 行）、`tasks.md`（主体至 §十九）、`checklist.md`（§一/§二/§三/§十/§十二/§十三/§十四/§十七/§十八 等关键判据段）。读取时间 2026-11-08。
> **性质**：**设计 + 验证准备，不是测量结果**。本文件不宣称任何测量通过、不宣称 f34/f39 闭合、不宣称 2G 获准。`PASS/FAIL/BLOCKED/UNDECIDABLE/STALL/TIMEOUT` 六值只用于未来实测；本文件不产生任何红/绿。
> **写面**：本文件 + `f34/ledger/gn004_2g_request.md` + `test_reports/f34/w3i/probe_w3i_async_termination.py`（骨架，未执行）+ f39 ledger append。

---

## 〇、首屏结论

1. **N6 的「guard」不是泛指权限闸门，而是特指 f34 无响应仲裁器（G1 `f34_eureka_guard.py`，G2 `f34_hang_guard.py` 同判据）产生的事件面**；系统里另有 ≥11 类同名/近名 guard（权限、核看护、桥看护、B7、资源、UI 状态等），必须按「入口/触发链/产物」逐一区分，否则「guard 驱动」无法落地。见 §一。
2. **T3-5/N13 的测量对象是三段时延**：`decision→kernel`（abort 生效）、`kernel→record`（守卫确认落 record）、`record→UI`（投影到达），并给出总时延 `kernel→UI` 与幂等性。**<300ms 是对总长尾的「人类无感」目标；>1s 是 N13 的缺陷线；300ms–1s 是必须显式上报的可感区间**。见 §二.3。
3. **现有 f34 guard-subtree 样本已给出关键实测锚点**：`kernel→record` ≈ **+302 / +303 / +350ms**（`t3_5_terminal_events_strict.json` 三会话逐条 `confirmedAt − kernel_part.confirmedAt`）——已贴/超 300ms 线；`record→UI` 是主要未知（node-scope 样本曾 2.5min 仍 running，属 N13 缺陷信号）。测量必须**分段归因，不得把两段混成一个「guard 慢」**。
4. **预终止态**只在「技术幂等已到尽头」时允许，且必须显式、人类可感知、**不得伪装终态**；测量必须能判「pre 出现 / pre 非终态 / pre→终态有界」。
5. **2G/A1-02**：现证据表明冷构建「巧压 1536」**未成立**（最好 1537.9MB，差 ~1.9MB；有效子进程预算差 ~2.1MB）。本叶只给 GN-004 的验证问题与候选判据，**不自行批准 2G**；详见 `gn004_2g_request.md`。
6. **N7** 的「已终止后代终态帧」由 **f27/cherry + f39 投影**承接，**不作 f34 闭合门**；接口与验收见 §四。

---

## 一、N6 展开：系统里的「guard」到底指什么

### 1.1 为什么必须先消歧

N6 的原话是「本系统有这么多的 guard，无法知道具体是指什么」。这是**真实歧义**，不是措辞问题：本仓至少有四类东西都叫 guard——

- **仲裁 guard**：f34 无响应仲裁器（判「无活动」→ 终止），产 `arbitration/terminated`、`guard/failed/arbitrated`；
- **权限 guard**：治理三族 + 工具 permission 闸门（判 allow/deny/ask），产 U1 permission 事件；
- **生命周期 guard**：核看护 / 桥看护 / B7 看护（判存活、重启、quiesce）；
- **资源 / 状态 guard**：测试资源门、UI 状态投影守卫（判 RSS/avail、状态合法性）。

N6 的「guard 驱动 vs UI node 驱动」**只对第一类成立**。其余三类若被误当成 N6 的「guard」，会得出互相矛盾的结论。

### 1.2 Guard 全量清单（入口 / 触发链 / 产物）

> 说明：以下为**静态清点**（只读代码/文档路径），行号为文档既有引用或文件定位，不保证与未来代码逐字一致；执行时以运行期为准。

| # | Guard（类） | 层 / 文件入口 | 触发链（要点） | 产物（观测面） | 与 N6 关系 |
|---|---|---|---|---|---|
| **G1** | **f34-E eureka 无响应仲裁器** | eureka 运行时；`modules/模块0_核适配层/f34_eureka_guard.py`；事件落 `test_reports/f34/f34e/` | 作用域 = `agent=="eureka"` 根 + 整棵子树 → 活动注册表（核 SSE 主 / 桥 SSE 备 / DB 兜底；白名单 `message.part.delta` / `session.next.tool.progress` 等）→ `arbitrable = busy && !awaiting_human && known && now-lastActivity ≥ window && tree-lastActivity ≥ window` → 取 **deepest eligible** → Cherry 主行动 `terminateClusterNode`（sidecar/loopback）或降级核直连 `abort`（subtree）→ 确认 idle → 结构化 terminal 投影（`guard/failed/arbitrated`）→ 根起搏（上限 42） | `arbitration/terminated`、`parent_notification_skipped`、`main_action_attempt/ok/fallback`、`guard/failed/arbitrated`、TerminalRecord / RootTerminalRecord | **N6 的正解**：1a「guard 驱动」= G1 事件面 |
| **G2** | **f34-D 本工程侧无响应仲裁器** | 本工程 dev 执行面；`f34_hang_guard.py` + `f34_hang_guard_standalone.py` | 与 G1 同判据族；只监控本工程 dev 会话；`terminate`（subtree）+ 确认 + 降级；根起搏显式 `unsupported` | guard 事件 JSONL、`cancelReason`、`n7_audit` | 同判据族，但**不进 eureka 集群树**；N6 若说「guard 事件」通常指 G1，G2 仅同构参照 |
| **G3** | **f34 T3 判定口径（纯函数）** | `f34_t3_criteria.py` | 消费 guard/kernel/projection 三面证据：T3-1 目标子树逐层（每层 ≥2 证据）、T3-2 `delivered=true` + 零裸父 + 零 fallback、T3-4 `guard/failed/arbitrated` + `mismatch=false`、T3-5 后代 `terminal_events` 覆盖 | `criteria.*` | **判据层，不是 guard 动作**；N6 的 1a/1b 是「用哪一面喂 G3」 |
| **G4** | **根终止记录守卫** | cherry 主进程；`EurekaAgentService.ts`（`assertGuardRootArbitration` / `isGuardRootArbitration`）；契约 `public/schema/subagent/root_terminal_record.schema.json` | `driver=guard + actor=target + registered + parentSessionId=null` → RootTerminalRecord；human 根自终止 FORBIDDEN；`scope=root` | `RootTerminalRecord`（frameId/state/cause/affected…） | 终止语义守卫；N6 的 guard 1a 最终落到它的 record |
| **G5** | **f36 共享核看护** | `kernel_guardian.py` | lease 唯一写方 → canonical 4096 优先 → 所有权谓词（ours/foreign/non-kernel/undecidable，fail-closed）→ 回退口 4096..4115 → 有界重试 `[0,2,5,10,30]→300s×37` → quiesce → 周期二核检测 | `kernel_instance.json` lease、anomaly 事件 | 生命周期 guard；**不是终止判据** |
| **G6** | **桥进程守护** | 根 `bridge_guardian.py` | poll 桥退出 → 采归因锚 → 退避重拉 → 15s `/healthz` 探活 → 连续 5 次失败 QUIESCED 熔断 → 稳定 300s 清零 | `bridge_stderr.log`、respawn 事件 | 生命周期 guard；影响 N13 的「桥卡死」场景，但不是 N6 的 guard 事件 |
| **G7** | **B7 桥看护/健康** | `u0_http_bridge.py`（`/healthz`、`bridgeCounters`）+ `b7_worker.py`/`b7_readmodel.py`/`b7_protocol.py`；测试 `test_u0_b7_guard_*` | worker 归属（bridge/guard/off）→ outbox 提交 → healthz 增量计数（accepted/rejected/queueDepth/workerBusy/listenBacklog） | `bridgeCounters`、B7 事件 | 观测/存活 guard；与 N13 的「桥面故障」相关 |
| **G8** | **U0 子会话协同协议闸门** | `u0_subagent_signal.py` | 请示路由（`default_route` + L3 覆盖）→ `escalate` 逐层 → `routeTrace` 逐位一致（否则 fail-loud）→ 回传 `resolve_delivery` → 治理族嵌套预算 → 长尾聚合/`blocked` 超时（禁静默悬挂） | SignalEnvelope / DecisionEnvelope | 治理信号 guard；**不是终止 guard** |
| **G9** | **HSG 四边界观测器** | `u0_hsg_signal.py` | `session_start` / `session_resume` / `pre_closure` / `pre_high_risk` → module13 `signal_api.push`，fail-closed | HSG 卡片 | 观测 guard；与终止无直接关系 |
| **G10** | **权限/治理 guard（三族 + rules）** | `.eureka/agents`、`madoka_*`、工具 permission 求值路径 | 工具调用 → permission 评估 → `deny/allow/ask` → 拒绝经 `CorrectedError.feedback` / `tool.failed`；受保护资源走 `governance_submit` | U1 `permission_裁决`、核 `permission` 表 | **另一义**；N6 若被误读成它，会完全走错 |
| **G11** | **资源护栏** | F40 `test_reports/_harness/test_entry_adapter.py`（`--rss-limit-mb` / `--avail-floor-mb`）；guard 内 `resource_guard_stop` | preflight 资源门 → watchdog 周期采样 → 超限 kill + `BLOCKED(resource)` | `resources.json`、`BLOCKED(resource)` | 测试/装置 guard；测量本身也要过它 |
| **G12** | **UI/状态 guard** | `modules/模块9_IDE协同面/.../fileViewGuard.ts`；f39/f27 `deriveNodeActivity` / `terminalFacts` runId 门；`subagentState` 转移表 | 文件视图守卫；run 状态机合法转移；terminal fact 的 `runId`/`runStartedAt` 有效性门 | DOM `data-state` / `data-cluster-terminated` / `data-node-activity`、terminal fact | **N6 的 1b「UI node 驱动」直接落在这一层** |

### 1.3 N6 的两个选项，用可测量语言重述

- **1a（guard 驱动）**：T3-5 的后代终态判据以 **G1 的终端记录/事件** 为准（`guard_main_action_record` / `arbitration/terminated` / `kernel_terminal`），不要求 renderer DOM 在窗口内出现终态。与 T3-1/T3-2 自洽（二者本就依赖 guard 事件）。
- **1b（UI node 驱动）**：保留 UI 单节点驱动，但把后代判据从「DOM 必须出现 terminal」改为「**核执行终止**」（assistant message 有 error/completed 或确认窗内 idle），不要求 renderer terminal 覆盖。
- **共性**：两者都承认「核执行终止」为真相；差异只在**观测面**（guard 事件 vs UI DOM）与**责任归属**（f34 vs f27/cherry）。N6 的展开结论：**「guard」= G1**；1a/1b 都可用本文件的测量区分，不需要在测量前锁定。

### 1.4 一句话给人类

> N6 里的 guard = **f34-E eureka 无响应仲裁器（G1）**；它产 `arbitration/terminated` 与 `guard/failed/arbitrated`。系统里其余 guard（权限/核/桥/B7/资源/UI 状态）是不同层的东西，不参与 T3-5 的「驱动源」选择。

---

## 二、T3-5 / N13 三档测量设计

### 2.1 测量问题

1. 「核终止真相」到「UI 投影终态」的滞后有多大？长尾是多少？
2. 滞后主要发生在哪一段：`decision→kernel` / `kernel→record` / `record→ui`？
3. 重复终止 / 重复投影 / reload 后，终态是否幂等收敛？
4. 若技术幂等已到尽头，是否需要一个显式的「预终止」态？它是否被伪装成终态？
5. 一段式的「guard 慢」是否其实是**驱动源错配**（node-scope 驱动 subtree 判据）造成的假红？

### 2.2 三个时钟与指标定义

对每个目标会话 `s`：

| 符号 | 含义 | 权威取法 |
|---|---|---|
| `t_decide(s)` | 终止决策时刻 | G1 首个 `action=terminate` 的仲裁事件 `atMs`；人驱则取 UI/IPC 请求时刻 |
| `t_kernel(s)` | 核执行终止真相 | 核 sqlite `message.time.completed`（assistant `MessageAbortedError`）/ `event` 末条 `message.updated` / `/session/status` 确认 idle；**以 DB 时间为准** |
| `t_record(s)` | 终止记录确认时刻 | TerminalRecord / RootTerminalRecord `confirmedAt`（ISO）；或 guard 账本 `arbitration.confirmedAt` |
| `t_ui(s)` | UI 投影终态时刻 | renderer `terminalFacts` 的 `receivedAt`（首选）；或 CDP MutationObserver 首次观测到该节点 `data-cluster-terminated=true` / `data-state ∈ {failed,cancelled}` 的 `Date.now()` |

派生指标：

- `D_abort = t_kernel − t_decide`（终止动作生效）
- `D_record = t_record − t_kernel`（守卫确认/落 record）
- `D_proj = t_ui − t_record`（记录→投影）
- `D_total = t_ui − t_kernel`（**T3-5 用户可感主指标**）
- `D_reload_render`（reload 后从节点首次渲染到显示终态的时延，单独口径）

> 时钟域：单机假设 `Date.now()` / ISO 同源；UI 侧记录 `performance.timeOrigin + performance.now()` 并换算为 epoch；探针记录每次观测的 `Date.now()`，若出现 >1s 的回跳判器械异常（见 §二.8）。跨机场景不适用本设计。

### 2.3 判定阈值（三值 + 可感区）

| 指标 | PASS | OBSERVABLE（必须上报，不判缺陷） | DEFECT（N13） | UNDECIDABLE |
|---|---|---|---|---|
| `D_total`（主） | `max < 300ms` 且长尾样本齐全 | `300ms ≤ max < 1000ms` | `max ≥ 1000ms`（>秒级 = 非幂等缺陷信号） | UI 观测未建立（自检不过）或样本不足 |
| `D_record` | `max < 300ms` | `300ms ≤ max < 1000ms` | `max ≥ 1000ms` | record 缺失且非「已确认无 record」 |
| `D_abort` | 只作归因，不单独判红 | — | — | — |
| `D_proj` | `max < 300ms` | `300ms ≤ max < 1000ms` | `max ≥ 1000ms` | — |

**关键纪律**：
- 不得把 `D_record` 与 `D_proj` 混成一个 `D_total` 后只报总数——必须**分段归因**（否则无法判断是 guard 慢还是投影慢）。
- `>300ms 但 <1s` 不是缺陷，但**违反原则 2 的「人类无感」目标**，必须显式登记为 OBSERVABLE，并进入「是否需要预终止态」的讨论；不得静默放过。
- `t_ui` 缺失时：只有「核终止存在 + record 存在 + UI 观察器已安装 + 目标锚点命中 >0」才可判 DEFECT；否则 UNDECIDABLE。
- 现有 `t3_5_terminal_events_strict.json` 的 `D_record` 已贴线（+302/+303/+350ms），应作为**设计输入**，不是历史绿证。

### 2.4 三档测量矩阵

> 每档 = 一个或多个 F40 case；单 case ≤120s，整轮 ≤300s（§4.16 单次 ≤5min）。样本数按「能落在墙内」切分，**不靠减少样本伪装达标**。

#### 档 1 · 一般（general）

| 维度 | 设计 |
|---|---|
| 拓扑 | root → A（叶，可静默）；可加 B（健康叶）作对照；depth 1–2 |
| 驱动 | G1 guard 自动仲裁静默叶（1a 正本）；另设一条**人驱 node-scope** 作 N7/1b 对照 |
| 刺激 | 正常 SSE / 正常 provider / 无额外负载 |
| 样本 | ≥5 独立 run × 每 run 1–2 目标 = **≥10 个 (s, timeline)** |
| 断言 | `D_total`、`D_record`、`D_proj` 各样本；幂等重放 3×；无重复 UI 终态帧 |

#### 档 2 · 极端（extreme）

| 维度 | 设计 |
|---|---|
| 拓扑 | depth 3–5；多分支（root→A→B→C + sibling D）；父等待子（waiting_children）；blocked 后代（awaiting_human）；多叶同时静默（测 deepest-first 级联） |
| 驱动 | G1 guard deepest-first 级联；并发人驱 + guard 并发终止同一会话（幂等/优先级） |
| 刺激 | 慢 provider（受控）、长工具、并发多目标、host 中度负载 |
| 样本 | ≥10 个 (s, timeline)，覆盖 depth3/depth5、fanout2/fanout4、blocked、concurrent 各 ≥2 |
| 断言 | 逐层 `D_*`；最深优先序；不误伤健康分支；并发终止 `frameId`/`idempotencyKey` 稳定；`duplicate_records=0` |

#### 档 3 · 重尾（heavy-tail）

| 维度 | 设计 |
|---|---|
| 拓扑 | 同档 2 的复杂树，或单目标 + 大 fanout；注入装置级扰动 |
| 刺激（每类 ≥2 样本） | ① 稀疏 SSE 心跳（tick 5000ms / stale 边界）；② SSE 短暂断连→重连；③ DB 兜底接管；④ provider 黑洞（受控上游不响应）；⑤ 机器负载（受控）；⑥ 终止过程中 reload（投影恢复）；⑦ 快速连续重复终止 |
| 样本 | 每类刺激 ≥2 → **≥14 个 (s, timeline)** |
| 断言 | `max(D_total)` 长尾；`activityUnknown` 不得被写成 idle/终态；reload 后 `D_reload_render`；幂等（重复/重连/reload 不产生重复或回退）；预终止态（若出现）显式且非终态 |
| 意义 | 这是 N13「>秒级 = 缺陷」的**主要发现面**；也是最可能需要「预终止态」的档 |

### 2.5 采样方法

1. **事件驱动观测，不用固定轮询**：UI 侧在终止前通过 CDP 注入 MutationObserver + `terminalFacts` 订阅，记录首次终态出现的精确时间；核/guard 侧事后读 DB/JSONL 的既有时间戳。避免 ≤100ms 轮询把 <300ms 抹平。
2. **单时钟换算**：采集 `performance.timeOrigin`、`Date.now()`、各面时间戳；统一换算 epoch ms；记录换算公式与误差上界（单机 ≈ 0–2ms）。
3. **逐目标配对**：`(t_kernel, t_record, t_ui)` 必须按同一 `sessionId`（核 id）配对；cherry id ↔ 核 id 用 `f34_session_mapping` / 既有 resolver；映射失败 → `UNDECIDABLE`（不得丢样本）。
4. **样本量**：按 §2.4；长尾判定至少要求档 3 的 max 样本数 ≥14（不足则报 `UNDECIDABLE(样本不足)`，不报绿）。
5. **重复性**：每档至少一次复跑（同一脚本、同一参数）验证可重复；复跑不一致 → 登记 D-T4（负载敏感）并升级样本量。

### 2.6 幂等性测量

- **重放 record**：同一 `(sessionId, runId)` 的 terminal record 投递 3×；断言 record store `put` 返回既有（append-only），UI 不产生第二个终态帧，状态不回退。
- **重复终止 IPC**：同一目标连续 3 次 terminate；断言 `idempotencyKey` 稳定、`frameId` 同值、第二次起只观察不重复 abort（以第一次受理为准）。
- **reload 恢复**：终止后 reload 页面；断言终态由 `terminalFacts` runId 门恢复，`D_reload_render` 记录；旧 run 的 fact 不得压制新 run。
- **判据**：`duplicate_records=0`、`state_flip_count=0`、`duplicate_ui_terminal_frames=0`、`D_reload_render` 按 §2.3 分类。任一不满足 → 该档幂等 FAIL（有自检前提）。

### 2.7 预终止态测量（principle 3）

**允许条件**：充分证明技术幂等已到尽头（例如重尾档的 `D_total` 长尾仍 >1s 且无工程手段可压），才允许一个**显式的「预终止」态**。

测量必须验证：

| 检查 | 判据 |
|---|---|
| 显式出现 | 存在可机判的 `pre_terminating` / `arbitrating`（非终态）观测 |
| 非终态 | 该状态下 `state ∉ {succeeded, failed, cancelled, unknown}`，UI 文案/徽标不显示「已终止」 |
| 人类可感知 | UI 有明确指示（徽标/文案），不「呆」不静默 |
| 有界收敛 | `pre_to_terminal` ≤ 预声明 deadline（默认 1500ms，须在 spec/checklist 显式登记；>deadline 视为缺陷或再评估） |
| 不得伪造 | 不得用预终止态替代真实的 `D_total` 指标；两者分开记录 |

> 预终止态**不是免死金牌**：它允许「人类知道还没终止」，但不允许「UI 假装已终止」，也不允许无限悬挂。

### 2.8 红先证（每个判据都要能红）

对每个**判定函数**（`judge_timeline` / `judge_idempotency` / `judge_preterminate`）做两跑：

- **RED（反事实）**：喂入必定不满足的合成时间线（如 `D_total=1500ms`、`duplicate_records=1`、`pre_state` 显示为终态），断言判定函数**必须**给出 DEFECT/FAIL，若给出 PASS 则 `AssertionError`。
- **GREEN（正向）**：喂入满足的合成时间线（如 `D_total=120ms`、`duplicate=0`），断言 PASS。
- **器械假红/假绿防护**：还要故意把 `t_ui` 置空，验证判定函数返回 `UNDECIDABLE` 而非 PASS（证明「缺失」与「确认无」不同形）。
- 记录 `red_raised=true` / `green_passed=true`；任一不成立 → 判定函数不可用于实测。

### 2.9 器械自检（观测动作确实发生）

每案报结论前必须提交自检证据：

| 面 | 自检项 | 不成立时 |
|---|---|---|
| 核 | 目标会话存在；末条 message/event 为终止/abort；查询计数 >0 | `UNDECIDABLE` |
| guard | 事件 JSONL 含目标 `arbitration/terminated` 或 record；`confirmedAt` 非空；事件计数 >0 | `UNDECIDABLE` |
| UI | `window.__w3i_obs` 已安装；`[data-cluster-node="<id>"]` querySelector 命中 >0；mutation 计数 >0 | `UNDECIDABLE`（**不得报渲染缺陷**） |
| 进程 | guard PID / kernel owner / probe PID 与预期一致；端口 owner 去重核对 | `UNDECIDABLE` / `BLOCKED` |
| 时钟 | `time_origin` 已取；两次 `Date.now()` 无 >1s 回跳 | `UNDECIDABLE` |
| 资源 | preflight avail ≥6144MB；adapter RSS <1024MB | `BLOCKED(resource)` |

### 2.10 F40 唯一入口与时间墙

**唯一入口**：`test_reports/_harness/test_entry_adapter.py`（F40）。参数默认：`--case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30`。

命令模板（**本叶不执行**，供 W5-L5）：

```powershell
# 档 1（general）
python test_reports/_harness/test_entry_adapter.py ^
  --script test_reports/f34/w3i/probe_w3i_async_termination.py ^
  --script-arg --tier --script-arg general ^
  --script-arg --out-dir --script-arg test_reports/f34/w3i/general/<run_id> ^
  --case-timeout-s 120 --whole-timeout-s 300 ^
  --evidence-dir test_reports/f34/w3i/general/<run_id>/f40

# 档 2（extreme）/ 档 3（heavy_tail）同构；档 3 按刺激分 case，每 case ≤120s，整轮 ≤300s
```

- 若确需 >300s：必须 `--approved-overrun --approval-ref`（>120≤300）或 `--human-approved`（>300）且**跑前**取得该轮人类授权；本设计**不预设** >300s。
- 代码级墙：脚本内 `time.monotonic()` deadline + stall + `finally` 清理；外部 shell 只作第二层。
- 资源：单 dev 窗口（offset 领用）；共享核 4096 / 桥 8770 只读 attach；不并存 2 套 dev；不重启共享面。

### 2.11 证据落点

```
test_reports/f34/w3i/<tier>/<run_id>/
  timeline.json          # 每目标 (t_decide,t_kernel,t_record,t_ui) + 派生 D_*
  judge.json             # 三档判定 + 长尾 + 分段归因
  idempotency.json       # 重复终止/重放/reload
  preterminate.json      # 预终止态（若出现）
  red_first.json         # RED/GREEN 两跑
  selfcheck.json         # 各面自检
  summary.json           # 六值计数 + 门/版本/资源
  f40/                   # F40 适配器九件证据
```

### 2.12 脚本骨架

已落 `test_reports/f34/w3i/probe_w3i_async_termination.py`（**骨架，未执行**）：

- 默认 `--mode dry-run`：只校验时间线 schema + 跑内部 `judge_*` 的 RED/GREEN 合成用例，**不连任何 live 面**；
- `--mode live`：`collect_kernel_face/collect_guard_face/collect_ui_face` 为显式待接线（`NotImplementedError` + TODO 指向真实数据源），防止「未接线却报绿」；
- 内置 monotonic deadline / stall / `TEST_WALL_PROGRESS_FILE` heartbeat / `finally` no-op 清理；
- 不 spawn 任何进程、不启动 dev、不注入。

### 2.13 Live runbook（W5-L5 前置；本叶不执行）

**前置门（任一不过 → `BLOCKED`，不注入）**：

1. 实例归属：`OFFSET_REGISTRY` + `runtime_ports` + 实际 owner 一致；端口三源对账；CDP 连本实例口（≠9333 baseline）。
2. agent API 200；eureka 状态 `madokaEnabled=true`（真实 UI 开关）；路由 `#/agents`。
3. provider/model/apiKey 有效；受控上游（极端/重尾）可注入且可精确还原。
4. 输入口：目标会话/textarea 可达；send enabled。
5. 资源：avail ≥6144MB（目标 ≥8192）；adapter RSS <1024MB；单 dev 窗口。
6. 共享面：核 4096 / 桥 8770 owner 前后不变（只读 attach）；人类 Cherry 不触。
7. 观测：MutationObserver / terminalFacts 订阅**在终止前**安装；记录 `time_origin`。
8. 场景：一次一 case；异常立即 `BLOCKED`/`UNDECIDABLE`，不报产品红/绿。
9. 清理：只按自记 PID 树 `taskkill /PID <pid> /T /F`；不按名/端口模糊杀。

**分片**：档 2/3 按拓扑/刺激拆 case，每 case ≤120s；整轮 ≤300s；不靠「减少样本」达标。

---

## 三、2G / A1-02（摘要；详 `gn004_2g_request.md`）

- 证据：冷构建基线 1615.3MB；`GOGC/GOMEMLIMIT/GOMAXPROCS/--singleThreaded/--incremental false` 最好 **1537.9MB**（child 1510.5），总超 1536 约 1.9MB；有效子进程预算 ≈1508.4，差 ~2.1MB；暖增量 1056–1269MB 稳定 PASS。
- GN-004 的问题：**是否存在真正的「巧压 1536」方案**（冷构建 + 全量语义 + 可复现 <1536 + 墙内）。候选：暖增量、分段 typecheck、进程树瘦身、并行降宽、GC 旋钮、incremental、工具链拆分、CI cache、profile 定位。每项给可验证判据（见请求文件）。
- 规则：**成立 → 直接做，不呈裁；不成立且存在语义分歧（冷构建是否硬门槛 / 是否申请 2G）→ 升 R**。**本叶不批准 2G，不写永久 2G**。

---

## 四、N7：UI 后代「已终止」终态帧由 f27/cherry 承接

### 4.1 归属与边界

- **Owner = f27 / cherry（W1-β）**；数据面复用 f39 W0-C3 设计；**不作 f34 闭合门**（f34 仍以 G1 事件 / 终端记录为真相）。
- 触发场景：目标节点终止（含 `scope=node`）后，核级联已实际 abort 的后代，需要 UI 显示「已终止」终态帧；**健康后代不得被错误标终态**。

### 4.2 接口（复用既有资产，不造第二套）

| 层 | 接口 | 说明 |
|---|---|---|
| 主进程 | `terminateClusterNode(targetId, scope, {note,tags,reasonCode})` → `ClusterTerminateResult.record` / `affected` / `cascade` | 现有 f27 WP-D 入口；node-scope 后对核已 abort 后代做 best-effort 投影（复用 `stopSessionCascade` / `affectedRuns`），不新造原语 |
| 主进程序列化 | f39 `subtreeActivity(sessionId)` → `SubtreeActivity{active,runningRuns,activityUnknown,source,...}` | BFS 核 `/status` + `/children`；id 空间 cherry；核 id 映射失败 → `activityUnknown`（fail-closed） |
| 渲染派生 | `deriveNodeActivity(runState, subtreeActivity)` → `NodeActivity{terminal,completed,waiting_children,...}` | run 终态 + 子树活跃 → `waiting_children`；run 终态且子树不活跃 → `terminal`/`completed`；**不得**把 `waiting_children` 显示成终态 |
| 事实表 | `terminalFacts` runId 门（`terminalFactOf` / `history` / `latest`） | 新 run 不被旧 fact 压制；reload 后恢复 |
| UI 锚点 | `data-state`（9 态）+ `data-cluster-terminated` + `data-node-activity` | 终态帧 = 后代节点显示 `failed`/`cancelled`（或 `terminal` activity），且 `data-cluster-terminated=true` |

### 4.3 验收（f27/cherry 的产品验收，不是 f34 门）

1. **后代终态帧**：目标 `scope=node` 终止后，被核 abort 的后代在 `D_total` 阈值内出现终态帧；核未 abort 的健康后代**不得**显示终态。
2. **记录一致**：每个后代若产出 record，`frameId` 与核 task part `cancelReason.terminal.frameId` 一致（有则可对账）；`mismatch=false`。
3. **幂等**：重复终止 / reload 不产生重复或冲突终态；旧 run fact 不压制新 run。
4. **诚实**：未确认 `idle` 的后代不得显示「已终止」（`unknown` 显示未知）。
5. **证据**：f27/cherry 的 live MDLT（DOM 断言 + record/DB 交叉）+ f39 T13/T9 证据；f34 侧只提供 G1 事件 / record 作为事实源。

### 4.4 当前状态

- f39 W0-C3 为**设计冻结、未实现**；`terminalFacts` runId 门 / record store 属 W5-R/WP8-R（`w1_closure_ledger W1-12` 未闭合）。
- 因此 N7 的落地**不由本叶完成**；本叶只确认归属、接口与验收口径，并把它从 f34 闭合门中排除。

---

## 五、未决 / 条件升级 R

| # | 未决 | 触发升级 R 的条件 |
|---|---|---|
| U1 | `<300ms` 是对 `D_total` 还是也含 `D_record`？本设计以 `D_total` 为主、`D_record` 分段上报 | 若人类要求 `D_record` 也硬 <300ms，而现有样本 +302~350ms → 需设计取舍 |
| U2 | 冷构建是否硬门槛（2G/A1-02） | GN-004 验「巧压」失败 **且** 语义分歧未消 → R |
| U3 | 预终止态是否必要、deadline 取多少 | 重尾档实测 `D_total` 长尾 >1s 且工程手段耗尽 → 需裁决 |
| U4 | node-scope 是否应真正不级联（E-1） | 若要求 node 只停自身 → 核语义/E-1，另案 |
| U5 | 1a vs 1b 是否仍为真分叉 | 测量后若两者给出不同产品结论（不是可测量项） → R |

> 按 T3-5 家族纪律：**测量前不呈裁**；只有「原则无法覆盖 + 设计分叉」才升级 R。

---

## 六、不宣称

- 不宣称 T3-5/N6/N13 已测量、不宣称 f34/f39 闭合、不宣称 2G 获准、不宣称 N7 已实现。
- 本文件不含任何 live 红/绿；`PASS/FAIL/...` 均为未来实测的候选判定，不是本次结果。
- 未跑 live、未起 dev、未注入、未改产品码 / current-note / public / 用户 DECISION_SHEET。

---

## 七、三段交接（rules-5）

### (1) 工程过程

读齐指定输入（decision_reconciliation 三件、branch_gap_audit、f34 四锚 + ledger、f27/f39 终止/投影、vgb2_dossier §二、T3-5 根因与 strict 证据）→ 展开 guard 全量清单并锁定 N6 = G1 → 设计三档测量/指标/阈值/采样/幂等/预终止/红先证/自检/F40/资源/证据 → 设计 2G GN-004 问题与候选判据 → 确认 N7 归属 f27/cherry 与接口验收 → 落脚本骨架（未执行）→ 写两份 ledger。

### (2) 交接状态（三值）

| 项 | 三值 |
|---|---|
| N6 guard 展开 | **已完成（本叶）** |
| T3-5/N13 测量设计 | **已完成（可执行设计，未执行）** |
| 测量脚本骨架 | **已落盘（未执行；dry-run 供 W5-L5）** |
| 2G/A1-02 GN-004 请求 | **已准备（未提交审查、未裁决）** |
| N7 归属/接口/验收 | **已确认（落地未做）** |
| T3-5/N6/N13 实测 | **未执行（当前不可判定）** |
| f34 / f39 闭合 | **未宣称** |

### (3) 最终结果 / 接续入口

- 产物：本文件、`gn004_2g_request.md`、`test_reports/f34/w3i/probe_w3i_async_termination.py`、f39 ledger append。
- 接续（W5-L5）：按 §2.13 前置门 → 经 F40 跑档 1 → 档 2 → 档 3 → 回填 `judge/timeline` → 再交 GN-004/人类。
- 2G 接续：把 `gn004_2g_request.md` 交独立审查；仅在「巧压失败 + 语义分歧」时升 R。
- N7 接续：f27/cherry 在 W1-β 落 `terminalFacts` + `subtreeActivity`；f34 不以其为门。

---

*W3-I（测量/验证设计叶）｜2026-11-08｜静态设计，未跑 live / 未起 dev / 未注入 / 未改产品码 / 未写 current-note / 未写 public / 未写用户 DECISION_SHEET*
