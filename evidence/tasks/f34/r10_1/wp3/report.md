# R10.1 WP3 — Q4 多实例：隐问题、候选架构、8G/16G 可行性与永久账单

> **身份**：R10.1 研究拓扑 WP3 叶执行者（general）。只做 WP3 正文，不向下委派。
> **依据**：`.trae/specs/f34-subagent-hang-guard/ledger/R10_1_RESEARCH_PLAN.md` §5 Q4 / §7 / §8 / §14；约束 C4/C6。
> **边界**：只读分析。未启 dev 实例、未重启共享核/桥、未改产品源码 / `public/` / 核 / 根 `AGENTS.md`。只写 `test_reports/f34/r10_1/wp3/**`。
> **证据基线**：`test_reports/f34/r10_1/evidence/env_snapshot.json`（2026-11-10 07:50:34）与 `derived_models.json`（2026-11-10 07:51:27）。
> **标注**：`[实测]` = 本次证据/真实进程；`[代码事实]` = 源码/配置可复核；`[推断]` = 由实测/代码外推并给依据；`[UNMEASURED]` = 未测，不写成红/绿。

---

## 0. 器械自检与 Q4 覆盖

**器械自检（观测动作确实发生）**：`env_snapshot.json.self_check` = `kernel_pid_present=true` / `port_4096_owner_is_kernel=true` / `db_counts_positive=true`，且 `process_rows_observed=11`——本次采集命中了核进程、4096 端口 owner 与核 DB 计数，不是空采集。

| Q4 子问 | 本报告落点 | 状态 |
|---|---|---|
| 现状隐问题（≥11 项） | §3 隐问题表 H1–H13 | 已答（每项带证据） |
| 候选架构（7 类） | §5 主表 + §5.2 九维账单 | 已答 |
| 8G/16G 实例数/内存/公平性 | §6 | 已答（含 `[推断]` 边界） |
| 纯收益 vs 永久账单/永久税 | §7 | 已答（逐项分类） |
| N 实例 live 实测 | §8 | `[UNMEASURED]`（需协同，本叶未起实例） |

**关键算术反事实核对（非新判据红先证）**：本 WP 未新增机测判据，故不适用"新增判据先红后绿"。对关键算术做了反事实核对：若把 N=4 当"4 套完整栈"重复计核/桥，WS = 4×(367.3+321.9+5.4+8×20) = 3418.4MB；按共享核/桥修正后 = (321.9+5.4)+4×(367.3+8×20) = 2436.5MB；差值 981.9MB = 3×321.9 + 3×5.4，恰好等于"多算 3 份核 + 3 份桥"。这证明 §6.1 的修正不是笔误。

---

## 1. 结论摘要

1. **当前多实例不是"多租户"，而是"多个完整 UI 争用一套全局单点"**：共享核 1 个进程 / 1 个 loop，共享桥 1 个进程 / 1 个常驻 event loop；每实例 1 条 GES SSE 客户端，桥为每条客户端再建 1 条核上游订阅，且核事件不做 session 过滤（全量透传）。N 实例 = N 份全量事件重复解析。`[代码事实]`
2. **最危险的隐问题不是单实例 363ms，而是共享核/桥故障的 N 倍波及 + 资源门只看 avail**：实测 3 个 opencode 进程 private 合计 5999.8MB，而 avail 仍 14020MB；共享核曾因 avail 2927MB 死亡并被 guardian 重生（2026-11-03）。`[实测]`
3. **SSE 客户端默认上限 8 是当前最硬的实例数天花板**：硬上限 8 条客户端；设计预算按 N=6 GES + 2 探针，N=7/8 可起但没有探针余量，第 9 条快速 503。它不是物理定律；抬上限只把 O(N) 上游/解析压回单 loop，不会消除重复。`[代码事实]`
4. **8G**：1 个 full SI，或 2 个浅隔离实例（8–16 hot×10–20MB）可运行；3 个是硬上限且不能再带独立 agent 宿主；100 concurrent 不可行。**16G**：2 个 full SI 或 4 个浅隔离；6 个浅隔离仅在 H=8 且限制 agent 时可行；100 resident 需 cold snapshot，100 concurrent 仍需核分片。`[推断，基于 sensitivity_ws + 实测组件]`
5. **纯收益**：桥单上游去重、确定性端口、共享 vite（dev-only）。**永久税**：N 路复用生命周期、全局准入、公平调度、核分片、薄宿主隔离。**核分片在 ≤100 阶段是永久税 >> 收益，不建议本轮做。**

---

## 2. 现状基线（实测）

### 2.1 组件内存与进程（2026-11-10 07:50:34）

| 组件 | WS (MB) | Private (MB) | 说明 |
|---|---:|---:|---|
| 核 `opencode` pid 20004（4096 owner） | 321.9 | 971.6 | 单进程；SDK DB 7634 sessions / 2532 eureka / 29282 messages / 81369 parts |
| 桥 `python` pid 3084（8770 owner） | 5.4 | 76.5 | 单进程；单全局 event loop |
| Cherry UI 进程树（6 进程） | 367.3 | 1107.3 | 当前无 dev server（5173/9333/23334 为空） |
| agent 宿主 pid 9280 | 1456.4 | 2609.2 | 独立 `opencode` 进程 |
| agent 宿主 pid 25268 | 923.2 | 1312.0 | 独立 `opencode` 进程 |
| agent 宿主 pid 30484 | 1063.9 | 2078.6 | 独立 `opencode` 进程 |
| **UI+核+桥合计** | **694.6** | **2155.4** | 共享基线 |
| **3 个 agent 宿主合计** | **3443.5** | **5999.8** | 与 UI/核/桥分开 |

