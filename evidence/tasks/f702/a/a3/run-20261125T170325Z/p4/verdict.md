# A3 / G20 桥映射（durable 文本 -> session.next.text.*）— 判定（实现者视角 · 待独立复核 · 不自称闭合）

> 叶：F702 面-B 事件链支线 A3（G20 桥映射）。写面：`modules/模块0_核适配层/u0_http_bridge.py`（T-bridge 唯一写权）。
> run-scoped 证据：`test_reports/f702/a/a3/run-20261125T170325Z/`。
> 装置：进程内（import u0_http_bridge 的 `_DurableTextMapper` + `_DroppingQueue` + `_is_delta_event`）+ 真契约 1.1.0（jsonschema）。
> **live 腿（真核 UI 文本可达 / F1 S2 H1/H2）= BLOCKED(kernel_window)**；不以机制级冒充 live PASS。判定 owner ≠ 实现者；本条不构成 A3 闭合。

## 1. P0 取证结论（现状，可复算 `p0/forensics.json` + `p0/forensics.md`）

1. **durable 到桥的现有通路**：Prokaryon compat `GET /event`（`http_api._serve_sse(opencode_compat=True)`）经 `_opencode_event_payload` 把 durable 行变 `{id,type,properties}`；桥 `_stream_events` 读 `handle.aiter()` -> `_normalize_event`（properties→data）+ adapter `_map_v1_event`（`u0_kernel_adapter.py:2417-2421`）。原生 `GET /api/event`（`aiter_raw`）仅供 `_NativeTerminalPump`（terminal 面）。
2. **part.text 当前处理**：A3 前桥无 durable 文本映射。`part.text*` / `message.assistant` 在 adapter `_map_v1_event` 走**默认透传**（`u0_kernel_adapter.py:3152 return [event]`）→ 以原名直发；`DELTA_EVENT_TYPES` 仅 `session.next.text.delta`/`session.next.reasoning.delta`（`:2857-2862`），全文件仅一处 delta 名（`:2859`）。Cherry `TYPE_MAPPERS` 只认 `session.next.text.*` ⇒ durable 文本在 UI 不可达（G20 缺陷）。
3. **adapter 帧是否到桥**：旧核 V1（`message.part.updated`/`.delta`）经 `aiter` **已在桥内**产 `session.next.text.*`（既有可达，`_map_text_part`:2514 / `_map_part_delta`:2688）；新核 durable（`part.text*`）**不经** `_map_v1_event` ⇒ A3 前仅到测试口径，未映射到 `session.next.text.*`。
4. **幂等现状**：compat 主 loop 无 `(message_id,part_id,seq)` 去重；仅原生泵 `_NativeTerminalPump._ingest` 按 per-session cursor(seq) 过滤（terminal 面）。
5. **生产 emit 形态**（`execution.py:985-1046`）：每轮产 `message.assistant` + `part.text`（**单条终态形**，同正文）；`part.text.started/ended` 生产未落地（E2 未接）；`part.text.delta` 仅 runner=None 合成旧形（非生产、无 part_id）。

> 结论：G20 最后一跳缺陷 = 桥不把 durable `part.text*` 映射为 `session.next.text.*`；A3 正是补此映射。

## 2. 改动（纯 additive：162 行新增 / 0 行删除，`before/diff.patch`）

| 区段 | 行号（当前） | 内容 |
|---|---|---|
| `_DURABLE_TEXT_EVENT_TYPES` + `_is_durable_text_event` | `2914-2926` | durable 文本事件集（`part.text`/`.started`/`.delta`/`.ended`）判定 |
| `class _DurableTextMapper` | `2929-3072` | durable 文本事件 → `session.next.text.{started,delta,ended}`；幂等 + 双形互斥 + ended 携全文；有界（max_parts=4096，LRU 淘汰） |
| `_stream_events` 接线 | `8334`（`text_mapper = _DurableTextMapper()`）+ `8469-8472`（`for _text_frame in text_mapper.map(event): _enqueue(_text_frame)`） | per-connection 映射器；仅在 `_bp3_forward`（非 post-terminal）时产帧 |

