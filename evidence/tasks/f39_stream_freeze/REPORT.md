# F39 流冻结独立复核 · 阶段一 REPORT（改前取证）

> 角色：独立复核叶（波普尔之剑）。不采信主线程结论，自证。
> 取证时间：2026-12-07 20:14（本地）。只读 DB（`mode=ro`）；不 spawn dev/核/桥/浏览器；不读写 Key。
> 纪律：单次脚本内建 deadline + finally 清理；全程未改任何产品代码/产品测试/变更档/public/cherry。

## 0. 证据指纹（可复算）

| 项 | 值 |
|---|---|
| DB | `modules/模块i_EurekaProkaryon/data/truth_eureka.db` size=`118595584` mtime=`2026/12/7 20:03:16`（运行中，文件被核占用，无法速度文件哈希；以只读查询复算为准） |
| 改前冻结副本 | `test_reports/f39_stream_freeze/execution_prefix_frozen.py` size=`216148` sha256=`AFC3FC180409EEC7E8449B9E5486A692ACD23FC95C5F3ACF06A31F7236C011A7` mtime=`2026/12/7 18:08:30` |
| 探针快照树 | `prefix_tree/session/execution.py` sha256 同上（探针 `sys.path` 指向该快照，`execution_file` 输出亦指向它） |
| DB 复算产物 | `db_analysis.json` sha256=`56DD3F5455B3AFCA1F66B3E0CC3A493692A1188BB60B6A11362A6309873CA7AA` |
| 改前探针产物 | `probe_prefix_main.json` sha256=`BD4E0D8415F6F2D09EE6843B0A4069F3E90A62DC1142E35D33E104D997AA4378` |
| 复算脚本 | `analyze_db.py`（SQL+归集）、`probe_prefix.py`（黑盒探针） |

> 冻结说明：当前仓无 git 提交（`main` 无 commit，全部 untracked），无法从 git 取改前版本；故对 `session/` 作了**改前瞬时快照**（排除 `__pycache__`），探针从该快照导入 `execution`（sibling 包 `aep/readmodel` 取活动树——修复叶不动它们）。快照 `execution.py` 与冻结副本 sha 一致，由此证明探针执行的确是改前逻辑。

## 1. 数据库独立复算（只读）

数据源：`rm_part` 为投影结果（`deltas`/`ended`/`text`）；流式逐条真相在 `event` 表——`part.text.delta` / `part.reasoning.delta` 各条 `appended_at_ms`（毫秒墙钟）与 `index`、`text`。复算按 `part_id` 归集。

### 1.1 总体统计（三会话）

| 会话 | 流式 part 数 | 恰好 n=9（行预算封顶） | n<9（自然结束） | 含"≥1s 空档 + 末条巨块" | n=9 的 8→9 间隔 min/median/max (ms) |
|---|---|---|---|---|---|
| `ses_stoj5bnniesvawpdxjpmjhig` | 13 | 13 | 0 | 12 | 133 / **8318** / 16348 |
| `ses_wdculmifrxouosqkgpo565da` | 6 | 6 | 0 | 3 | 507 / 1608 / 5180 |
| `ses_yecuh3uee76auioggggrl7u5`（GN-004 子会话） | 52 | 48 | 4 | 26 | 204 / **1201** / **26788** |
| **合计** | **71** | **67** | **4** | **41** | — |

- **67/71 = 94.4%** 的流式 part 精确停在 **9 条 delta**（= `max_delta_rows(8)` 条流中 flush + 1 条 finalize 巨块），仅 4 条因输出太短自然结束。
- **0/71** 出现 `ended_len != Σdelta_len` ⇒ DB 层**无丢字、无重复**；`ended.chunks` 恒等于 delta 条数。冻结是"停写 + 尾块一次性落账"，不是内容损坏。

### 1.2 关键 part（"8 小 + 1 巨块 + 秒级空档"实证）

