# F34 · B0 机制设计（Subagent 无响应仲裁 · Madoka 卡死守卫）· **v7**

> **锚位**：f34 支线 B0 设计件（ledger）——C-f34-1「设计定稿」载体。
> **v7（2026-10-19）**：v6（v5 单一权威 + 人类决策并入 + 五审处置）+ **七/八/九/十/十一审全锚点集整合**（§十五）。**v1~v5 历史 → `note.md` §⑫（审查记录）+ §⑮（人类决策）**；**取证 → `ledger/v3/{eng_terminate,signal,assets,placement,tests,f27_iface}.md`（件内 superseded 标注见各件首）。**
> **依据**：人类 2026-10-19（定向改核 + 深度嵌套前提 + F34/F27 整体协同 + 父等待不算 + ⑦/④/⑤/⑧/⑨/⑭/⑯/⑰ + SB-A/N6/N7）。
> **状态**：**v7 设计定稿（GN-004 十三审警示放行，无硬阻断）→ 待人类批准（C-f34-1）**。

---

## 一、机制总纲

### 1.1 核心判据（Phase-1：subtree 作用域 / deepest eligible）

```text
busy(s)              := /session/status 中 s 的 type != idle（含 retry；retry 计入「无活动」，见下）
awaiting_human(s)    := 核 GET /permission ∪ GET /question（E/D 同源；E 侧并 _PENDING_ASK/Madoka 投影）
                        （源不可达/陈旧 ⇒ undecidable，fail-closed）
known(s)             := 活动注册表已播种（见 §5.3）
grace_until(s)       := 若 s 的子会话近期被仲裁终止 → 一次性「过渡窗」截止（§1.2）
tree_last_activity(t):= max(last_activity(x) for x in {t} ∪ descendants(t))
last_activity(x)     := 最近一条「真实进度事件」的时刻（§3.2 白名单）

arbitrable(s) := busy(s) AND NOT awaiting_human(s)
             AND known(s) AND (now - seeded_at(s) >= window)          # warm-up
             AND (now - max(last_activity(s), grace_until(s)) >= window)
             AND (now - tree_last_activity(s) >= window)              # 整棵子树零活动

safe_target(s) := arbitrable(s)
             AND ∀ d ∈ descendants(s): known(d) AND NOT busy(d) AND NOT awaiting_human(d)
             AND s = deepest eligible（tie-break：depth desc → last_activity asc → session_id asc）
             AND (s ≠ root OR root_strict_met(s))                      # 根：严格判据（§1.2）
```

- **fail-closed（D7 补全）**：`/session/status` / awaiting 源 / **`/children`（树源）** / 活动流（核 SSE）任一**不可达或陈旧** ⇒ `undecidable`，**不做终止决策**；**多实例须按 `directory/workspace` 枚举**，任一实例枚举失败 ⇒ `undecidable`（不得判「无后代/无等待」）。
- **unknown 后代** ⇒ 其祖先**不进入仲裁**（防新 spawn 未登记期误杀）。
- **E/D 侧 awaiting 同源**（D6 修正）：均取核 `GET /permission`+`GET /question`；E 侧**并** `_PENDING_ASK`/Madoka 投影（取并集；`_PENDING_ASK` 仅在 U3=="ask" 登记 → 单独不足）。
- **retry 计入无活动**（N6 人类 2026-10-19 裁 A）：`session.status=retry` 被排除为活动 ⇒ provider 长重试无 part ⇒ 触发终止。
- **`no_running_job` 弃用**（不可观测）→ 以 `known + busy + tree_last_activity` 覆盖。

- **判据 = 「无活动」，不是「总时长」**：持续有真实进度即豁免。
- **树级豁免**：任一后代会话有活动 ⇒ 其祖先豁免（人类 2026-10-19 确认「父等待合法长子任务不算没反应」）。
- **等待人类 = 不仲裁**（自身与全部后代）。
- **warm-up**：检测器重启后须先 `known + seeded_at` 满一个窗口才可判定（重播种窗 = 不可判定，且**不得当作无活动**）。

### 1.2 动作（Phase-1 = subtree 终止〔deepest eligible〕；Phase-2 = 非递归）