- **映射规则**：生命周期 `part.text.started/delta*/ended` → 1:1 `session.next.text.{started,delta,ended}`；单条终态 `part.text` → `started` + `delta(全文)` + `ended(全文)`（一形）。
- **不改** `DELTA_EVENT_TYPES`（属 A4）；started/ended（非 delta）走 `put_terminal` 永不丢，只有 delta 走 `put_delta`（droppable）。
- **不私发未约定事件名**：只产 `session.next.text.*`（契约/既有命名空间）；未新增帧名 ⇒ 无需 s0601。
- SHA256 before `55C17AFDC86455520AEF394D956C86399D5AF8DE7F94C750E7A51B3082962478` → after `33FFFFECC6509D87F4B34A4430537D2FB32971E05C792EBDBD5889B59BF1D3A9`。

### 2.1 两个显式实现决策（提请独立复核）

- **单条 `part.text` 选择 `started+delta+ended`（而非仅 `started+ended`）**：D5 渲染链只从 `text-delta` 取文——`EurekaAgentService.mapTextEnd`(:598-606) **不带 text**，`ChannelMessageHandler.ts:632-637` 的 `text-end` 只提交 `currentBlockText`（来自 `text-delta`）。若单条形仅产 `started+ended`，当前生产（每轮恰两条：`message.assistant`+`part.text`，E2 未接）文本在 UI **不可见**，G20 不达。故单条形用「一形可渲染」：`started -> delta(全文) -> ended(全文)`（delta 承载全文使 #4「可渲染文本」成立，ended 仍携全文作丢帧回填）。
- **`message.assistant` 不单独映射为文本帧**：生产路径 `message.assistant` 与同轮 `part.text` **正文相同**（`execution.py:1006-1029` 注释「事件粒度不变：仍是一条 assistant + 一条 part.text」）；两者都映射将**双发**。文本由 `part.text` 形态承载。`c6_non_interference` 钉死 `message.assistant` 与已映射 `session.next.text.*` 均不被本 mapper 二次映射。

## 3. 五条验收（逐条机判；`p1/green/green.json`）

| # | 验收 | 判定 | 证据原文 |
|---|---|---|---|
| 1 | 帧级映射三态齐、字段正确 | **PASS**（机制级） | `c1.types` = `["session.next.text.started","session.next.text.delta","session.next.text.delta","session.next.text.ended"]`；started `textID=prt_…`/`messageID=msg_…`；delta `delta="Hel","lo"`；ended `text="Hello"` |
| 2 | 同 part 事件重放 N=5 → 帧数不增（幂等） | **PASS**（机制级） | `c2`：`first_n=4, replay_n=0`；单条形 `single_first_n=3, single_replay_n=0` |
| 3 | 双形互斥（单条形与生命周期形不混发） | **PASS**（机制级） | `c3`：单条形 types=started,delta,ended，随后生命周期 `after_lifecycle_n=0`；反向生命周期后单条形 `single_after_lifecycle_n=0` |
| 4 | G06 后无文本丢弃：ended 携带可渲染文本 | **PASS**（机制级） | `c4`：生命周期（ended 不带 text，delta 被当丢弃）`lifecycle_ended_text="abcdef"`（回填累计）；单条形 `single_ended_text="FullText"` |
| 5 | 契约校验（event_envelope 1.1.0） | **PASS**（机制级） | `c7`：`schema_id=urn:eureka:prokaryon:event_envelope:1.1.0`、`schema_version=1.1.0`；part.text.started/delta×2/ended/part.text 全 `valid=true` |
| — | live 腿（真核 UI 文本可达 / F1 H1/H2） | **BLOCKED(kernel_window)** | `green.json.live_leg`；无隔离核实例窗口，不以 fake 冒充 live |
| — | 终态帧不被 dropping 队列丢（附） | **PASS**（机制级） | `c5`：`is_delta={delta:true,started:false,ended:false}`；容量 1 下第 2 delta `dropped`，`survivors=["d1","started","ended"]` |

**formal 执行**：三模式均经 `test_reports/_harness/test_entry_adapter.py`（`p0/adapter_fresh`、`p1/adapter-red`、`p1/adapter-green`，均 `rc=0 / PASS`，单案 wall ≈2–3s、整轮 ≤120s、RSS/avail 达标）。

## 4. 红先证（RED/GREEN 两跑；`p1/red/red_first.json`）

