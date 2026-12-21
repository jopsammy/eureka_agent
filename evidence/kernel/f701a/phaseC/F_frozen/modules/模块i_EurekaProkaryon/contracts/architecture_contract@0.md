# architecture_contract@0 · A0 最小架构与契约增量

> **身份**：F701 · A0-ARCH 产物；`modules/模块i_EurekaProkaryon/contracts/`。机器可读正本 = `architecture_contract@0.json`（本文件为人读说明，字段与 JSON 一一对应）。
> **状态**：`draft-for-downstream`，**未冻结**（冻结 = V2/s0601 + 人类批准后由 Homura 侧处理；本支线只出提案）。
> **消费方**：A0-EXEC / A0-HOT / A0-METER / A0-COMPAT / A0-READ（A0-COLD 见 `N/A` 声明）。
> **标注**：`[实测]` / `[报告声称]` / `[推断]` / `[UNMEASURED]`。本包无 live 测试，全部实测位为 `[UNMEASURED]`。

## 一、四平面最小切片（逐面一句话）

| 面 | 一句话定义（A0 最小切片） | A0 内 | 指标关联 |
|---|---|---|---|
| **执行面（AEP）** | N 个 Python 执行分片进程承载全部 session；每个 session 同一时刻只允许一个 active executor（lease + fencing），执行面只发事实、不写裁决/终态/闭合。 | 是 | M1 / M2 / M4 |
| **真相热面** | 单写者 SQLite append-only 事件账本：per-aggregate 单调 `seq`、`event_id` 主键去重、显式 `fencing_token` 校验、durable 终态事实恰好一次，且不存在硬删 API。 | 是 | M1 / M2 / M3 |
| **真相冷面** | 首轮 `N/A`：只定义异步消费界面（只读账本、可并行、可重放、不阻塞），不实现任何对账/闭合逻辑。 | **否（N/A 声明）** | — |
| **读模型** | 从事件账本按 `seq` 派生的只读投影（session/message/part/terminal + 水位），可整表删除后全量重建，任何路径都不得当权威或写回真相。 | 是 | M1 |

**为什么这四面够测 M1–M4**（回答 `tasks.md §三.1` 必答项）：

- **M1** 需要「interrupt 受理时刻 + 外部可观测静止 + durable 终态恰好一次 + 无 post-terminal」⇒ 执行面（interrupt/状态帧）+ 热面（终态事实/seq/timestamp）。
- **M2** 需要「事件吞吐 + 队列深度 + 扩缩记录 + 进程数」⇒ 执行面（AEP 控制器/healthz）+ 热面（账本行增长）。
- **M3** 需要「N_sweep 每个 N 的进程树 RSS 合计」⇒ 执行面（每 shard pid）+ OS 读数。
- **M4** 需要「外部 kill 一个执行对象 → 受影响 session 比例 / fail-closed / 有界恢复」⇒ 执行面（shard 列表/pid）+ 热面（重建来源）+ 读模型（重建路径）。
- 冷面不贡献任何一项外部观测 ⇒ 首轮 `N/A`（[推断]，须 F0 复核，见 `topology.md §三 A0-COLD`）。

## 二、AEP 增量（相对 opencode）