`[实测]` 数字直接来自 `env_snapshot.json.processes` 与 `derived_models.json.memory.measured_now`。

### 2.2 口径校正（很重要）

1. **今天没有 dev 实例**：`ports.5173=""`、`ports.9333=""`、`ports.23334=""`；所以 367.3MB 是 **UI 进程树**，不含 vite/dev stack。`AGENTS.md §4.16` 的"单 dev 实例 ≈2.6GB WS / 15 进程"是 2026-10-08 实测，**今天未复测**。用 367.3MB 推 8G/16G 会低估 dev 多开成本。`[实测 + 历史]`
2. **`0.9GB/subagent` 是口径混淆**：`derived_models.json.memory.correction_0_9gb` 明确——0.9GB 不是"核内一个活跃 session 的边际"，而是**独立 agent 宿主进程**的量级（实测 WS 923–1456MB / private 1312–2609MB）。核 private 971.6MB 承载 7634 sessions；"每个 subagent 0.9GB"不能直接乘进共享核预算。`[实测 + 已校正]`
3. **Private 远大于 WS**：Cherry 树 private/WS ≈ 3.0×；核 ≈ 3.0×。资源门若只看 avail / WS，会低估 commit 压力。`[实测]`

---

## 3. 隐问题表（Q4 现状）

> 严重度：Critical = 可导致全实例同时失败或数据/治理错乱；High = 显著限制规模或公平性；Medium = 可运维但会持续制造漂移/成本。