- **Phase-1（本版交付）**：只终止 **`safe_target`**（deepest eligible：自身 busy 非等待人类 + 整棵子树零活动；**可有静默后代**）→ 级联取消的后代**均无活动**，语义可接受。
  - 逐层解链：终止后父收到**结构化取消原因**（§4.2）→ 父恢复或仍静默 → 下一窗口父成为新目标 → 链式向上（有界 = 深度 × 窗口）。
- **Phase-2（后续）**：核 `cancel` 非递归模式（只终止本级）——前置 = `tool/task.ts:284` 抑制 + A-3b + A-10 无条件断言。
- **只 `abort`，禁 `delete`**（delete 毁证据，仅人类授权独立流程）。
- **终止确认**：abort 后以 `/session/status`（busy 集）+ `pollKernelSessionIdle` 判定；**N=5s 未确认 → 升级**（重试 / 上报）；`/session/status` 不可达 ⇒ **`undecidable`（fail-closed，不做终止决策）**。
- **根会话（⑭ 人类裁定 · D9 数值化）**：**`root_strict_met(s)` := 连续 M=3 个窗口无活动（或 ≥3×window 无活动）且无 in-flight part**（**低灵敏、高准确，普通级不适用根**）→ 触发：**提示人类 + 自动终止 + 自动起搏（重启/恢复根会话）**；**起搏成功 ⇒ 提示消失、继续任务**；**起搏失败 ⇒ 持续起搏 + 持续提示（**上限 = 42 次；超限 → 停手 + 持续提示 + 上报人类**），直到人类在右下角主动按「终止」**（「终止」= 停止起搏并保持终止态；对象 = 该根会话）。
- **作用域/mode（D4 修正）**：Phase-1 的 `terminate` **仅接受 `mode:"subtree"`**；`self` / `node` ⇒ **400/unsupported**（`node` = 旧 `self` 换名，非递归属 Phase-2）。〈Phase-1 = 目标树（后代均无活动），整树终止。〉

### 1.3 有界性

- 各层同时静默（父发起 task 后即静默）⇒ 实际 ≈ **1×窗口**（同窗起点）。
- 层间错峰静默 ⇒ 最坏 ≈ **深度 × 窗口**（+ 每层确认/升级时延）。
- **树级豁免上界**：按人类口径「有动作不算」⇒ 任一后代活跃则祖先**不自动终止**（无界豁免）；但对「长期活跃子树」给**告警**（不杀，见 §6 A-13）。

---

## 二、双支线（E / D）

> **共享面登记**：两线共享同一核、同一 `opencode-dev.db`、同一 U0 桥（§4.15）⇒ 须**所有权谓词**（`{projectId, agent, treeRootId}`）+ 协同；**仅 F34-E → f27**（F34-D 不进 eureka 集群树）。

| 面 | F34-E（eureka 侧） | F34-D（本工程侧） |
|---|---|---|
| 监控对象 | eureka 运行时 subagent（**含根**） | 本工程 `task` 委派树（**含根**） |
| 检测器落点 | **混合**：判据进程直读核面 → 动作主进程优先 → 降级直连 abort → **外部代码守护** | **独立看护进程 + 代码守护**（被监视会话冻结不能自救） |
| 动作 | `abort`（Phase-1 subtree/deepest eligible）；复用 `stopGovernanceChild`/`terminateClusterNode`/`ChildSessionCoordinator` | `interrupt_session` + 确认 idle |
| 上报 | 结构化取消原因 → 父；根 → UI/f27 | 结构化落盘 + 轮询（最小保底）；UI 增强 |
| 闭合 | C-f34-E-1~4 | C-f34-D-1~4 |

- **既有资产复用**：`stopGovernanceChild` / `terminateClusterNode` / `ChildSessionCoordinator`（停止+确认 idle）/ `sendClusterParentMessage` / `pollKernelSessionIdle` / `u0_subagent_state.settle_session(...,'failed','timeout')`；**`reconcile_stale` 不可作无活动判据**（`asOf` 仅状态迁移刷新）。
- **附带项**：核独立化（dev-抢 C 类）归属 = 决策点 ⑤。

---

## 三、信号源与活动白名单（§4.1）

### 3.1 信号源
- **主源 = 核 SSE 面**（`GET :4096/event`，含 `message.part.delta`）；**桥面 `session.next.*` = E 侧备选**；DB 轮询 = 兜底且**声明流式盲区**（`delta` 不落库，实测 `%delta%`=0）。