| 会话 | part_id | kind | n | 各条长度（前 8 小 / 第 9 巨） | 8→9 间隔 | ended.chunks | ended 长度 | Σdelta | Σ==ended |
|---|---|---|---|---|---|---|---|---|---|
| ses_yecuh（GN-004 子会话） | `prt_igrtw352cs6x5hzvukx2clwb` | text | 9 | `[49,6,23,15,5,6,4,16]` → **10618** | **23744 ms** | 9 | 10742 | 10742 | ✅ |
| ses_yecuh | `prt_ww2joddfavsvthg4n4sfvxzb` | reasoning | 9 | `[4,1,73,33,3,12,14,1]` → 1805 | **26788 ms** | 9 | 1946 | 1946 | ✅ |
| ses_stoj | `prt_6e7ne777wxmnsddgbatcio2p` | reasoning | 9 | `[3,5,36,36,29,29,11,29]` → 9516 | 16348 ms | 9 | 9694 | 9694 | ✅ |
| ses_stoj | `prt_c4z7b3k34whgiaia6l2qp4yc` | text | 9 | `[41,4,7,6,6,12,6,10]` → 5005 | 13434 ms | 9 | 5097 | 5097 | ✅ |
| ses_stoj | `prt_c5gzbpt5ryqlel3yaz4b6zsy` | text | 9 | `[48,8,14,13,5,21,20,6]` → 1273 | 3983 ms | 9 | 1408 | 1408 | ✅ |
| ses_stoj | `prt_hvojtkppfv4t2lfu5xj2stcy` | reasoning | 9 | `[2,1,1,18,22,4,6,4]` → 729 | 2375 ms | 9 | 787 | 787 | ✅ |
| ses_wdcul | `prt_jwazjzck3alrffzqaa4qcrer` | text | 9 | `[48,6,8,3,5,7,10,2]` → 2116 | 5180 ms | 9 | 2205 | 2205 | ✅ |

- `prt_igrtw352cs6x…` = 任务所指"**子会话 text 10.6KB / 24s**"案例：末条巨块 **10618 字符**，第 8→9 条空档 **23.7s**。✅ 完全吻合。
- 前一瞥"先出一小段"也由 DB 证实：前 8 条多为几~几十字符、相邻间隔百毫秒级；随后长期停写，最后一次性吐巨块。
- 完整逐 part 表见 `db_analysis.json`（71 条）。

### 1.3 DB 结论

**主线程假设成立**：`execution.py` 的 `max_delta_rows=8` 行预算达到后停止流中 flush，剩余缓冲在 finalize 一次性落账。DB 时间戳（`event.appended_at_ms`）是核侧独立真相，非 UI 观感。

## 2. 改前黑盒探针（确定性复现）

构造：`StubStreamRunner` 每 `10ms` 回调一片，共 **300 片 × 8 字符 = 2400 字符**（约 3s 的稳定 token 流，模型侧节奏恒定、无慢生成），驱动 `ExecutionService(delta_sink=True)`，默认 delta 配置（`start_ms=180/start_chars=48/flush_ms=120/flush_bytes=256/max_delta_rows=8`）；FakeEventPort 落账，记录每条 `part.text.delta` 的墙钟。

原始输出（`probe_prefix_main.json`）：

```
execution_sha256 = afc3fc18...011a7   （= 改前冻结副本）
pieces=300 chars=2400 interval_ms=10.0 wall_s=3.146
PART prt_o2lbmrfmfg2p kind=text n=9
  lens=[48, 96, 96, 96, 96, 96, 96, 96, 1680]
  gaps=[124, 125, 124, 123, 124, 124, 123, 2164]
  maxgap=2164  gap8_9=2164  lastlen=1680
  ended_chunks=9  ended=2400  sum=2400  eq=True
```

判读：

| 断言 | 实测 | 结论 |
|---|---|---|
| delta 条数 | 9（8 小 + 1 巨） | ✅ 复现行预算封顶 |
| 前 8 条相邻间隔 | ≈124ms（≈flush_ms 120 + 抖动） | ✅ 正常节拍 |
| 第 8→9 条间隔（冻结窗） | **2164ms** | ✅ 秒级空档（模型恒定 10ms 供给、期间无落账） |
| 末条 delta 长度 | **1680**（占全文 70%） | ✅ 末条巨块 |
| `ended == Σdelta` | 2400 == 2400 | ✅ 无丢字/重复 |