| ID | 隐问题 | 证据（实测 / 代码事实） | 严重度 | 判定 |
|---|---|---|---|---|
| H1 | **SSE 客户端硬预算 8**：每实例 1 条 GES；硬上限 8 条客户端（设计预算 N=6 GES + 2 探针；N=7/8 可起但无探针余量）；第 9 条快速 503，不建核订阅 | `u0_capacity_params.py:138-141`（`BRIDGE_SSE_CLIENT_MAX=8`，注释写明 N=6 GES + 2 探针）；`u0_http_bridge.py:4557-4576`（token 失败 503 + Retry-After）；`:5328`（`BoundedSemaphore(8)`）；`GlobalEventStream.ts:1-9,235`（每主进程 1 条） | High | 实例数天花板，不是物理定律；env 可抬，但抬了只会加重上游/loop |
| H2 | **每实例一条核上游订阅**：桥对每条 SSE 客户端调用 `connect_event_stream()`，不是桥内单上游扇出 | `u0_http_bridge.py:4538-4541,4582`（`_sse_flow` 内建核订阅）；`:4686`（断流重连再建一条）；`u0_kernel_adapter.py:1352-1402`（`GET /event`） | Critical | N 实例 = N 条核 SSE；核侧连接/序列化/内存 O(N) |
| H3 | **全量事件**：核事件不按 session 过滤；`session_id` 只用于治理事件定向注入，不改变核事件透传 | `u0_http_bridge.py:4517-4523`（"事件一律全局透传，不再按 session 过滤"）；`GlobalEventStream.ts:4-9`（客户端按 sessionID 分发，连接 O(1)）；`opencode/.../groups/event.ts:14-16`（单 `/event` 流） | Critical | 每个实例都收全量事件；N 份重复解析/带宽 |
| H4 | **单核单 loop**：核是 1 个 `opencode serve` 进程；桥是 1 个 Python 进程 + 1 个常驻 asyncio loop；所有 SSE 流/HTTP 请求/解析共用 | `env_snapshot.json` 单核 pid 20004；`u0_http_bridge.py:261-283`（`_global_loop` 单例 + `run_forever`）；`opencode/packages/opencode/AGENTS.md` "V2 Session Core"：local Session drains process-local until clustering is implemented | Critical | 一个租户的事件风暴/重负载可拖慢所有实例；无进程级隔离 |
| H5 | **`~0.9GB/subagent` 口径错误**：把"独立 agent 宿主进程"当成"核内 session 边际" | `derived_models.json.memory.correction_0_9gb`；`env_snapshot.json` 3 个 opencode 进程 WS 923–1456MB | Medium | 按 0.9GB×100 做预算会严重高估共享核成本；按 0.9GB 做单实例上限又会低估 agent 宿主 |
| H6 | **故障不对称**：共享核/桥故障 = 所有实例同时失联；单实例 UI 崩溃 = 只影响自己 | 见 §4.2 实测事件：共享核 34132 因 avail 2927 死亡、guardian 5 次 spawn gate 拒、00:56:16 自愈（`OFFSET_REGISTRY.md:94`）；核 32628→40016 两次自愈（`:95`）；桥 8770 DOWN（`:48`）；f27 核 degraded/自愈（`:90-91`） | Critical | 实例越多，命中共享故障的概率越高；共享面是 N 倍 blast radius |
| H7 | **端口漂移**：API Server 动态 +1（上限 +20）；核 4096 被非本工程占用时 4096..4115 回退；CDP 可能落在 Windows 保留段/被系统进程占用而 EACCES | `STARTUP.md:9-10,14,72,100,243`（API 动态/核回退/端口谱）；`OFFSET_REGISTRY.md:42`（offset 30 vite 5203 EACCES/10013）、`:88`（offset 23 cdp 9356 被 gsupservice.exe 占用）；`:81`（dev-24 计划 23557、实际 23357） | Medium | 计划面与事实面分叉；启动失败/证据对不上；只能靠 runtime_ports + owner 兜底 |
| H8 | **共享配置 / 模型绑定不隔离**：provider key-only 写 per-instance 死文件且 shared 跳过重启 → 核侧不生效；模型绑定写在共享核 DB → 影响所有实例 | `OFFSET_REGISTRY.md:50`（f31 D3：key-only L2 FAIL，"provider 写入 per-instance 死文件且 shared 跳重启"）；`:97`（f26 在共享 DB 绑定 `eureka.model`，并备份 DB） | High | "每实例独立配置"是假象；共享核是单一配置真相 |
| H9 | **治理键互覆**：模式审计/模式状态是单文件（`mode_switch.jsonl` / `bridge_mode.json`）；`.eureka/.anchors` 是单命名空间；共享桥是单写者但无 tenant 维度 → 后写覆盖先写 | `u0_mode_control.py:66-68`（默认 `_DEFAULT_AUDIT_PATH = <root>/.eureka/config/mode_switch.jsonl`、`_DEFAULT_MODE_STATE_PATH = data/logs/bridge_mode.json`）；实测 `.eureka/config/mode_switch.jsonl` 单文件 4855B；`.eureka/.anchors/state` 单目录（只读观测，不写入） | High | 两个实例同时切模式/写锚点 = 语义覆盖；审计可 append 但状态是 last-writer-wins |
| H10 | **资源门只看 avail**：§4.15/§4.16 的门是 `avail ≥6144MB` + 本进程 RSS >1GB 停手；不建 commit/private 预算，不预留核/DB/磁盘，不按实例配额 | `AGENTS.md:455,467,491,510,515`；`derived_models.json` 3 agent private 5999.8MB vs avail 14020MB；`OFFSET_REGISTRY.md:94`（两 dev 并存 avail 2927 → 旧核死亡）、`:101`（avail 9246→5579 <6144 中止） | Critical | "avail 够"不等于 commit 够；多实例可一起过门然后一起把核拖死 |
| H11 | **无公平性**：worker 24 / SSE 8 / HTTP 32 全局共享；无 per-tenant 配额/权重/优先级；核 loop 单点 | `u0_capacity_params.py:84,93,97,105,141`；`u0_http_bridge.py:261-283`；`AGENTS.md:471`（共享 1 核 + 1 桥，worker/SSE/HTTP 单点定义） | Critical | 一个租户的 100-subagent 风暴可饿死其他租户的 GetHistory/SSE；无 SLO 隔离 |
| H12 | **SSE 无 replay，重连靠历史重拉**：桥断流/核重启后事件不重放；`GlobalEventStream` 以重连 + 历史重拉兜底 | `u0_http_bridge.py:4655-4698`（重连，预算 3 次）；`GlobalEventStream.ts:47-64`（重连 1s / 看护 15s） | High | N 路复用会放大"重连窗口丢事件"的正确性负担；需要 per-client resume 语义 |
| H13 | **共享 DB 单文件 1.2GB / 7634 sessions**：所有实例/子代理写同一 `opencode-dev.db`；`max_children_per_parent=72` | `env_snapshot.json.kernel_db`（1235.9MB / 7634 / 2532 / 29282 / 81369 / max 72）；`STARTUP.md:241`（真相源路径） | High | DB 锁/写放大/迁移是全局故障面；72 是当前已观测上限，>100 尚未实证 |

**隐问题之间的耦合**：H2/H3/H4/H11 是同一根因的四个面——**"没有多路复用层，也没有租户调度层"**。只加 SSE slot（H1）或只改资源门（H10）都不能消除 O(N) 重复和饥饿；必须同时有"单上游扇出 + 每客户端有界队列 + 全局准入/配额"。

---

## 4. 故障域与公平性分析

### 4.1 故障域矩阵

| 触发 | 波及面 | 恢复路径 | 证据 |
|---|---|---|---|
| 核进程崩溃 / OOM | **全部实例**：SSE 断、在飞 prompt 丢、治理事件停、历史拉取失败 | kernel guardian 重启核；桥/客户端重连（`MAX_RECONNECT_ATTEMPTS=3`）；历史重拉兜底 | `env_snapshot` 单核；`u0_kernel_adapter.py:277`；`OFFSET_REGISTRY.md:94-95` |
| 桥进程崩溃 | **全部实例**：SSE/治理/GetHistory 同时不可用 | start_dev 桥守护退避重启；GES 1s 重连 + 15s 看护 | `STARTUP.md:91`；`GlobalEventStream.ts:47-64`；`OFFSET_REGISTRY.md:48` |
| 共享核事件风暴（单租户 100 子代理） | **全部实例**：核 loop / 桥 loop / 每实例 SSE 解析同时变慢；p95 抬升 | 无自动隔离；只能等风暴结束或人工降载 | `u0_http_bridge.py:261-283,4517-4542`；R10 p95 757ms busy-window |
| 单实例 UI 崩溃 | **仅该实例**：核/桥/其他实例不受影响 | 重启该实例；attach 共享核/桥 | 架构事实（每实例独立 Electron 树） |
| 单实例端口撞号/保留段 | **仅该实例**：起不来或 CDP 不可用 | 换 offset；预检 bind；runtime_ports 为准 | `OFFSET_REGISTRY.md:42,88` |
| 单实例治理写 | **全局语义**：模式/锚点状态被覆盖；审计 append 但状态 last-writer-wins | 人工对账；无 tenant 命名空间 | `u0_mode_control.py:66-68`；`.eureka/config/mode_switch.jsonl` 单文件 |
| 单实例配置写 | **共享核语义**：provider/model 绑定影响所有实例；per-instance 写可能不生效 | 重启共享核才可能生效（需协同） | `OFFSET_REGISTRY.md:50,97` |