### 3.2 活动事件分类表（**关键：排除自扰**）

| 事件 | 计活动？ | 理由 |
|---|---|---|
| `message.part.delta`（核面）/ `session.next.*.delta`（桥面） | **是** | 模型/工具真实流式进度 |
| `session.next.tool.progress` | **是** | 工具进度 |
| `message.part.updated`（**非**仲裁注入） | **是** | 真实 part 变更 |
| **`session.status` / `session.idle`** | **否** | 生命周期事件；abort 会发 `set(idle)` → 若计入则**重置父树级计时（假绿）** |
| **`session.updated`** | **否** | touch/改名；`prompt.ts:1058` 注入即 touch |
| `session.created` / `session.deleted` | **否** | 生命周期 |
| **仲裁注入的 noReply 消息**（`TextPartInput.metadata.arbiter=true` 标记） | **否** | 自扰 |
| **abort 致 task part error**（`metadata.cancelReason.source` ∈ {arbiter, engine, interrupted}） | **否** | 自扰 |
| `server.heartbeat` 等全局噪声 | **否** | 非会话进度 |

- **标记方案**：用 **schema 合法的 `metadata.arbiter=true`**（**不用**非法的 `synthetic:'arbiter'`）。
- **一次性 `graceMs` 过渡窗**：终止目标 T 后，对其父 P 做**一次性** `graceMs` 重置（显式登记为「仲裁过渡窗」，仅一次；非普通活动），使 P 有机会消费结构化取消原因。→ 同步修正测试 A-05/B-D 期望（见 §6）。

### 3.3 参数契约（⑦ = **仅 per-task 特批**，动核；N7 = 允许自填 + 审计留痕）
- `hangWindow` 为 **per-task 特批参数**：核 `task` 工具 schema 新增可选字段（或经 U0 合成器注入）→ **K-11 改核**；缺省 = 15min。
- **不降级为实例/env**（人类 2026-10-19 裁 B）。
- **N7**：**允许调用模型自填**（人类裁 A），但**须落审计留痕**（记录 `hangWindow` 值 + 会话/树根 + 时间 → U1 账本 / 日志）；**传输路径**：检测器自**父 task part 的 input/metadata**（`jobId`/`sessionID` 绑定）读取子会话的 `hangWindow`（D8 补）。
- `graceMs/confirmMs` 可并入 `subagent_limits.timeouts.*`（s0601）。

---

## 四、信号契约

### 4.1 结构化取消原因（E-3 主路径）
- 目标：`task` 取消错误从 `"Task cancelled"` → **结构化**（`task.ts:326-333` **须改**：读 `result.metadata.cancelReason`，当前**未读**）；承载于 `Info.metadata` / tool part `metadata`（**零 schema 变更可行**）。
- 字段（**单一 schema，含 `source`**）：`{reason:'hung', sessionId, silenceMs, owner, source:'arbiter'|'engine'|'interrupted'}`；写入时**整对象替换须保留 `parentSessionId/sessionId/model`**（`ctx.metadata` 为整对象替换）。

### 4.2 「疑似卡死」信号
- **机→机**（非 EC-6/EC-7 机→人）；主路径 = §4.1 结构化取消原因；`noReply` 注入 = **best-effort 补充**；`sessionBackground` promotion = **非信号路**（仅离手）。
- **契约（⑨ = P1）**：**复用 `notification` 类型 + 新增 `payload`**（走 **s0601 + Geass + 人类**）。
- **⑰ 静默长工具信号**：终止反馈中**必须显式携带**「疑似因合法静默长工具误杀」语义 + **委派指引**：下次委派/续接须 ① 主动加豁免特批 或 ② 显式优化静默脚本 或 ③ 在大而长脚本中主动引入过程/进度/反馈（**不得纯静默跑**）；**逾 15min 无反馈的合法静默脚本 = 失败的委派指引**；**须明确：大概率是基建/指引问题，不到万不得已不要轻易动用豁免特批（否则导致整体系统效率低下）**。

---

## 五、检测器生命周期与完整性