**这是一个可判红的确定性复现**：即使模型以恒定 10ms 稳定出片，引擎仍在第 8 条后停止落账约 2.16s，最后一次性吐 1680 字符。根因不在模型慢生成，而在核侧行预算门。

## 3. App 侧是否有额外放大/缓冲

### 3.1 渲染适配器 `AiSdkToChunkAdapter.ts`（cherry 1.9 renderer）

- `text-delta`（`AiSdkToChunkAdapter.ts:229` → 发射 `ChunkType.TEXT_DELTA` `:275`）：**每条 delta 到达即发**，无批量、无延迟；`accumulate=false` 时发增量文本，`true` 时发累计快照（载荷放大，但**时序仍是逐条即时**）。
- `reasoning-delta`（`:302` → `ChunkType.THINKING_DELTA` `:308`）：逐条即时发；携带累计 `final.reasoningContent`（快照式载荷），同样**不改变到达时序**。
- `reasoning-end`（`:312`）→ `THINKING_COMPLETE`（全文收口）——正常收口，非冻结源。
- 结论：适配器是**忠实传送带**。核侧那条 10KB finalize 巨块到这里仍是**单条 TEXT_DELTA**，因此 UI 表现为"瞬间吐完"——这是核侧巨块的直接投影，非适配器新造。

### 3.2 核侧 SSE 出口 `session/http_api.py::_serve_sse`

- 轮询 `fast_poll = EUREKA_SSE_POLL_MS` **默认 50ms**（`http_api.py:1410-1411`），逐行 `wfile.write(frame)` 后 `flush()`（`:1470-1487`），活动期有唤醒（`wait_sse_activity`）。
- 结论：最多加 ~50ms 帧延迟，**无秒级聚合/缓冲**；DB 的秒级空档被如实透传。

### 3.3 桥 `modules/模块0_核适配层/u0_http_bridge.py`

- 有界 dropping 队列 `_DroppingQueue`（`:2994`）：`put_delta`（`:3008`）**满时丢 delta、不阻塞不聚合**；`put_terminal` 永不丢；drain 循环（`:9728`）`write(frame)+flush()` 逐帧即时写出。
- 结论：桥**不引入秒级冻结**。极端积压时它**丢中间 delta**（会触发 `sseDeltaDrops` 计数），但 `ended.text` 为全文快照可回填丢帧——这是"可能丢中间态、终态可恢复"的独立风险，**与本冻结主因不同**。

### 3.4 渲染层 `burstRevealScheduler.ts`（潜在嫌疑项，已排除）

- `isBurstRevealEnabled()` **默认 false**（`featureFlags.ts:130-137`：仅 localStorage `featureFlag.burstReveal='on'` 才开）。
- 即便开启：仅对**排队/背压数据**（源侧 read 解出 <4ms 视为排队）按帧节拍拉开揭示（`SEGMENTS_PER_REVEAL=5`，≈8ms/批），且有界收敛（`JUMP_LAG_BOUND_MS=1200` / `JUMP_DURATION_MS=500` / `MAX_YIELDS_PER_STREAM=400`），**只改消费节拍、不改内容/顺序**。
- 结论：默认关闭；开启也不制造秒级冻结，至多是"瞬时巨块"的轻微平滑。

### 3.5 App 侧结论

**主因在核侧（DB 时间戳已证）；app 侧无造成秒级冻结的额外缓冲/聚合机制**。app 是忠实传送带：核侧"停写→秒级空档→单条巨块 finalize"被逐帧如实呈现为"先一小段→长冻结→瞬间吐完"。
- 次要放大点（非主因，仅登记）：① `reasoning-delta` 发累计快照（载荷随长度平方增长，渲染压力随输出变长）；② 桥 `_DroppingQueue` 过载丢中间 delta（终态可回填）。二者都**不产生**秒级停写。

## 4. 与主线程假设的对照 / 修正与新发现