**结论**：当前架构的故障域是"**共享面 N 倍、租户面 1 倍**"。多开不是把风险摊薄，而是把共享面风险集中；实例数越多，单租户触发共享故障的概率越高。**要提升实例数，先降低共享面 blast radius，而不是先加实例。**

### 4.2 实测故障事件（共享面）

- **2026-11-03 00:49:56**：共享核 4096 degraded（lease degraded / pid 34132 不存在 / 桥 kernelChannel=down）；00:57:06 由 guardian 自愈（generation 3 / pid 32628）。`OFFSET_REGISTRY.md:90-91`
- **2026-11-03 01:25:21–44**：共享核 32628 → 40016（generation 4），执行者未重启；f29 记录"第二次自愈"。`OFFSET_REGISTRY.md:95`
- **2026-11-03 00:50:02**：f34 记录共享核 degraded；00:56:16 guardian 自愈（pid 32628 / generation 3）。`OFFSET_REGISTRY.md:92`
- **2026-11-03 f29**：两 dev 并存 avail 2927MB → 旧核 34132 死亡；guardian 5 次 spawn gate 拒（avail 3684–4643 < 6144）；停 dev 后 00:56:16 自愈。`OFFSET_REGISTRY.md:94`
- **2026-10-19**：f31 收尾发现共享桥 8770 DOWN（未自行重启，登记 incident）。`OFFSET_REGISTRY.md:48`
- **2026-10-21**：f31 记录共享 4096 closed / 8770 closed（外部波动，非本组重启）；说明共享面并非高可用。`OFFSET_REGISTRY.md:58-59`

这些事件共同证明：**共享核/桥是真实的单点故障源，不是理论风险；且故障发生时所有 attach 实例同时受影响。**

### 4.3 公平性缺口（为什么"没有公平"）

1. **事件复制不公平**：一个租户的 N 个子代理事件，会被复制到所有实例的 SSE 流；风暴成本由**所有租户**承担。`[代码事实]`
2. **单 loop 不公平**：核/桥各一个 loop；一个租户的解析/序列化占用，直接推迟其他租户的帧。`[代码事实]`
3. **全局池不公平**：worker 24 / SSE 8 / HTTP 32 是全局 semaphore；先到先占，无 per-tenant 保留/权重。`[代码事实]`
4. **准入不公平**：资源门只看全局 avail，不看"谁占了多少"；先启动的实例可以先吃满预算，后来者被拒。`[代码事实 + 实测]`
5. **优先级缺失**：终止/控制事件与后台流式/历史快照共用一条通道；没有 urgent lane，长任务可压住终态。R10 已实测 p95 757ms 的 busy-window 碰撞。`[实测]`
6. **治理无租户维度**：模式/锚点/审计是单命名空间；两个租户对同一 key 的写入是覆盖关系。`[代码事实]`

**公平性判据建议（R11 可用）**：在单租户风暴下，其他租户的 `GetHistory p95` 与 `SSE 帧→renderer p95` 的相对劣化 ≤ X%（X 由 R11 实测标定）；无此判据，任何"多实例"都只是"多开"，不是"多租户"。

---

## 5. 候选架构（Q4）

### 5.1 主表（机制 / 收益 / 分类）