### 5.1 生命周期
- **独立 launcher**（全脱离 `DETACHED_PROCESS|CREATE_NEW_PROCESS_GROUP|CREATE_NO_WINDOW` + `stdin=DEVNULL` + std 重定向文件 + `close_fds=True`；pidfile 单实例）；**外部代码守护**（healthz + miss_threshold + respawn）。
- **资源**：spawn 门 avail ≥6144MB；RSS>1GB / avail<6GB ⇒ 立即停手上报；常驻 SSE 属「观测用途」受 §4.16 规则 4 约束（每次调用带 deadline、有界集合、超限自停）。

### 5.2 存活矩阵（本体见 `placement.md`）
| 落点 | 会话冻结 | 桥卡死 | 核卡死 | 检测器自身死亡 |
|---|---|---|---|---|
| 主进程 | 可 | 可（直连核） | 受限 | 需外部守护 |
| 桥侧 | 可 | **不可** | 受限 | 需守护 |
| 独立进程 | 可 | 可 | 受限（重播种） | **需守护+healthz** |
- **检测器自身死亡 = 假绿**：须有 **freshness 协议**（heartbeat 文件 `asOfMs/seq`）；`now-asOfMs > K×tick` ⇒ **守卫失明（红）**，不得判「无异常」。

### 5.3 重播种（防重启假杀）
- 注册表字段：`{session_id, last_activity_ms, seeded_at_ms, known}`；`arbitrable` 要求 `known AND now-seeded_at >= window`。
- 重启后从核面（`/session/status` busy 集 + `/children`/DB `parent_id`）重播种；**重播种窗 = 不可判定**。

---

## 六、双通道测试（本体见 `tests_v6_delta.md`，此列必测）

- **通道 A**：A-01 冻结触发 / **A-02 父等待活跃子不触发** / A-03 活跃长任务不触发 / **A-03b 合法静默长工具**（决策点 ⑰）/ **A-07b awaiting_human 自身与祖先均不仲裁** / A-04 词表对齐 / A-05 多级嵌套（期望按「一次性 graceMs」修正）/ **A-06 idle** / A-07 awaiting_human / A-08 检测器自死→新鲜度红 / A-09 runner 消失/abort 无效 / **A-10 subtree 作用域（deepest eligible）** / A-11 结构化原因 / A-12 被阻塞父上报 / A-13 长期活跃子树**告警不杀** / A-14 窗口边界 / A-15 桥不可达独立性 / A-16 DB 兜底盲区 / **A-N6 retry 计无活动** / **A-N7 特批自填+审计留痕**。
- **通道 B**：case A（bash 管道持有）/ case B（并行 task + 长跑，**子 21min 不误杀**）/ case C（单 task error）/ **多级嵌套**。
- **红先证双向**：触发方向 + **不误伤方向**（含「仲裁自扰不计」与「等待人类不仲裁」）；**器械自检**；**根：普通级不终止；严格级（连续 3×window 无活动）→ 提示 + 自动终止 + 自动起搏（§1.2）**。
- **短窗**：30/45/60s 阶梯分层；单案 ≤5min；资源护栏。

---

## 七、决策点 ①~⑰（选项 + 判据 + 推荐 + 默认 + 状态）