| 项 | 主线程假设 | 本复核 |
|---|---|---|
| 根因 = `max_delta_rows=8` 达后停流 | yes | ✅ 证实（DB + 确定性探针双证） |
| "永久停流" | 达后不再 flush 直到 finalize | ✅ 证实；但**按 part/step 独立**（每 part 各得 8+1），并非全局永久；"永久"仅指当前 part 收口前 |
| 第 8→9 条秒级空档 | yes | ✅ 证实，最大 26.8s |
| 8 条小 + 1 条巨块 | yes | ✅ 证实；**94% 流式 part 均如此**，覆盖面比"长输出才中招"更广 |
| 子会话同构 | 同一 `_model_chat` | ✅ 证实（`ses_yecuh` GN-004 子会话同形，见 §1） |

**新发现（登记，不修）**：

1. **覆盖面被低估**：不是只有超长输出才冻结。因 `flush_ms=120` 为按时间触发，模型 token 稍慢（>120ms/段）时，即便正文仅百余字符，也会在 ~1s 内用满 8 次时间触发，再冻结到结束一次性落尾块。DB 中 `prt_ohqmn4oi2riz`（ended 仅 157 字符）仍 n=9、gap 507ms 即例。⇒ 这是**普发**现象，非长文本特例。
2. **`ended.chunks` 语义 = 9**：`chunks` 计数含 finalize 那次 flush（`execution.py:2957-2958` 每次 `_delta_flush` +1；finalize 亦走 `_delta_flush`）。修复若改"降频永不停流"，该字段将 >9——阶段二应核对"行数符合速率上限而非 ≤9"时**不要**沿用旧 `chunks<=9` 断言。
3. **reasoning 与 text 各有独立行预算**（`execution.py:2730` text / `:2753` reasoning），二者互不共享额度；`_flush_reasoning_before_text`（`:2776-2791`）另保证 reasoning 先于 text 收口。修复需**两条路径都改**，否则只修 text 仍会观察到思考链冻结。
4. **桥过载丢 delta**（§3.3）是与本冻结正交的独立保真风险；若阶段二在高负载下复测，需同时看 `sseDeltaDrops` 与 `ended.text` 回填，避免误判为"修复引入丢字"。

## 5. 三值结论（阶段一）

| # | 命题 | 判定 | 依据 |
|---|---|---|---|
| ① | 冻结现象存在且可在改前复现 | **已证实** | DB 71 part/SQL 时间戳 + 确定性探针（300 片 10ms → gap 2164ms、末条 1680） |
| ② | 根因 = 核侧 `max_delta_rows` 停流，而非 app 缓冲 | **已证实** | `execution.py:2730/2753` + 探针；app 路径逐帧即时（§3，file:line） |
| ③ | app 侧存在造成秒级冻结的放大器 | **已证伪** | AiSdkToChunkAdapter 逐条即时 / 桥 dropping 非聚合 / kernel SSE 50ms / burstReveal 默认关 |
| ④ | DB 层内容丢失/重复 | **已证伪（0/71）** | Σdelta == ended 全部相等 |
| ⑤ | 修复后不再出现秒级空档 | **当前不可判定（待阶段二）** | 终版树未到 |
| ⑥ | 子会话路径与主会话同构 | **已证实** | 同一 `_model_chat`/`_delta_*`；`ses_yecuh` GN-004 子会话同形 |

## 6. 阶段二（待主线程通知后执行）

1. 对终版树重跑本探针：断言 `max 相邻间隔 ≤ 修复声明 max_flush_ms(+抖动)`、`ended==Σdelta`、行数符合速率上限（非旧 ≤9）。
2. `pytest test_delta_stream_continuity.py test_a1_model.py test_model_retry.py -q` 记计数。
3. 回归分片：`test_execution.py / test_cancel.py / test_execution_system_hint.py / test_execution_agent_bind.py`；核对修复未改 `model_runner.py` 与 app。
4. 终版三值：①改前冻结可复现（本 REPORT 已立）②修复后无秒级空档 ③无丢字/重复 ④子会话同构。

> 只登记不修：§4 的 4 项新发现交由修复叶/主线程裁决；本报告不改任何产品代码。

## 附件

- `analyze_db.py` / `db_analysis.json`（DB 复算，71 part 全表）
- `probe_prefix.py` / `probe_prefix_main.json`（改前黑盒探针）
- `execution_prefix_frozen.py`（改前冻结副本，sha 见 §0）
- `prefix_tree/session/`（探针所用改前瞬时快照）