| 候选 | 机制 | 主要收益 | 分类 |
|---|---|---|---|
| **A. 桥单上游 + N 路多路复用** | 桥只建 1 条核 `/event` 上游；解析一次；按 session/tenant 扇出到 N 个客户端 sink；每 sink 有界队列 + 丢弃/背压策略；可选服务端会话过滤 | 核订阅 N→1；事件解析 N→1；上游网络 N→1；桥 loop 负载从 O(N×events) 降到 O(events + 扇出)；公平性有了落点（每 sink 队列/权重） | **上游单订阅 = 纯收益；N 路复用 = 永久税（可控）** → 条件收益 |
| **B. 共享 vite** | 1 个 vite dev server 服务 N 个 renderer；每实例仍独立 Electron/userData | 去掉 N-1 个 vite 进程/构建缓存；启动更快；HMR 一份；dev 内存显著下降 | **dev/test 纯收益；永久税 = 版本耦合/HMR 联动/共享故障** |
| **C. headless 测试档** | 测试实例无窗口/离屏渲染；只跑主进程 + preload + CDP；或隐藏窗口 | 去掉窗口/GPU/合成开销；测试密度上升；符合 §4.15 无可见窗纪律 | **条件收益**（若仍要测 UI，离屏仍占 renderer；不是纯收益） |
| **D. 确定性端口** | 每实例领一个端口块（vite/cdp/api）；spawn 前 127.0.0.1+0.0.0.0 双绑预检；排除 Windows reserved ranges；lease + PID/heartbeat；失败 fail-closed，不再静默 +1 | 消除计划/事实分叉；启动可复现；证据可对账；减少 EACCES/10013 类失败 | **纯收益 + 小额永久税（allocator/lease）** |
| **E. 全局准入** | 单准入服务/租约：按 WS+commit+磁盘+事件率+SSE slot+端口块做预算；per-tenant 配额；排队/拒绝带理由；lease TTL + 崩溃回收 | 把"avail 够"升级为"commit/配额够"；防共享核 OOM；给公平性一个执行点；N 可预测 | **条件收益 + 永久税（状态机/租约/策略）** |
| **F. 核分片** | 多个核进程（按 tenant/project 分片）；桥按 session 路由；每片独立 DB/loop | CPU/loop 隔离；故障隔离；真正的并行 | **永久税 >> 收益（≤100 阶段）**；破坏单核单真相/治理对账；opencode clustering 未实现 |
| **G. 薄宿主多租户** | 1 个 Electron main + 1 个 API server + 1 个 vite；N 个 renderer 窗口/分区；共享核/桥 | 去掉 N-1 套 main/API/vite；密度最高；一个端口/一个 dev server | **条件收益 + 永久税（隔离/安全/故障域）**；后期再做 |

### 5.2 九维永久账单矩阵

> 九维 = 架构债 / 维护复杂度 / 运行时开销 / 正确性语义 / 平台锁定 / 测试矩阵 / 故障域 / 治理 / 可观测性。单元格为"引入后必须长期承担什么"。

| 候选 | 架构债 | 维护/复杂度 | 运行时开销 | 正确性/语义 | 平台锁定 | 测试矩阵 | 故障域 | 治理 | 可观测性 |
|---|---|---|---|---|---|---|---|---|---|
| **A. 单上游 + 多路复用** | 桥变成 stateful fan-out hub：订阅生命周期、每 sink 队列、慢客户端隔离、断线/重连/resume、事件去重/顺序 | 新增 sink 状态机、背压策略、过滤规则、重连恢复；比现在多一层 | 桥常驻内存略增（每 sink 有界队列）；CPU 从 N×解析降到 1×解析 + N×写 | 必须钉"同一事件对所有 sink 的顺序一致"；服务端过滤不能改变事件语义；断线窗口可能丢事件，需 resume 或明确 at-most-once | 无新增（Python/HTTP） | 需 N sink 并发/慢 sink/断线/过滤/顺序/重连矩阵；比现在大 | 桥本身已是单点；fan-out bug 会同时影响所有客户端（但上游只有 1 条，核侧 blast 降低） | 不改变治理单写者；但桥需知道 tenant/session 映射（只读） | 每 sink 队列深度/丢弃/重连/过滤命中；新增 counters + 阈值 |
| **B. 共享 vite** | 一个 dev server 服务多实例；构建缓存/HMR 共享 | 版本/分支隔离消失；HMR 联动；dev server 生命周期需统一 | 少 N-1 个 vite 进程（历史口径 ~1.4GB/进程，需复测）；启动快 | 不改产品语义（dev-only）；但"测试的不是同一份构建"风险 | Node/vite（dev-only） | 需多客户端 HMR/缓存失效矩阵 | vite 崩溃 = 所有 dev 实例白屏；比现在共享面更大 | 无 | HMR 客户端数/构建耗时/缓存命中 |
| **C. headless 测试档** | 第二条启动路径；headless 与 headed 的 parity | 需要维护两套启动/调试/截图 | 去掉窗口/GPU；若离屏渲染仍占 renderer，省的是 GPU/合成，不是全部 UI 内存 | 测试覆盖可能偏离真实 UI；CDP/事件时序可能不同 | Electron/Chromium | 双路径矩阵；UI 回归需 headed 复核 | 测试装置自身故障；不影响产品 | 无 | headless 就绪/CDP/帧率/内存 |
| **D. 确定性端口** | 端口 allocator + lease + 预检 + 回收 | 新增分配服务/脚本；reserved range 维护；stale lease GC | 启动多一次 bind 预检（毫秒级） | 不改产品语义；但端口块用尽需排队/拒绝 | OS 网络栈（Windows reserved ranges 会变） | 端口冲突/保留段/崩溃回收/并发领用矩阵 | allocator 故障 = 起不来；但比"静默 +1 到错口"更可诊断 | 无 | 端口块占用/lease 年龄/预检结果/失败原因 |
| **E. 全局准入** | 准入状态机 + 租约 + 配额 + 公平策略 + 崩溃回收 | 新增服务/协议；策略调参；override 通道 | 启动前一次预算查询；常驻少量状态 | 不能把"拒绝"写成"故障"；lease 过期/脑裂需 fail-closed；配额不能让治理/人类操作被饿死 | 无新增 | 预算边界/并发领用/lease 过期/崩溃回收/配额/优先级矩阵 | 准入服务是新的单点；必须允许人类 override，且不能让 stale lease 永久阻塞 | 容量预算成为单写者（与治理单写者同向）；需审计 | 预算/已用/拒绝原因/队列/lease 年龄；告警阈值 |
| **F. 核分片** | 多核/多 DB/路由/分片键/迁移/跨片查询 | 最高：会话路由、跨片 list/search、配置复制、版本升级 | N 个核进程（每个 ~1GB private 量级）+ N 个 DB；内存先爆 | 破坏"单核单真相"；治理/对账/审计需跨片；会话迁移复杂 | 无新增（但依赖 opencode 未来 clustering） | 分片路由/跨片/迁移/故障/一致性矩阵；巨大 | 单核故障只影响一片（好）；但路由/迁移是新故障源 | **与治理单写者冲突**：需重新定义 anchor/DB 的权威片 | 每片健康/路由命中/跨片延迟 |
| **G. 薄宿主多租户** | 一个 main/API/vite 服务多 renderer；tenant 生命周期/隔离 | IPC 路由、窗口管理、tenant 数据目录、权限边界 | 去掉 N-1 套 main/API/vite；密度最高；renderer 仍需内存 | renderer store/IPC 必须 tenant 隔离；一个 renderer 崩溃不能拖垮其他 | Electron（强锁定） | 多窗口/IPC/隔离/崩溃/权限矩阵 | 一个 main 崩溃 = 所有 tenant（比现在更集中）；renderer 崩溃可隔离 | 单 main 是单写者；治理权限需 tenant 维度 | 每 tenant 窗口/IPC/内存/崩溃 |

