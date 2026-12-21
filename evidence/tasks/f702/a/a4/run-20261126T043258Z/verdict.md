# A4（F702 面-B / G16）· 桥 delta 分类覆盖新核名 · verdict

> **状态 = PASS（待独立复核）**｜角色 = 叶｜写面 = `modules/模块0_核适配层/u0_http_bridge.py`（T-bridge）
> 判定 owner ≠ 实现者：本文件为实现叶自填，**待独立复核**后由 leader / 复核者裁定闭合。

## 1. P0 事件名对差表（进入投递队列的逐 token 中间态）

来源（`p0/forensics/forensics.json`）：
- 新核 durable `part.text.delta` → compat `/event` → adapter `_map_v1_event`（未登记→透传）→ 桥 `_bp3_forward` 原样入队。
- 旧核 V1 `message.part.delta` → adapter 映射 `session.next.text.delta` / `session.next.reasoning.delta` 入队。
- A3 `_DurableTextMapper` → `session.next.text.started/delta/ended` 入队。

契约 `event_envelope 1.1.0` durable 类型：`session.created / message.user / message.assistant / part.text / part.text.started / part.text.delta / part.text.ended / tool.call / tool.result / session.terminal`；其中唯一 `*.delta` = `part.text.delta`。

| 事件名 | 可丢 | 依据 |
|---|---|---|
| `session.next.text.delta` | 是 | 旧核 V1 text delta / A3 单条·生命周期 delta |
| `session.next.reasoning.delta` | 是 | 旧核 V1 reasoning delta |
| `part.text.delta` | 是（**A4 补齐**） | 新核 durable 逐 token 文本增量；UI 由 A3 映射帧消费 |
| `part.text` | 否 | 单条终态形（全量快照） |
| `part.text.started` / `part.text.ended` | 否 | 契约：started/ended 永不可丢；ended 携可渲染全文 |
| `session.next.text.started/ended`、`session.next.reasoning.started/ended` | 否 | 生命周期终态 |
| `tool.*` / `permission.*` / `question.*` / `session.*` / `message.*` | 否 | 控制面 / 终态 |

对差：`missing = []`（覆盖率 100%），`forbidden_overreach = []`。

## 2. 改动行号 + diff 摘要（`p1/change.diff`，+30 / -4，6 hunk）

- `u0_http_bridge.py:2857-2870`：`DELTA_EVENT_TYPES` 增 `part.text.delta`，更新分类注释注释面。
- `u0_http_bridge.py:2883-2899`：`_DroppingQueue.__init__(capacity, on_drop=None)`；`put_delta` 丢弃时回调（异常吞掉不影响背压）。
- `u0_http_bridge.py:8415-8427`：`_stream_events` 构造队列接入 `metrics.mark_sse_delta_drop`。
- `u0_http_bridge.py:8711-8712` / `8794-8801` / `8967-8970`：`_BridgeServerMetrics` 增 `_sse_delta_drops` / `mark_sse_delta_drop` / snapshot `sseDeltaDrops`（add-only）。

sha256：before `1EBA8CB4…89AAEB` → after `a42c0a89…E554FC`。

## 3. m1–m6 四值 + 证据（`p1/green/green.json`、`p6_live/`）

| 判据 | 判值 | 证据 |
|---|---|---|
| m1 新核 delta 名覆盖率 100% | **PASS** | candidates={part.text.delta, session.next.text.delta, session.next.reasoning.delta} ⊆ DELTA_EVENT_TYPES；missing=[] overreach=[] |
| m2 capacity=1 下 started/ended 永不丢 | **PASS** | survivors 含 started_raw/ended_raw/started_mapped/ended_mapped；delta 被丢 dropped=2 |
| m3 长回复压力无文本丢失 + 丢帧>0 且有界 | **PASS** | N=200/cap=8：dropped=394，survivors=10 ≤ bound=12，mapped_ended 全文 800 字、raw_ended 全文一致 |
| m4 旧核 V1 不回归 | **PASS** | message.part.updated/delta → text.started/ended、text/reasoning.delta；is_delta(text/reasoning)=True，started/ended=False |
| m5 A3 / D5 帧级不破 | **PASS** | A3 生命周期 4 帧、单条 3 帧、幂等重放 0 帧、ended 全文；D5 `frames.json meta.lifecycle_frame_types` 完全一致；既有 `TestBridgeDroppingQueue` PASS |
| m-obs 丢帧可观测 | **PASS** | `mark_sse_delta_drop(3)` → snapshot `sseDeltaDrops` 0→3 |
| m6 live（隔离核+桥，长回复） | **PASS** | 见 §6 |