| 组件 | A0 要求 | 机判点 |
|---|---|---|
| **控制器** | 输入 = avail / 总 RSS / 每分片 RSS / session 总数与活跃数 / agent 数 / 事件率 / 队列深度 / CPU / p95；输出 = `n_target` / 每分片 session 上限 / 预热 / drain / 迁移；模式 `adaptive|manual|fixed` | `mode` 与 `n_target` 可从 `/healthz.pool` 读出；`fixed ⇔ manual ∧ min=max=target` 或 `mode=fixed`（三处等价） |
| **防抖** | deadband + 滞回 + cooldown + 预测性扩容 + 空闲缩容 | 每次扩/缩写 `app_scale_event`（ts / from / to / reason / cooldown_hit） |
| **护栏** | `max_shards` / `min_shards` / `sessions_per_shard_cap` / OOM 水位 / `avail ≥ 6144MB` / 失败回退 `fixed` | AEP-4；越界或回退必须留痕 |
| **放置** | `session-affine rendezvous hash`：`shard = sorted(eligible)[hash(session_id) mod len(eligible)]` | 同 `(session_id, eligible)` 必得同一 shard；写权仍由 fencing 决定 |
| **扩缩** | 先 drain 后缩；缩容完成条件 = 被移除 shard 的 active session = 0 | AEP-2；drain 前后集合差集 = ∅ |
| **drain / handoff** | drain 期不再收新 prompt；handoff 新 shard 取 `token+1`；旧 token 写入 409；边界 seq N → N+1 无空洞 | AEP-3 / AEP-5 |
| **五不变量** | AEP-1..5（见 §四） | 每条的断言与反例见 `checklist.md §十` / `tasks.md §十.2` |

**隔离层（process-per-agent）**：**不是默认、不在红线内**；A0 `disabled`；启用须 V4 + 资源-收益证明 + 有界 pin。

## 三、契约增量（相对 opencode）

| ID | 面 | 变更 | 兼容性 | 依据 |
|---|---|---|---|---|
| CI-1 | 事件信封 | canonical `id` → `event_id`；新增 `durable` / `causation_id` / `correlation_id` / `fencing_token` / `schema_version` / `appended_at_ms` | rename = MAJOR；新增字段 = MINOR | `[报告声称]` schema 现仅 id/type/data/durable{aggregateID,seq,version}/location/metadata（`opencode/packages/schema/src/event.ts:29-40`） |
| CI-2 | 终态事实 | 新增 durable `session.terminal`，partial unique index 保证每 session 恰好一次 | MINOR | `[报告声称]` 终止端点只返回受理回执，不写 durable 终态（`spec §七` 现状差距） |
| CI-3 | lease/fencing | 新增 `aep_lease` + `aep_fencing_counter`；令牌单调；冲突 409 显式失败 | MAJOR（语义收紧） | `[报告声称]` `event.ts:291-293` 静默 return；`:525-532` claim 无条件覆盖 |
| CI-4 | HTTP | 单一执行契约；新增 `GET /session/{id}/state`、`POST /session/{id}/interrupt`；`/healthz` 扩展 AEP 计数 | MINOR | `[报告声称]` V1/V2 双路径并接（`prompt.ts:1352` / `session.ts:360-382`） |
| CI-5 | 删除能力 | 不提供 remove/delete/update 已发生事实的 API | MAJOR（能力删除） | `[报告声称]` `remove()` 硬删两表（`event.ts:514-523`，调用点 `session/session.ts:630`） |
| CI-6 | 状态帧 | `{state ∈ idle|busy|terminal, version 单调, seq, fencing_token, executor_shard_id}` | MINOR | `[报告声称]` `run-state.ts:163-171` 只返回描述对象 |
| CI-7 | 池配置 | `mode` / `min_shards` / `max_shards` / `target_sessions_per_shard` / `mem_watermark_mb` / `scale_cooldown_ms` / `scale_deadband_pct` | MINOR | 新增 |

**不采用的 opencode 能力**（显式登记，避免「默认继承」）：`remove()`（硬删）；`claim()` 无条件覆盖；fencing 静默跳过；V1/V2 双执行路径中任一单独作为权威。

## 四、AEP 五不变量（唯一五条，与 FC-26 逐条一致）

