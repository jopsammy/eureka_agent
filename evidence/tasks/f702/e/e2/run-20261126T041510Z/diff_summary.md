# E2 / G06 改动摘要（diff 摘要，非 git patch）

> 未生成 git patch：本仓 `git status` 对 `modules/**` 目标文件不显示 tracked diff（区域未纳入索引/被忽略）；以**写前/写后 sha256** 为权威变更证据（`before/sha256_before.txt`、`after/sha256_after.txt`）。

## 写面（仅这 4 个文件被本叶修改）
| 文件 | sha256 before → after |
|---|---|
| `session/execution.py` | A085AAF0…8684D6 → 5CD25BDF…D16C09 |
| `session/model_runner.py` | 136E3432…5BA989 → 6DE63A9B…26F9BE |
| `readmodel/projector.py` | 3FD3F82F…F3F2A28D → 4D47C050…B1AC40 |
| `session/test_a1_model.py` | 440BF6DD…975225 → 6F4570F3…F2AF888 |

## 未被本叶修改（验收证据）
| 文件 | 结论 |
|---|---|
| `session/router.py` | 未变（before==after：B5028316…） |
| `session/http_api.py` | 未变（before==after：FDF538BB…） |
| `u0_http_bridge.py` | **非本叶修改**：before→after 变化（33FFFFEC→1EBA8CB4），mtime 12:20:04 落在并发 **C3-FIX（T-adapter+T-bridge）**窗口；本叶未触碰 |
| `u0_kernel_adapter.py` | **非本叶修改**：before→after 变化（1D173353→C7840D8A），mtime 12:19:26 同上，归 C3-FIX |

## `session/model_runner.py`
- `ModelRunner.chat(..., on_delta=None)`（仅流式）：每收到一个非空 `delta.content`，在主循环线程同步回调 `on_delta(piece)`；异常上抛（不吞）。`None` = 逐字旧行为。
- `_chat_stream(..., on_delta=None)`：在 `content_parts.append(piece)` 后调用回调。内部仍累积、结束仍返回完整 `ModelResponse`（ttft/chunks 不变）。

## `session/execution.py`
- 常量/开关（`ENV_DELTA_SINK` 等，`execution.py:51` 起）：`delta_sink` 默认读 `EUREKA_DELTA_SINK`（缺省关）；`delta_cfg` 可覆写 `start_ms/start_chars/flush_ms/flush_chars`。
- `_project_history_nodes`（`:356`）：支持 `part.text.started/delta/ended`；同 `(message_id,part_id)` delta 累积进同一 part；`message.assistant` 晚到并入已存在节点（不产生重复 assistant）；runner=None 合成旧形保持逐 step 追加。
- `_runner_accepts_on_delta`（`:1384`）：签名探测，旧 stub 自动回退。
- `_model_chat`（`:1394`）：delta_sink 且流式且可回调时执行**自适应窗口合并**：缓冲直到 `buf_len>=start_chars` 或 `elapsed>=start_ms` 才提交 `part.text.started`（短回复因此从不提交）；随后按 `flush_chars`/`flush_ms` 合并 `part.text.delta`；任何退出（正常/取消/失败）经 `_finalize` 尽力 `part.text.ended` 收口。
- `_delta_start/_delta_flush/_delta_end`（`:1463/:1488/:1519`）：持 `sess.lock` + `_maybe_renew_locked` + `sess.fencing_token` 落账；同步更新内存 part。
- `_ensure_assistant_node_locked` / `_update_assistant_part_text_locked`（`:1544/:`）：生命周期先建 assistant 节点，避免重复。
- `_append_assistant`（`:1612`）：新增 `stream_state`；生命周期已提交时复用其 `assistant_mid`、**不再发单条 `part.text`**（双形互斥）；否则保持旧单条写路。
- `_run_turn_model`：`response, stream_state = self._model_chat(...)`；`_append_assistant(..., stream_state=...)`。

### 事件形状（与 event_envelope 1.1.0 / A3 契约一致）
- `part.text.started` data：`{message_id, part_id, type:"text"}`
- `part.text.delta` data：`{message_id, part_id, text, index}`
- `part.text.ended` data：`{message_id, part_id, type:"text", text:<全文快照>, chunks}`
- 次序：`session.created → message.user → session.status → part.text.started → part.text.delta* → part.text.ended → message.assistant → session.terminal`
  （**parts 先于 message.assistant**：为拿首可见；readmodel 对先到 parts 建骨架 `rm_message` 行，`message.assistant` 晚到 upsert，不留重复）。

## `readmodel/projector.py`
- 常量 `EVENT_PART_TEXT_STARTED/ENDED`（`:114/:115`）；`_apply_locked` 分发（`:583/:585`）。
- `_ensure_message_stub`（`:814`）：为「先于 message.assistant」的流式 part 建骨架 `rm_message`（`ON CONFLICT DO NOTHING`；已存在 no-op），规避 `_upsert_part` orphan 守卫。
- `_read_text_part`（`:845`）：读取累积态（text/deltas/last_index/ended）。
- `_on_part_text_started`（`:864`）/`_on_part_text_ended`（`:889`）：幂等（同 `(message_id,part_id)`），ended 后忽略 started/delta。
- `_on_part_text_delta`（`:918`）：支持 `part_id`（流式）/`index`（幂等，`index<=last_index` 忽略）/`ended` 后拒绝；流式形先建骨架行；合成旧形（无 part_id）行为不变。

## `session/test_a1_model.py`
- `_make_runtime(..., delta_sink=None, delta_cfg=None)` 透传。
- 默认两处「无 delta」硬钉改为双形分支断言：`_assert_single_form(rows)`（默认单条形）。
- 新增：`_DeltaStubRunner`（零网络流式 stub）、`_assert_lifecycle_form`、4 个用例：
  - `test_delta_sink_lifecycle_events_and_ordering`
  - `test_delta_sink_short_reply_single_form_zero_delta`
  - `test_delta_sink_off_preserves_legacy_single_form`（RED 反事实）
  - `test_delta_sink_projects_to_readmodel_with_stub_and_idempotency`（S9：投影 + 骨架 + 幂等/互斥）

## 回退开关
- **总开关**：`ExecutionService(delta_sink=None)` 读 `EUREKA_DELTA_SINK`（缺省关）；显式 `delta_sink=False` = 强制旧行为（逐字：单条 `part.text` + runner=None 合成形）。
- **单回合自适应回退**：短回复（默认 `start_ms=180`/`start_chars=48` 内完成）从不进入生命周期 ⇒ 自动回退单条 `part.text`。
- 阈值可经 `EUREKA_DELTA_START_MS/START_CHARS/FLUSH_MS/FLUSH_CHARS` 或 `delta_cfg` 覆写（不改判据，仅参数）。
- **未回退项**：B1 安全阀、B3 终态 release、B9 淘汰、A3 桥映射均**未触碰**。
