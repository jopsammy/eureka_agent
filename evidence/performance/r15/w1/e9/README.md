# R15 W1-E9 · 核侧 SSE 长连 / 心跳 / 写超时 / 跨聚合游标

> 叶：`R15 W1-E9`（R15 中层派发，R-B 核侧）。写面 = `modules/模块i_EurekaProkaryon/session/**`、`event/**`（+测试）。
> 上游：E5R 证据（`test_reports/r15/w1/e5r/README.md` §3.3）。**本文件是叶自述，不宣称 R15 闭合、不替代 GN-004 / 中层验收。**
> 唯一测试入口：`test_reports/_harness/test_entry_adapter.py`（F40；case ≤120s / whole ≤120s）。

---

## 0. 结论（三值）

| 验收 | 结论 | 一句话 |
|---|---|---|
| **A 不 premature EOF** | **已闭合（叶内）** | 写超时改为 `max(30s, heartbeat*2+5s)`（默认对 15s→**35s**）；5.05s 写阻塞（= E5R 重连节奏量级）**不掉流**，且改回旧固定 5.0s 的消融**必掉流**（`sse_drops=1`）。 |
| **B cursor 续读** | **已闭合（叶内）** | `/api/event`（跨聚合适配）支持 `after_seq` floor / `Last-Event-ID` 锚点 / live 游标；无游标**首连 `full`**（显式标记），其后 `tail`（只发新行）。 |
| **C 重连语义** | **已闭合（叶内）** | 断连后按最后**确实写出**的 seq 续读；第二次连接与首次无交集；第三次（无新行）**0 帧**。 |
| **D 兼容** | **已闭合（叶内）** | compat `/event` 仍 `compat-full`（第二次连接照样全量回放）；`/api/event` 仅新增响应头；`session.terminal` 行形状未动。 |
| **E 回归** | **PASS** | `session/` **211 passed**；`event/` **77 passed**；指定四文件 **30 passed**（记录见 §5）。 |
| **F 红先证** | **PASS** | 10/10 RED（反事实断言全部 `AssertionError`）+ 15/15 GREEN。 |

> **未闭合 / 需裁决**：见 §7（GN-004 独立观察未发起；`/event` compat 的"静默忽略 after_seq"为既有行为，未改）。

---

## 1. 假设 → 证据（file:line）→ 判定

| # | 假设 | 证据 | 判定 |
|---|---|---|---|
| H1 | 固定 5s 写超时 < 心跳 15s ⇒ 长连被误判断连 | `session/http_api.py:630`（**改前**）`self.connection.settimeout(5.0)`；`session/config.py:48` `sse_heartbeat_ms=15000`；`http_api.py:689-691` `except socket.timeout: note_sse_drop(); close_connection=True` | **成立（已修）**：两个常量互不知情；不变式改为 `write_timeout > heartbeat + 5s`，且显式配置也夹到该下限。 |
| H2 | 跨聚合无游标 ⇒ 每次连接从 `-1` 全量回放 | **改前** `http_api.py:640-643` `multi_cursors={}` → `router.py:1087-1092` `cursors.get(sid,-1)`；桥侧 `u0_kernel_adapter.py:2068` `GET /api/event` 不带游标 | **成立（已修）**：`/api/event` 无游标时以 per-aggregate live 游标（最后写出 seq）起读，首连才全量并标记 `full`。 |
| H3 | 单会话 `after_seq`/`Last-Event-ID` 已排他、无重复 | `http_api.py:602-617`、`event_port.py:313-334`、`test_tx5_replay.py` G-`after_seq_exclusive` | **不成立（已正确）**：保持不动，回归覆盖。 |
| H4 | 跨聚合 `after_seq` 被静默忽略（fail-open） | **改前** `http_api.py:602` 读入但 `:640-643` 分支不消费 | **成立（已修）**：显式 `after_seq` = 每 aggregate floor（`default_after`），响应头 `X-Eureka-Sse-Cursor-Mode: after-seq`。 |

**机制闭环（自反馈）**：写阻塞掉流 → 重连全量回放 → 回放批次更大 → 更容易写阻塞。A 与 B 必须同时修才切断。

---

## 2. 改动清单

| 文件 | 改动 |
|---|---|
| `session/config.py` | 新增 `sse_write_timeout_ms`（0=派生，env `EUREKA_SSE_WRITE_TIMEOUT_MS`）；新增纯函数 `sse_heartbeat_s` / `sse_write_timeout_s`（`SSE_WRITE_TIMEOUT_MARGIN_S=5.0` / `MIN=30.0`）。 |
| `session/http_api.py` | `ExecutionApp`：live 游标表（`sse_live_cursors_snapshot/advance/reset`）+ 活跃流计数（`sse_active_streams`）；`_serve_sse`：写超时改派生值、三类响应头、跨聚合游标模式、逐行推进 live 游标、`_connection_gone`（select+MSG_PEEK）先判再取、`finally` 释放计数。 |
| `session/router.py` | `fetch_events_multi(..., default_after=-1)`；新增 `resolve_event_cursor(event_id)`（跨聚合 `Last-Event-ID` 锚点，未命中 400）。 |
| `session/test_r15_e9_sse_longconn.py` | 新增 RED/GREEN 套件（假时钟 + 假 socket + in-process server + 消融对照）。 |