| # | 决策点 | 选项 | 判据 | 推荐/默认 | 状态 |
|---|---|---|---|---|---|
| ① | 信号源 | A 核SSE主+B桥备+C DB兜底 | 覆盖/延迟/故障独立 | **A（核 SSE 主）** | 已定 |
| ② | E 落点 | A 主进程 · B 桥侧 · C 混合 | 存活矩阵 | **C 混合** | 已定 |
| ③ | D 落点 | A 独立进程+守护 · B OS服务 · C 调度器单发 | 存活/可见/资源 | **A** | 已定 |
| ④ | 向上跃迁 | A 纳入 · B 后置 | 与 I6.1 耦合/成本 | **B 逐层** | **已定** |
| ⑤ | 核独立化归属 | A 并入 F34-D · B 独立基建支线 | 共享面变更 | **B（另立 f36，加入 W1-β）** | **已定** |
| ⑥ | 子支线表示 | A f34 父+E/D 轨道 · B 两独立 slug | 记账 | **A** | 已定 |
| ⑦ | 参数宿位 | A `subagent_limits.timeouts.*`(s0601) · B **per-task 特批（动核 task schema，A-11）** | 可实现性 | **B（仅 per-task）** | **已定** |
| ⑧ | 共享面仲裁器协同 | A 立协同锚点 · B 单归属 | 所有权谓词 | **A** | **已定（待 f27 ack）** |
| ⑨ | 信号契约 | P1 notification+payload(s0601) · P2 新枚举(s0601) | 变更面 | **P1** | **已定** |
| ⑩ | 活动白名单 | A 本文 §3.2 表 · B 调整(须具体) | 事件分类 | **A** | 已定 |
| ⑪ | abort vs delete | A 只 abort · B 授权 delete | 取证/安全 | **A** | 已定 |
| ⑫ | 终止确认与升级 | A N=5s 未确认→升级 · B 仅 abort | 确认证据 | **A** | 已定 |
| ⑬ | D 可见通道 | A 主线程提示 · B UI · C 落盘+轮询 | 独立性 | **C 打底 + B 增强** | 已定 |
| ⑭ | 根终止授权 | A 自动 · B 需确认 · C **提示+自动终止+自动起搏（严格判据）** | 风险/假阳率 | **C** | **已定** |
| ⑮ | 信号运输路径 | A 结构化取消原因(主)+noReply(备) · B promotion | 送达/生效 | **A** | 已定 |
| ⑯ | Phase-1 级联范围变更 | A 接受（后代无活动才触发） · B 不接受到 Phase-2 | 语义/风险 | **A** | **已定（接受）** |
| ⑰ | 合法静默长工具 | A 接受误杀并声明 + 委派指引 · B 工具进度白名单 · C 放宽窗口 | 区分度 | **A** | **已定** |

---

## 八、人类裁定点（2026-10-19 全部已裁）

- **已裁**：①核 SSE 主 · ④**逐层** · ⑤**另立 f36 基建支线**（加入 W1-β） · ⑦**仅 per-task 特批**（动核 A-11） · ⑧**立协同锚点 + 所有权谓词** · ⑨**P1（notification+payload）** · ⑭**根 = 提示 + 自动终止 + 自动起搏（严格判据）** · ⑯**接受 Phase-1 级联** · ⑰**接受误杀并声明 + 委派指引**。②③⑥⑩⑪⑫⑬⑮ 见 §七。
- **仍待**：**K-1~K-11** 逐项改核授权留痕 · s0601（`graceMs/confirmMs` + `subagent_signal payload`） · f27 U3/U6（f27 侧）。

---

## 九、闭合判据

- **父级**：C-f34-1 设计定稿（本文 + GN-004 十三审警示放行 + 人类批准）；C-f34-5 锚点登记。
- **F34-E / F34-D**：各 C-*-1~4。
- **全门**：双通道（含「父等待不误伤」「等待人类不仲裁」「多级嵌套」「仲裁自扰不计」）全绿；**根：普通级不杀 / 严格级（连续 3 窗）终止+起搏**。

---

## 十、未独立验证项（当前不可判定）

1. `abort` 对「工具悬挂 / loop 已退出」的实际生效性；2. awaiting_human 在 `/session/status` 是否恒 busy；3. `/children` 在仲裁器实际基址的可达性；4. noReply 在 V1/V2 面的事件产物；5. `session.status/idle` 在 abort 时是否 100% 发布；6. 桥 `_DroppingQueue` 高负载丢 delta 概率；7. V1/V2 主路径占比；8. 多实例直连核 SSE 的连接配额/重连；9. f27 渲染层对 `arbitration?` 的消费能力；10. 人类对 ④⑤⑧⑨⑭⑯⑰ 的裁决；11. `credential`/授权留痕。

---

## 十一、改核授权表（K-1~K-11，Phase 分列）

