# L-MSG 阶段 1：消费者映射（D-LKM-2 `sess.messages` / `sess.prompts` 热窗口）

> 叶角色：L-MSG（Wave 2a / D-LKM-2 单会话消息热窗口）。approval_ref=`human-20261205-longrun-soak`。
> 本文件是**改码前置**产物：在任何截断/裁剪/改码之前冻结「谁读历史、读什么、需不需要全量」。
> 行号以 2026-12-05 断面 `modules/模块i_EurekaProkaryon/` 为准（execution.py 约 3804 行）。

## 一、结论速览

- `sess.messages`（`list[MessageNode]`，`SessionState.messages`，execution.py:500）是**执行面内存历史**。
- **durable 权威源** = 事件账本（`port.fetch_events` / `port.events_for`），由 `_project_history_nodes(events)`（execution.py:583）可**完整重建**为同形 `MessageNode`——**含** user/assistant/part text（单条 & 流式双形）、`tool.call`/`tool.result`（tool_calls/tool_results）、user `attachments`。
- 因此「内存热窗口 + durable 按需回读」在原理上可行：**旧消息可从账本无损重建**，不需要把全量历史常驻内存。
- **必须全量**的三处：`_model_messages`（模型回放）、`messages()` 的旧页（读面越界页）、adopt/rebuild（恢复）。其余**只需当前回合**或**只需热窗口**。
- `sess.prompts` 已在 L-KM 收敛为 512 封顶（`_remember_prompt_locked`）；本叶不重复改，只登记。

## 二、`sess.messages` 消费者清单（file:line · 读取目的 · 需全量/热窗/当前回合）

| # | file:line | 路径/用途 | 读取目的 | 需求分类 |
|---|---|---|---|---|
| M1 | execution.py:1816 `_admit_locked` | 受理新 user 消息 | **写**：追加 user `MessageNode`（durable `message.user` 已先落账） | 当前回合（写） |
| M2 | execution.py:2768 `_ensure_assistant_node_locked` | 回合内 assistant 节点建立 | **写/扫**：按 `assistant_mid` 找或追加 assistant 节点 | 当前回合 |
| M3 | execution.py:2780 `_update_assistant_part_text_locked` | 回合内流式 part 文本更新 | **写/扫**：按 `assistant_mid`+`part_id` 更新/追加 part | 当前回合 |
| M4 | execution.py:2799 `_model_messages` | 模型回放（OpenAI chat messages） | **读全量**：按 seq 排序回放 user+assistant(tool_calls)+tool 结果；孤儿 tool_call 跳过 | **必须全量** |
| M5 | execution.py:2905 `_turn_user_text` | 工具意图判定 | **读当前回合**：仅找 `active_message_id` 的 user 文本 | 当前回合 |
| M6 | execution.py:3104 `_append_tool_result` | 回填 tool 结果 | **写/扫**：按 `assistant_mid` 把 tool_result 记到对应 assistant 节点 | 当前回合 |
| M7 | execution.py:3145 `_project_part` | runner=None 合成 part | **写/扫**：追加 part（含创建 assistant 节点） | 当前回合 |
| M8 | execution.py:3574 `ExecutionService.messages()` | GET `/session/:id/message` 读面 | **分页读**：`seq > after_seq`，前 `limit`（≤200）+ `next_cursor` | **热窗 + 旧页 durable** |
| M9 | execution.py:1004 `_rebuild_readonly` | B9 淘汰后只读重建 | **读全量**：从账本投影临时 `SessionState`（不驻留） | 必须全量（durable） |
| M10 | execution.py:3752 `adopt_session` | 写面接手 / 重启重建 | **读全量**：从账本投影并**驻留** `_sessions` | 必须全量（durable） |
| M11 | builtin_tools.py:1961 `task` 工具 | 父读子会话历史 | 调 `service.messages(...)` 分页（同 M8） | 热窗 + 旧页 durable |
| M12 | http_api.py:957 | HTTP 路由 | 调 `service.messages(...)`（同 M8） | 透传 |
| M13 | router.py:1735 `messages` / 1760 `_replay_messages` / 1537 `_readmodel_messages` | router 读面（多 shard / readmodel 装配） | **不读 `sess.messages`**：走 readmodel `query.list_messages` 或 durable `fetch_events`+`_project_history_nodes` | 全量（durable/readmodel，独立路径） |

