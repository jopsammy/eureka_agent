# C2 / G14 · 实现留痕（P2）

> 顺序铁律遵守：**先修 catch_up 批事务 → 再接 router 读路径**。改动只落三处写面；未触碰 A1 唤醒 / A5 去扇出/合并 语义，未改 `execution.py` / `http_api.py` / `u0_*`。

## 1. readmodel/projector.py（先）

| 位置 | 改动 | 摘要 |
|---|---|---|
| `__init__` L376-377 | 新增 `self.catch_up_rounds = 0`、`self.last_batch` | 批事务观测（additive，不改 `stats` 形状/语义） |
| `apply_many` L512-514 | 改为委托 `_apply_batch(events)` | 批量单事务（与 catch_up 同语义） |
| `catch_up` L516-526 | 改为委托 `_apply_batch(self._source.iter_events())` | 批事务；docstring 记录根因（逐行 601 事件 ≈ 601 事务 ≈ 900ms） |
| `_apply_batch` L528-552（新增） | 物化+校验（写事务之外）→ `BEGIN IMMEDIATE` 单事务 `_apply_locked` 全量 → `COMMIT` | N 次写锁获取降为 1；账本读在锁外（不反压写路径）；异常整体 ROLLBACK |

**语义不变点**：`apply(single)` 仍单事件单事务；幂等/乱序（`seq > projected_seq`）/重建（`rebuild_all` 本就单事务）语义不变；`stats` 累计口径不变（批尾一次性累加，与逐条累加等价）。**唯一**行为差异：批中途异常由「已提交前缀 + 抛出」变为「整体回滚」（更贴近 `rebuild_all` 与契约 §一「同一事务内」的原子性，且在派生读面可重试）。

## 2. contracts/readmodel_contract@0.md（模块内 PATCH）

| 位置 | 改动 |
|---|---|
| §三（L84-88） | 新增「批事务（C2 / G14）」条：`catch_up`/`apply_many` 明示为单事务批量应用（先物化+校验于写事务之外再取写锁），对齐 §一既有「同一事务内 / 不得反压执行路径」 |
| §八（L136-141，新增） | 变更记录：`0.1.1 / 2026-11-25 / PATCH`——文档澄清，**无 schema/表结构/投影规则/读接口语义变更**；`@0` 文件名不变 |

## 3. session/router.py（后）

| 位置 | 改动 | 摘要 |
|---|---|---|
| `__init__` L271-289（新增块） | `_readmodel_*` 字段 | 开关 `EUREKA_ROUTER_READMODEL`（默认 1，`=0` 关闭）、节流 `..._CATCHUP_MS`（默认 50ms）、lock/状态计数 |
| L1080-1088 | `_readmodel_db_path()` | 解析 `EUREKA_READMODEL_DB` / `EUREKA_TRUTH_DB` / `port.db_path`；不可解析→None |
| L1091-1126 | `_ensure_readmodel()` | 三命名空间导入面（同 `event.*` 模式）惰性构造 `ReadModelProjector + ReadModelQuery`；失败 fail-open（置 `_readmodel_failed`） |
| L1128-1153 | `_readmodel_catch_up()` | 节流单飞调用 `projector.catch_up()`；异常记录并降级（不反噬请求路径） |
| L1155-1179 | `readmodel_state()` / `_readmodel_messages()` | 热读派生视图（`rm_*` 只读查询） |
| L1181-1192 | `readmodel_stats()` | 观测面（catchup_rounds/applied_total/last_catchup_ms/last_error…） |
| `_replay_messages` L1211-1214 | 取历史优先 `_readmodel_messages`；None→原样回退旧原始重放 | **只接管 fallback 历史读**；shard-alive 主路径（`messages()`→shard HTTP）不变 |
| `shutdown` L1817-1826 | 关闭 `ReadModelQuery` + `ReadModelProjector`（先于 pool/port） | 生命周期收口 |

**边界声明（INV-B-1）**：readmodel 是**派生、只读、非权威**；`state()` 仍以核/shard 为权威（不用于终止/lease 裁决）。C2 只接管「取历史」读路径（`_replay_messages`），不改 A2 的 `/state` 权威出口。

## 4. 未触碰（证据见 p0/snapshot.json）

`session/execution.py`、`session/http_api.py`、`u0_http_bridge.py`、`u0_kernel_adapter.py` mtime 前后一致；`public/**` 未改。