| # | 文件 | 目标语义 | Phase | 授权/留痕 |
|---|---|---|---|---|
| K-1 | `session/run-state.ts` | `cancel` 非递归分支 | **P2** | 待 [V] 逐项 |
| K-2 | `session/session.ts` | `cancelBackgroundJobs` 去重 | **P2** | 待 [V] |
| K-3a | `tool/task.ts:326-333` | **读 `metadata.cancelReason` + 假完成修复** | **P1** | 待 [V] |
| K-3b | `tool/task.ts:284` | 级联抑制（非递归前置） | **P2** | 待 [V] |
| K-4 | `session/prompt.ts` | abort reason 下传 + part error 结构化 | **P1** | 待 [V] |
| K-5 | `session/processor.ts` | abort 清理结构化原因 / 自扰标记 | **P1** | 待 [V] |
| K-6 | `core/background-job.ts` | `cancel` reason / 可选 detach | **P1** | 待 [V] |
| K-7 | `httpapi/{groups,handlers}/session.ts` | `terminate` 端点/回执 + **P1 仅接受 `mode:subtree`（`self`/`node` ⇒ 400）** + abort 404 | **P1** | 待 [V] |
| K-8 | `httpapi/{groups,handlers}/experimental.ts` | `sessionBackground` 回执增强（可选） | P1 可选 | 待 [V] |
| K-9 | `session/status.ts` + schema | 活跃态/事件（若新增枚举） | P1 | 待 [V] |
| K-10 | `packages/client/**` | 再生成（非手改） | P1 | — |
| K-11 | `tool/task.ts`（Parameters schema） | 新增 **per-task 特批参数 `hangWindow`**（⑦） | **P1** | 待 [V] |

> 旧文 `A-1~A-11` 指改核项者一律读作 `K-*`（编号分域：改核 K- / 测试 A-01~A-16）。
> 逐项留痕须落 `governance`/[V] + 变更档（rules-6）+ 回滚点；触 `public/schema` 走 s0601。

---

## 十二、F34 ↔ F27 接口契约（**对齐 `f27_iface.md`，整体协同**）

```jsonc
ArbitrationEvent {
  "type": "subagent.arbitration",
  "v": 1, "eventId": "...", "revision": 0, "atMs": 0,           // atMs = 事件时刻
  "sessionId": "...", "rootSessionId": "...", "parentSessionId": "...", "cherrySessionId": "...",
  "owner": { "projectId": "...", "agent": "...", "treeRootId": "..." },
  "status": "suspected" | "arbitrating" | "terminated",          // cleared = 事件外清除；exempt 不作持久态
  "windowMs": 900000, "silenceMs": 0,
  "lastActivityAt": "ISO8601", "lastActivityType": "...", "lastSource": "...",
  "action": "none" | "notify_parent" | "terminate" | "escalate",
  "result": { "attempted": true, "confirmed": false, "state": "...", "abortSentAt": "ISO8601",
              "confirmWindowMs": 5000, "deliveredToParent": false,
              "terminationCause": "...", "terminatedBy": "..." }
}
```
> 字段以 **本 §十二（v7）为唯一权威**；`ledger/v3/f27_iface.md` 为**历史对齐源（superseded）**；冻结前由 f27/W1-β 逐项 ack。
> **`status` 枚举 = `suspected|arbitrating|terminated`（3 值）**；**`cleared` = 事件外清除（叠加注记清除），不入枚举**。

- **状态映射**：F34 `suspected` ↔ f27 `suspected`；`cleared` **清除叠加注记**；**`exempt` 不作为持久节点状态**（用 `cleared`）。
- **边界**：**仅 F34-E → f27**；F34-D 不进 eureka 集群树。
- **投递**：转移触发 + 快照拉取；主进程 fan-in；f27 侧 `ClusterTreeNodeVM.arbitration?` 叠加（**B6 阶段预留该字段**，不改 9 态/public schema）。
- **处置入口**：f27 `WP-D` 复用为人工处置（**仅叶/最深沉默节点**；中间节点受级联限制、root 不轻树终止）。
- **M2（接口冻结）** = 本契约 + 状态映射 + `f27_iface` 完整字段经 **f27/W1-β 逐项 ack + 人类确认** 后冻结；协同锚点 §八 须追加 F34 正式回应。

---

## 十三、v5 修正对照（GN-004 四审 B-1~B-6）