## 4. 红先证 RED / GREEN（`p1/red/red_first.json`）

- **RED-1（m1）**：A4 前旧集合 `{session.next.text.delta, session.next.reasoning.delta}` → 丢 `part.text.delta` 分类；200 帧入 cap=8 队列 → `len=200 > 8`、`dropped=0`（背压失效，缺陷可复现）。
- **RED-2（m2）**：毒化集合把 `part.text.started/ended` 当 delta → cap=1 下 `put_delta` 返回 False，survivors 仅 `seed`（started/ended 被丢，缺陷可复现）。
- 两跑均 `defect_reproduced=true / non_tautological=true`；**GREEN** 用生产集合 m1–m5 全绿。

## 5. A3 / D5 回归

- A3 `_DurableTextMapper` 语义零改动；帧级输出与 A3 验证（`session.next.text.started→delta→delta→ended`）一致。
- D5 主进程帧级期望（`test_reports/f702/d/d5/run-20261126T041422Z/p1_frames/frames.json` 的 `meta.lifecycle_frame_types`）对齐一致。
- 既有 `modules/模块0_核适配层/test_u0_http_bridge.py::TestBridgeDroppingQueue` 经适配器执行 rc=0 PASS。
- 适配器执行：`p0/adapter`、`p1/adapter-red`、`p1/adapter-green`、`p5_regression/adapter-unittest`（均 `--mdlt-gate off`、单案/整轮 ≤120s）。

## 6. Live 结果（`p6_live/live_summary.json`）

- 栈：隔离 prokaryon 核 `23448` + 专用桥 `8788`（无 dev/electron/vite/cdp/api；未碰共享 23336/8770/8779/4096、f42 offset11、人类 Cherry 23333）。
- 环境：核 `EUREKA_DELTA_SINK=1`（G06 生产启用 delta 生命周期）；桥 `EUREKA_SSE_DROP_QUEUE_SIZE=1`（强制有界 dropping）。
- 真模型长回复（deepseek flash 路径）：
  - 核 DB：`part.text.delta=9`、`part.text.started=1`、`part.text.ended=1`（生命周期确证）。
  - 桥 `sseDeltaDrops=10`（>0，丢帧发生且可观测）。
  - `session.next.text.ended` 全文 786 字，首尾标记 `A4START`/`A4END` 俱在 → **delta 丢帧时文本不丢**。
- 清理：`u0_bridge_standalone --stop` rc=0 + `taskkill /T /F 26176`；`23448/8788` FREE。
- 方法注：live 腿沿用 D5/C3 已采纳的独立 driver（自带代码级时间墙 WALL_S=240 + 资源门 + finally 精确 PID 清理）；因隔离核栈 > 适配器 1024MB 子树 RSS 门，未塞入适配器。m1–m5 静态判据均经 `test_entry_adapter.py`。

## 7. 是否触发 s0601

**否。** 仅改桥内部 delta 分类集合 + 观测计数；`part.text.delta` 早已在 `event_envelope 1.1.0` 契约内，未改 `public/**`、未新增事件名、未改 `execution.py`/`router.py`/`http_api.py`。

## 8. 残余 / 未闭合

- live 仅 9 个 `part.text.delta`（模型实际 token 偏少，非流缺陷）；丢帧鲁棒性主证以静态 m3（394 drop）为准。
- `sseDeltaDrops` 为 per-bridge 累计（add-only），未按会话拆分——与既有 `bridgeCounters` 口径一致。
- `execution.py` mtime（04:34:04Z）变更为并发 B8（T-exec）支线所致，非 A4 写面（A4 仅写 `u0_http_bridge.py`）。
- 本叶未写 `face-tasks.md` 台账（leader 写权）；A4 行状态待 leader 依本 verdict 回填，并按「待独立复核」处理。
