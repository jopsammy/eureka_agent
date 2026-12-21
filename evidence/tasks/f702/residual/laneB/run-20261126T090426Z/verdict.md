# F702 面-B · 残差收尾叶 B（laneB）Verdict — R-3 / R-8 / R-1

- 叶：残差收尾叶 B（对象 = 面-B 剩余残差 R-3 / R-8 / R-1，按序串行）
- 人类指令：2026-11-26「面-B 残差全部搞完」
- 写面（本叶）：`readmodel/**` + 面锚点文档（face-spec / face-checklist / face-tasks）+ 测试
- 证据目录：`test_reports/f702/residual/laneB/run-20261126T090426Z/`

## 〇、结果速览

| 残差 | 交付 | 机制级判定 | 诚实边界 |
|---|---|---|---|
| **R-3** `/session` 增量 `start=` | `readmodel/query.py` `list_sessions(start=)` = `updated_at_ms` 含下界 + 230 会话契约测试 | **PASS（读模型层）** | live `GET /session` 走 `http_api→execution/router`（**他叶写面，本叶禁写**）→ 端到端 `?start=` 生效待接线叶调用 `ReadModelQuery.list_sessions(start=...)` |
| **R-8** stub→merge 契约 | `test_r8_*_green` + `test_r8_*_red_when_merge_removed` + 下游假设清单 | **PASS（RED+GREEN）** | 待独立复核 |
| **R-1** B9 per-shard 定稿 | face-spec INV-B-6 + face-checklist CP-B-B9 + `test_b9_per_shard_bound.py` | **PASS（机制级 3/3）** | 不改淘汰实现；**未引入跨分片全局锁**；待独立复核 + 人类接受 per-shard 口径 |

> 点级三值均为 `未闭合`（机制级达标，待独立复核；不宣称面闭合 / 技术全绿）。

## 一、R-3 —— `list_sessions(start=)` 读模型增量下界

**实现**（`modules/模块i_EurekaProkaryon/readmodel/query.py`）：
- 新增关键字参数 `start: Optional[int] = None`；语义 = `updated_at_ms >= start`（**含**下界），
  与 EAS `EurekaAgentService` 已发的 `?limit=200&start=<time_updated>` 增量参数同义（仅「更新方向」）。
- **不改排序契约**（仍 `created_at_ms DESC, session_id ASC`）、**不改** `limit ≤ 200`（`_MAX_LIMIT` 未动）、
  **不做无界查询**（过滤后仍取前 `limit`；`start` 与 `cursor` 可 AND 叠加）。
- 不带 `start` 时逐字历史行为；非法 `start`（负数 / bool）抛 `ValueError`。

**判据证据**（`modules/.../readmodel/test_readmodel.py::test_list_sessions_start_lower_bound_no_overlap_no_gap`，PASS）：
构造 **230** 会话（created/updated 受控严格递增）：
1. 不带 `start`：前 200（created DESC）+ keyset `next_cursor` + 次页 30，行为不变；
2. `start=updated[50]`：返回 i=50..229 共 180，**无空洞**（每个 updated≥start 均在）、**无重叠**（updated<start 一个不出现）、排序仍 created DESC；
3. 两窗口：后窗（start=updated[60]）⊆ 前窗，差集恰 `[50,60)`（区间全覆盖、无缝无叠）；
4. 边界：`start=updated[50]` 含 50；`start=updated[50]+1` 排除 50；
5. `limit=201/0` 抛错（上限不变；start 不产生无界）；`start ∈ {-1, True}` 抛错；
6. `start` + `cursor` AND 叠加结果 = i∈[50,80)。

**诚实边界（前提纠正）**：任务书「`readmodel/query.py` 是 `/session` 列表查询」与实况不符——
live `GET /session` 由 `session/http_api.py:690` → `app.service.list_sessions`（`execution.py:2102` /
`router.py:1307`）承载，**不经 readmodel**，且这三文件在**他叶写面**。故本叶把 `start=` 语义与接口
**钉死在读模型层**；端到端生效 = 接线叶在 list 路径调用 `ReadModelQuery.list_sessions(start=...)`
（router 已有 `readmodel_state` / `_readmodel_messages` 同款接入范式，新增 `readmodel_list_sessions` 即通）。

## 二、R-8 —— stub→merge 契约钉死（RED+GREEN）

**契约**：`part.text.started/delta` 先于 `message.assistant` 到达 → projector 建 stub message；
随后 `message.assistant` **必须合并到同一 message**（不产生重复行、不丢 text / 终态元数据）。