| 四审阻断 | v5 处置 |
|---|---|
| B-1 谓词缺 awaiting_human/后代/根/tie-break | §1.1 `safe_target` 显式加入 `!awaiting_human`（自身+后代）、后代「非 busy/无运行 job」、根策略、tie-break；A-07b/A-10 P1/A-05 根断言 |
| B-2 自扰排除不可落地 | §3.2 事件分类表（排除 status/idle/updated/created/deleted + 注入 + abort part error）；`metadata.arbiter`（合法）；一次性 `graceMs`；tests 期望同步 |
| B-3 行级引用不实/授权集矛盾/self 假保证 | §4.1 改「**须改** `task.ts:326-333` 读 cancelReason」；§十一 Phase 表（K-3a/K-4/K-5/K-6/K-7 入 P1）；P1 仅接受 `mode:subtree`（self/node=400） |
| B-4 定稿未同步 | **单一权威 v5 全文重写**（本节即证明：§一/§四/§五/§七/§十/§十一/A-1~A-10 全部实际改写）；`/children` 存在并入 §1.1/§5.3 |
| B-5 F34→F27 契约不一致 | §十二 采纳 `f27_iface` 完整字段（eventId/revision/owner/window/parent/result）；状态映射；仅 E→f27；M2 定义；协同锚点回应 |
| B-6 重播种/上界/静默长工具/根/不可达/tie-break | §1.1/§5.3（known/seeded_at/warm-up）；§1.3（上界告警 A-13）；决策点 ⑰（静默长工具）；§1.2（根 confirm、状态不可达 fail-closed、tie-break） |

---

## 十四、v6 修正（人类决策并入 + 五审处置 · 2026-10-19）

**人类决策并入**（§一/§3.3/§4.2/§七/§八/§十一 已实际改写）：⑦ per-task（A-11）· ④ 逐层 · ⑤ 另立 **f36 基建支线**（加入 W1-β）· ⑧ 协同锚点 · ⑨ P1 · ⑭ 根=提示+自动终止+自动起搏（严格判据）· ⑯ 接受级联 · ⑰ 接受误杀+委派指引。

**五审处置**：
- **B-1 安全判据**：§1.1 补 **D 侧 awaiting 源**（`GET /permission`+`/question`）+ **fail-closed**（源不可达⇒undecidable）+ **unknown 后代⇒祖先不仲裁** + **弃用 `no_running_job`**（不可观测）。
- **B-2 自扰/graceMs**：保留 §3.2 事件分类（排除 status/idle/updated/created/deleted + 注入 + abort part error）；`metadata.arbiter` 标记。**`graceMs` 定义**：终止目标 T 后，对父 P 授予**一次性「仲裁过渡窗」`graceMs`**（P 在此窗内**不参与仲裁**，以便消费结构化取消原因后恢复）；**P 的常规窗口自 `graceMs` 结束起算**；默认 `graceMs=30s`（可并入 `subagent_limits`，s0601）。→ **tests A-05/B-D 期望须据此改写**（见 `tests_v6_delta.md`）。
- **B-3 契约/命名统一**：结构化取消原因**单一 schema**（§4.1，含 `reason/sessionId/silenceMs/owner/source`）；`mode` 统一 **`node|subtree`**（**P1 仅接受 `subtree`**）；参数名统一 **`hangWindow`**；**改核项 `K-1~K-11` 与测试项 `A-01~A-16` 编号分域**。
- **B-4 锚点同步**：spec §八/§九、note §②、tasks §〇/§四 同步 v6；**补 `topology.md` + `checklist.md`**。
- **B-5 f27 契约**：§十二 采**完整字段**（`type/atMs/status/ISO 时间/lastActivityType/lastSource`）；IS2→**B6**；M2 定义；协同锚点须追加 F34 正式回应（待 f27 ack）。
- **B-6**：known/seeded_at/warm-up（§1.1/§5.3）；上界告警（§1.3）；⑰ 静默长工具；根策略；fail-closed；tie-break。

**仍待**：**K-1~K-11** 逐项 [V] 留痕 · s0601（`graceMs/confirmMs` + `subagent_signal payload`）· f27 接口 ack 与 U3/U6。

---

## 十五、v7 全锚点集整合（七审 BLK-1~6 + 八审 B-1~B-10 + 九审 R1~R3 + 十审 BLK-A/B/C + 十一审 B-1~B-3/O-1/O-2 处置 · 2026-10-19）