| # | 不变量 | 机判 | 反例（FAIL） |
|---|---|---|---|
| AEP-1 | 一 session 一 active executor | `aep_lease` 中同 session `state='active'` 行数 ≤ 1 | 出现 2 个 active |
| AEP-2 | 缩容不丢 session | drain 前后 active 集合差集 = ∅ | 缩容后 session 消失 |
| AEP-3 | 无 split-brain | token 单调；旧 token 写入返回 409 `EUREKA_FENCING_STALE` | 旧 lease 仍可写 / 静默成功 |
| AEP-4 | OOM 护栏 | `min ≤ n_current ≤ max`；不 OOM | OOM exit / 超 max / 低于 min |
| AEP-5 | 迁移幂等 | 迁移重放两次结果一致；`seq` 无空洞 | 重放发散 / 跳号 |

> **真相单写不在五条内**：由 FC-10 + J2 + I-5 覆盖；AEP 只要求「执行面可扩缩而真相单写不变」。

## 五、回滚点

| ID | 触发 | 回退目标 | 代价 |
|---|---|---|---|
| R-ARCH | 架构契约被否决 / 与上位锚点冲突 | A0 前状态（只读蓝本，未建新核） | 零产品影响 |
| R-EXEC | AEP 异常（thrash / split-brain / OOM / FC-26 破） | 强制 `mode=fixed`（min=max=target=1），保留单执行契约与热面 | M2 轴作废；M1/M3/M4 仍可测 |
| R-HOT | 热面断言失败（seq 空洞 / 去重错 / fencing 静默 / 终态重复） | `truth_hot_contract@0` 冻结基线副本 | 重跑 A0-HOT 契约断言 |
| R-READ | 读模型不一致 / 出现权威写回 | 删除 `rm_*` 并从账本全量重建 | 读侧短暂不可用 |
| R-COMPAT | 改名提案被 V2 否决 / 兼容回归失败 | 上一版映射表；内核零改动 | 零内核影响 |

> **禁止回滚到 opencode 原始事件实现**：它带 `remove()` 硬删，回退会破坏 J2（`topology.md §十` 明确「不得降级为可硬删」）。回滚目标是**本契约的冻结基线副本**，不是上游原型。

## 六、可实验性声明（A0 必须提供什么）

| 指标 | A0 必须提供 | 外部探针读数源 |
|---|---|---|
| M1 | interrupt 受理回执含服务端单调 `accepted_at_ms`；状态帧 `idle/busy/terminal` + `version` 单调；durable 终态恰好一次；终态后无 post-terminal；SSE 帧含 `seq/event_id/fencing_token/schema_version` | `POST /session/{id}/interrupt` + `GET /session/{id}/state` + `GET /api/event` + `event.appended_at_ms` |
| M2 | `events_appended_total` 单调；`queue_depth` / `queue_depth_max`；`pool.n_current/n_target/mode`；每 shard session 计数；`N_sweep` 可配置 | `GET /healthz` + event 行增长 + `app_scale_event` + 注入器计数 |
| M3 | 每 shard `pid`；实例归属（`instance_id` / 端口 / offset）；各 N 可起停 | `GET /healthz.pool.shards[].pid` + OS 进程树 RSS |
| M4 | shard 列表含 `pid` / `active_sessions`；受影响 session 可枚举；fail-closed = 409/503 + 机器可读错误码；状态可由账本重建；恢复事件可见 | `GET /healthz` + `GET /session` + `GET /session/{id}/state` + 错误码 + 重建 |

**明确不做（A0）**：冷面实现、设置页 UI、接线、`public/` 改名落盘、process-per-agent 隔离层、其他 S5 支线功能。
**明确不得作为指标的**：渲染层指标、端到端 UI 口径、8GB/100 concurrent、process-per-agent 内存推断值。

## 七、交叉核对（本包自检口径）

1. `execution_contract@0` 的 HTTP 面 ⊇ §六 表「读数源」全部端点 ✅（逐端点见 `execution_contract@0 §二`）。
2. `truth_hot_contract@0` 字段 ⊇ A0-HOT 需要（`event_id/aggregate_id/seq/type/data/durable/causation_id/correlation_id/fencing_token/schema_version`）✅。
3. `readmodel_contract@0` 无权威写回路径（只读投影 + 重建）✅。