### 2.1 规则（最终口径）

```
heartbeat_s       = max(0.01, sse_heartbeat_ms/1000)
write_timeout_s   = max(30.0, heartbeat_s*2 + 5.0)      # configured>0 时：max(configured, heartbeat+5)
```

| 请求 | 起读 | 响应头 `X-Eureka-Sse-Cursor-Mode` |
|---|---|---|
| `/api/event` 无 `session_id`、无游标、live 表空 | 全部 aggregate `-1`（首次全量） | `full` |
| `/api/event` 无 `session_id`、无游标、live 表非空 | live 游标（上次已发 seq） | `tail` |
| `/api/event` 无 `session_id` + `after_seq` | 每 aggregate floor = `after_seq` | `after-seq` |
| `/api/event` 无 `session_id` + `Last-Event-ID` | 锚点 aggregate=锚点 seq（**权威**）；其余=live | `last-event-id` |
| `/api/event?session_id=` ± 游标 | 既有行为（首窗断言 / 锚点解析不变） | `session` / `session-last-event-id` |
| `/event`（compat） | 既有全量透传（**不变**） | `compat-full` |

新增响应头（add-only，不改帧）：`X-Eureka-Sse-Cursor-Mode` / `X-Eureka-Sse-Heartbeat-Ms` / `X-Eureka-Sse-Write-Timeout-Ms`。

---

## 3. 红先证（RED / GREEN）与消融

证据：`red/result.json`、`green/result.json`、`red/assertions.json`、`green/assertions.json`。

| 项 | 内容 |
|---|---|
| RED（10，须 `AssertionError`） | `default_timeout_le_heartbeat` / `write_timeout_le_heartbeat` / `write_timeout_le_legacy_five_s` / `stall_drops_stream` / `no_heartbeat` / `second_connection_replays_all` / `second_connection_duplicates` / `after_seq_ignored` / `last_event_id_repeats_anchor` / `third_connection_replays_tail` |
| GREEN（15） | 超时>心跳+margin（含出厂默认对）/ 心跳按配置发出（12 次）/ 5.05s 写阻塞存活（stall 后仍 11 次心跳）/ 响应头透出配置 / 首连 `full` / 第二连 `tail` / 无重复且第三连 0 帧 / `after_seq` floor / `Last-Event-ID` 续读 / 未知锚点 400 / 单会话排他 / 单会话全量 / compat 不变 / **两条消融** |
| 消融 1（写超时） | 同一 5.05s 注入、把 `sse_write_timeout_s` 强制回 `5.0` ⇒ `settimeout=[5.0]`、`sse_drops=1`（证明修复**承重**，RED 判据非恒真） |
| 消融 2（游标） | 第二连接前 `sse_live_cursors_reset()`（= 旧「无游标记忆」）⇒ 第二连接**全量回放**首连 5 行 |
| 结果 | `red 10/10`、`green 15/15`（red 3.67s / green 3.69s，adapter 两次独立跑） |

**红归因锚（三件套）**：

1. **缺陷栈**：RED 判据均针对"旧行为"断言（例：`write_timeout_s <= heartbeat_s`、`second.seqs == 首连 5 行`），在当前实现上全部 `AssertionError`（`red/assertions.json` 的 `R-*` 行含原始 note）。
2. **日志/观测行**：`A_stall` 事实 = `stall_s=5.05`、`stall_at` 非空、`sse_drops=0`、`framed_after_stall=11`；消融事实 = `settimeout_values=[5.0]`、`sse_drops=1`（同一注入，仅超时值不同）。
3. **状态快照**：`B_first.agg_seqs`（5 行）→ `B_second.agg_seqs`（仅新增 2 行）→ `B_third.frames=0`；消融后 `second == first`。
   **归因论证**：红/绿的差异只随「写超时值」与「live 游标是否保留」两个自变量改变（其余注入、桩、假时钟完全相同），故红绿来自目标缺陷而非测试自身。

---

## 4. 器械自检（观测动作确实发生）

`green/assertions.json → instrument_self_check`：

```json
{"heartbeat_frames_observed": 12, "heartbeat_observation_occurred": true,
 "cursor_header_observed": true, "cursor_parse_occurred": true,
 "stall_observed": true, "writes_after_stall": 11,
 "ablation_legacy_timeout_drops": true, "ablation_no_cursor_replays": true,
 "multi_fetch_calls": 2}
```

- 心跳：假时钟推进 13s / 心跳 1s → 实收 **12** 个 `: hb`；
- 游标：`X-Eureka-Sse-Cursor-Mode` 在 `full`/`tail`/`after-seq`/`last-event-id`/`compat-full`/`session` 六种下均被读到；`default_afters` 含 floor=1；`anchor_calls=1`；
- 写阻塞：`stall_at` 非空 + 阻塞后仍写出 11 次心跳（不是"没跑到"的假绿）；
- 代码级墙：`threading.Timer + os._exit`，110s（`code_wall.armed=true`）。

