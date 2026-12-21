# 叶 K 证据 · readmodel 投影/读面顺序修复（K2 内核侧）

- 日期：2026-12-18
- 角色：叶 K（general），仅内核 readmodel 侧 + 桥顺序区段
- 变更档（只读未改）：`.trae/documents/20261218_模块16_TUI渲染错位与历史顺序修复.md`
- 范围：不改 public/.eureka/.trae rules/AGENTS/current-note/.trae documents；不重启/终止 live 进程；不启动 dev；不写 live DB；测试只用 tmp_path 临时库。

## 一、根因确认 / 推翻

### 1. B2 part 顺序缺陷——确认（RED 复现）

- `modules/模块i_EurekaProkaryon/readmodel/projector.py::_upsert_part`（改前约 2048-2062）
  `ON CONFLICT(part_id) DO UPDATE SET ... seq = excluded.seq`。流式 part（`part.text.started/delta/ended`、reasoning、legacy `part.updated`）每次更新都把 `seq` 改成最新事件 seq。
- `modules/模块i_EurekaProkaryon/readmodel/query.py::list_parts` 按 `ORDER BY seq ASC, part_id ASC`，导致已创建的文字 part 被推到后续 `tool_call`/`tool_result` 之后。
- RED 实测：text(创建 seq=3) → tool_call(4) → tool_result(5) → text.delta(6) → text.ended(7) → tail(8) 后，`list_parts` 返回 `tool_call, tool_result, text, tail` 且 text.seq=7（期望 `text, tool_call, tool_result, tail` 且 text.seq=3）。

### 2. 消息 upsert 覆盖 seq/created_at_ms——确认（RED 复现）

- `projector.py::_on_message_created`（改前 1522-1530）与 `_on_conversation_message`（改前 1594-1611）均 `ON CONFLICT(message_id) DO UPDATE SET ... seq = excluded.seq, created_at_ms = excluded.created_at_ms`。
- 流式 assistant 先由 `_ensure_message_stub` 建骨架（seq=首 part 事件 seq），轮末 `message.assistant` 合并时把 seq 改到轮末事件 seq；若流式期间有排队 `message.user` 事件落在两者之间（内核 pending 队列允许），消息顺序被改成 `u1, u2, a1`（期望 `u1, a1, u2`）。legacy `message.created` 重放同样改写首次 seq/created_at_ms。

### 3. 读面契约

- `list_messages` 保持 `WHERE seq > after_seq ORDER BY seq ASC LIMIT ?` 与 `next_cursor=末条 seq` 契约逐字不变；现语义 = 首次创建 seq 升序（新写入与重建）。
- `list_parts` 改为 `ORDER BY rowid ASC`（首次创建序；见下存量兼容）。

## 二、改动文件清单（精确路径 + 区段）

1. `modules/模块i_EurekaProkaryon/readmodel/projector.py`
   - `_on_message_created` ON CONFLICT 区段（现 1526-1528）：DO UPDATE 移除 `seq`、`created_at_ms`（仅保留 session_id/role 更新）。
   - `_on_conversation_message` ON CONFLICT 区段（现 1598-1602）：DO UPDATE 移除 `seq`、`created_at_ms`（保留 content/data 合并）。
   - `_upsert_part` ON CONFLICT 区段（现 2052-2056）：DO UPDATE 移除 `seq`（保留 message_id/session_id/type/data 更新）。
2. `modules/模块i_EurekaProkaryon/readmodel/query.py`
   - `list_messages` docstring（现 288-294）：记录 seq=首次创建 seq + 存量库边界；SQL 未改。
   - `list_parts`（现 329-342）：`ORDER BY seq ASC, part_id ASC` → `ORDER BY rowid ASC`，docstring 说明新库/存量库方案与 seq 透出口径。
3. `modules/模块i_EurekaProkaryon/readmodel/test_part_order.py`（新增）
   - 5 个测试：流式 part 首次序、流式消息 stub 合并保持创建 seq/序、legacy message.created 重放首义胜、存量库被覆盖 seq 的 parts 用 rowid 恢复、消息 seq/after_seq 分页契约不变。
4. `modules/模块0_核适配层/u0_http_bridge.py`
   - `_bp2_compat_messages_with_seq` 排序区段（现 6461-6468）：排序 key 由 `_message_created_ms` 改为 `(_message_created_ms, seq)` 降序 tie-break（仅此顺序区段；其余桥代码未改）。
5. `modules/模块0_核适配层/test_20261218_compat_order_tiebreak.py`（新增）
   - 2 个测试：等毫秒 tie 必须 seq 降序（新→旧）；`_rewind_fetch_last_user_message_id` 等毫秒时取最新 user。

## 三、红→绿原始数字（日志均在 evidence_K/）