- **RED-1（消融 = A3 前无映射）**：把 `_DurableTextMapper.map` 置空（等价 A3 前「durable 文本无映射」）→ 生命周期帧输入产出 `session.next.text.*` 帧数 = **0**（原缺陷可复现；`defect_reproduced=true`, `non_tautological=true`）。
- **RED-2（承重：无互斥则双发）**：朴素映射（不做双形互斥）对同 `(mid,pid)` 先生命周期、再单条形 → `ended` 帧数 = **2**（双发缺陷可复现）。
- **GREEN**：真 mapping → `c1..c7` 全 `ok`；`mechanism_verdict=PASS`。
- A3 非迭代点（face-checklist §三 迭代点 = A1/A2/A5/B1/C1/C2/E2），故 CP-iter-G1 预注册门不适用；红先证两跑已落盘，且 before/after 快照 + diff 可复算。

## 5. 幂等实现方式

- **键**：状态按 `(session_id, message_id, part_id)` 分桶；事件级去重键 = `("seq", seq)`（原生/带 seq）或 `("id", event_id)`（compat 无 seq）；`part.text.delta` 带 `index` 时并入 `("idx", index)`。
- **去重位置**：`_DurableTextMapper.map()` 入口——命中 `state["seen"]` 即返回 `[]`（不产帧）。`ended` 置 `state["ended"]=True` 后，同 part 后续 `delta` 直接丢弃（契约「ended 后不得再追加 delta」）。
- **双形互斥**：`state["form"]` ∈ {None, `single`, `lifecycle`}；一旦定为 `single`，后续生命周期事件一律 `[]`；定为 `lifecycle`，后续单条形一律 `[]`——一个 part 只产一种形态。
- **有界**：`_parts` LRU（max_parts=4096），随连接生命周期，防长期膨胀。

## 6. 是否触发 s0601

**否。** 未新增/变更 `public/` 契约、未改事件名/字段契约；只消费既有 1.1.0（只读校验）。未写 `public/**`。

## 7. 残余 / 待复核

- **A4 分类缺口（不在本叶）**：`DELTA_EVENT_TYPES` 仅 `text.delta`/`reasoning.delta`；新核更多 delta 名（如未来 lifecycle 扩展）的分类覆盖属 **A4**。A3 只保证 started/ended（非 delta）不被 dropping 队列丢（已证 `c5`）。
- **C5 fresh 联动点（不在本叶）**：C5（bridge 缓存 + main fresh）依赖 A4/D5；A3 落地后 durable 文本帧可达，但 fresh 语义（500ms 缓存保留）属 C5，未触及。
- **D5 渲染侧口径（跨叶，需协同）**：`EurekaAgentService.mapTextEnd` 不带 text、`ChannelMessageHandler` 仅在 `text-delta` 累文——单条形文本**依赖 A3 产的 delta** 才可见（见 §2.1）。若后续 D5/E2 改为生命周流（started/delta*/ended），A3 已 1:1 支持；但「ended.text 直渲染」需 D5 侧补（不改主进程，本叶不碰）。
- **message.assistant 不映射（防双发）**：见 §2.1；如未来某轮仅有 `message.assistant` 无 `part.text`（`response.text` 为空时不产 `part.text`，正文亦空），无文本可显，不构成缺口。
- **回归非本叶回归**：`test_u0_bridge_terminal_routes.py::test_green_no_bridge_aggregation_or_aep`（`AssertionError: 0 != 1`）在 **before(55C1…)** 与 **after(33FF…)** 两版**完全相同失败**（`p2_regression/AB_before.txt` / `AB_after.txt`）——**pre-existing/环境性**（并行支线 C4b/A5/B1 正改 `http_api.py`/`execution.py`，mtime 17:02–17:05Z），非 A3 回归。其余四套 R15 关键回归 **PASS**（`compat_reconcile`/`native_terminal`/`terminal_projection` 全绿）。

## 8. 未触碰文件证据（`p4/untouched_files.json`）

- 唯一产品写面 = `u0_http_bridge.py`（diff 纯 additive 162/0，`before/diff.patch`）。
- 本叶**未**对 adapter / execution / event_port / http_api / router / builtin_tools / model_runner / `public/schema/**` / `EurekaAgentService.ts` / `OpenCodeKernelManager.ts` 执行任何 write/edit。上述文件 mtime 若接近 run 起点，系**并行支线**（W2 C4b/A5、W3 B1）所改，非 A3（证据：A3 全程 edit/write 仅命中 `u0_http_bridge.py`；diff 仅该文件）。
- 未触碰 `public/**`；s0601 需求 = 无。