### 5.3 推荐组合（供 R11 决策，不是实现）

- **P1（先做，收益/成本比最高）**：**A + D + E**。A 去掉 O(N) 上游/解析并给出公平落点；D 消除端口漂移；E 把资源门从 avail-only 升级为预算/配额。三者都不改产品语义，但都触及共享面，需跨支线协同。
- **P2（dev/test 专用）**：**B + C**。共享 vite 与 headless 测试档只服务测试/开发，不进产品运行时；先做 B（纯收益），C 视"是否仍要测 UI"决定。
- **P3（后期）**：**G**。薄宿主是密度终局，但隔离/安全/故障域账单大；应在 A/E 稳定、tenant 语义清楚后再做。
- **不做（本轮）**：**F 核分片**。在 ≤100 目标下，分片的 DB/路由/治理账单远大于收益；opencode 源码明确 local Session drains process-local until clustering is implemented。除非 R11 实测证明单核 loop 是 100 的硬瓶颈，否则不启动。

---

## 6. 8G / 16G 民用机可行性

### 6.1 计量口径（必须先钉）

1. **WS vs private/commit**：`derived_models.feasibility` 明确"private/commit is the tighter budget"。本报告给 WS 与 private 下界；private 上界 `[UNMEASURED]`。
2. **共享核/桥不重复计**：`derived_models.memory.formula` 的 `M_instance = M_ui + M_kernel_idle + M_bridge + H_hot*m_session + ...` 在"每实例独立核"时成立；当前是**共享核/桥**，N 实例时核/桥只算一次。修正：
   `M_shared(N,H,m) = M_kernel + M_bridge + N*(M_ui + H*m)`。
   反例见 §0：N=4 时 naive 多算 981.9MB。
3. **per-session 边际 `m_session` = `[UNMEASURED]`**：`derived_models.memory.formula.m_session_status` 明确未测。下表用 `sensitivity_ws` 的 10/20/50MB 三档，不给单点结论。
4. **4G/实例上限的口径未定**：若指 RSS/WS，2.6GB 的 full SI 可满足；若指 commit/private，当前数据不足以裁定 full SI 是否满足 4G。**R11/WP4 必须先钉"4G 是 RSS 还是 commit"。** `[UNMEASURED]`

### 6.2 场景表（`[推断]`，基于 sensitivity_ws + 实测组件）

> 假设：浅隔离实例 = 共享核/桥 + 本实例 UI + 本实例 H 个 hot session；`m` = 10/20/50MB WS；private 下界 = 实测 UI private + 核/桥 private（不含 per-session private，因为未测）；agent 宿主按实测 1.3–2.6GB private 另计。8G 预留 OS/其他 ~2.5GB；16G 预留 ~2.5GB。

| 机型 | 模式 | N | WS 估算 (MB) | private 下界 (MB) | 判定 |
|---|---|---:|---:|---:|---|
| 8G | full SI（独立核/桥/UI） | 1 | 2.6GB + H*m ≈ 2.8–2.9GB | 未测；按 WS×1.7 粗估 ~4.4–4.9GB | 可行但紧；4G commit 口径未定 |
| 8G | 浅隔离 H=8,m=20 | 2 | 1381.9 | 3262.7（不含 session private） | **可行**（+1 agent ≈ 4.6GB） |
| 8G | 浅隔离 H=8,m=20 | 3 | 1909.2 | 4370.0 | 上限；+agent 易越 8G |
| 8G | 浅隔离 H=8,m=20 | 4 | 2436.5 | 5477.3 | **不推荐**（+agent/OS 越界） |
| 8G | 100 concurrent（单实例） | 1 | 2694.6（H=100,m=20） | 未测；>4GB 风险高 | **不可行**（违反 4G/实例） |
| 16G | full SI | 2 | ~5.2GB + H*m | 未测；粗估 ~8–9GB | 可行 |
| 16G | 浅隔离 H=8,m=20 | 4 | 2436.5 | 5477.3 | **可行**（+2 agent ≈ 8.1GB） |
| 16G | 浅隔离 H=16,m=20 | 4 | 3076.5 | 5477.3 | 可行；更紧 |
| 16G | 浅隔离 H=8,m=20 | 6 | 3491.1 | 7691.9 | 可行但贴线；SSE 8 上限内；需限 agent |
| 16G | 100 resident（8–16 hot + cold） | 2 | ~2.4–3.4GB | 未测；需 WP4 冷热分层 | 目标形态；非 concurrent |
| 16G | 100 concurrent | 1–2 | 5.4GB+（2×2694.6） | 未测；>8GB 风险 | **不可行**（需分片/降并发） |

