# R-8 · 下游消费者假设清单（message / part 顺序）

> 目的：钉死 stub→merge 后，确认「`part.text.started/delta` 可先于 `message.assistant`」这一事实
> 是否破坏下游对 message 顺序的假设。范围：面-B 内部读面 + 面-D（渲染消费/集群树）+ 面-E（验收）。
> 生成：2026-11-26（laneB 残差收尾叶 B）。

## 一、结论（一句话）

**没有任何下游消费者要求「`message` 必须先于 `part`」**。stub→merge 只影响 readmodel 内部建行顺序，
对外读面（`list_messages`）仍按 `seq` 稳定序返回，故下游不受影响；唯一需知晓的是「assistant message
可能先以骨架存在、`message.assistant` 晚到合并」——而该合并语义在内核侧早已实现（`_project_history_nodes` 同款）。

## 二、逐消费者

| 消费者 | 位置 | 读什么顺序 | 假设 message 先于 part？ | 结论 |
|---|---|---|---|---|
| readmodel 读面 | `readmodel/query.py:193-237` `list_messages` / `list_parts` | messages `ORDER BY seq ASC`；parts `ORDER BY seq, part_id` | 否——按 `message_id` 关联 parts，不依赖写入先后 | 安全 |
| 内核历史重建 | `session/execution.py:357-460` `_project_history_nodes` | 账本 `(aggregate_id, seq)` 升序 | 否——**显式**处理「part 生命周期先落、`message.assistant` 晚到并入已存在 node」（同 R-8 语义） | 安全（同构） |
| 会话读取工具 | `session/builtin_tools.py:757-779` | 按 `after_seq` 分页遍历 messages，拼接 text parts | 否——遍历已投影 messages，顺序为 messages 列表序 | 安全 |
| EAS GetHistory（cherry-main） | `EurekaAgentService.ts:2501-2513 / 2859-2913 / 2976-3013` | 以 orderedParts 重建 block，`messageId` 归组，`role==='assistant'` 取文本 | 否——按 part 自带 `messageId` 归组；blocks 顺序跟 part 序，不要求 message 行先出现 | 安全 |
| cherry SessionMessageService | `SessionMessageService.ts:86-87 / 514` | `part.text` 追加到 textBuffer，assistant role 归并 | 否——按到达序累积文本 | 安全 |
| 面-D：集群树（模块12） | `modules/模块12_集群树可视化/src/domain/turnTimeline.ts`、`workTime.ts`、`view/*` | 会话/回合结构、终态、忙态、时间线 | **否**——集群树读 session/turn 结构，不读 message/part 文本顺序 | 无影响 |
| 面-D：IDE 面板（模块8） | `modules/模块8_IDE协同面/src/*` | 文件树 / diff / 终端 / 搜索 | **否**——不消费聊天 message 顺序 | 无影响 |
| 面-E：验收·测量 | `test_reports/**` 测量脚本 | 指标/证据（p50、写放大、端口等） | **否**——读测量产物，不读 message 顺序 | 无影响 |

## 三、风险与边界

1. **骨架行短暂可见**：在 `part.text.started` 与 `message.assistant` 之间，readmodel 中该 assistant
   message 的 `content` 为 `NULL`（stub），`data` 为空；`message.assistant` 到达后合并填充。
   → 若有消费者在**流式窗口内**直接读 readmodel 的 `content`，会得到 `NULL` 而非空串；应以
   `rm_part.text` 或 `content is None` 判「尚未收尾」，不要把它当作「空回复」。当前无此类消费者。
2. **`seq` 语义**：stub 的 `seq` 取 `part.text.started` 事件的 seq；`message.assistant` 合并时改回其
   自身 `seq`（`data.seq ?? event.seq`）。同一会话内 `UNIQUE(session_id, seq)` 仍成立（R-8 契约测试覆盖）。
3. **不改顺序契约**：`list_messages` 的 `ORDER BY seq ASC` 与 `list_parts` 的 `ORDER BY seq, part_id`
   **未变**；`next_cursor = 末条 seq` 语义未变。
4. **面-D/面-E 若要消费聊天文本**（如未来详情卡展示历史），应经 EAS GetHistory / readmodel
   `list_messages`，不要假设「message 行必然先于其 part 出现」。

## 四、复算入口

- 契约测试：`modules/模块i_EurekaProkaryon/readmodel/test_readmodel.py::test_r8_stub_then_assistant_merges_green`
  与 `::test_r8_stub_merge_contract_red_when_merge_removed`（RED+GREEN）。
- 代码定位：`readmodel/projector.py:814-843`（`_ensure_message_stub`）、`:744-786`（合并 upsert）、
  `:864-967`（started/delta/ended）。