- **BLK-1（锚点同步）**：B0 升 **v7**（本条）；spec §六 补修订记录；note §②/§③ 与 `§⑮ 人类决策` 一致；四锚轮次统一「一~十一审」；tasks 悬空引用改正；`checklist:37` 改指 `tests_v6_delta.md`；**`ledger/v3/{assets,placement,eng_terminate,signal}.md` 加 v6 superseded（逐件冲突行）**（已完成）。
- **BLK-2（命名/编号/契约）**：全锚点统一 `hangWindow`；改核项 **K-1~K-11**（§十一表头已并入 K-）；`cancelReason` 单一 schema（含 `source`）；测试编号唯一 `A-01~A-16`（+ N6/N7）。
- **BLK-3（D4 mode）**：A-7 = **P1 仅接受 `mode:subtree`；`self`/`node` ⇒ 400**（已改）；A-10 更名「subtree 作用域（deepest eligible）」。
- **BLK-4（D5 单一契约）**：`action` 闭集 `none|notify_parent|terminate|escalate`（已入 §十二）；`cleared` 统一「**事件外清除**」（不作持久节点态）；f27_iface 顶部标注不得声称 B0 含其不含的字段。
- **BLK-5（D9 根策略）**：全锚点统一——「**普通窗口不终止根；连续 3×window 无活动且无 in-flight part → 提示 + 自动终止 + 自动起搏**」。
  - **根起搏机制（⑭ 补定义 · 中断续跑，两档）**：
    - **原理**：LLM 推理**无状态**（每次调用重发上下文）+ 会话上下文**已持久化**（opencode `session`/`message`/`part`）⇒ **「上下文快照 + 重投上游」原理上可正确续接**，逼近**完美中断续跑**。**唯一不可约项 = 悬空 tool call 的最小协议闭合**（provider 要求 `tool_use` 必有 `tool_result`）—— 这即「内注续跑信号」的**实质（协议补全，非粗暴提示）**。
    - **首选（完美续跑）**：快照上下文（至最后一个已落盘 part）→ 以**字节一致前缀** + 最小悬空闭合**重投上游**（直连 provider，绕过卡死 loop）；命中 provider **前缀缓存**则近乎无损无感（未命中仅重 prefill 成本，**无语义损失**）。
    - **兜底（内注续跑）**：无法字节一致/直连时，**保留会话** + `abort` + 内注**最小闭合信号**（协议补全 + 「执行停滞已恢复，请基于现有上下文继续未完成的工作」），由 opencode 自身带上下文续跑（**LLM/人类无感**；无重放、无重复副作用）。
    - **不可约边界**：① 悬空闭合（协议必需）；② 重 prefill（成本，非正确性）；③ 未落盘流式帧丢失（可忽略）。
    - **上限 = 42 次**；超限 → 停手 + 持续提示 + 上报人类。可调用方：F34-E（核 API / cherry 主进程）；**F34-D 仅核 API**。
- **BLK-6（新裁验收缺口）**：**N6**（`retry` 无 part → 触发终止）与 **N7**（自填 `hangWindow` 落 U1 审计字段 + 查询方式）须补**机判用例 + 红先证**入 `tests_v6_delta.md`/`checklist.md`（已完成）。
- **SB-1（方向残留）**：`assets/placement/eng_terminate/signal` 的反向陈述（per-dispatch 反对 / hangMs / mode:self / awaiting 源）→ 逐件 superseded 标注 + 冲突行列出。

- **九审 R1~R3**：R1（`topology` 版本→v7）/ R2（`checklist` A-10→subtree 作用域）/ R3（`B0:114` 补 `source`）。
- **十审（BLK-A/B/C）**：§4.1 双清单合一 + 轮次同步 + spec §三 标 v7。
- **十一审（B-1/B-2/B-3/O-1/O-2）**：① `source` 闭集统一 `arbiter|engine|interrupted`（§3.2/§4.1/tests 一致）；② 页脚/topology/tasks/note/tests 轮次统一「一~十一审」；③ **核不可达 = fail-closed**（不做终止决策；进程级降级不在本设计范围，归 f36 可用性）；④ §十五 标题/正文一致；⑤ **N7 审计字段** = `hang_window_ms` + `tree_root_id` + `ts`，检索 `grep '"hang_window_ms"' modules/模块1_治理事件日志/data/events.jsonl`；⑥ **首选档机判** = 重投前缀 SHA == 原前缀 + 重复副作用=0 + `message` 计数不变。

**下一闸**：**人类批准（C-f34-1）**（GN-004 十三审警示放行，无硬阻断）。

---

*文件：`ledger/B0_design.md`｜**v7**（2026-10-19；v6 + 七/八/九/十/十一审处置）｜状态：**GN-004 十三审警示放行 → 待人类批准（C-f34-1）***

---