**读法**：上表是 WS 下界；private/commit 通常更紧（实测 Cherry private/WS ≈3×）。所以"8G 跑 3 个浅隔离"只在 **没有独立 agent 宿主、且 per-session private 很低**时成立；有 agent 宿主时应按 2 个算。`[推断]`

### 6.3 100 subagent 的边界

- 当前 DB 证据：`max_children_per_parent=72`（`env_snapshot.json.kernel_db`）——**>100 尚未在核 DB 中实证**；C1 的 >100 是目标，不是现状。
- **100 concurrent**：单实例 H=100,m=20 → 2694.6MB WS；8G/4G 上限直接破；16G 也只剩很少余量给 UI/核/agent。**8G/16G 都不应承诺 100 concurrent。**
- **100 resident**：可行形态是"8–16 hot + 其余 cold snapshot / 懒加载"（WP4 的目标）。8G 只能 1 个实例；16G 可 2 个实例；前提是 cold 部分不常驻、且准入能压住并发。`[推断，与 derived_models.feasibility 一致]`

### 6.4 8G/16G 下的公平性

- **8G**：没有余量再起第二个核；公平性只能在**桥/准入层**做（每 sink 有界队列、per-tenant 配额、urgent lane）。核 loop 仍是共享的，所以"一个租户 100 子代理拖慢所有租户"在 8G 上**无法靠分片消除**，只能靠准入限制其并发/事件率。
- **16G**：可以负担 2 个 full SI，用"进程级隔离"换公平性/故障隔离；代价是核/桥/DB 变成两份，治理单写者与对账要重定义。若不做 SI，则与 8G 一样，公平性仍靠桥/准入。
- **结论**：8G/16G 的公平性不是"内存够就自然有"；它是**准入 + 队列 + 优先级**的函数。内存只决定"能起几个"，不决定"是否公平"。

---

## 7. 纯收益 / 条件收益 / 永久税（Q4 必答）

| 措施 | 纯收益（无持续成本或成本可忽略） | 永久账单 / 永久税（持续成本） | 分类 |
|---|---|---|---|
| 桥**单上游**去重（只建 1 条核 `/event`） | 核订阅 N→1；核侧连接/序列化/内存 N→1；上游网络 N→1 | 无（若只做单上游、不做扇出，则客户端仍需各自拿数据——所以必须配扇出） | **纯收益**（组件级） |
| 桥 **N 路多路复用 / 扇出** | 解析 1×；每 sink 独立队列；公平性落点；会话过滤可降每客户端带宽 | fan-out 生命周期/慢 sink/重连/resume/顺序/过滤正确性/测试矩阵；桥成为 stateful hub | **永久税（可控）** → 整体条件收益 |
| 共享 vite | 少 N-1 个 vite 进程；启动快；HMR 一份 | 版本/分支隔离消失；HMR 联动；vite 崩溃波及所有 dev 实例 | **dev/test 纯收益**；产品无税 |
| headless 测试档 | 去窗口/GPU/合成；测试密度上升 | 双路径 parity；若离屏仍渲染，省的不是全部 UI 内存；调试/截图成本 | **条件收益**（不是纯收益） |
| 确定性端口 | 消除漂移/计划-事实分叉；启动可复现；证据可对账 | allocator/lease/预检/GC；Windows reserved ranges 维护；端口块用尽需排队 | **纯收益 + 小额永久税** |
| 全局准入 | 防共享核 OOM；把 avail-only 升级为预算/配额；N 可预测 | 准入状态机/租约/配额/公平策略/override；新单点；stale lease 风险 | **条件收益 + 永久税** |
| 核分片 | CPU/loop 隔离；故障隔离；真并行 | 多核/多 DB/路由/跨片查询/迁移/治理对账；内存先爆；opencode clustering 未实现 | **永久税 >> 收益（≤100 不做）** |
| 薄宿主多租户 | 去 N-1 套 main/API/vite；密度最高 | tenant 隔离/IPC/安全/一崩全崩/测试矩阵；Electron 锁定 | **条件收益 + 永久税（后期）** |
| per-tenant 配额 / 公平调度 | 防 noisy neighbor；SLO 可定义 | 调度器/策略/观测/调参；与核 loop 共享的矛盾仍在 | **永久税（必要）** |
| 会话过滤（扇出时按 session 只发相关事件） | 每客户端带宽/解析下降；隐私面更小 | 事件→session 映射正确性；过滤不能改变事件语义；mask/unknown 事件处理 | **条件收益** |