| 跑次 | 命令目标 | 结果 | 日志 |
|---|---|---|---|
| RED | `readmodel/test_part_order.py` | **4 failed, 1 passed**（0.60s） | `red_part_order_pytest.txt` |
| GREEN | `readmodel/test_part_order.py` | **5 passed**（0.46s） | `green_part_order_pytest.txt` |
| RED | 桥 `test_20261218_compat_order_tiebreak.py` | **2 failed**（0.92s） | `red_bridge_tiebreak_pytest.txt` |
| GREEN | 桥 `test_20261218_compat_order_tiebreak.py` | **2 passed**（0.86s） | `green_bridge_tiebreak_pytest.txt` |
| 回归 | `readmodel/` 全目录 | **129 passed, 2 warnings**（32.67s） | `green_readmodel_regression.txt` |
| 回归 | `event/test_rewind.py` | **4 passed**（0.64s） | `green_event_rewind_regression.txt` |
| 回归 | `session/test_20261208_history_readmodel_priority.py` | **8 passed**（0.54s） | `green_session_history_priority.txt` |
| 基线（改桥前） | 桥 rewind + p1_projection_seq + history_user_content_recall | **30 passed**（12.78s） | `baseline_bridge_related.txt` |
| 回归（改桥后） | 同上三文件（rewind + p1_projection_seq + history_user_content_recall） | **30 passed**（11.85s；新增 tiebreak 文件单独 2 passed） | `green_bridge_related_regression.txt` |

> 注：`green_bridge_related_regression.txt` 是改桥后跑的既有三文件（30 passed）；新增 tiebreak 文件单独日志见上行。全量 readmodel 已含 `test_readmodel.py`、`test_terminal_closes_streaming_parts.py`、`test_leafK_incremental_cursor.py` 等。

## 四、存量库兼容方案与边界

- **方案（rm_part）**：SQLite `rm_part` 为普通 rowid 表；`INSERT ... ON CONFLICT DO UPDATE` 不改写既有 rowid，rebuild 重放按事件序插入、rewind/purge 删除不改变剩余行相对 rowid 序。因此 `list_parts ORDER BY rowid ASC` 对新旧库都等于首次创建序；旧库被覆盖的 `seq` 不再影响排序。
- **seq 字段口径**：读面返回的 `part.seq` 仍原样透出存储值（不伪造/不改写）；新库中等于首次创建 seq；旧库中可能非单调（历史存量事实，未做迁移）。
- **消息存量边界**：`list_messages` 必须保持 `seq` 升序 + `after_seq` 分页契约（不破坏既有读面），故不能用 rowid 重排消息。新写入/重建后消息 seq=首次创建 seq 已正确；旧库中已被 `message.assistant` 覆盖的流式消息若没有其它消息事件插入两者之间（正常串行轮次），相对消息顺序仍正确；仅在“流式期间排队 user 消息落在 stub 与 message.assistant 之间”的旧数据上可能把 assistant 排到后到 user 之后——无迁移脚本时无法无损还原首次 seq（不伪造 seq、不破坏 cursor 契约）。该边界写入 `query.list_messages` docstring；如需旧库彻底纠正可从 ledger `rebuild_all()`（或后续迁移）重放，本叶未自动执行。
- **rewind 边界**：`event/rewind.py::_repair_readmodel` 按 `seq >= before_seq` 删除 rm_part/rm_message；新语义下 seq=首次创建 seq，故创建于 boundary 之前的流式 part/message 不再因后续 delta 更新被误删。既有 rewind 测试 4 passed。

## 五、bridge 是否需要修改及证据

- **修改（顺序区段）**：`u0_http_bridge.py::_bp2_compat_messages_with_seq`（6461-6468）等毫秒 tie 缺陷已用 RED 复现（2 failed）→ 改为 `(created_ms, seq)` 降序后 GREEN（2 passed）。功能性证据：tie 场景下 `_rewind_fetch_last_user_message_id` 改前返回旧 user `m_old`，改后返回最新 user `m_new`。
- **无需改 `_normalize_prokaryon_message` / `_project_message`**：两者均按输入 `raw_parts` 顺序线性遍历（normalize 2517-2607，project 2332-2386），不做 parts 排序；`list_parts` 修复后创建序直接透传。`tool_result` 归并到对应 `tool_call` 的位置语义不变；仅“无 text part 时”的合成文本 user 头部 / assistant 尾部为既有约定。
- **未改的相邻点（越界登记）**：`u0_kernel_adapter.py::_project_prokaryon_messages`（约 2657）同样只按 `_message_created_ms` 降序 stable tie；该文件不在本叶允许写面（仅允许 `u0_http_bridge.py` 顺序区段），作为残余登记，未修改。

## 六、未闭合 / 残余

- 未做真实 GUI/TUI 手工活测（契约禁止）；由组级 lead / 叶 O 集成验收。
- 存量 rm_message 覆盖 seq 的有限边界见第四节（未提供迁移脚本；rebuild 可恢复）。
- `u0_kernel_adapter._project_prokaryon_messages` 等毫秒 tie 排序未修（写面越界，残余）。
- 未宣称全局闭合；仅叶 K 最小可验收单元（内核 readmodel 顺序 + 桥 compat tie 顺序）交付。