---

## 5. 回归数字（F40，含 time_wall）

| case | 命令 | 数字 | wall |
|---|---|---|---|
| `regress_session` | `pytest modules/模块i_EurekaProkaryon/session -q` | **211 passed** | 39.12s / 120s |
| `regress_event` | `pytest modules/模块i_EurekaProkaryon/event -q` | **77 passed** | 6.28s / 120s |
| `regress_named4` | `pytest test_compat_opencode.py test_tx5_replay.py test_healthz_counters.py test_terminal_route.py -q` | **30 passed** | 16.67s / 120s |
| `e9_red` | `test_r15_e9_sse_longconn.py --out .../red` | red 10/10, green 15/15 | 3.65s |
| `e9_green` | 同脚本 `--out .../green` | red 10/10, green 15/15 | 3.67s |

**环境事实（D-T3 / 非产品红）**：本机动态端口范围极小（`start=1024 / count=13977`），运行期观测 `TIME_WAIT ≈ 20.7–21.4k`（持续由他路/基线活动补充）。期间有 3 次 F40 回归跑出现 `WinError 10048`（`regress_session` / `regress_session2` / `regress_session3`）：
- `regress_session`：`test_cancel` + `e9` 各 1 fail（**隔离单跑均绿**）；
- `regress_session2`：`test_execution::test_sse_frames_and_heartbeat` 1 fail（客户端 `urllib` **connect** 阶段报 10048，与断言无关）；
- `regress_session3`：仅本叶测试 1 fail（**真 fixture 缺陷**：`_Flat` 复用 app 时 live 游标抬高了显式锚点 → 已修为"锚点权威"，见 §2.1）。

修复后 `regress_session4` = **211 passed**。失败证据目录**保留不删**（`f40/regress_session{,2,3}`、`f40/red{,2}`、`f40/green{,2}`），最终绿证 = `f40/*3` / `f40/regress_session4` / `f40/regress_event2` / `f40/regress_named4b`。

---

## 6. time_wall 与越墙

| 项 | 值 |
|---|---|
| 单命令 | ≤42s（本地直跑）；无单命令 >30s 的探针循环 |
| 单案 | 最大 41.98s（`regress_session2`）≤120s |
| 整轮 | 每次 adapter 单 case，whole=120s，`wall_violation=false`（14 个 `time_wall.json` 全为 false） |
| stall | 无 `STALL` / `TIMEOUT` |
| 资源 | 全部 in-process（无 dev/核/桥）；adapter RSS 见各 `resources.json`；`avail` 未见 <6144MB |
| 越墙 | **无** |

---

## 7. 未闭合 / 需裁决

| # | 事项 | 现状 / 选项 |
|---|---|---|
| U-1 | **桥侧是否改用 `after_seq`/`Last-Event-ID`**（`modules/模块0/**` 不在本叶写面） | 核侧已同时提供：①无游标 live-tail（**桥零改动即止血**）②显式游标 API。**A** 桥侧后续另立叶改写（获得精确续读）；**B** 保持现状（live-tail 已消除 96% 回放） |
| U-2 | **`/event`（compat）的 `after_seq` 仍被静默忽略**（既有行为，本叶按 D 保持不变） | **A** 维持（D 优先）；**B** 另立叶把它改为显式 400/floor（会改 compat 语义，需人类批） |
| U-3 | **live 游标是进程内状态** | 进程重启后退化为首连 `full`（响应头显式标记）。**A** 接受；**B** 另立叶持久化（需契约/存储决策） |
| U-4 | 多客户端同时连 `/api/event` 无游标 | live 表只作**种子**，各连接本地游标独立；但"后连者跳过先连者已发区间"是 live-tail 的固有语义（已由 `tail` 标记显式化）。**A** 接受（现网单泵）；**B** 若需多订阅者一致回放 → 用显式 `after_seq`/`Last-Event-ID` |
| U-5 | GN-004 独立观察 | 本叶**未发起**（委派未要求）；红归因锚已自审一遍（换视角复核三件套与消融自变量），独立复核待中层/GN-004 |

---

## 8. 证据索引

| 内容 | 路径 |
|---|---|
| 本文件 | `test_reports/r15/w1/e9/README.md` |
| 红/绿输出 | `red/{result,assertions,red_green,summary}.json`、`green/…` |
| F40 九件 | `f40/red3/e9_red/**`、`f40/green3/e9_green/**`、`f40/regress_session4/**`、`f40/regress_event2/**`、`f40/regress_named4b/**` |
| 回归聚合 | `regress/{session,event,named4}_summary.json` |
| 清理 / 环境 | `cleanup.json` |
| 变更档 | `.trae/documents/20261118_模块i_SSE长连与cursor.md`（issue `模块i-20261118-03`） |
| 测试脚本 | `modules/模块i_EurekaProkaryon/session/test_r15_e9_sse_longconn.py` |