**一句话**：**"少复制"（单上游/共享 vite/确定性端口）多是纯收益；"多租户化"（扇出/准入/公平/薄宿主/分片）都是永久税。** 人类已给定"愿付多实例薄化/队列/准入/核热池"（plan §8），所以 A/D/E 在支付意愿内；F 不在。

---

## 8. 未测项与不可决定（诚实边界）

| # | 未测项 | 为什么未测 | 需要什么才能定 |
|---|---|---|---|
| U1 | **N 实例 live（2/4/6 实例 + 事件风暴）** | 本叶禁起 dev 实例；需先跨支线协同/资源计划 | group lead 批准 + offset 领用 + F40 适配器 + 资源门 |
| U2 | **`m_session` / per-session private** | 需隔离核 + synthetic sessions；`derived_models` 明确 UNMEASURED | WP4 的隔离核实验 |
| U3 | **实际 SSE 客户端数 / 上游订阅数 / 事件率** | 当前无 dev 实例；只有代码/参数 | 在 1 个实例上读 `/healthz bridgeCounters` + 核连接数 |
| U4 | **N 实例下核 loop / 桥 loop 的 CPU 饱和点** | 同上；不能靠推断代替 profiler | R11 画像（核/桥 CPU、事件率、队列深度） |
| U5 | **公平性 p95（单租户风暴对其他租户）** | 需 N 实例 + 受控风暴 | R11 A/B：storm on tenant A，测 tenant B 的 GetHistory/帧→renderer p95 |
| U6 | **治理键冲突频率/后果** | 需两实例并发写模式/锚点；本叶未起实例 | 两实例受控实验（只读观测 + 审计对账） |
| U7 | **100 subagent live** | DB 实测 max children=72；真 100 需人类批准 + 资源计划 | WP4/WP6 的 synthetic/replay + 小规模 live 递进 |
| U8 | **今天 dev stack 的真实内存** | 当前 5173/9333 为空；2.6GB 是 2026-10-08 历史值 | 起 1 个 dev 实例测 WS/private/commit（需协同） |
| U9 | **4G/实例上限的计量口径（RSS vs commit）** | 约束只写"单实例上限 4G"；现有数据不足以裁定 full SI | 人类/WP4 先钉口径，再测 |

**不可决定（R10.1 内）**：8G 上"2 个 full SI + 1 个 agent 宿主"是否可行——取决于 private/commit 与 per-session private，二者均未测；本报告只给 `[推断]` 区间，不写成 PASS/FAIL。

---

## 9. 独立复核请求（叶的自检边界）

本报告是自建分析，关键数字建议由 **group lead 或另一叶盲复算**（只读、不重跑 live）：

1. `694.6 = 367.3 + 321.9 + 5.4`（UI+核+桥 WS）。
2. N=4/H=8/m=20：`(321.9+5.4) + 4×(367.3+160) = 2436.5`；naive `4×854.6 = 3418.4`；差 `981.9 = 3×321.9 + 3×5.4`。
3. private 下界：`N×1107.3 + 971.6 + 76.5`（N=2→3262.7；N=3→4370.0；N=4→5477.3）。
4. SSE 上限：`BoundedSemaphore(BRIDGE_SSE_CLIENT_MAX=8)` + 503 分支（代码事实；未 live 观测第 9 条 503）。
5. `max_children_per_parent=72`（DB 只读查询可复算；未做 live 100）。

**复核结论若与本文冲突，以复核为准；本文不宣称 GN-004 已通过。**

---

## 10. 三段交接（rules-5）

- **(1) 工程过程**：读 R10.1 研究计划 → 读 `env_snapshot.json` / `derived_models.json` → 读 `STARTUP.md` / `OFFSET_REGISTRY.md` / `u0_capacity_params.py` → 读桥 SSE 实现 / `GlobalEventStream.ts` / opencode `/event` 路由 / `u0_mode_control.py` 默认路径 → 反事实核对关键算术 → 写 WP3 报告与证据索引。
- **(2) 交接状态**：Q4 的隐问题/候选/8G-16G/纯收益-永久税均已答；**N 实例 live 与 per-session 边际 = `[UNMEASURED]`**；未碰禁写路径、未重启共享核/桥、未起 dev 实例。三值 = **未闭合（研究叶已交付，待组级复核/收口）**。
- **(3) 最终结果**：`test_reports/f34/r10_1/wp3/report.md`（本文）+ `evidence_index.md`；核心结论 = 多实例的瓶颈是"共享单点 + 无多路复用 + 无公平准入"，不是单实例 363ms；建议 P1 = A+D+E，P2 = B+C，P3 = G，F 本轮不做。

---

## 附录 A：Q4 子问→章节速查

| 子问 | 章节 |
|---|---|
| SSE 8 / 每实例上游 / 全量事件 | §3 H1–H3；§5 A |
| 单核单 loop | §3 H4；§4.1 |
| 0.9GB/subagent | §2.2；§3 H5 |
| 故障不对称 | §4.1–4.2 |
| 端口漂移 | §3 H7；§5 D |
| 共享配置 / 治理键互覆 | §3 H8–H9 |
| 资源门只看 avail | §3 H10；§5 E |
| 无公平性 | §3 H11；§4.3 |
| 候选 7 类 | §5.1–5.2 |
| 8G/16G | §6 |
| 纯收益 / 永久税 | §7 |
