# F701 AEP 设计（Adaptive Executor Pool / process-n-agent）

> **人类裁决（2026-11-10）**：F701 默认执行面 = **自适应执行池 AEP**；`process-per-agent` 只作**有界隔离层（V4 门）**，**不列红线**。
> **配套**：`M2 全程必须超越`；`V1 / 模块i` 以人类对话为裁决记录。

## 1. 术语

| 概念 | 定义 |
|---|---|
| **process** | **执行分片（executor shard）**，不是 agent 身份；一个进程承载很多 session |
| **session / agent** | 逻辑身份在真相面（日志/读模型），**不绑定进程** |
| **AEP** | Adaptive Executor Pool：N 个执行进程，session-affine 放置，按资源/会话/事件自适应扩缩 |

## 2. 关系（进程 ↔ session）

- **多对多、带 affinity**：一个 session 在同一时刻只有**一个 active executor**（lease + fencing）；一个进程承载多个 session。
- 进程可扩/缩；session 可迁移（drain + lease handoff）；**真相单一写者不变**；读模型不受影响。
- 进程扩缩**不改变** session/agent 的逻辑身份与因果顺序。

## 3. 自适应控制器

- **输入**：avail / 总 RSS / 每进程 RSS、session 总数与活跃数、agent 数、事件率、队列深度、CPU、p95。
- **输出**：N（进程数）、每进程 session 上限、预热/排空/迁移。
- **模式**：`adaptive`（自动）/ `manual`（用户设 min/max/target）/ `fixed`（钉死）。
- **防抖**：deadband + 滞回 + cooldown + **预测性扩容**（水位前扩）+ **空闲缩容**（drain 后缩）。
- **护栏**：max/min、每进程 session cap、OOM 水位、资源门（AGENTS §4.15/§4.16）、失败回退。

## 4. 设置页

- **标签**：`Adaptive` / `Manual`。
- **字段**：min/max processes、target sessions/process、内存水位、扩缩冷却。
- **只读展示**：当前 N、sessions/process、每进程 RSS、最近扩缩事件、迁移次数。

## 5. 隔离层（process-per-agent 特例）

- 高风险/不可信 agent 可 **pin 到专用进程**；**有界**、**V4 门**、资源/收益证明；默认不启用。
- 不是红线；不是默认；是 AEP 的一个模式。

## 6. 不变量（硬）

1. **一 session 一 active executor**；无 split-brain。
2. **缩容不丢 session**：drain + lease handoff + fencing。
3. **真相单写**；执行面可扩缩。
4. **不 OOM**；不超 max；不低于 min。
5. **迁移幂等**；事件顺序/因果不破。

## 7. 实验轴（并入 E0/E1/…）

- **arm**：`fixed pool` vs `adaptive pool`。
- **负载**：N=10/50/100（预注册声明）。
- **指标**：吞吐、p95、内存、扩缩次数、迁移正确性、OOM、恢复。
- **方法**：预注册 + 红先证；同夹具/同探针；装置串行。
- **风险**：抖动/thrash、迁移 split-brain、延迟尖峰、控制器调参；用滞回/冷却/drain/fencing/实验缓解。

## 8. 与 spec 的关系

- AEP = **执行面默认拓扑**；真相热面/冷面/读模型不变。
- `process-per-agent` = 隔离层（V4 门），不是红线。
- `M2 全程必须超越`；`V1 / 模块i` 以对话为裁决记录。