**测试**（`readmodel/test_readmodel.py`）：
- `test_r8_stub_then_assistant_merges_green`（**GREEN**）：恰 1 行 assistant、`content`=全文、
  `data.usage`=终态元数据、`rm_part` 恰 1 条且 `deltas`=chunk 数、读面 `list_messages` 单 assistant。
- `test_r8_stub_merge_contract_red_when_merge_removed`（**RED**）：把合并改成 `ON CONFLICT ... DO NOTHING`
  （去合并）→ 同一 `_stub_merge_ok` 不变量断言**失败**（stub `content` 停留 `NULL`）⇒ 判据非恒真、合并承重。

**下游消费者假设清单**：`R8_downstream_assumptions.md`（EAS GetHistory / `execution._project_history_nodes`
/ readmodel `list_messages` 稳定序 / `builtin_tools` 会话读取；面-D 渲染与面-E 测量**不依赖** message 顺序）。

## 三、R-1 —— B9 per-shard 语义定稿（不改淘汰实现）

- **面锚点**：`face-spec.md §二` 新增 **INV-B-6**（`EUREKA_MAX_SESSIONS` = 单分片 `_sessions` 上限；
  全局总量 = 分片数×上限；只在插入点触发、超限批量降水位；**不引入跨分片全局锁**；`0`=关闭淘汰）；
  `face-checklist.md §二` 新增 `CP-B-B9（per-shard bound）`。
- **测试**（`session/test_b9_per_shard_bound.py`，**3 passed**）：
  1. 单分片连续建 24（limit=8）→ 每次 create 后 `resident ≤ 8`，峰值 ≤8，确有淘汰；
  2. 两独立分片各建 24 → 各 ≤8，**合计 = 16 > 单分片上限** 且 ≤ 2×8（证明 per-shard，非全局 8）；
  3. `EUREKA_MAX_SESSIONS=0` → 关闭淘汰（12 会话全驻留、淘汰计数=0）。
- **未改淘汰实现**：`execution.py` 的 `_enforce_session_bound_locked` 零改动（本叶未写该文件）。

## 四、回归（全部 PASS，日志见 `reg_*.txt`）

| 套件 | 结果 |
|---|---|
| `readmodel/` 全量（含新增 R-3/R-8） | **21 passed**（reg_readmodel.txt） |
| `session/test_tx5_replay.py` | **1 passed**（reg_tx5_replay.txt） |
| `session/test_b9_per_shard_bound.py` | **3 passed**（reg_b9_per_shard.txt） |
| D2 增量（EAS vitest，`EurekaAgentService.d2HotWatchIncremental.test.ts`） | **7 passed**（d2_vitest.txt） |

> **C2 catch_up**：由 readmodel 全量套件多处 `projector.catch_up()` 用例覆盖（含幂等/乱序/重建，21 passed）；
> router `_readmodel_catch_up` 为其薄封装。本叶 diff 仅**新增** `list_sessions(start=)` 过滤（不触 `catch_up` /
> `get_state` / `list_messages` / router 读路），故未另起 C2 机制 probe（其原 run 目录为 append-only 证据，
> 就地重跑会覆盖历史；另起栈无必要）。若独立复核要求，可在专用 offset 栈复跑 `c/c2/c2_probe.py`。

## 五、未触碰文件证据（`untouched_sha256.json`）

| 文件 | 状态 |
|---|---|
| `session/http_api.py` | sha256 与叶起点**逐字节相等** = 本叶未触 |
| `session/router.py` | sha256 与叶起点**逐字节相等** = 本叶未触 |
| `session/execution.py` | **叶窗口内为他叶并发改写**（现含 `session_kind`/`_PUBLIC_METADATA_KEYS` = 面-B R-1-b）；本叶**从不写**此文件 |
| `cherry .../EurekaAgentService.ts` | **叶窗口内被他叶并发改写**；本叶未写 EAS |
| `EurekaAgentService.ts`(OCM) / `u0_http_bridge.py` / `public/**` | 本叶未写（见 JSON sha+mtime） |

> 本叶实际写入 = `readmodel/query.py`、`readmodel/test_readmodel.py`、`session/test_b9_per_shard_bound.py`（新）、
> `.eureka/.../02-core-delivery/{face-spec,face-checklist,face-tasks}.md`。见 `unchanged_by_this_leaf` 段。

## 六、未闭合项（不宣称闭合）

1. R-3 端到端 `?start=`：待接线叶把 list 路径接到 `ReadModelQuery.list_sessions(start=...)`（本叶禁写 http_api/router/execution）。
2. 三残差均待**独立复核**（GN-004）与人类签收。
3. B9 per-shard 口径待人类接受（面-D/面-E 消费「全局总量=分片数×上限」）。