> M13 说明：router 读路径已**完全绕开** `sess.messages`，直接用 readmodel/账本，是外部读面同一契约的**第二实现**。本叶改动不触碰它（保证外部读语义不变）。

## 三、`sess.prompts` 消费者清单

| # | file:line | 用途 | 需求 |
|---|---|---|---|
| P1 | execution.py:861 `_remember_prompt_locked` | 写幂等重放条目（同 `message_id`） | **写**；L-KM 已封顶 `prompt_cache_max`（默认 512，env `EUREKA_PROMPT_CACHE_MAX`，0=旧行为） |
| P2 | execution.py:1628 `prompt()` | 读幂等（同 `message_id` 同载荷→重放；异载荷→409） | 仅最近 N 条重放窗口（L-KM 已收敛） |

> `sess.prompts` 只服务**幂等重放**，**不参与**历史读取/模型回放；L-KM 修复已覆盖。本叶**不改** prompts，仅在热窗口实现中确保互不干扰。

## 四、prompt assembly / 历史回放

- `prompt_assembly.py`：只生成 **system 文本 / skills / instructions**，**不读** `sess.messages` 历史（grep 无 `.messages` 读点）。历史回放完全由 `_model_messages`（M4）承担。
- 故「prompt assembly 语义等价」的判据 = `_model_messages` 对同一历史产生**等价** chat messages（不能因淘汰而丢旧 user/assistant/tool）。

## 五、durable 可重建性核验（为什么旧消息可从账本无损回读）

`_project_history_nodes`（execution.py:583-719）逐事件重建：
- `message.user` → user 节点 + parts + `attachments`（data.attachments）。
- `message.assistant` → assistant 节点（与先到的 part 生命周期并合，不重复）。
- `part.text` / `part.text.started` / `part.text.delta` / `part.text.ended` → 双形 part（delta 累积）。
- `tool.call` → assistant 节点 `tool_calls`（tool_call_id/name/arguments）。
- `tool.result` → assistant 节点 `tool_results`（tool_call_id/name/content/ok/error_code）。

⇒ 模型回放所需的全部字段（role/content/tool_calls/tool_results）均可在 durable 重建，**热窗口淘汰不会丢模型上下文**（前提：durable 已落账——写入路径一贯 durable-first）。

## 六、已知边界 / 残差（映射阶段识别，供阶段 2 判定）

1. **单请求 5000 上限**：`gateway.py` `MAX_QUERY_LIMIT=5000`（`fetch_events` 单次最多 5000 事件）。现有 `_rebuild_readonly`/`adopt_session`/`_replay_messages` 均以 `limit=5000` 拉取——**>5000 事件（≈>1600~2500 消息）的会话在既有重建路径上已被静默截断**（潜在既有缺陷）。本叶的 durable 回读**必须分页**，顺带修复此截断（仅影响超长会话，短会话零变化）。
2. **user `part_id` 非 durable**：`_admit_locked` 内存 user 节点用 `new_part_id()`，而 durable `message.user` 不含 part_id；重建时合成为 `prt_{seq}`。故 user 消息 `part_id` 在「内存驻留」与「淘汰后重建」间**本就不同**（既有 B9 行为）。热窗口会让长会话旧 user 消息走重建 part_id——与既有淘汰行为同源，非本叶新引入的契约变更；`/message` 公开投影契约（`public/interface_stub` `KernelMessage` = id/type/content/time/model）**不含 part_id/next_cursor**，不构成 public 契约钉死。
3. **读面语义**：`messages()` 只保证「分页返回的每个 message 来自单一来源（内存或 durable）」，不承诺跨页 part_id 恒等——与既有 B9 淘汰口径一致。

## 七、映射判定（进入阶段 2）

- **需全量**：M4（模型回放）、M8 旧页、M9/M10（恢复）。
- **只需热窗**：M8 近页、M11/M12 透传。
- **只需当前回合**：M2/M3/M5/M6/M7（当前 run 消息必须驻留/保护，不得因淘汰读不到）。
- 未完成本映射前**不得**截断/改码——本文件即完成标记。
